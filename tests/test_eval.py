from eval import has_facts, hit, summarise


def test_has_facts_alternatives_and_boundaries():
    assert has_facts("Up to six months [Law Art. 9].", ["6|six", "month"])
    assert not has_facts("Up to 16 months.", ["6|six"])
    assert has_facts("30 days", ["30"]) and not has_facts("130 days", ["30"])


def test_hit():
    assert hit(["Law Art. 9", "Reg Art. 2"], ["Reg Art. 2"]) and not hit(["Law Art. 9"], [])


def test_summarise_counts():
    rows = [
        {"id": "q1", "question": "a", "gold": ["Law Art. 9"], "retrieved": ["Law Art. 9"], "rag_correct": True, "base_correct": False,
         "cites_gold": True, "bad_citations": [], "not_covered": False, "rag_tokens": 100, "base_tokens": 50},
        {"id": "q2", "question": "b", "gold": [], "retrieved": [], "rag_correct": False, "base_correct": False,
         "cites_gold": False, "bad_citations": [], "not_covered": True, "rag_tokens": 80, "base_tokens": 40},
    ]
    retrieval = {m: {"q1": True, "q2": False} for m in ("bm25", "vector", "hybrid")}
    out = summarise(rows, retrieval)
    assert "| RAG (hybrid + rewrite, top 5) | 1/1 (100%) |" in out and "| hybrid + query rewrite (used by the app) | 1/1 (100%) |" in out and "correctly refused by RAG: 1/1" in out
