#!/usr/bin/env python3
"""Text transforms for Alfred Universal Actions. Prints the result to stdout."""
from __future__ import annotations

import base64
import json
import re
import sys
import unicodedata
from urllib.parse import quote, unquote


def notify(msg: str) -> None:
    # Keep this tiny; failures shouldn't hang the workflow.
    import subprocess
    subprocess.run(
        ["osascript", "-e", f'display notification {json.dumps(msg)} with title "Dev Actions"'],
        check=False,
    )


def fail(msg: str) -> None:
    notify(msg)
    print(msg, file=sys.stderr)
    sys.exit(1)


def to_words(s: str) -> list[str]:
    s = s.strip()
    s = re.sub(r"['’]", "", s)
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", s)
    s = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", s)
    parts = re.split(r"[^A-Za-z0-9]+", s)
    return [p for p in parts if p]


def kebab(s: str) -> str:
    return "-".join(p.lower() for p in to_words(s))


def snake(s: str) -> str:
    return "_".join(p.lower() for p in to_words(s))


def camel(s: str) -> str:
    words = to_words(s)
    if not words:
        return ""
    first, *rest = words
    return first.lower() + "".join(w[:1].upper() + w[1:].lower() for w in rest)


def apply(kind: str, text: str) -> str:
    if kind == "lower":
        return text.lower()
    if kind == "upper":
        return text.upper()
    if kind == "kebab":
        return kebab(text)
    if kind == "snake":
        return snake(text)
    if kind == "camel":
        return camel(text)
    if kind == "trim":
        return "\n".join(line.strip() for line in text.splitlines()).strip()
    if kind == "urlencode":
        return quote(text, safe="")
    if kind == "urldecode":
        return unquote(text)
    if kind == "b64encode":
        return base64.b64encode(text.encode("utf-8")).decode("ascii")
    if kind == "b64decode":
        s = re.sub(r"\s+", "", text)
        try:
            return base64.b64decode(s, validate=False).decode("utf-8")
        except Exception as e:
            fail(f"Not valid Base64: {e}")
    if kind == "jsonpretty":
        try:
            obj = json.loads(text)
        except json.JSONDecodeError as e:
            fail(f"Not valid JSON: {e}")
        return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"
    fail(f"Unknown transform: {kind}")
    return text


def main() -> None:
    if len(sys.argv) < 2:
        fail("Usage: transform.py <kind> [text]")
    kind = sys.argv[1]
    if len(sys.argv) > 2:
        text = " ".join(sys.argv[2:])
    else:
        text = sys.stdin.read()
    sys.stdout.write(apply(kind, text))


if __name__ == "__main__":
    main()
