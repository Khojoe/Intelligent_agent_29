"""Find which model settings work with the ReAct prompt (staged troubleshooting).

Runs the same first step five ways and prints OK or the provider's error code.
Paste the output when asking for help. Uses only a few requests.
"""
import os
import re
import sys

from dotenv import load_dotenv
from litellm import completion

from prompts import build_system_prompt

load_dotenv()
MODEL = os.getenv("LLM_MODEL")
QUESTION = ("I have GHS 1,200. I want 4 bags of rice at GHS 185 each and "
            "3 gallons of oil at GHS 95 each. How much will I have left?")

STOP = {"stop": ["Observation:"]}
VARIANTS = [
    ("A  stop only (current default)",        {**STOP}),
    ("B  no stop",                            {}),
    ("C  stop + reasoning_effort low",        {**STOP, "reasoning_effort": "low"}),
    ("D  no stop + reasoning_effort low",     {"reasoning_effort": "low"}),
    ("E  stop + hide reasoning",              {**STOP, "extra_body": {"include_reasoning": False}}),
]


def probe(llm=completion):
    messages = [{"role": "system", "content": build_system_prompt()},
                {"role": "user", "content": QUESTION}]
    for label, options in VARIANTS:
        try:
            r = llm(model=MODEL, messages=messages, temperature=0, **options)
            text = (r.choices[0].message.content or "").strip().replace("\n", " | ")
            print(f"{label}: OK -> {text[:150]}")
        except Exception as err:
            code = re.search(r'"code":"(\w+)"', str(err))
            print(f"{label}: FAIL -> {code.group(1) if code else type(err).__name__}")


if __name__ == "__main__":
    if not MODEL:
        print("Error: LLM_MODEL is missing. Copy .env.example to .env and set it.")
        sys.exit(1)
    probe()