"""Answer a question from retrieved articles, citing them. Also a no-documents baseline for the eval."""
import re

from .llm import Usage, chat, text_of

SYSTEM = """You answer questions about UAE private-sector employment law for workers and HR staff.
Use ONLY the law articles provided. Each article has a tag like [Law Art. 43] or [Reg Art. 12].
Rules:
- Answer in 2 to 6 short sentences, plain English. Give exact numbers (days, months, percentages) when the articles state them.
- After each claim, cite the tag(s) of the article(s) it comes from, e.g. [Law Art. 43].
- If the articles do not answer the question, reply exactly: "The provided articles don't cover this." and nothing else.
- Never invent article numbers. This is information, not legal advice."""

BASELINE_SYSTEM = """You answer questions about UAE private-sector employment law (Federal Decree-Law No. 33 of 2021 and its Executive Regulations).
Answer in 2 to 6 short sentences, plain English, with exact numbers where you know them. If you are not sure, say so."""

REWRITE_SYSTEM = """Rewrite a worker's question about UAE private-sector employment into the formal terms a labour law statute would use,
so it can be searched in the law. Reply with ONE line of search terms (8 to 20 words), no explanation."""

NOT_COVERED = "The provided articles don't cover this."
TAG_RE = re.compile(r"\[(Law|Reg) Art\. (\d+)\]")


def tag(a: dict) -> str:
    return f"[{a['source']} Art. {a['number']}]"


def build_context(articles: list[dict]) -> str:
    return "\n\n".join(f"{tag(a)} {a['title']}\n{a['text']}" for a in articles)


def cited_tags(answer: str) -> list[str]:
    seen = []
    for src, num in TAG_RE.findall(answer):
        t = f"{src} Art. {num}"
        if t not in seen:
            seen.append(t)
    return seen


def rewrite_query(question: str, client, usage: Usage) -> str:
    """One short LLM call that turns everyday wording into legal wording (query expansion)."""
    resp = chat(client, usage, max_completion_tokens=300, messages=[
        {"role": "system", "content": REWRITE_SYSTEM},
        {"role": "user", "content": question},
    ])
    return text_of(resp).splitlines()[0][:300] if text_of(resp) else ""


def answer(question: str, retriever, client, usage: Usage | None = None, k: int = 5, mode: str = "hybrid",
           rewrite: bool = True) -> dict:
    usage = usage or Usage()
    rewritten = rewrite_query(question, client, usage) if rewrite else ""
    hits = retriever.search(question, k=k, mode=mode, extra_queries=[rewritten] if rewritten else None)
    resp = chat(client, usage, messages=[
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": f"Articles:\n\n{build_context(hits)}\n\nQuestion: {question}"},
    ])
    text = text_of(resp)
    allowed = {tag(a).strip("[]") for a in hits}
    cites = cited_tags(text)
    return {
        "answer": text,
        "rewritten": rewritten,
        "retrieved": [tag(a).strip("[]") for a in hits],
        "citations": cites,
        "bad_citations": [c for c in cites if c not in allowed],  # cited but not retrieved = made up
        "not_covered": text.startswith(NOT_COVERED),
        "articles": hits,
    }


def baseline_answer(question: str, client, usage: Usage | None = None) -> dict:
    usage = usage or Usage()
    resp = chat(client, usage, messages=[
        {"role": "system", "content": BASELINE_SYSTEM},
        {"role": "user", "content": question},
    ])
    return {"answer": text_of(resp)}
