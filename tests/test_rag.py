import numpy as np

from rag.answer import NOT_COVERED, answer, cited_tags
from rag.retrieve import Retriever
from tests.fake_llm import FakeClient, text_reply

ARTS = [
    {"source": "Law", "source_name": "Labour Law", "number": 29, "title": "Annual Leave",
     "text": "The worker is entitled to annual leave of 30 days for each year of service."},
    {"source": "Law", "source_name": "Labour Law", "number": 43, "title": "Termination by notice",
     "text": "Either party may terminate the contract with written notice of at least 30 days and not more than 90 days."},
    {"source": "Reg", "source_name": "Executive Regulations", "number": 6, "title": "Probation",
     "text": "The probation period shall not exceed six months."},
]


def retriever():
    return Retriever(ARTS, vectors=None)


def test_bm25_finds_leave():
    assert retriever().search("how many days of annual leave", k=1)[0]["number"] == 29


def test_bm25_finds_notice():
    assert retriever().search("notice period to terminate my contract", k=1)[0]["number"] == 43


def test_hybrid_fuses_rankings():
    vecs = np.eye(3, dtype=np.float32)
    r = Retriever(ARTS, vectors=vecs, query_embed=lambda q: np.array([0, 0, 1], dtype=np.float32))
    top = r.search("probation length", k=3, mode="hybrid")
    assert top[0]["number"] == 6 and [a["rank"] for a in top] == [1, 2, 3]


def test_answer_flags_made_up_citation():
    client = FakeClient([text_reply("You get 30 days [Law Art. 29]. Also see [Law Art. 99].")])
    out = answer("annual leave days?", retriever(), client, k=2, rewrite=False)
    assert out["citations"] == ["Law Art. 29", "Law Art. 99"]
    assert out["bad_citations"] == ["Law Art. 99"]
    assert "[Law Art. 29]" in client.requests[0]["messages"][1]["content"]


def test_not_covered():
    out = answer("visa fees?", retriever(), FakeClient([text_reply(NOT_COVERED)]), rewrite=False)
    assert out["not_covered"] and out["citations"] == []


def test_cited_tags_dedupes():
    assert cited_tags("[Reg Art. 6] and [Reg Art. 6] [Law Art. 43]") == ["Reg Art. 6", "Law Art. 43"]


def test_think_block_stripped():
    out = answer("annual leave?", retriever(), FakeClient([text_reply("<think>hmm</think>30 days [Law Art. 29].")]), rewrite=False)
    assert out["answer"] == "30 days [Law Art. 29]."


def test_stemmer_matches_word_forms():
    from rag.retrieve import tokenize
    assert tokenize("probation")[0] == tokenize("probationary")[0]
    assert tokenize("worker")[0] == tokenize("workers")[0]


def test_rewrite_query_is_searched_too():
    # The question shares no words with Art. 43; the rewrite does, so 43 must come back.
    client = FakeClient([text_reply("terminate contract written notice period"), text_reply("At least 30 days [Law Art. 43].")])
    out = answer("how long before I can quit?", retriever(), client, k=1)
    assert out["rewritten"] == "terminate contract written notice period"
    assert out["retrieved"] == ["Law Art. 43"] and out["citations"] == ["Law Art. 43"]
