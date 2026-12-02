#!/usr/bin/env python3
"""Alfred Quick Currency: type 1usd / 250 eur / 100 usd to eur. Default target INR."""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Optional

RATES_URL = "https://open.er-api.com/v6/latest/USD"
CACHE_TTL = 3600  # 1 hour
TIMEOUT = 5
DEFAULT_TARGET = "INR"
INR_FALLBACK_TARGET = "USD"
SECONDARIES = ("EUR", "GBP", "USD", "INR")

SYMBOLS = {
    "$": "USD",
    "₹": "INR",
    "€": "EUR",
    "£": "GBP",
    "¥": "JPY",
    "₩": "KRW",
}

# Word / short aliases (not bare 1-letter). ISO codes are resolved against live rates.
ALIASES = {
    "usd": "USD",
    "dollar": "USD",
    "dollars": "USD",
    "buck": "USD",
    "bucks": "USD",
    "inr": "INR",
    "rs": "INR",
    "rupee": "INR",
    "rupees": "INR",
    "eur": "EUR",
    "euro": "EUR",
    "euros": "EUR",
    "gbp": "GBP",
    "pound": "GBP",
    "pounds": "GBP",
    "sterling": "GBP",
    "jpy": "JPY",
    "yen": "JPY",
    "cny": "CNY",
    "rmb": "CNY",
    "yuan": "CNY",
    "krw": "KRW",
    "won": "KRW",
    "aud": "AUD",
    "cad": "CAD",
    "chf": "CHF",
    "franc": "CHF",
    "francs": "CHF",
    "sgd": "SGD",
    "hkd": "HKD",
    "nzd": "NZD",
    "aed": "AED",
    "dirham": "AED",
    "dirhams": "AED",
    "thb": "THB",
    "baht": "THB",
}

SYMBOLS_OUT = {
    "USD": "$",
    "INR": "₹",
    "EUR": "€",
    "GBP": "£",
    "JPY": "¥",
    "KRW": "₩",
    "CNY": "¥",
}

EMPTY = {"items": []}


def cache_path() -> str:
    cache_dir = os.environ.get("alfred_workflow_cache") or os.path.expanduser(
        "~/Library/Caches/com.runningwithcrayons.Alfred/Workflow Data/com.rajdeep.alfred.quick-currency"
    )
    os.makedirs(cache_dir, exist_ok=True)
    return os.path.join(cache_dir, "ratesUSD.json")


def load_cache() -> Optional[dict]:
    path = cache_path()
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict) and isinstance(data.get("rates"), dict):
            return data
    except (OSError, json.JSONDecodeError):
        return None
    return None


def cache_age(data: Optional[dict]) -> Optional[float]:
    if not data:
        return None
    fetched = data.get("fetched_at")
    if not isinstance(fetched, (int, float)):
        # fall back to file mtime
        try:
            return time.time() - os.path.getmtime(cache_path())
        except OSError:
            return None
    return time.time() - fetched


def save_cache(payload: dict) -> None:
    path = cache_path()
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, separators=(",", ":"))
    os.replace(tmp, path)


