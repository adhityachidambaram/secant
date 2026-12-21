from guardrails.redactor import SemanticRedactor


def test_correlation_preserving_redaction():
    redactor = SemanticRedactor()
    text = (
        "auth failed: api_key=sk_live_1234567890abcdef vs "
        "configured api_key=sk_live_zzzzzzzzzzzzzzzz for user alice@example.com"
    )
    redacted = redactor.redact_text(text)
    assert "sk_live_1234567890abcdef" not in redacted
    assert "sk_live_zzzzzzzzzzzzzzzz" not in redacted
    assert "alice@example.com" not in redacted
    assert "<REDACTED_KEY_1>" in redacted
    assert "<REDACTED_KEY_2>" in redacted
    assert "<REDACTED_EMAIL_1>" in redacted

    # Same secret again should reuse <REDACTED_KEY_1>
    second = redactor.redact_text("retry with api_key=sk_live_1234567890abcdef")
    assert "<REDACTED_KEY_1>" in second
