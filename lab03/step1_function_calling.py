"""Lab 3, Step 1: native function calling with LiteLLM (no MCP yet)."""
import csv, json, os
from dotenv import load_dotenv
from litellm import completion

load_dotenv()
MODEL = os.environ["LLM_MODEL"]
DATA = "data/pharmacy_stock.csv"


def check_stock(item: str, strength: str = "") -> list[dict]:
    with open(DATA, newline="") as f:
        rows = [r for r in csv.DictReader(f) if item.lower() in r["item"].lower()]
    if strength:
        rows = [r for r in rows if strength.lower() in r["strength"].lower()]
    return rows


TOOLS = {"check_stock": check_stock}

tool_schemas = [{
    "type": "function",
    "function": {
        "name": "check_stock",
        "description": "Look up pharmacy stock rows by item name (e.g. 'amoxicillin') "
                       "and optionally strength (e.g. '500mg'). Returns quantity, "
                       "unit price in GHS and expiry date.",
        "parameters": {
            "type": "object",
            "properties": {
                "item": {"type": "string", "description": "Drug name or part of it"},
                "strength": {"type": "string", "description": "Strength such as 500mg. Optional."},
            },
            "required": ["item"],
        },
    },
}]

messages = [
    {"role": "system", "content": "You are a pharmacy stock assistant. Use tools for facts; never guess stock."},
    {"role": "user", "content": "Do we have amoxicillin 500mg?"},
]

resp = completion(model=MODEL, messages=messages, tools=tool_schemas, temperature=0)
msg = resp.choices[0].message
print("TOOL CALLS:", msg.tool_calls)          # message 2 in the worked example

messages.append(msg.model_dump())
for tc in msg.tool_calls or []:
    args = json.loads(tc.function.arguments)
    result = TOOLS[tc.function.name](**args)  # YOUR code runs the tool, not the model
    messages.append({"role": "tool", "tool_call_id": tc.id, "content": json.dumps(result)})

resp = completion(model=MODEL, messages=messages, tools=tool_schemas, temperature=0)
print("FINAL:", resp.choices[0].message.content)
