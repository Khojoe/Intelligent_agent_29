"""Lab 3: agent that discovers tools from the MCP server at run time and
logs every tool call to evidence/tool_calls.jsonl."""
import asyncio, json, os, time, sys
from datetime import datetime, timezone
from dotenv import load_dotenv
from litellm import acompletion
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

load_dotenv()
MODEL = os.environ["LLM_MODEL"]
LOG = "evidence/tool_calls.jsonl"
MAX_STEPS = 6  # always cap the loop (free-tier budget)

SYSTEM = ("You are a pharmacy stock assistant. Use the tools for every fact about "
          "stock, prices and expiry; never guess. Prices are in GHS. "
          "Only record a sale when the user explicitly asks for one.")

params = StdioServerParameters(command="python", args=["server.py"])


def log_call(name, args, result_text, ms):
    os.makedirs("evidence", exist_ok=True)
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "tool": name,
        "arguments": args,
        "result_summary": result_text[:150],
        "duration_ms": round(ms),
    }
    with open(LOG, "a") as f:
        f.write(json.dumps(entry) + "\n")


async def ask(session, schemas, question):
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": question}]
    for _ in range(MAX_STEPS):
        resp = await acompletion(model=MODEL, messages=messages, tools=schemas, temperature=0)
        msg = resp.choices[0].message
        messages.append(msg.model_dump())
        if not msg.tool_calls:
            return msg.content
        for tc in msg.tool_calls:
            args = json.loads(tc.function.arguments or "{}")
            t0 = time.perf_counter()
            result = await session.call_tool(tc.function.name, args)  # YOUR code executes it
            ms = (time.perf_counter() - t0) * 1000
            text = "\n".join(c.text for c in result.content if hasattr(c, "text"))
            log_call(tc.function.name, args, text, ms)
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": text})
    return "(stopped: max steps reached)"


async def main(questions):
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools      # discovery at run time
            print("Discovered tools:", [t.name for t in tools])
            schemas = [{"type": "function", "function": {
                "name": t.name, "description": t.description,
                "parameters": t.inputSchema}} for t in tools]
            for q in questions:
                print(f"\nQ: {q}")
                print("A:", await ask(session, schemas, q))
                await asyncio.sleep(2)  # be kind to the free-tier rate limit


if __name__ == "__main__":
    qs = sys.argv[1:] or ["Do we have amoxicillin 500mg?"]
    asyncio.run(main(qs))
