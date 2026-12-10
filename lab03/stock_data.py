"""Data layer for the pharmacy stock server (Lab 3).

Plain Python, no MCP and no model. All the safety rules for the write tool
live here IN CODE, so they hold even if the model ignores its prompt.
Columns in the CSV: item, strength, form, quantity, unit_price_ghs, expiry_date.
"""
import csv
import os
import tempfile
from datetime import date
from pathlib import Path

# Resolved from this file, so the server works from any working directory.
DATA_FILE = Path(__file__).resolve().parent / "data" / "pharmacy_stock.csv"
MAX_RESULTS = 25


# ------------------------------------------------------------------ loading
def load(path=None):
    """Return (rows, fieldnames) from the CSV."""
    with open(path or DATA_FILE, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return list(reader), list(reader.fieldnames or [])


def save(rows, fieldnames, path=None):
    """Write the CSV atomically: write a temp file, then replace the original."""
    target = Path(path or DATA_FILE)
    fd, tmp = tempfile.mkstemp(dir=target.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        os.replace(tmp, target)
    except Exception:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


# ------------------------------------------------------------------ helpers
def _norm(text):
    """Lower-case and drop spaces, so '500 mg' matches '500mg'."""
    return (text or "").lower().replace(" ", "")


def _to_int(value):
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def _to_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _clean(row, today=None):
    """A row with real numbers, plus days_left until expiry."""
    out = dict(row)
    out["quantity"] = _to_int(row.get("quantity"))
    out["unit_price_ghs"] = _to_float(row.get("unit_price_ghs"))
    try:
        expiry = date.fromisoformat((row.get("expiry_date") or "").strip())
        out["days_left"] = (expiry - (today or date.today())).days
    except ValueError:
        out["days_left"] = None
    return out


def _label(row):
    return f"{row['item']} {row['strength']} ({row['form']})".replace("  ", " ")


def find_rows(item, strength="", path=None):
    """Rows whose item (plus form) contains `item` and whose strength contains `strength`."""
    if not _norm(item):
        return []
    rows, _ = load(path)
    want_item, want_strength = _norm(item), _norm(strength)
    return [r for r in rows
            if want_item in _norm(r["item"] + r["form"])
            and (not want_strength or want_strength in _norm(r["strength"]))]


def _whole_number(value):
    """Return value as an int if it is a whole number (2, 2.0 or '2'), else None.
    Booleans, text, nan and infinity are rejected."""
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
        return int(number) if number == int(number) else None
    except (TypeError, ValueError, OverflowError):
        return None


def _positive_int(value):
    number = _whole_number(value)
    return number if number is not None and number > 0 else None


def _resolve_single(item, strength, path=None):
    """Return (row, None) for exactly one match, or (None, error_dict)."""
    matches = find_rows(item, strength, path)
    if not matches:
        return None, {"ok": False,
                      "message": f"No stock item matches '{item} {strength}'.".strip()}
    if len(matches) > 1:
        return None, {"ok": False,
                      "message": "More than one item matches. Ask which one is meant.",
                      "candidates": [_label(r) for r in matches[:MAX_RESULTS]]}
    return matches[0], None


# --------------------------------------------------------------- read tools
def check_stock(item, strength="", path=None, today=None):
    rows = [_clean(r, today) for r in find_rows(item, strength, path)][:MAX_RESULTS]
    if not rows:
        return {"found": 0, "rows": [],
                "message": f"No stock item matches '{item} {strength}'.".strip()}
    return {"found": len(rows), "rows": rows}


def search_items(query, path=None, today=None):
    """Match the query against item name, strength and form."""
    want = _norm(query)
    if not want:
        return {"found": 0, "rows": [], "message": "Give a word to search for."}
    rows, _ = load(path)
    hits = [_clean(r, today) for r in rows
            if want in _norm(r["item"] + r["strength"] + r["form"])][:MAX_RESULTS]
    if not hits:
        return {"found": 0, "rows": [], "message": f"Nothing matches '{query}'."}
    return {"found": len(hits), "rows": hits}


def list_expiring(days, path=None, today=None):
    """Items expiring within `days` days, soonest first. Already-expired items
    are included with a negative days_left."""
    limit = _whole_number(days)
    if limit is None or limit < 0:
        return {"found": 0, "rows": [],
                "message": "days must be a whole number of 0 or more."}
    rows, _ = load(path)
    soon = [_clean(r, today) for r in rows]
    soon = [r for r in soon if r["days_left"] is not None and r["days_left"] <= limit]
    soon.sort(key=lambda r: r["days_left"])
    return {"found": len(soon), "rows": soon[:MAX_RESULTS],
            "message": "" if soon else f"Nothing expires within {limit} days."}


def quote_price(item, strength="", qty=1, path=None):
    """Price for qty packs of ONE item (the multiplication is done in code,
    not by the model)."""
    number = _positive_int(qty)
    if number is None:
        return {"ok": False, "message": "qty must be a whole number above 0."}
    row, error = _resolve_single(item, strength, path)
    if error:
        return error
    price = _to_float(row["unit_price_ghs"])
    stock = _to_int(row["quantity"])
    result = {"ok": True, "item": _label(row), "qty": number,
              "unit_price_ghs": price, "total_ghs": round(number * price, 2)}
    if stock is not None and number > stock:
        result["warning"] = f"Only {stock} in stock."
    return result


# -------------------------------------------------------------- write tool
def record_sale(item, strength="", qty=1, path=None, today=None):
    """Sell qty packs of ONE item. Every refusal leaves the data unchanged.

    Checks, in order: positive whole qty, exactly one matching item, not
    expired, enough stock. These checks are in code because a prompt rule
    such as 'never oversell' is only a request to the model."""
    number = _positive_int(qty)
    if number is None:
        return {"ok": False, "message": "Refused: qty must be a whole number above 0."}

    rows, fieldnames = load(path)
    want_item, want_strength = _norm(item), _norm(strength)
    matches = [r for r in rows
               if want_item and want_item in _norm(r["item"] + r["form"])
               and (not want_strength or want_strength in _norm(r["strength"]))]
    if not matches:
        return {"ok": False, "message": f"Refused: no stock item matches '{item} {strength}'.".strip()}
    if len(matches) > 1:
        return {"ok": False,
                "message": "Refused: more than one item matches. Ask which one is meant.",
                "candidates": [_label(r) for r in matches[:MAX_RESULTS]]}

    row = matches[0]
    cleaned = _clean(row, today)
    if cleaned["days_left"] is not None and cleaned["days_left"] < 0:
        return {"ok": False,
                "message": f"Refused: {_label(row)} expired on {row['expiry_date']} and must not be sold."}
    stock = cleaned["quantity"] or 0
    if number > stock:
        return {"ok": False,
                "message": f"Refused: only {stock} of {_label(row)} in stock, "
                           f"{number} requested. Nothing was changed."}

    row["quantity"] = str(stock - number)
    save(rows, fieldnames, path)
    price = cleaned["unit_price_ghs"] or 0
    return {"ok": True, "message": f"Sold {number} x {_label(row)}.",
            "total_ghs": round(number * price, 2), "remaining": stock - number}