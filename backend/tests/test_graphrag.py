from types import SimpleNamespace

from app.llm.graphrag import expand, match_entities, significant_tokens


def _ent(id, name):
    return SimpleNamespace(id=id, name=name)


def _rel(s, t, case):
    return SimpleNamespace(source_id=s, target_id=t, case_id=case)


def test_significant_tokens_drops_legal_forms():
    assert "nordbank" in significant_tokens("NordBank AG")
    assert "ag" not in significant_tokens("NordBank AG")
    assert "clinic" not in significant_tokens("BerlinHealth Clinic")


def test_match_entities_links_question_to_controller():
    entities = [
        _ent("e1", "NordBank AG"),
        _ent("e2", "CloudHost EU"),
        _ent("e3", "BerlinHealth Clinic"),
    ]
    matched = match_entities(entities, "Which claimants share NordBank's processor?")
    names = {e.name for e in matched}
    assert "NordBank AG" in names
    assert "BerlinHealth Clinic" not in names


def test_expand_from_controller_reaches_claimants_and_cases():
    # c1,c2 -AFFECTED_BY-> i1 -CONTROLLED_BY-> ctrl1 -USES-> p1
    rels = [
        _rel("c1", "i1", "case1"),
        _rel("c2", "i1", "case2"),
        _rel("i1", "ctrl1", "case1"),
        _rel("i1", "ctrl1", "case2"),
        _rel("ctrl1", "p1", "case1"),
        _rel("ctrl1", "p1", "case2"),
    ]
    visited, case_ids = expand(rels, {"ctrl1"}, hops=2)
    assert case_ids == {"case1", "case2"}
    assert {"c1", "c2", "i1", "p1"} <= visited


def test_expand_from_processor_reaches_controller_cases():
    rels = [
        _rel("c1", "i1", "case1"),
        _rel("i1", "ctrl1", "case1"),
        _rel("ctrl1", "p1", "case1"),
    ]
    _, case_ids = expand(rels, {"p1"}, hops=2)
    assert "case1" in case_ids
