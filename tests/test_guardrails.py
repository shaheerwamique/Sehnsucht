"""Unit tests for guardrails service."""

import pytest
from backend.app.services.guardrails_service import GuardrailsService


class TestGuardrailsService:
    @pytest.fixture
    def service(self):
        return GuardrailsService()

    def test_validate_input_clean(self, service):
        """Test validation of clean input."""
        result = service.validate_input("This is a legitimate support request about a bug.")
        assert result["ok"] is True

    def test_validate_input_short(self, service):
        """Test validation rejects too short input."""
        result = service.validate_input("too")
        assert result["ok"] is False
        assert "short" in result.get("reason", "").lower()

    def test_validate_input_sql_injection(self, service):
        """Test validation detects SQL injection attempt."""
        result = service.validate_input("SELECT * FROM users; DROP TABLE users;")
        assert result["ok"] is False
        assert "sql" in result.get("reason", "").lower()

    def test_validate_output_valid(self, service):
        """Test validation of valid output."""
        output = {
            "classification": "new",
            "confidence": 0.75,
            "similar_tickets": [],
        }
        result = service.validate_output(output)
        assert result["ok"] is True

    def test_validate_output_invalid_type(self, service):
        """Test validation rejects non-dict output."""
        result = service.validate_output("not a dict")
        assert result["ok"] is False

    def test_pii_redaction(self, service):
        """Test PII redaction in outputs."""
        output = {
            "text": "SSN is 123-45-6789 and credit card is 4111111111111111",
            "ticket": "TICKET-001",
        }
        result = service.validate_output(output)
        redacted = result.get("output", output)
        text = str(redacted.get("text", ""))
        assert "[REDACTED]" in text
        assert "123-45-6789" not in text
