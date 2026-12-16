"""Ask one question from the terminal:  python ask.py "How long is annual leave?" """
import sys

from rag.answer import answer
from rag.llm import Usage, get_client
from rag.retrieve import Retriever

if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) or input("Question: ")
    usage = Usage()
    out = answer(q, Retriever.load(), get_client(), usage)
    print(out["answer"])
    print("\nRetrieved:", ", ".join(out["retrieved"]))
    if out["bad_citations"]:
        print("WARNING cited but not retrieved:", out["bad_citations"])
    print(f"Tokens: {usage.total_tokens}  Time: {usage.seconds:.1f}s")
