"""One model call with waiting on rate limits (same pattern as Labs 2 to 4)."""
import os
import re
import time

from dotenv import load_dotenv
from litellm import completion

load_dotenv()
MODEL = os.getenv("LLM_MODEL")


def _wait_seconds(message: str) -> float:
    m = re.search(r"try again in\s+(?:(\d+)m)?\s*([\d.]+)?\s*(ms|s)?", message)
    if not m:
        return 20.0
    mins, num, unit = m.groups()
    secs = float(num or 0) / (1000 if unit == "ms" else 1)
    return (int(mins) * 60 if mins else 0) + secs + 1.0


def llm(system: str, user: str, max_tokens: int = 800) -> str:
    """The model may spend tokens thinking before it answers, so keep max_tokens generous."""
    for attempt in range(5):
        try:
            r = completion(model=MODEL, temperature=0, max_tokens=max_tokens,
                           messages=[{"role": "system", "content": system},
                                     {"role": "user", "content": user}])
            return (r.choices[0].message.content or "").strip()
        except Exception as err:                           # noqa: BLE001
            if "rate" in str(err).lower() and attempt < 4:
                wait = _wait_seconds(str(err))
                print(f"  (rate limited, waiting {wait:.0f}s)")
                time.sleep(wait)
                continue
            raise
    return ""