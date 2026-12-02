"""Lab 2: a ReAct agent from scratch (no framework).

Loop: the model writes a Thought and an Action; our code runs the tool and
sends back an Observation; repeat until the action is `finish` or max_steps.
"""
import os
import re
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from litellm import completion

from parsing import parse
from prompts import build_system_prompt
from tools import TOOLS

load_dotenv()
MODEL = os.getenv("LLM_MODEL")
EVIDENCE_DIR = Path(__file__).resolve().parent / "evidence"

# Settings for the model call. If the provider rejects the default call,
# run probe_model.py: it shows which combination works. Then edit these two.
USE_STOP = True      # pass stop=["Observation:"] to the model
# max_tokens caps each reply. The free Groq tier limits tokens per minute and
# counts the tokens you REQUEST, so a cap leaves room for more calls.
LLM_OPTIONS = {"max_tokens": 1000}
SLEEP = time.sleep   # replaced by a fake in tests

DEFAULT_QUESTION = (
    "I have GHS 1,200. I want 4 bags of rice at GHS 185 each and "
    "3 gallons of oil at GHS 95 each. How much will I have left?"
)

FORMAT_REMINDER = (
    "Your reply could not be parsed. Reply in exactly this format:\n"
    "Thought: <your reasoning>\n"
    "Action: <calculator | wiki_lookup | finish>\n"
    "Action Input: <input>"
)


def save_trace(lines):
    """Save a trace to evidence/trace_<n>.txt using the next free number."""
    EVIDENCE_DIR.mkdir(exist_ok=True)
    n = 1
    while (EVIDENCE_DIR / f"trace_{n}.txt").exists():
        n += 1
    path = EVIDENCE_DIR / f"trace_{n}.txt"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


# Two kinds of transport problem, each with its own small retry budget. Neither
# uses up the agent's max_steps:
#  - a rate limit: wait the time the provider asks for, then retry
#  - a rejected reply (a native function call, or text the provider cannot
#    parse): retry with a reminder
RECOVERABLE = ("tool_use_failed", "output_parse_failed")
MAX_PROVIDER_RETRIES = 3
MAX_RATE_LIMIT_RETRIES = 4


def _is_rate_limit(err):
    return type(err).__name__ == "RateLimitError" or "rate_limit" in str(err).lower()


def _retry_after(err):
    """Seconds to wait, read from the provider's message (capped at 60)."""
    text = str(err)
    if re.search(r"try again in \d+m[\d.]", text):      # e.g. 1m5.3s: just wait a minute
        return 60
    m = re.search(r"try again in ([\d.]+)\s*(ms|s)", text)
    if not m:
        return 20
    secs = float(m.group(1)) / (1000 if m.group(2) == "ms" else 1)
    return min(secs + 1, 60)


def call_model(llm, messages, emit):
    """Call the model, coping with rate limits and rejected replies.

    The reminder is added to the retry only, so it never enters the saved
    conversation history. Anything else is raised to the caller.
    """
    attempt_messages = messages
    rejections = rate_waits = 0
    while True:
        # stop=["Observation:"] stops the model from inventing its own
        # observations: only our code may supply those.
        kwargs = dict(model=MODEL, messages=attempt_messages,
                      temperature=0, **LLM_OPTIONS)
        if USE_STOP:
            kwargs["stop"] = ["Observation:"]
        try:
            return llm(**kwargs)
        except Exception as err:
            if _is_rate_limit(err) and rate_waits < MAX_RATE_LIMIT_RETRIES:
                rate_waits += 1
                wait = _retry_after(err)
                emit(f"[rate limit reached; waiting {wait:.0f}s, wait "
                     f"{rate_waits} of {MAX_RATE_LIMIT_RETRIES}]")
                SLEEP(wait)
                continue
            if (any(code in str(err) for code in RECOVERABLE)
                    and rejections < MAX_PROVIDER_RETRIES):
                rejections += 1
                emit(f"[provider rejected the reply; retry {rejections} of "
                     f"{MAX_PROVIDER_RETRIES} with a reminder]")
                # Worded about the NEXT reply: earlier wording ("your last reply
                # was rejected") made the model repeat its previous step.
                reminder = (
                    f"System notice ({rejections}): the response being generated "
                    "was not accepted by the server. Write your next reply as "
                    "plain text only, exactly: Thought / Action / Action Input. "
                    "You cannot call functions. Do not repeat earlier steps: "
                    "continue from the latest Observation."
                )
                attempt_messages = messages + [{"role": "user", "content": reminder}]
                continue
            raise


def run_agent(question, max_steps=6, llm=completion, save=True):
    """Run the loop. Never raises: always returns a result dictionary.

    `llm` can be replaced by a fake function so the loop can be tested
    without calling a real model.
    """
    lines = []

    def emit(text):
        print(text)
        lines.append(text)

    messages = [
        {"role": "system", "content": build_system_prompt()},
        {"role": "user", "content": question},
    ]
    emit(f"Model: {MODEL}")
    emit(f"Question: {question}\n")

    status, answer, total_tokens = "max_steps", None, 0

    for step in range(1, max_steps + 1):
        emit(f"--- Step {step} ---")
        try:
            resp = call_model(llm, messages, emit)
        except Exception as err:
            # Not recoverable: rate limit, network, bad key, or too many
            # provider rejections. End the run cleanly.
            emit(f"API error: {type(err).__name__}: {err}")
            status = "api_error"
            break

        reply = (resp.choices[0].message.content or "").strip()
        reply = reply.split("Observation:")[0].strip()  # never keep an invented one
        usage = getattr(resp, "usage", None)
        total_tokens += getattr(usage, "total_tokens", 0) or 0

        emit(reply if reply else "(empty reply)")
        messages.append({"role": "assistant", "content": reply or "(empty reply)"})

        action, action_input = parse(reply)

        if action is None:                      # unparseable reply
            observation = FORMAT_REMINDER
        elif action == "finish":                # termination
            answer, status = action_input, "finished"
            emit(f"\nFinal answer: {answer}")
            break
        elif action not in TOOLS:               # unknown tool name
            observation = (f"Error: unknown action '{action}'. "
                           f"Choose one of: {', '.join(list(TOOLS) + ['finish'])}.")
        else:                                   # run the tool (our code, not the model)
            observation = TOOLS[action](action_input)

        emit(f"Observation: {observation}")
        messages.append({"role": "user", "content": f"Observation: {observation}"})
    else:
        emit(f"\nStopped: reached max_steps ({max_steps}) without a final answer.")

    emit(f"\n[status: {status} | total tokens: {total_tokens}]")
    path = save_trace(lines) if save else None
    return {"answer": answer, "status": status,
            "tokens": total_tokens, "trace_file": path}


if __name__ == "__main__":
    if not MODEL:
        print("Error: LLM_MODEL is missing. Copy .env.example to .env and set it.")
        sys.exit(1)
    question = " ".join(sys.argv[1:]) or DEFAULT_QUESTION
    run_agent(question)