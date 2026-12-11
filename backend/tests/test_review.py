from app.routers.cases import _is_override


def test_override_detection():
    # Human accepts what the AI wanted to reject → override.
    assert _is_override("accepted", "reject") is True
    # Human rejects what the AI wanted to pursue → override.
    assert _is_override("rejected", "pursue") is True
    # Agreement is not an override.
    assert _is_override("accepted", "pursue") is False
    assert _is_override("rejected", "reject") is False
    # Escalation / pending are never overrides.
    assert _is_override("escalated", "reject") is False
    assert _is_override("pending", "pursue") is False
    # No AI recommendation → nothing to override.
    assert _is_override("accepted", None) is False
