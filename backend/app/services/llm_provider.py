import os
from typing import Optional, Dict, Any


class LLMProvider:
    """Abstracts LLM calls. By default this is a stub. Configure OPENAI_API_KEY to enable OpenAI.

    NOTE: No LLM dependency declared by user, so this file provides a safe stub and
    an optional OpenAI-based path if the `openai` package is installed and configured.
    """

    def __init__(self):
        self.provider = None
        self.client = None
        if os.getenv("OPENAI_API_KEY"):
            try:
                import openai

                openai.api_key = os.getenv("OPENAI_API_KEY")
                self.provider = "openai"
                self.client = openai
            except Exception:
                self.provider = None

    def generate(self, prompt: str, max_tokens: int = 512) -> Dict[str, Any]:
        if self.provider == "openai" and self.client is not None:
            resp = self.client.ChatCompletion.create(
                model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_tokens,
            )
            return {"text": resp.choices[0].message.content, "raw": resp}
        # Fallback stub
        return {"text": "[LLM_STUB] No LLM configured. Install openai and set OPENAI_API_KEY.", "raw": None}
