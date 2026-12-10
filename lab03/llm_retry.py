"""Model calls that cope with free-tier rate limits and rejected tool calls.

Same idea as Lab 2: these are transport problems, not reasoning steps, so
they get their own small retry budgets.
  - rate limit: wait the time the provider asks for, then retry
  - rejected tool call (malformed JSON arguments, unparseable output):
    retry once or twice with a reminder that is NOT saved in the history
"""
import asyncio
import re

from litellm import acompletion

RECOVERABLE = ("tool_use_failed", "output_parse_failed")
MAX_REJECTION_RETRIES = 2
MAX_RATE_LIMIT_RETRIES = 4


def is_rate_limit(err):
    return type(err).__name__ == "RateLimitError" or "rate_limit" in str(err).lower()


def retry_after(err):
    """Seconds to wait, read from the provider's message (capped at 60)."""
    text = str(err)
    if re.search(r"try again in \d+m[\d.]", text):
        return 60
    m = re.search(r"try again in ([\d.]+)\s*(ms|s)", text)
    if not m:
        return 20
    secs = float(m.group(1)) / (1000 if m.group(2) == "ms" else 1)
    return min(secs + 1, 60)


async def call_llm(messages, emit=print, completion_fn=acompletion,
                   sleep=asyncio.sleep, **kwargs):
    """Call the model. Raises anything that is not a recoverable problem."""
    attempt_messages = messages
    rejections = rate_waits = 0
    while True:
        try:
            return await completion_fn(messages=attempt_messages, **kwargs)
        except Exception as err:
            if is_rate_limit(err) and rate_waits < MAX_RATE_LIMIT_RETRIES:
                rate_waits += 1
                wait = retry_after(err)
                emit(f"  [rate limit reached; waiting {wait:.0f}s, wait "
                     f"{rate_waits} of {MAX_RATE_LIMIT_RETRIES}]")
                await sleep(wait)
                continue
            if (any(code in str(err) for code in RECOVERABLE)
                    and rejections < MAX_REJECTION_RETRIES):
                rejections += 1
                emit(f"  [provider rejected the reply; retry {rejections} of "
                     f"{MAX_REJECTION_RETRIES} with a reminder]")
                notice = (f"System notice ({rejections}): the previous reply was "
                          "not accepted by the server. If you need a tool, call it "
                          "with valid JSON arguments that match its schema. "
                          "Otherwise answer in plain text.")
                attempt_messages = messages + [{"role": "user", "content": notice}]
                continue
            raise