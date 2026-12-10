"""Lab 3: MCP server for the pharmacy stock assistant.

Read tools (percepts):  check_stock, search_items, list_expiring, quote_price
Write tool (action):    record_sale

The model never sees this code. It sees each tool's NAME, DOCSTRING and
ARGUMENT TYPES, so the docstrings below are part of the prompt. All the real
logic and safety checks live in stock_data.py.

Run from anywhere:  python server.py
Inspect:            npx @modelcontextprotocol/inspector python server.py
"""
from mcp.server.fastmcp import FastMCP

import stock_data as sd

mcp = FastMCP("pharmacy-stock")


# ------------------------------------------------------------- read tools
@mcp.tool()
def check_stock(item: str, strength: str = "") -> dict:
    """Look up how many packs of a medicine are in stock, with price and expiry.

    Use for questions like "Do we have amoxicillin 500mg?" or "How many
    paracetamol packs are left?". `item` is the medicine name (for example
    "amoxicillin"). Use the full medicine name as it is
    written in stock ("Oral Rehydration Salts", not "ORS"): never an
    abbreviation or brand nickname. `strength` is optional (for example "500mg"); pass it
    whenever the user gives one. Returns the matching rows, or a message if
    nothing matches. This only reads data and changes nothing.
    """
    return sd.check_stock(item, strength)


@mcp.tool()
def search_items(query: str) -> dict:
    """Search the stock list by a single word.

    If an exact name is not found by another tool, use this with a single
    word of the full name (for example "rehydration", not "ORS"). Also use it when the user is browsing rather than asking about one specific
    medicine, for example "what syrups do we have?" (query "syrup") or
    "anything for pain" (query a likely medicine name). The query is matched
    against the item name, strength and form. Returns matching rows.
    This only reads data and changes nothing.
    """
    return sd.search_items(query)


@mcp.tool()
def list_expiring(days: int) -> dict:
    """List items that expire within a number of days from today.

    Use for questions like "which items expire within 60 days?". `days` is a
    whole number, 0 or more. Results are sorted soonest first. Items that have
    ALREADY expired are included with a negative days_left. This only reads
    data and changes nothing.
    """
    return sd.list_expiring(days)


@mcp.tool()
def quote_price(item: str, strength: str = "", qty: int = 1) -> dict:
    """Work out the price of a number of packs of ONE medicine.

    Use for questions like "what do 2 packs of paracetamol cost?". Always use
    this tool for prices instead of multiplying yourself. Use the full medicine
    name as written in stock, not an abbreviation (if a name is not found, call
    search_items with ONE word from the full name, then retry). `qty` is the number
    of packs (a whole number above 0). If more than one item matches, the
    result lists the candidates: ask the user which one they mean. This only
    reads data and changes nothing.
    """
    return sd.quote_price(item, strength, qty)


# ------------------------------------------------------------- write tool
@mcp.tool()
def record_sale(item: str, strength: str = "", qty: int = 1) -> dict:
    """Record a sale and REDUCE the stock. This changes real data.

    Call this ONLY when the user explicitly asks to record or sell something
    ("sell 2 packs of ...", "record a sale of ..."). Never call it to answer a
    question, to check a price or to test. Give the exact `item`, `strength`
    and a whole-number `qty` above 0. The tool refuses if the quantity is not
    positive, the item is ambiguous, the item has expired, or there is not
    enough stock, and it then changes nothing. Pass the tool's message on to
    the user as it is.
    """
    return sd.record_sale(item, strength, qty)


if __name__ == "__main__":
    mcp.run()