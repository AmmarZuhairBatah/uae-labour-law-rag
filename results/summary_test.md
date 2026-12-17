# Eval results (test set)

18 questions (15 answerable, 3 out of scope).

## Retrieval (answerable questions): gold article in top 5

| Method | Hit@5 |
|---|---|
| bm25 | 11/15 (73%) |
| vector | 11/15 (73%) |
| hybrid | 12/15 (80%) |
| hybrid + query rewrite (used by the app) | 12/15 (80%) |

## Answers (answerable questions): all key facts present

| System | Correct |
|---|---|
| RAG (hybrid + rewrite, top 5) | 12/15 (80%) |
| No documents (same model) | 7/15 (47%) |

- RAG answers citing a gold article: 12/15 (80%)
- RAG answers with a made-up citation: 0
- RAG wrongly said "not covered" on answerable questions: 1
- Out-of-scope questions correctly refused by RAG: 3/3 (100%)

Average tokens per question: RAG 1949, no documents 172.

## RAG misses

- t02: Is my weekly day off paid, and how many days off a week am I guaranteed? (gold Law Art. 21; retrieved Law Art. 19, Law Art. 43, Reg Art. 18, Law Art. 28, Law Art. 24)
- t05: I'm doing a part-time degree. Can I get time off work for my exams, and how many days? (gold Law Art. 32; retrieved Reg Art. 18, Reg Art. 30, Law Art. 29, Reg Art. 21, Law Art. 7)
- t10: What is the longest my employer can suspend me without pay as a punishment? (gold Law Art. 39; retrieved Law Art. 40, Law Art. 64, Reg Art. 24, Law Art. 60, Law Art. 61)
