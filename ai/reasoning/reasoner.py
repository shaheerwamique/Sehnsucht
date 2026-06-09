"""
Reasoning Layer - LLM-based synthesis and analysis

Responsibilities:
- Re-rank search results using LLM judgment
- Extract root cause from context
- Generate remediation recommendations
- Synthesize information from multiple sources

Libraries:
- openai (optional, with fallback to heuristics)
- tavily-python (for web research)
"""
from typing import List, Dict, Any, Optional
import os

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None


class ReasonerService:
    """LLM-based reasoning and synthesis."""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4"):
        """Initialize reasoner.
        
        Args:
            api_key: OpenAI API key (or use OPENAI_API_KEY env var)
            model: Model name to use
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = model
        self.client = None
        
        if self.api_key and OpenAI is not None:
            self.client = OpenAI(api_key=self.api_key)
    
    def synthesize_root_cause(
        self,
        query: str,
        similar_tickets: List[Dict[str, Any]],
        code_results: List[Dict[str, Any]],
    ) -> str:
        """Synthesize root cause from search results.
        
        Args:
            query: Original user query
            similar_tickets: Relevant historical tickets
            code_results: Relevant code files
            
        Returns:
            Root cause analysis text
        """
        if self.client is None:
            return self._heuristic_root_cause(query, similar_tickets, code_results)
        
        # Build context for LLM
        context = f"""
        User Issue: {query}
        
        Similar Historical Tickets:
        {self._format_tickets(similar_tickets)}
        
        Relevant Code Files:
        {self._format_code(code_results)}
        
        Based on this context, provide a concise root cause analysis.
        """
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a senior software engineer analyzing issues."},
                    {"role": "user", "content": context},
                ],
                temperature=0.3,
                max_tokens=500,
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"LLM error: {e}")
            return self._heuristic_root_cause(query, similar_tickets, code_results)
    
    def _heuristic_root_cause(
        self,
        query: str,
        similar_tickets: List[Dict[str, Any]],
        code_results: List[Dict[str, Any]],
    ) -> str:
        """Fallback heuristic root cause generation."""
        parts = []
        
        if similar_tickets:
            parts.append(f"Similar to {len(similar_tickets)} historical issue(s).")
        else:
            parts.append("This appears to be a new issue pattern.")
        
        if code_results:
            parts.append(f"Likely related to {len(code_results)} code file(s).")
        
        parts.append(f"Investigation focus: {query[:100]}")
        
        return " ".join(parts)
    
    def _format_tickets(self, tickets: List[Dict[str, Any]]) -> str:
        """Format tickets for LLM context."""
        if not tickets:
            return "None found"
        
        lines = []
        for t in tickets:
            lines.append(f"- {t.get('id', 'unknown')}: {str(t)[:200]}")
        return "\n".join(lines[:3])
    
    def _format_code(self, code_results: List[Dict[str, Any]]) -> str:
        """Format code results for LLM context."""
        if not code_results:
            return "None found"
        
        lines = []
        for c in code_results:
            lines.append(f"- {c.get('id', 'unknown')}: {c.get('file_path', 'unknown')}")
        return "\n".join(lines[:3])
    
    def generate_fix_recommendations(
        self,
        query: str,
        root_cause: str,
    ) -> List[str]:
        """Generate remediation recommendations.
        
        Args:
            query: Original query
            root_cause: Root cause analysis
            
        Returns:
            List of remediation steps
        """
        if self.client is None:
            return self._heuristic_recommendations(query, root_cause)
        
        prompt = f"""
        Issue: {query}
        Root Cause: {root_cause}
        
        Provide 3-5 specific remediation steps. Return as a JSON array of strings.
        """
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a senior software engineer."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
                max_tokens=300,
            )
            # Parse response (simplified)
            text = response.choices[0].message.content.strip()
            import json
            try:
                return json.loads(text)
            except:
                return [line.strip() for line in text.split("\n") if line.strip()]
        except Exception:
            return self._heuristic_recommendations(query, root_cause)
    
    def _heuristic_recommendations(self, query: str, root_cause: str) -> List[str]:
        """Fallback recommendations."""
        return [
            "Review code changes related to the issue",
            "Check system logs for error patterns",
            "Verify database connections and timeouts",
            "Run comprehensive test suite",
            "Deploy fix to staging environment first",
        ]
