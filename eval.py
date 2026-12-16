"""Evaluate retrieval and answers on data/eval_questions.json.

Per question:
- retrieval hit@5 for bm25, vector and hybrid (free, no LLM calls)
- RAG answer (hybrid) and no-documents baseline answer, each checked for the key facts
- whether the RAG answer cites a gold article, and any citation that wasn't retrieved (made up)
Out-of-scope questions (gold = []) are correct when the RAG app refuses.

Two question sets: dev (data/eval_questions.json, used while building) and
test (data/eval_questions_test.json, written after the build was frozen, never tuned on).

Usage:  python eval.py [--set dev|test]          (resumes from results/eval_<set>.jsonl)
        python eval.py --set test --fresh        (starts again)
        python eval.py --set dev --retrieval-only [--rewrite]   (--rewrite costs 1 short LLM call per question)
"""
import json
import re
import sys
import time
from pathlib import Path

from rag.answer import answer, baseline_answer, rewrite_query
from rag.llm import DailyLimitReached, Usage, get_client
from rag.retrieve import Retriever

ROOT = Path(__file__).resolve().parent
SETS = {"dev": ROOT / "data" / "eval_questions.json", "test": ROOT / "data" / "eval_questions_test.json"}
MODES = ("bm25", "vector", "hybrid")


def has_facts(text: str, facts: list[str]) -> bool:
    """Every fact must appear. A fact may list alternatives with '|', e.g. '6|six'."""
    low = text.lower()
    return all(any(re.search(rf"(?:^|[^\w.]){re.escape(alt.lower())}(?!\d)", low) for alt in f.split("|")) for f in facts)


def hit(retrieved: list[str], gold: list[str]) -> bool:
    return any(g in retrieved for g in gold)


def load_cache(cache: Path) -> dict:
    if not cache.exists():
        return {}
    rows = [json.loads(line) for line in cache.read_text(encoding="utf-8").splitlines() if line.strip()]
    return {r["id"]: r for r in rows}


def pct(n: int, d: int) -> str:
    return f"{n}/{d} ({100 * n / d:.0f}%)" if d else "n/a"


def summarise(rows: list[dict], retrieval: dict, name: str = "dev") -> str:
    inscope = [r for r in rows if r["gold"]]
    oos = [r for r in rows if not r["gold"]]
    lines = [f"# Eval results ({name} set)", "", f"{len(rows)} questions ({len(inscope)} answerable, {len(oos)} out of scope).", ""]
    lines += ["## Retrieval (answerable questions): gold article in top 5", "", "| Method | Hit@5 |", "|---|---|"]
    for m in MODES:
        lines.append(f"| {m} | {pct(sum(retrieval[m][q['id']] for q in inscope), len(inscope))} |")
    lines.append(f"| hybrid + query rewrite (used by the app) | {pct(sum(hit(r['retrieved'], r['gold']) for r in inscope), len(inscope))} |")
    rag_ok = sum(r["rag_correct"] for r in inscope)
    base_ok = sum(r["base_correct"] for r in inscope)
    lines += ["", "## Answers (answerable questions): all key facts present", "", "| System | Correct |", "|---|---|",
              f"| RAG (hybrid + rewrite, top 5) | {pct(rag_ok, len(inscope))} |", f"| No documents (same model) | {pct(base_ok, len(inscope))} |", ""]
    lines.append(f"- RAG answers citing a gold article: {pct(sum(r['cites_gold'] for r in inscope), len(inscope))}")
    lines.append(f"- RAG answers with a made-up citation: {sum(bool(r['bad_citations']) for r in rows)}")
    lines.append(f"- RAG wrongly said \"not covered\" on answerable questions: {sum(r['not_covered'] for r in inscope)}")
    if oos:
        lines.append(f"- Out-of-scope questions correctly refused by RAG: {pct(sum(r['not_covered'] for r in oos), len(oos))}")
    tok_rag = sum(r["rag_tokens"] for r in rows) / len(rows)
    tok_base = sum(r["base_tokens"] for r in rows) / len(rows)
    lines += ["", f"Average tokens per question: RAG {tok_rag:.0f}, no documents {tok_base:.0f}.", ""]
    wrong = [r for r in inscope if not r["rag_correct"]]
    if wrong:
        lines += ["## RAG misses", ""] + [f"- {r['id']}: {r['question']} (gold {', '.join(r['gold'])}; retrieved {', '.join(r['retrieved'][:5])})" for r in wrong]
    return "\n".join(lines) + "\n"


