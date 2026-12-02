#!/usr/bin/env python3
"""List ~/.ssh/config hosts and Rex stored hosts for Alfred."""
import json
import os
import subprocess
import sys
from pathlib import Path

query = " ".join(sys.argv[1:]).strip().lower() if len(sys.argv) > 1 else ""
items = []
seen = set()


def add(title, subtitle, arg, uid, match=""):
    key = (title.lower(), arg)
    if key in seen:
        return
    seen.add(key)
    blob = f"{title} {subtitle} {match}".lower()
    if query and query not in blob:
        return
    items.append({
        "uid": uid,
        "title": title,
        "subtitle": subtitle,
        "arg": arg,
        "autocomplete": title,
        "valid": True,
    })


# ~/.ssh/config
cfg = Path.home() / ".ssh/config"
if cfg.exists():
    current = []  # list of host aliases for the current block
    hostname = ""
    user = ""

    def flush():
        global hostname, user
        for h in current:
            if any(c in h for c in "*?!"):
                continue
            hostline = hostname or h
            who = f"{user}@" if user else ""
            add(
                h,
                f"ssh {who}{hostline}",
                f"ssh:{h}",
                f"ssh-{h}",
                match=f"{h} {hostline} {user} ssh",
            )
        current.clear()
        hostname = ""
        user = ""

    for raw in cfg.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        key, vals = parts[0], parts[1:]
        kl = key.lower()
        if kl == "host":
            flush()
            current = list(vals)
        elif kl in ("hostname", "hostName"):
            hostname = vals[0]
        elif kl == "user":
            user = vals[0]
    flush()

# Rex stored hosts
rex = Path.home() / "Library/Application Support/com.superlogical.rex/RexServer/Versions/Current/Rex Server.app/Contents/MacOS/rex"
if rex.exists():
    try:
        raw = subprocess.check_output(
            [str(rex), "hosts", "--json"],
            stderr=subprocess.DEVNULL,
            timeout=5,
        )
        data = json.loads(raw.decode())
        for entry in data.get("hosts") or []:
            host = (entry or {}).get("host") or {}
            label = host.get("label") or ""
            endpoints = host.get("endpoints") or []
            if not label:
                continue
            ep = endpoints[0] if endpoints else ""
            add(
                label,
                f"Rex host · {ep}" if ep else "Rex host",
                f"rex:{label}",
                f"rex-{label}",
                match=f"{label} {ep} rex devbox",
            )
    except Exception:
        pass

if not items and not query:
    items.append({
        "title": "No SSH or Rex hosts found",
        "subtitle": "Add Host entries to ~/.ssh/config or Rex hosts",
        "valid": False,
        "arg": "",
    })

json.dump({"items": items}, sys.stdout, ensure_ascii=False)
