"""Lab 3: pharmacy stock MCP server.
Read tools (percepts): check_stock, search_items, list_expiring
Write tool (actuator): record_sale
Run from inside lab03/ so the data path resolves.
"""
import csv
from datetime import date, timedelta
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("pharmacy-stock")
DATA = "data/pharmacy_stock.csv"
FIELDS = ["item", "strength", "form", "quantity", "unit_price_ghs", "expiry_date"]


def load():
    with open(DATA, newline="") as f:
        return list(csv.DictReader(f))


def save(rows):
    with open(DATA, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)


# ---------- READ TOOLS (percepts) ----------

@mcp.tool()
def check_stock(item: str, strength: str = "") -> list[dict]:
    """Return stock rows whose item name contains `item` (and strength, if given).
    Use for questions like 'Do we have amoxicillin 500mg?'. Each row has item,
    strength, form, quantity (packs in stock), unit_price_ghs and expiry_date."""
    rows = [r for r in load() if item.lower() in r["item"].lower()]
    if strength:
        rows = [r for r in rows if strength.lower() in r["strength"].lower()]
    return rows


@mcp.tool()
def search_items(query: str) -> list[dict]:
    """Free-text search across item name, strength and form (e.g. 'syrup',
    'antibiotic name', 'tablet'). Use when the user does not name one exact drug.
    Returns matching rows."""
    q = query.lower()
    return [r for r in load()
            if q in r["item"].lower() or q in r["strength"].lower() or q in r["form"].lower()]


@mcp.tool()
def list_expiring(days: int) -> list[dict]:
    """List items that expire within the next `days` days (days must be a whole
    number, e.g. 60). Items already expired are included. Use for 'Which items
    expire within 60 days?'."""
    limit = date.today() + timedelta(days=days)
    return [r for r in load() if date.fromisoformat(r["expiry_date"]) <= limit]


# ---------- WRITE TOOL (actuator) ----------

@mcp.tool()
def record_sale(item: str, strength: str, qty: int) -> dict:
    """RECORD A SALE: permanently reduces stock of ONE specific item by `qty` packs.
    Only call when the user clearly asks to sell/record a sale. `item` and `strength`
    must identify exactly one stock row (check with check_stock first if unsure).
    `qty` must be a positive whole number. Returns ok=True on success, or ok=False
    with a message explaining why the sale was refused."""
    if qty <= 0:
        return {"ok": False, "message": f"Refused: quantity must be positive (got {qty})."}

    rows = load()
    matches = [r for r in rows
               if item.lower() in r["item"].lower()
               and strength.lower() in r["strength"].lower()]
    if not matches:
        return {"ok": False, "message": f"Refused: no stock row matches '{item} {strength}'."}
    if len(matches) > 1:
        names = [f"{r['item']} {r['strength']} ({r['form']})" for r in matches]
        return {"ok": False, "message": f"Refused: '{item} {strength}' is ambiguous: {names}. Be more specific."}

    row = matches[0]
    have = int(row["quantity"])
    if qty > have:
        return {"ok": False, "message": f"Refused: only {have} packs of {row['item']} {row['strength']} in stock, cannot sell {qty}."}
    if date.fromisoformat(row["expiry_date"]) < date.today():
        return {"ok": False, "message": f"Refused: {row['item']} {row['strength']} has expired ({row['expiry_date']})."}

    row["quantity"] = str(have - qty)
    save(rows)
    total = round(qty * float(row["unit_price_ghs"]), 2)
    return {"ok": True, "message": f"Sold {qty} x {row['item']} {row['strength']}. Total GHS {total}. Remaining: {row['quantity']}."}


if __name__ == "__main__":
    mcp.run()
