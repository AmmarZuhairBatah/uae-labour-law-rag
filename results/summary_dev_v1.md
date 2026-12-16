# Eval results

35 questions (30 answerable, 5 out of scope).

## Retrieval (answerable questions): gold article in top 5

| Method | Hit@5 |
|---|---|
| bm25 | 20/30 (67%) |
| vector | 23/30 (77%) |
| hybrid | 23/30 (77%) |

## Answers (answerable questions): all key facts present

| System | Correct |
|---|---|
| RAG (hybrid, top 5) | 23/30 (77%) |
| No documents (same model) | 13/30 (43%) |

- RAG answers citing a gold article: 23/30 (77%)
- RAG answers with a made-up citation: 0
- RAG wrongly said "not covered" on answerable questions: 5
- Out-of-scope questions correctly refused by RAG: 5/5 (100%)

Average tokens per question: RAG 1824, no documents 175.

## RAG misses

- q02: I'm still on trial and want to leave the UAE for good. How much warning do I have to give my employer? (gold Law Art. 9; retrieved Law Art. 61, Law Art. 33, Law Art. 60, Law Art. 55, Law Art. 40)
- q12: How is my gratuity worked out when I leave after several years as a full-time expat employee? (gold Law Art. 51; retrieved Reg Art. 18, Law Art. 29, Reg Art. 30, Law Art. 31, Law Art. 7)
- q18: I was hurt at work and can't do my job. Will I still be paid while I'm being treated? (gold Law Art. 37; retrieved Reg Art. 23, Law Art. 45, Law Art. 18, Law Art. 43, Reg Art. 5)
- q19: Can my company fine me by cutting my salary for breaking its rules, and is there a limit? (gold Law Art. 25; retrieved Law Art. 18, Law Art. 60, Law Art. 64, Law Art. 62, Law Art. 22)
- q20: How long after leaving a job do I have to bring a claim for money I'm owed? (gold Law Art. 54; retrieved Reg Art. 29, Reg Art. 18, Law Art. 9, Reg Art. 21, Law Art. 33)
- q21: Can I save up unused holiday and take it next year? (gold Reg Art. 19; retrieved Law Art. 28, Law Art. 29, Law Art. 51, Law Art. 32, Reg Art. 30)
- q26: After how many days of a worker not showing up can the employer report them for absconding? (gold Reg Art. 28; retrieved Law Art. 31, Law Art. 45, Law Art. 16, Law Art. 44, Law Art. 29)