def fetch_rates() -> tuple[Optional[dict], Optional[str]]:
    """Return (data, error). data always includes rates vs USD."""
    cached = load_cache()
    age = cache_age(cached)
    if cached and age is not None and age < CACHE_TTL:
        return cached, None

    req = urllib.request.Request(
        RATES_URL,
        headers={"User-Agent": "Alfred-QuickCurrency/1.0", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            raw = json.load(resp)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        if cached and cached.get("rates"):
            return cached, None
        return None, f"Could not fetch rates ({exc})"

    rates = raw.get("rates") if isinstance(raw, dict) else None
    if not isinstance(rates, dict) or not rates:
        if cached and cached.get("rates"):
            return cached, None
        return None, "Rates response was empty"

    payload = {
        "fetched_at": time.time(),
        "base": raw.get("base_code") or raw.get("base") or "USD",
        "date": raw.get("time_last_update_utc") or raw.get("date") or "",
        "source": "open.er-api.com",
        "rates": {str(k).upper(): float(v) for k, v in rates.items() if _is_number(v)},
    }
    if "USD" not in payload["rates"]:
        payload["rates"]["USD"] = 1.0
    try:
        save_cache(payload)
    except OSError:
        pass
    return payload, None


def _is_number(v: Any) -> bool:
    try:
        float(v)
        return True
    except (TypeError, ValueError):
        return False


def looks_like_calculator(q: str) -> bool:
    if re.search(r"[+*/=()]", q):
        return True
    if re.search(r"\d\s*-\s*\d", q):
        return True
    return False


def resolve_code(token: str, rates: Optional[dict]) -> Optional[str]:
    t = token.strip().lower()
    if not t:
        return None
    if t in ALIASES:
        return ALIASES[t]
    if re.fullmatch(r"[a-z]{3}", t):
        code = t.upper()
        if rates is None or code in rates:
            return code
    return None


def parse_query(query: str, rates: Optional[dict] = None) -> Optional[dict]:
    """Return {amount, source, target} or None if this is not a currency query."""
    q = (query or "").strip()
    if not q or looks_like_calculator(q):
        return None

    # Turn symbols into spaced codes first so $100 / 100$ work.
    qn = q
    for sym, code in SYMBOLS.items():
        qn = qn.replace(sym, f" {code} ")
    qn = re.sub(r"(?i)\s+(to|in|as)\s+", " ", qn)
    # Split glued amounts and codes: 1usd, 10.5gbp, 100usd
    qn = re.sub(
        r"(?i)(?P<num>\d{1,3}(?:,\d{2,3})+(?:\.\d+)?|\d+\.\d+|\d+|\.\d+)(?P<code>[A-Za-z]{2,})",
        r"\g<num> \g<code>",
        qn,
    )
    # Drop thousands separators once number and code are split
    qn = re.sub(r"(?<=\d),(?=\d)", "", qn)
    tokens = qn.split()
    if len(tokens) < 2 or len(tokens) > 3:
        return None

    num_re = re.compile(r"\d+(?:\.\d+)?|\.\d+")
    # Allow "100 usd", "usd 100", "$100", "100$", "100 usd eur"
    if num_re.fullmatch(tokens[0]):
        amount = float(tokens[0])
        source = resolve_code(tokens[1], rates)
        target_tok = tokens[2] if len(tokens) == 3 else None
    elif num_re.fullmatch(tokens[1]):
        source = resolve_code(tokens[0], rates)
        amount = float(tokens[1])
        target_tok = tokens[2] if len(tokens) == 3 else None
    else:
        return None
    if not source:
        return None

    if target_tok is not None:
        target = resolve_code(target_tok, rates)
        if not target:
            return None
    else:
        target = DEFAULT_TARGET if source != DEFAULT_TARGET else INR_FALLBACK_TARGET

    if source == target:
        return None
    return {"amount": amount, "source": source, "target": target}


def format_plain(amount: float) -> str:
    # Trim trailing zeros but keep at least 2 decimal places for money-like values
    s = f"{amount:.2f}"
    return s


def format_rate(amount: float) -> str:
    """Unit rates need more precision than a converted money amount."""
    if amount == 0:
        return "0"
    if abs(amount) >= 100:
        return f"{amount:.2f}"
    if abs(amount) >= 1:
        s = f"{amount:.4f}"
    else:
        s = f"{amount:.6f}"
    return s.rstrip("0").rstrip(".") or "0"


def format_grouped_western(amount: float) -> str:
    sign = "-" if amount < 0 else ""
    amount = abs(amount)
    s = f"{amount:.2f}"
    whole, frac = s.split(".")
    grouped = ""
    while len(whole) > 3:
        grouped = "," + whole[-3:] + grouped
        whole = whole[:-3]
    grouped = whole + grouped
    return f"{sign}{grouped}.{frac}"


def format_grouped_indian(amount: float) -> str:
    sign = "-" if amount < 0 else ""
    amount = abs(amount)
    s = f"{amount:.2f}"
    whole, frac = s.split(".")
    if len(whole) <= 3:
        grouped = whole
    else:
        last3 = whole[-3:]
        rest = whole[:-3]
        parts: list[str] = []
        while len(rest) > 2:
            parts.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            parts.append(rest)
        grouped = ",".join(reversed(parts)) + "," + last3
    return f"{sign}{grouped}.{frac}"


def format_money(amount: float, code: str) -> str:
    grouped = format_grouped_indian(amount) if code == "INR" else format_grouped_western(amount)
    sym = SYMBOLS_OUT.get(code)
    if sym:
        return f"{sym}{grouped}"
    return f"{grouped} {code}"


def convert(amount: float, source: str, target: str, rates: dict) -> Optional[float]:
    try:
        src_r = float(rates[source])
        tgt_r = float(rates[target])
    except (KeyError, TypeError, ValueError):
        return None
    if src_r == 0:
        return None
    # rates are vs USD
    return amount * (tgt_r / src_r)



WORKFLOW_DIR = Path(__file__).resolve().parent
FLAG_REL_DIR = "images/flags"


def flag_icon(code: str) -> Optional[dict]:
    """Use the official workflow's mapping: images/flags/{CODE}.png."""
    filename = f"{code}.png"
    if (WORKFLOW_DIR / FLAG_REL_DIR / filename).is_file():
        return {"path": f"{FLAG_REL_DIR}/{filename}"}
    return None


def item_for(amount: float, source: str, target: str, converted: float, rate: float, *, main: bool) -> dict:
    formatted = format_money(converted, target)
    plain = format_plain(converted)
    title = f"{formatted} {target}" if not format_money(converted, target).endswith(target) else formatted
    # Avoid "₹1,00,000.00 INR" duplication? Show "₹1,00,000.00" as title if we have a symbol
    if target in SYMBOLS_OUT:
        title = formatted
    else:
        title = f"{formatted}"
    subtitle = f"{format_plain(amount)} {source} = {format_plain(converted)} {target}"
    if main:
        subtitle += "  ·  1 {0} = {1} {2}".format(
            source, format_rate(rate), target
        )
    item = {
        "title": title,
        "subtitle": subtitle,
        "arg": plain,
        "valid": True,
        "text": {"copy": plain, "largetype": formatted},
        "mods": {
            "cmd": {
                "arg": formatted,
                "subtitle": f"Copy {formatted}",
                "valid": True,
            }
        },
        "variables": {"copy_text": plain},
    }
    icon = flag_icon(target)
    if icon:
        item["icon"] = icon
    if not main:
        item["title"] = f"{title}  ({target})"
    return item


def items_for(query: str) -> dict:
    # Parse without rates first so calculator / plain text never hits the network.
    parsed = parse_query(query, rates=None)
    if not parsed:
        return EMPTY

    data, err = fetch_rates()
    if not data:
        return {"items": [{
            "title": "Currency rates unavailable",
            "subtitle": err or "No cached rates. Try again when you're online.",
            "valid": False,
        }]}

    rates = data["rates"]
    # Re-parse with rates so unknown ISO codes are rejected.
    parsed = parse_query(query, rates=rates)
    if not parsed:
        return EMPTY

    amount, source, target = parsed["amount"], parsed["source"], parsed["target"]
    if source not in rates or target not in rates:
        missing = source if source not in rates else target
        return {"items": [{
            "title": f"Unknown currency {missing}",
            "subtitle": "Not in the Exchange Rate API list",
            "valid": False,
        }]}

    converted = convert(amount, source, target, rates)
    if converted is None:
        return EMPTY
    unit = convert(1.0, source, target, rates) or 0.0

    items = [item_for(amount, source, target, converted, unit, main=True)]
    seen = {source, target}
    for extra in SECONDARIES:
        if extra in seen or extra not in rates:
            continue
        extra_amt = convert(amount, source, extra, rates)
        extra_rate = convert(1.0, source, extra, rates)
        if extra_amt is None or extra_rate is None:
            continue
        items.append(item_for(amount, source, extra, extra_amt, extra_rate, main=False))
        seen.add(extra)
        if len(items) >= 3:
            break
    return {"items": items}


def rebuild_query(argv: list[str]) -> str:
    if len(argv) >= 2 and argv[1] == "--query":
        return " ".join(argv[2:]).strip()
    # Alfred: currency.py <digit> <argument...>
    if len(argv) >= 2 and re.fullmatch(r"\d", argv[1]):
        prefix = argv[1]
        rest = " ".join(argv[2:]) if len(argv) > 2 else ""
        # If the argument already starts with the prefix (direct full-query call), don't double it
        if rest.startswith(prefix):
            return rest.strip()
        return f"{prefix}{rest}"
    # Bare query
    return " ".join(argv[1:]).strip()


def main() -> None:
    query = rebuild_query(sys.argv)
    print(json.dumps(items_for(query), ensure_ascii=False))


if __name__ == "__main__":
    main()
