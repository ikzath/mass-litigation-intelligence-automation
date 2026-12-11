from app.llm.extract import heuristic_extract
from app.seed import sample_documents


def test_heuristic_extract_first_record():
    _, text = sample_documents()[0]
    ex = heuristic_extract(text)
    assert ex.claimant_name == "Anna Keller"
    assert ex.claimant_email == "anna.keller@example.de"
    assert ex.data_controller == "NordBank AG"
    assert ex.breach_type == "unauthorized_access"
    assert "CloudHost EU" in ex.data_processors
    assert ex.incident_date == "2024-03-14"
    assert ex.claimed_damages_eur == 2500.0
    assert "financial" in " ".join(ex.data_categories).lower()
    assert ex.legal_basis == "Art. 82 GDPR"
    assert ex.summary


def test_missing_email_is_none():
    # Record index 2 (Sabine Hoffmann) has no email in the intake form.
    _, text = sample_documents()[2]
    ex = heuristic_extract(text)
    assert ex.claimant_name == "Sabine Hoffmann"
    assert ex.claimant_email in (None, "(not provided)")


def test_german_money_format():
    from app.llm.extract import _money

    assert _money("1.234,56") == 1234.56
    assert _money("2500") == 2500.0
    assert _money("EUR 900") == 900.0
    assert _money(None) is None
