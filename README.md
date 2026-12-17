# UAE Labour Law Assistant (RAG)

Ask a question about UAE private-sector employment law in plain English and get a short answer that cites the exact articles it used, or an honest "the articles don't cover this".

**Live demo:** https://uae-labour-law-az.streamlit.app/ · Information only, not legal advice.

![The live app answering a gratuity question with article citations](screenshots/live-answer.jpg)

## Problem
Workers and HR staff in the UAE often need quick answers (notice periods, leave, gratuity, overtime), but the law is a long PDF and general chatbots answer from memory, sometimes wrongly. On my eval, the same model answering from memory got under half the questions right.

## Data
The official English text of **Federal Decree-Law No. 33 of 2021** (with amendments to Articles 8, 54 and 60) and its **Executive Regulations** (Cabinet Resolution No. 1 of 2022), from the MOHRE consolidated PDF. Parsed into **113 articles** (74 Law, 39 Regulations) in `data/articles.json`. Sources are listed in `data/raw/SOURCES.md`; the PDF itself is not committed.

## Approach
1. **Parse:** read the PDF by text position (its pages are two-page spreads), one record per article, keeping only the amended wording.
2. **Search (hybrid):** BM25 keyword search with a Snowball stemmer, plus static embeddings (`minishlab/potion-retrieval-32M` via model2vec, numpy only), merged by reciprocal rank fusion.
3. **Query rewrite:** one short LLM call rewrites the question into the law's formal wording ("gratuity" becomes "end of service benefits"); the question and the rewrite are both searched and fused.
4. **Answer:** the top 5 articles go to `qwen/qwen3.8-27b` on Groq with a strict prompt: answer only from these articles, cite each claim like `[Law Art. 43]`, or reply "The provided articles don't cover this." Citations to articles that weren't retrieved are flagged.

## Results
Two question sets, each with gold article numbers and key facts checked automatically (an answer counts as correct only if every key fact appears):
- **Dev set** (35 questions: 30 answerable, 5 out of scope), used while building.
- **Test set** (18 questions: 15 answerable, 3 out of scope), written and frozen *after* the build, never tuned on.

**v1 (dev set, hybrid search, no rewrite):**

| | Correct |
|---|---|
| RAG (hybrid, top 5) | 23/30 (77%) |
| Same model, no documents | 13/30 (43%) |

- 0 made-up citations; all 5 out-of-scope questions refused.
- All 7 misses were retrieval misses (everyday words vs the law's wording), which led to the query-rewrite step.

**Retrieval, gold article in top 5 (dev set):** BM25 20/30, embeddings 23/30, hybrid 23/30, hybrid + query rewrite **28/30**.

**Final system on the held-out test set (15 answerable questions it was never tuned on):**

| | Correct |
|---|---|
| RAG (hybrid + rewrite, top 5) | **12/15 (80%)** |
| Same model, no documents | 7/15 (47%) |

- 0 made-up citations; all 3 out-of-scope questions refused.
- All 3 misses were search misses, e.g. the unpaid-suspension penalty (Law Art. 39) lost to the near-identical suspension-during-investigation article (Law Art. 40). I checked each miss against the article text: none was a correct answer marked wrong.
- On this set, query rewrite did not change retrieval (12/15 with and without it); on the dev set it fixed 5 of 7 misses.

See `results/` for every answer.

## Limitations
- English translation only; the Arabic text prevails.
- Free-tier Groq allows 100 requests a day for this model, so the demo has a per-visit cap.
- The fact check is strict string matching, so a correct answer worded differently can be marked wrong.
- Covers the private-sector Labour Law and its Regulations only: not visas, tax, free zones like DIFC/ADGM, or later ministerial resolutions.

## Tools
Python, pypdf, rank-bm25, snowballstemmer, model2vec, NumPy, Groq API (`qwen/qwen3.8-27b`), Streamlit, pytest (12 tests, no API key needed).

## Run it
```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env   # then paste your Groq key into .env
python ask.py "How much notice must I give if I resign?"
streamlit run app.py
python eval.py --set test
```

## Author
Ammar Zuhair · [Portfolio](https://ammarzuhairbatah.github.io) · [GitHub](https://github.com/AmmarZuhairBatah)
