"""
Guardrails Layer - Input and output validation, PII detection, safety checks

Flow:
1. INPUT VALIDATION (before processing)
   - Length checks (minimum 5 chars)
   - SQL injection patterns (DROP TABLE, DELETE FROM, etc.)
   - Script injection (<script>, onerror, etc.)
   - PII detection (optional)
   
2. PROCESSING (after analysis)
   - JSON schema validation
   - Type checking
   
3. OUTPUT VALIDATION (before returning to user)
   - Schema enforcement
   - PII redaction (SSN, credit cards, API keys)
   - Confidence threshold checks

Libraries:
- guardrails-ai: Optional YAML-based rules
- Fallback: regex-based patterns (always available)

PII Patterns to redact:
- \b\d{3}-\d{2}-\d{4}\b = SSN (123-45-6789)
- \b4[0-9]{12}(?:[0-9]{3})?\b = Visa-like card
- api[_-]?key\b[:=]\s*\S+ = API keys
- password\s*[:=]\s*\S+ = Passwords
"""
import re
from typing import Dict, Any, List
import os

try:
    from guardrails import Guard
except ImportError:
    Guard = None


class InputValidator:
    """Validates and sanitizes user input."""
    
    # Patterns for blocking malicious content
    MALICIOUS_PATTERNS = [
        r"DROP\s+TABLE",
        r"DELETE\s+FROM",
        r"<script[^>]*>",
        r"onerror\s*=",
        r"onclick\s*=",
        r"eval\(",
        r"exec\(",
    ]
    
    # Patterns for PII detection (alert, don't block by default)
    PII_PATTERNS = {
        "ssn": r"\b\d{3}-\d{2}-\d{4}\b",
        "credit_card": r"\b4[0-9]{12}(?:[0-9]{3})?\b",
        "api_key": r"api[_-]?key\s*[:=]\s*\S+",
        "password": r"password\s*[:=]\s*\S+",
    }
    
    def __init__(self):
        self.compiled_malicious = [re.compile(p, re.IGNORECASE) for p in self.MALICIOUS_PATTERNS]
        self.compiled_pii = {k: re.compile(p, re.IGNORECASE) for k, p in self.PII_PATTERNS.items()}
    
    def validate(self, text: str, allow_pii: bool = False) -> Dict[str, Any]:
        """Validate input text.
        
        Args:
            text: User input
            allow_pii: If False, warn about PII but don't block
            
        Returns:
            {
                "valid": bool,
                "reason": str (if invalid),
                "pii_detected": List[str] (if found),
            }
        """
        # Length check
        if not text or len(text.strip()) < 5:
            return {"valid": False, "reason": "Input too short (minimum 5 characters)"}
        
        # Malicious content check
        for pattern in self.compiled_malicious:
            if pattern.search(text):
                return {"valid": False, "reason": f"Potentially malicious pattern detected"}
        
        # PII detection
        pii_found = []
        for pii_type, pattern in self.compiled_pii.items():
            if pattern.search(text):
                pii_found.append(pii_type)
        
        if pii_found and not allow_pii:
            return {
                "valid": True,  # Allow, but warn
                "reason": None,
                "pii_detected": pii_found,
                "warning": f"PII detected: {', '.join(pii_found)}. Consider redacting.",
            }
        
        return {"valid": True}


class OutputValidator:
    """Validates and sanitizes output before returning to user."""
    
    # Patterns to redact in output
    REDACTION_PATTERNS = {
        "ssn": r"\b\d{3}-\d{2}-\d{4}\b",
        "credit_card": r"\b4[0-9]{12}(?:[0-9]{3})?\b",
        "api_key": r"(?:api[_-]?key|password|secret)\s*[:=]\s*\S+",
    }
    
    def __init__(self):
        self.compiled_patterns = {k: re.compile(p, re.IGNORECASE) for k, p in self.REDACTION_PATTERNS.items()}
    
    def validate_schema(self, output: Dict[str, Any]) -> Dict[str, Any]:
        """Validate output matches expected schema.
        
        Expected schema:
        {
            "classification": str (existing|new|fallback),
            "confidence": float (0-1),
            "similar_tickets": List,
            "root_cause": str,
            "code_recommendations": List,
            "tests_to_run": List,
            "tests_to_create": List,
        }
        """
        if not isinstance(output, dict):
            return {"valid": False, "reason": "Output must be a dictionary"}
        
        required_fields = ["classification", "confidence"]
        for field in required_fields:
            if field not in output:
                return {"valid": False, "reason": f"Missing required field: {field}"}
        
        if not isinstance(output.get("confidence"), (int, float)):
            return {"valid": False, "reason": "confidence must be a number"}
        
        return {"valid": True}
    
    def redact_pii(self, data: Any) -> Any:
        """Recursively redact PII from data structure."""
        if isinstance(data, str):
            redacted = data
            for pattern in self.compiled_patterns.values():
                redacted = pattern.sub("[REDACTED]", redacted)
            return redacted
        
        if isinstance(data, dict):
            return {k: self.redact_pii(v) for k, v in data.items()}
        
        if isinstance(data, list):
            return [self.redact_pii(v) for v in data]
        
        return data
    
    def validate(self, output: Dict[str, Any], redact: bool = True) -> Dict[str, Any]:
        """Validate and optionally redact output.
        
        Args:
            output: Analysis output
            redact: Whether to redact PII
            
        Returns:
            {
                "valid": bool,
                "reason": str (if invalid),
                "output": Dict (redacted if redact=True),
            }
        """
        # Schema check
        schema_check = self.validate_schema(output)
        if not schema_check.get("valid"):
            return schema_check
        
        # PII redaction
        if redact:
            redacted = self.redact_pii(output)
            return {"valid": True, "output": redacted}
        
        return {"valid": True, "output": output}


class GuardrailsOrchestrator:
    """Orchestrates input/output guardrails."""
    
    def __init__(self, rails_yaml_path: Optional[str] = None):
        """Initialize guardrails.
        
        Args:
            rails_yaml_path: Optional path to guardrails YAML rules file
        """
        self.input_validator = InputValidator()
        self.output_validator = OutputValidator()
        self.rails_yaml_path = rails_yaml_path
        self.guardrails = None
        
        # Attempt to load guardrails YAML if available
        if rails_yaml_path and Guard is not None and os.path.exists(rails_yaml_path):
            try:
                self.guardrails = Guard.from_path(rails_yaml_path)
            except Exception as e:
                print(f"Warning: Could not load guardrails YAML: {e}")
    
    def validate_input(self, text: str) -> Dict[str, Any]:
        """Validate input through guardrails pipeline."""
        # Try guardrails YAML first
        if self.guardrails is not None:
            try:
                result = self.guardrails.run(input=text, mode="no_llm")
                if result.issues:
                    return {"valid": False, "reason": "Guardrails blocked input"}
            except Exception:
                pass
        
        # Fallback to regex-based validation
        return self.input_validator.validate(text)
    
    def validate_output(self, output: Dict[str, Any]) -> Dict[str, Any]:
        """Validate output through guardrails pipeline."""
        # Try guardrails YAML first
        if self.guardrails is not None:
            try:
                result = self.guardrails.run(input=output, mode="no_llm")
                if result.issues:
                    return {"valid": False, "reason": "Guardrails blocked output"}
            except Exception:
                pass
        
        # Fallback to schema + PII redaction
        return self.output_validator.validate(output, redact=True)
