"""Lab 4: complaint workflow for NetLink Ghana (a fictional ISP), built with LangGraph.

Patterns in this graph:
  parallelisation       classify and sentiment both start from START
  routing               join -> billing | network | account | other
  prompt chaining       team node -> draft -> check
  evaluator-optimizer   check -> revise -> check (up to MAX_REVISIONS rounds)

Run from inside lab04/:
  python workflow.py "My internet has been down for 3 days"
  python workflow.py --graph          # print the Mermaid graph
Set USE_SKILL=0 in the environment for the baseline (no skill, no policy).
Set WEAKEN_DRAFT=1 to force a weak draft so you can show check FAIL and revise fix it.
"""
import os, re, sys, time, random
from pathlib import Path
from typing import TypedDict
from dotenv import load_dotenv
from litellm import completion
from langgraph.graph import StateGraph, START, END

load_dotenv()
MODEL = os.getenv("LLM_MODEL")
HERE = Path(__file__).parent
SKILL_DIR = HERE / "skills" / "complaint-reply"

USE_SKILL = os.getenv("USE_SKILL", "1") != "0"        # switch the skill off for a baseline
WEAKEN_DRAFT = os.getenv("WEAKEN_DRAFT", "0") == "1"  # force a bad draft for the demo
MAX_REVISIONS = int(os.getenv("MAX_REVISIONS", "1"))  # stretch: set to 3
CATEGORIES = ["billing", "network", "account", "other"]
SENTIMENTS = ["positive", "neutral", "negative", "angry"]


class State(TypedDict, total=False):
    complaint: str
    category: str
    sentiment: str
    team: str
    next_steps: str
    ticket: str
    reply: str
    verdict: str
    revisions: int


# ------------------------------------------------------------------ model helper
def _wait_seconds(message: str) -> float:
    """Read 'try again in 12.3s' (or 1m2s / 230ms) from a provider rate-limit message."""
    m = re.search(r"try again in\s+(?:(\d+)m)?\s*([\d.]+)?\s*(ms|s)?", message)
    if not m:
        return 20.0
    mins, num, unit = m.groups()
    secs = float(num or 0) / (1000 if unit == "ms" else 1)
    return (int(mins) * 60 if mins else 0) + secs + 1.0


def llm(system: str, user: str, max_tokens: int = 500) -> str:
    """One model call. Waits and retries on rate limits instead of crashing."""
    for attempt in range(5):
        try:
            r = completion(model=MODEL, temperature=0, max_tokens=max_tokens,
                           messages=[{"role": "system", "content": system},
                                     {"role": "user", "content": user}])
            text = (r.choices[0].message.content or "").strip()
            # models sometimes use special hyphens; ticket numbers must be plain NL-YYYY-NNNN
            return text.replace("\u2011", "-").replace("\u2010", "-").replace("\u2013", "-")
        except Exception as err:                       # noqa: BLE001
            text = str(err)
            if "rate" in text.lower() and attempt < 4:
                wait = _wait_seconds(text)
                print(f"  (rate limited, waiting {wait:.0f}s)")
                time.sleep(wait)
                continue
            raise
    return ""


def first_word(text: str, allowed: list, default: str) -> str:
    """Return the first allowed word that appears in the model's answer."""
    low = text.lower()
    for word in allowed:
        if re.search(rf"\b{word}\b", low):
            return word
    return default


# ------------------------------------------------------------------ nodes
def classify(state: State) -> dict:
    system = ("Classify a customer complaint for an internet provider. Answer with exactly one word:\n"
              "billing: charges, payments, refunds, invoices.\n"
              "network: slow or no internet, outages, coverage, router faults.\n"
              "account: login, personal details, plan changes, SIM or account access.\n"
              "other: praise, general questions, anything else.\n"
              "If a message has two issues, choose the one the customer stresses most.")
    return {"category": first_word(llm(system, state["complaint"], 300), CATEGORIES, "other")}


def sentiment(state: State) -> dict:
    system = ("Rate the customer's feeling. Answer with exactly one word: "
              "positive, neutral, negative or angry. Use angry for insults, shouting or threats.")
    return {"sentiment": first_word(llm(system, state["complaint"], 300), SENTIMENTS, "neutral")}


