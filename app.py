"""Streamlit app: ask a question about UAE Labour Law, get an answer that cites the articles.

Run locally:  streamlit run app.py
"""
import os

import streamlit as st

# On Streamlit Community Cloud the key comes from the app's Secrets settings.
try:
    for key in ("GROQ_API_KEY", "GROQ_MODEL"):
        if key in st.secrets:
            os.environ.setdefault(key, st.secrets[key])
except Exception:  # noqa: BLE001  (no secrets file locally is fine)
    pass

from rag.answer import answer  # noqa: E402
from rag.llm import DEFAULT_MODEL, DailyLimitReached, Usage, get_client  # noqa: E402
from rag.retrieve import Retriever  # noqa: E402

EXAMPLES = [
    "How many days of annual leave do I get?",
    "What is the longest probation period allowed?",
    "How much notice must I give if I resign?",
    "How is end-of-service gratuity calculated?",
    "Can my employer make me work overtime, and how is it paid?",
]
MAX_RUNS = 8  # per visitor session, to protect the free Groq quota

st.set_page_config(page_title="UAE Labour Law Assistant", page_icon="⚖️", layout="centered")
st.title("UAE Labour Law Assistant")
st.caption(
    "Answers questions from the official English text of Federal Decree-Law No. 33 of 2021 and its "
    f"Executive Regulations (Cabinet Resolution No. 1 of 2022), citing the articles used. Model: `{DEFAULT_MODEL}` on Groq."
)
st.warning("Information only, not legal advice. The Arabic text of the law prevails. Check with MOHRE for your case.", icon="⚠️")


@st.cache_resource
def load_retriever() -> Retriever:
    return Retriever.load()


with st.sidebar:
    st.subheader("How it works")
    st.write(
        "1. Your question, plus a rewrite in the law's own wording, is matched against 113 articles with keyword search (BM25) and embeddings, merged by rank.\n"
        "2. The top 5 articles go to the model, which must answer only from them and cite each one.\n"
        "3. If the articles don't cover it, it says so instead of guessing."
    )
    st.divider()
    st.markdown("[Source code and eval](https://github.com/AmmarZuhairBatah/uae-labour-law-rag)")

pick = st.selectbox("Try an example, or type your own below", ["(type my own)"] + EXAMPLES)
question = st.text_input("Question", value="" if pick == "(type my own)" else pick, max_chars=300)

runs = st.session_state.setdefault("runs", 0)
if runs >= MAX_RUNS:
    st.info(f"Demo limit reached ({MAX_RUNS} questions). Clone the repo to run it with your own Groq key.")

if st.button("Ask", type="primary", disabled=not question.strip() or runs >= MAX_RUNS):
    st.session_state["runs"] = runs + 1
    usage = Usage()
    try:
        with st.spinner("Searching the law..."):
            out = answer(question, load_retriever(), get_client(), usage)
    except DailyLimitReached:
        st.error("The free Groq quota for today is used up. Please try again tomorrow.")
        st.stop()
    st.markdown(out["answer"])
    if out["bad_citations"]:
        st.warning("The answer cites an article that wasn't retrieved: " + ", ".join(out["bad_citations"]))
    st.caption(f"Also searched as: \"{out['rewritten']}\" · {usage.total_tokens:,} tokens, {usage.seconds:.1f}s")
    st.subheader("Articles retrieved")
    for a in out["articles"]:
        tag = f"{a['source']} Art. {a['number']}"
        cited = " (cited)" if tag in out["citations"] else ""
        with st.expander(f"{a['rank']}. {a['source_name']}, Article {a['number']}: {a['title']}{cited}"):
            st.write(a["text"])
