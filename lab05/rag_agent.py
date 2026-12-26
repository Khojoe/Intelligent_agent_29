"""Lab 5, Steps 3 and 4: a retrieval agent for the Asempa Community Clinic (fictional).

Answers only from the documents in docs/, cites the source file in square brackets,
refuses when the answer is not there, and rewrites follow-up questions using the history.

Run from inside lab05/ after python ingest.py:
  python rag_agent.py                       # chat
  python rag_agent.py "What time does the lab open on Saturday?"
  python rag_agent.py --retrieve "lab Saturday"      # show the retrieved chunks only
Environment: K=3 (chunks retrieved), MAX_DISTANCE (stretch: refuse above this distance).
"""
import json
import os
import sys
from pathlib import Path

from ingest import get_collection
from llm_helper import llm

HERE = Path(__file__).parent
MEMORY_FILE = HERE / "memory.json"
K = int(os.getenv("K", "3"))
MAX_DISTANCE = float(os.getenv("MAX_DISTANCE", "0")) or None     # stretch task; off by default
ALWAYS_REWRITE = os.getenv("ALWAYS_REWRITE", "0") == "1"          # also clean up first questions (typos)
REFUSAL = "I don't have that information. Please call the clinic."
ALLOWED_PREFERENCES = {"preferred_language", "preferred_branch"}  # nothing else may be stored


# ------------------------------------------------------------ long-term memory
def load_memory(user_id: str, path: Path = MEMORY_FILE) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8")).get(user_id, {})


def save_preference(user_id: str, key: str, value: str, path: Path = MEMORY_FILE) -> str:
    """Store one preference per key. Refuses anything that is not on the allow-list."""
    if key not in ALLOWED_PREFERENCES:
        return f"Not stored: only {sorted(ALLOWED_PREFERENCES)} may be remembered."
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    data.setdefault(user_id, {})[key] = value.strip()[:40]
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return f"Remembered {key} = {value.strip()[:40]}."


# ------------------------------------------------------------ retrieval
def retrieve(question: str, k: int = K, collection=None) -> list:
    """Return the k nearest chunks: [{'text', 'source', 'distance'}]."""
    col = collection or get_collection()
    res = col.query(query_texts=[question], n_results=k)
    return [{"text": t, "source": m["source"], "distance": d}
            for t, m, d in zip(res["documents"][0], res["metadatas"][0], res["distances"][0])]


def format_history(history: list) -> str:
    return "\n".join(f"{role}: {text}" for role, text in history) or "(no earlier messages)"


def rewrite(question: str, history: list) -> str:
    """Turn a follow-up such as 'What about Sunday?' into a standalone question.
    With ALWAYS_REWRITE=1 it also runs on a first question and corrects spelling mistakes."""
    if not history and not ALWAYS_REWRITE:
        return question
    system = ("Rewrite the user's latest question so it can be understood on its own, using the "
              "conversation history. Correct any spelling mistakes (for example 'sturdays' means "
              "'Saturdays'). Return only the rewritten question. If it is already "
              "standalone and correct, return it unchanged.")
    user = f"History:\n{format_history(history)}\n\nLatest question: {question}"
    return llm(system, user, 400) or question


ANSWER_SYSTEM = f"""You are the help-desk assistant of the Asempa Community Clinic (a fictional clinic).
Rules:
1. Answer only from the CONTEXT below. Never use outside knowledge.
2. After each fact, cite the source file in square brackets, for example [opening_hours.md].
3. If the answer is not in the CONTEXT, reply exactly: {REFUSAL}
4. Keep answers short and in plain English. Do not give medical advice.
5. Use the USER PREFERENCES only for how you reply (for example the language); they are not facts about the clinic."""


def answer(question: str, history: list, user_id: str = "demo-user", collection=None) -> dict:
    standalone = rewrite(question, history)
    chunks = retrieve(standalone, K, collection)
    if MAX_DISTANCE and (not chunks or chunks[0]["distance"] > MAX_DISTANCE):
        text = REFUSAL                                      # stretch: refuse without calling the model
    else:
        context = "\n\n".join(f"[{c['source']}]\n{c['text']}" for c in chunks)
        prefs = json.dumps(load_memory(user_id)) or "{}"
        user = (f"USER PREFERENCES: {prefs}\n\nCONTEXT:\n{context}\n\n"
                f"HISTORY:\n{format_history(history)}\n\nQUESTION: {standalone}")
        text = llm(ANSWER_SYSTEM, user, 800) or REFUSAL
    history.append(("User", question))
    history.append(("Assistant", text))
    return {"answer": text, "standalone": standalone, "chunks": chunks}


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--retrieve":
        for c in retrieve(" ".join(sys.argv[2:])):
            print(f"[{c['source']}] distance={c['distance']:.3f}\n{c['text']}\n")
        return
    history: list = []
    if len(sys.argv) > 1:
        out = answer(" ".join(sys.argv[1:]), history)
        print(out["answer"])
        return
    print("Asempa Community Clinic help desk. Type 'quit' to exit. "
          "Type '/prefer preferred_language Twi' to save a preference.")
    while True:
        q = input("\nYou: ").strip()
        if q.lower() in ("quit", "exit", ""):
            break
        if q.startswith("/prefer "):
            _, key, *value = q.split(" ")
            print(save_preference("demo-user", key, " ".join(value)))
            continue
        out = answer(q, history)
        if out["standalone"] != q:
            print(f"  (searched for: {out['standalone']})")
        print("Bot:", out["answer"])


if __name__ == "__main__":
    main()