def tags_of(articles: list[dict]) -> list[str]:
    return [f"{a['source']} Art. {a['number']}" for a in articles]


def main() -> None:
    name = sys.argv[sys.argv.index("--set") + 1] if "--set" in sys.argv else "dev"
    questions = json.loads(SETS[name].read_text(encoding="utf-8"))
    cache = ROOT / "results" / f"eval_{name}.jsonl"
    summary = ROOT / "results" / f"summary_{name}.md"
    retriever = Retriever.load()
    retrieval = {m: {} for m in MODES}
    for q in questions:
        for m in MODES:
            retrieval[m][q["id"]] = hit(tags_of(retriever.search(q["question"], k=5, mode=m)), q["gold"])
    if "--retrieval-only" in sys.argv:
        answerable = [q for q in questions if q["gold"]]
        for m in MODES:
            print(f"{m:8s} hit@5 {sum(retrieval[m][q['id']] for q in answerable)}/{len(answerable)}")
        if "--rewrite" in sys.argv:
            client, ok = get_client(), 0
            for q in answerable:
                rw = rewrite_query(q["question"], client, Usage())
                got = hit(tags_of(retriever.search(q["question"], k=5, extra_queries=[rw])), q["gold"])
                ok += got
                print(f"  {q['id']} {'hit ' if got else 'MISS'} rewrite: {rw}", flush=True)
                time.sleep(2)
            print(f"hybrid+rewrite hit@5 {ok}/{len(answerable)}")
        return

    if "--fresh" in sys.argv and cache.exists():
        cache.unlink()
    cache.parent.mkdir(exist_ok=True)
    done = load_cache(cache)
    client = get_client()
    try:
        for q in questions:
            if q["id"] in done:
                continue
            u_rag, u_base = Usage(), Usage()
            rag = answer(q["question"], retriever, client, u_rag)
            base = baseline_answer(q["question"], client, u_base)
            row = {
                "id": q["id"], "question": q["question"], "gold": q["gold"], "facts": q["facts"],
                "rewritten": rag["rewritten"], "retrieved": rag["retrieved"], "rag_answer": rag["answer"], "base_answer": base["answer"],
                "citations": rag["citations"], "bad_citations": rag["bad_citations"], "not_covered": rag["not_covered"],
                "rag_correct": bool(q["gold"]) and not rag["not_covered"] and has_facts(rag["answer"], q["facts"]),
                "base_correct": bool(q["gold"]) and has_facts(base["answer"], q["facts"]),
                "cites_gold": hit(rag["citations"], q["gold"]),
                "rag_tokens": u_rag.total_tokens, "base_tokens": u_base.total_tokens,
            }
            with cache.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            done[q["id"]] = row
            print(f"{q['id']}: rag {'OK' if row['rag_correct'] else '--'}  base {'OK' if row['base_correct'] else '--'}", flush=True)
            time.sleep(3)  # stay under the per-minute limits
    except DailyLimitReached as err:
        print(f"Stopped: Groq daily limit reached ({err}). Run `python eval.py --set {name}` tomorrow to resume.")
    rows = [done[q["id"]] for q in questions if q["id"] in done]
    if len(rows) == len(questions):
        summary.write_text(summarise(rows, retrieval, name), encoding="utf-8")
        print(summary.read_text(encoding="utf-8"))
    else:
        print(f"{len(rows)}/{len(questions)} done; summary is written when all are done.")


if __name__ == "__main__":
    main()
