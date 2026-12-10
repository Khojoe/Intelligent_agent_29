"""Lab 3, Steps 3 to 5: an agent that DISCOVERS its tools from an MCP server.

The agent never imports the tool functions. It starts server.py over stdio,
asks it which tools exist (list_tools), gives the model those schemas, and
runs whatever the model asks for through session.call_tool.

Loop (native function calling):
    model -> tool_calls -> our code runs them -> tool messages -> model -> ...

Usage:
    python client_agent.py                    chat in the terminal
    python client_agent.py "Do we have amoxicillin 500mg?"
    python client_agent.py --tools            just list the discovered tools
"""
import argparse
import asyncio
import json
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from llm_retry import call_llm
from tool_log import log_tool_call, summarise

load_dotenv()
MODEL = os.getenv("LLM_MODEL")
SERVER = Path(__file__).resolve().parent / "server.py"
MAX_ROUNDS = 6   # at most this many model calls per question

SYSTEM_PROMPT = """You are a stock assistant for staff at a community pharmacy.
Use the tools to answer stock, expiry and price questions. Never guess stock
levels, prices or expiry dates, and never do price arithmetic yourself.
Record a sale only when the user explicitly asks you to. If a tool refuses or
returns candidates, tell the user plainly and ask what they want to do. Give
no medical advice: refer dosage or treatment questions to the pharmacist.
Keep answers short."""


def server_params():
    # sys.executable = the same Python that runs this file; cwd = lab03/
    return StdioServerParameters(command=sys.executable, args=[str(SERVER)],
                                 cwd=str(SERVER.parent))


def to_schemas(tools):
    """Turn the server's tool list into the `tools` argument for the model."""
    return [{"type": "function",
             "function": {"name": t.name,
                          "description": t.description or "",
                          "parameters": t.inputSchema}} for t in tools]


def result_text(result):
    parts = [c.text for c in result.content if getattr(c, "type", "") == "text"]
    return "\n".join(parts) if parts else json.dumps(
        getattr(result, "structuredContent", None))


def assistant_message(msg):
    """The assistant's tool-call message, built by hand with only the fields
    the API accepts (the model's own message can carry extra fields)."""
    return {"role": "assistant", "content": msg.content or "",
            "tool_calls": [{"id": tc.id, "type": "function",
                            "function": {"name": tc.function.name,
                                         "arguments": tc.function.arguments}}
                           for tc in msg.tool_calls]}


async def run_tool(session, call, question_id, emit):
    """Run one tool call through MCP and log it. Never raises."""
    name = call.function.name
    try:
        args = json.loads(call.function.arguments or "{}")
    except json.JSONDecodeError:
        args = None

    started = time.perf_counter()
    is_error = False
    if args is None:
        text, is_error = "Error: the arguments were not valid JSON.", True
    else:
        try:
            result = await session.call_tool(name, args)
            text, is_error = result_text(result), bool(result.isError)
            if is_error and not text.startswith("Error"):
                text = f"Error: {text}"
        except Exception as err:
            text, is_error = f"Error: {err}", True
    ms = round((time.perf_counter() - started) * 1000)

    log_tool_call(name, args, text, ms, question_id=question_id, is_error=is_error)
    emit(f"  tool call: {name}({args}) -> {summarise(text, 110)}")
    return text


async def answer(session, schemas, question, question_id=None,
                 messages=None, emit=print, llm=call_llm):
    """Answer one question. Pass `messages` to keep a conversation going."""
    if messages is None:
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.append({"role": "user", "content": question})

    for _ in range(MAX_ROUNDS):
        resp = await llm(messages, emit=emit, model=MODEL,
                         tools=schemas, temperature=0)
        msg = resp.choices[0].message
        calls = msg.tool_calls or []
        if not calls:                                   # no tool needed: final answer
            final = (msg.content or "").strip() or "(empty reply)"
            messages.append({"role": "assistant", "content": final})
            return final
        messages.append(assistant_message(msg))         # the model's decision (an action)
        for call in calls:
            text = await run_tool(session, call, question_id, emit)
            messages.append({"role": "tool", "tool_call_id": call.id,
                             "content": text})          # the result (a percept)

    final = "Stopped: too many tool rounds without a final answer."
    messages.append({"role": "assistant", "content": final})
    return final


async def open_session(stack):
    """Start the server and return an initialised session plus the tool schemas."""
    read, write = await stack.enter_async_context(stdio_client(server_params()))
    session = await stack.enter_async_context(ClientSession(read, write))
    await session.initialize()
    tools = (await session.list_tools()).tools          # discovery, at run time
    return session, to_schemas(tools), tools


async def main(question, show_tools):
    from contextlib import AsyncExitStack
    async with AsyncExitStack() as stack:
        session, schemas, tools = await open_session(stack)
        if show_tools:
            for t in tools:
                first_line = (t.description or "").strip().splitlines()[0]
                print(f"- {t.name}: {first_line}")
            return
        if question:
            print(f"\nYou: {question}\nBot: {await answer(session, schemas, question, 1)}")
            return
        print("Pharmacy stock assistant. Type 'quit' to exit.\n")
        messages = None
        while True:
            text = input("You: ").strip()
            if text.lower() == "quit":
                break
            if not text:
                continue
            if messages is None:
                messages = [{"role": "system", "content": SYSTEM_PROMPT}]
            print(f"\nBot: {await answer(session, schemas, text, messages=messages)}\n")


if __name__ == "__main__":
    if not MODEL:
        print("Error: LLM_MODEL is missing. Copy .env.example to .env and set it.")
        sys.exit(1)
    parser = argparse.ArgumentParser()
    parser.add_argument("question", nargs="*", help="one question to ask")
    parser.add_argument("--tools", action="store_true", help="list the discovered tools")
    args = parser.parse_args()
    asyncio.run(main(" ".join(args.question), args.tools))