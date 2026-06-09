from typing import Dict, Any
import os

try:
    from guardrails import Guard
except Exception:
    Guard = None


class GuardrailsService:
    def __init__(self, rails_path: str = "./backend/guardrails/rails.yml"):
        self.rails_path = rails_path
        self.guard = None
        if Guard is not None and os.path.exists(rails_path):
            try:
                self.guard = Guard.from_path(rails_path)
            except Exception:
                self.guard = None

    def validate_input(self, text: str) -> Dict[str, Any]:
        # Try using guardrails if available
        if self.guard is not None:
            try:
                r = self.guard.run(input=text, mode="no_llm")
                if r.issues:
                    return {"ok": False, "reason": "guardrails_input_blocked", "details": r.issues}
                return {"ok": True}
            except Exception:
                pass
        # Fallback basic checks
        if not text or len(text.strip()) < 5:
            return {"ok": False, "reason": "input_too_short"}
        if "DROP TABLE" in text.upper():
            return {"ok": False, "reason": "malicious_sql"}
        return {"ok": True}

    def validate_output(self, output: Dict[str, Any]) -> Dict[str, Any]:
        if self.guard is not None:
            try:
                r = self.guard.run(input=output, mode="no_llm")
                if r.issues:
                    return {"ok": False, "reason": "guardrails_output_blocked", "details": r.issues}
                # If guard produced a transformed output, return it
                if hasattr(r, "output") and r.output:
                    return {"ok": True, "output": r.output}
            except Exception:
                pass
        if not isinstance(output, dict):
            return {"ok": False, "reason": "invalid_output_type"}
        # Fallback PII redaction
        sanitized = self._redact_pii_in_output(output)
        return {"ok": True, "output": sanitized}

    def _redact_pii_in_output(self, data: Dict[str, Any]) -> Dict[str, Any]:
        import re
        txt = str(data)
        patterns = [r"\b\d{3}-\d{2}-\d{4}\b", r"\b4[0-9]{12}(?:[0-9]{3})?\b", r"api[_-]?key\b[:=]\s*\S+"]
        s = txt
        for p in patterns:
            s = re.sub(p, "[REDACTED]", s)
        # Best-effort: return original structure but with redaction applied to string fields
        def redact(obj):
            if isinstance(obj, str):
                out = obj
                for p in patterns:
                    out = re.sub(p, "[REDACTED]", out)
                return out
            if isinstance(obj, dict):
                return {k: redact(v) for k, v in obj.items()}
            if isinstance(obj, list):
                return [redact(v) for v in obj]
            return obj

        return redact(data)