TEAMS = {
    "billing": ("Billing", "Billing team verifies the charges within 2 working days."),
    "network": ("Network Operations", "Network team checks the line; a technician visits within 48 hours if it is not fixed remotely."),
    "account": ("Account Services", "Account team verifies identity through the NetLink app, then acts within 1 working day."),
    "other":   ("Customer Care", "Customer Care team reviews the message and replies within 24 hours."),
}


def make_team_node(category: str):
    team, steps = TEAMS[category]

    def node(state: State) -> dict:
        ticket = f"NL-{time.strftime('%Y')}-{random.randint(1000, 9999)}"
        return {"team": team, "next_steps": steps, "ticket": ticket, "revisions": 0}
    node.__name__ = category
    return node


def skill_text() -> str:
    skill = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    policy = (SKILL_DIR / "references" / "policy.md").read_text(encoding="utf-8")
    return f"{skill}\n\n---\nPOLICY (references/policy.md)\n{policy}"


def draft_system() -> str:
    if WEAKEN_DRAFT:
        return "Reply to the customer in one short sentence. Do not mention tickets or next steps."
    if USE_SKILL:
        return skill_text()
    return "You are a customer support agent for NetLink Ghana, an internet provider. Reply to the customer's message."


def case_text(state: State) -> str:
    return (f"Customer message:\n{state['complaint']}\n\nCategory: {state['category']}\n"
            f"Sentiment: {state['sentiment']}\nTeam: {state['team']}\n"
            f"Next steps: {state['next_steps']}\nTicket number: {state['ticket']}")


def draft(state: State) -> dict:
    return {"reply": llm(draft_system(), case_text(state), 900)}


CHECK_SYSTEM = ("You check a customer-service reply. It must include: (1) an apology, "
                "(2) a ticket number in the format NL-YYYY-NNNN, (3) a next step with a timeframe. "
                "If the customer's sentiment is positive (praise), the apology is not required. "
                "Answer with only 'PASS' or 'FAIL: <short reason>'.")


def check(state: State) -> dict:
    user = f"Sentiment: {state['sentiment']}\n\nReply to check:\n{state['reply']}"
    verdict = llm(CHECK_SYSTEM, user, 400)
    return {"verdict": "PASS" if verdict.upper().startswith("PASS") else (verdict or "FAIL: empty verdict")}


def revise(state: State) -> dict:
    system = (draft_system() if not WEAKEN_DRAFT else skill_text()) + \
        "\n\nYou are revising a reply that failed a check. Fix the problem and return only the corrected reply."
    user = (case_text(state) + f"\n\nPrevious reply:\n{state['reply']}\n\nProblem found: {state['verdict']}")
    return {"reply": llm(system, user, 900), "revisions": state.get("revisions", 0) + 1}


def after_check(state: State) -> str:
    failed = not state["verdict"].upper().startswith("PASS")
    return "revise" if failed and state.get("revisions", 0) < MAX_REVISIONS else END


# ------------------------------------------------------------------ graph
def build():
    g = StateGraph(State)
    g.add_node("classify", classify)
    g.add_node("sentiment", sentiment)
    g.add_node("join", lambda s: {})
    for c in CATEGORIES:
        g.add_node(c, make_team_node(c))
    g.add_node("draft", draft)
    g.add_node("check", check)
    g.add_node("revise", revise)

    g.add_edge(START, "classify")                       # parallelisation
    g.add_edge(START, "sentiment")
    g.add_edge(["classify", "sentiment"], "join")       # wait for both
    g.add_conditional_edges("join", lambda s: s["category"],   # routing
                            {c: c for c in CATEGORIES})
    for c in CATEGORIES:
        g.add_edge(c, "draft")                          # chaining
    g.add_edge("draft", "check")
    g.add_conditional_edges("check", after_check, {"revise": "revise", END: END})
    g.add_edge("revise", "check")                       # evaluator-optimizer loop
    return g.compile()


app = None


def run(complaint: str) -> State:
    global app
    app = app or build()
    return app.invoke({"complaint": complaint})


if __name__ == "__main__":
    if "--graph" in sys.argv:
        print(build().get_graph().draw_mermaid())
    elif len(sys.argv) > 1:
        out = run(" ".join(sys.argv[1:]))
        print(f"USE_SKILL={USE_SKILL}  category={out['category']}  sentiment={out['sentiment']}  "
              f"team={out['team']}  revisions={out['revisions']}  verdict={out['verdict']}\n")
        print(out["reply"])
    else:
        print(__doc__)