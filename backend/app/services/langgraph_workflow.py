import asyncio
from typing import Dict, Any, List, Optional
from .embeddings import get_embeddings
from .vector_store import get_store
from .tavily_service import TavilyService
from .llm_provider import LLMProvider
from ..core.config import settings
from ..services.guardrails_service import GuardrailsService
import numpy as np


class TraceabilityWorkflow:
    """Implements the LangGraph-like workflow with concrete nodes:
    - Classifier
    - Re-ranker
    - Ticket Analyzer
    - Code Analyzer
    - Root Cause Reasoner
    - Fix Recommender
    - Traceability Mapper
    - Response Synthesizer
    """

    def __init__(self):
        self.embedding = get_embeddings(settings.embedding_model)
        self.tavily = TavilyService()
        self.llm = LLMProvider()
        self.guard = GuardrailsService()

    async def run(self, request_text: str) -> Dict[str, Any]:
        # Node 0: Guardrails input validation
        vin = self.guard.validate_input(request_text)
        if not vin.get("ok"):
            return {"status": "blocked", "reason": vin.get("reason"), "details": vin.get("details")}

        # Node 1: Classifier - embed and search ticket/test/code/pdf stores
        qvec = np.array(self.embedding.embed([request_text])[0]).astype(np.float32)

        tickets_store = get_store("faiss", qvec.shape[0], "./vector_store/tickets")
        ticket_matches = tickets_store.search(qvec, top_k=10)
        top_score = max([m.get("score", 0.0) for m in ticket_matches], default=0.0)
        if top_score >= settings.ticket_similarity_threshold:
            classification = "existing"
        elif top_score >= settings.new_issue_threshold:
            classification = "new"
        else:
            classification = "fallback"

        # Node 2A: Re-ranker - use LLM to re-rank top K tickets if LLM available
        reranked = await self._rerank_tickets(request_text, ticket_matches)

        # Node 3A: Ticket Analyzer - summarize and extract hints
        analyzed = await self._analyze_tickets(reranked)

        # Node 2B: Code Analyzer - search code store
        code_store = get_store("faiss", qvec.shape[0], "./vector_store/code")
        code_matches = code_store.search(qvec, top_k=10)

        # Node 3B: Root Cause Reasoner - combine request, tickets and code
        root_cause = await self._reason_root_cause(request_text, analyzed, code_matches)

        # Node 4B: Fix Recommender - generate candidate files/functions to change
        fix_recs = await self._recommend_fixes(request_text, code_matches, analyzed)

        # Node 5: Traceability Mapper - map tests to run/create
        tc_store = get_store("faiss", qvec.shape[0], "./vector_store/testcases")
        tests = tc_store.search(qvec, top_k=20)
        tests_to_run = [t.get("metadata") for t in tests]

        # Node 6: Response Synthesizer
        response = {
            "classification": classification,
            "confidence": float(top_score),
            "similar_tickets": [t.get("metadata") for t in reranked],
            "root_cause": root_cause,
            "solution_summary": None,
            "code_recommendations": fix_recs,
            "tests_to_run": tests_to_run,
            "tests_to_create": [],
            "references": [],
        }

        # If low confidence, enrich via Tavily
        if response["confidence"] < settings.new_issue_threshold:
            research = self.tavily.research(request_text)
            response["references"].extend([r.get("url") for r in research if r.get("url")])

        # Validate output via Guardrails
        vout = self.guard.validate_output(response)
        if not vout.get("ok"):
            return {"status": "blocked", "reason": vout.get("reason"), "details": vout.get("details")}

        await asyncio.sleep(0)
        return response

    async def _rerank_tickets(self, query: str, matches: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        if not matches:
            return []
        if self.llm.provider is None:
            return matches
        # Build prompt for re-ranking
        prompt = "Re-rank these tickets by relevance to the query:\nQuery:\n" + query + "\n\nTickets:\n"
        for m in matches:
            meta = m.get("metadata", {})
            prompt += f"- {meta.get('ticket_id', '')}: {meta.get('title', '')}\n"
        gen = self.llm.generate(prompt, max_tokens=256)
        # Simple parse: if LLM returns ticket ids in order, reorder accordingly
        text = gen.get("text", "")
        order = [line.strip().split(":")[0] for line in text.splitlines() if line.strip()]
        if not order:
            return matches
        id_to_match = {str(m.get("metadata", {}).get("ticket_id")): m for m in matches}
        reordered = [id_to_match[i] for i in order if i in id_to_match]
        return reordered or matches

    async def _analyze_tickets(self, tickets: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        out = []
        for t in tickets:
            meta = t.get("metadata", {})
            title = meta.get("title") or ""
            # ask LLM to summarize and extract root cause hints
            prompt = f"Summarize and extract root cause hints and impacted components for ticket:\nTitle: {title}\nDescription: {meta.get('description','') or ''}"
            gen = self.llm.generate(prompt)
            out.append({"ticket_id": meta.get("ticket_id"), "summary": gen.get("text")})
        return out

    async def _reason_root_cause(self, query: str, analyzed: List[Dict[str, Any]], code_matches: List[Dict[str, Any]]) -> str:
        prompt = "Given the user request and the following ticket analyses and code snippets, propose the most likely root cause.\nRequest:\n" + query + "\n\nTickets:\n"
        for a in analyzed:
            prompt += f"- {a.get('ticket_id')}: {a.get('summary')}\n"
        prompt += "\nCode candidates:\n"
        for c in code_matches[:5]:
            meta = c.get("metadata", {})
            prompt += f"- {meta.get('repo','')}/{meta.get('path','')} (chunk {meta.get('chunk_index')}):\n{meta.get('snippet','[snippet unavailable]')}\n"
        gen = self.llm.generate(prompt, max_tokens=400)
        return gen.get("text")

    async def _recommend_fixes(self, query: str, code_matches: List[Dict[str, Any]], analyzed: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        # use lightweight heuristics + LLM to propose files/functions to change
        recs = []
        for c in code_matches[:10]:
            meta = c.get("metadata", {})
            recs.append({"repo": meta.get("repo"), "path": meta.get("path"), "score": c.get("score")})
        if self.llm.provider is not None:
            prompt = "Propose remediation steps and candidate functions/files to inspect for the following request:\n" + query
            gen = self.llm.generate(prompt, max_tokens=400)
            recs.append({"llm_suggestion": gen.get("text")})
        return recs
