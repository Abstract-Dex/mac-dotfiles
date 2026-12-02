#!/usr/bin/env python3
import json, os, re, subprocess, sys

def items_for(query: str) -> dict:
    q = (query or "").strip()
    if not q:
        return {"items": [{
            "title": "Kill process by port",
            "subtitle": "Type a port number, e.g. 3000",
            "valid": False,
        }]}
    if not re.fullmatch(r"\d{1,5}", q) or not (1 <= int(q) <= 65535):
        return {"items": [{
            "title": f"Invalid port: {q}",
            "subtitle": "Enter a number between 1 and 65535",
            "valid": False,
        }]}
    port = q
    try:
        out = subprocess.check_output(
            ["lsof", "-nP", f"-iTCP:{port}", "-sTCP:LISTEN"],
            text=True, stderr=subprocess.DEVNULL,
        )
    except subprocess.CalledProcessError:
        out = ""
    seen = set()
    items = []
    for line in out.splitlines()[1:]:
        parts = line.split()
        if len(parts) < 2:
            continue
        cmd, pid = parts[0], parts[1]
        if not pid.isdigit() or pid in seen:
            continue
        seen.add(pid)
        user = parts[2] if len(parts) > 2 else ""
        name = parts[-1] if parts else f":{port}"
        title = f"{cmd}  ·  PID {pid}"
        subtitle = f"Listening on {name}" + (f"  ·  {user}" if user else "")
        items.append({
            "uid": pid,
            "title": title,
            "subtitle": subtitle,
            "arg": f"TERM {pid}",
            "autocomplete": port,
            "valid": True,
            "mods": {
                "cmd": {
                    "arg": f"KILL {pid}",
                    "subtitle": f"Force kill {cmd} (PID {pid})",
                }
            },
        })
    if not items:
        return {"items": [{
            "title": f"Nothing listening on port {port}",
            "subtitle": "No TCP LISTEN process found",
            "valid": False,
        }]}
    return {"items": items}

def kill(arg: str) -> None:
    parts = (arg or "").split()
    if len(parts) != 2 or parts[0] not in {"TERM", "KILL"} or not parts[1].isdigit():
        raise SystemExit(f"Bad kill argument: {arg!r}")
    sig = "-15" if parts[0] == "TERM" else "-9"
    os.execvp("/bin/kill", ["/bin/kill", sig, parts[1]])

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "search"
    if mode == "kill":
        kill(sys.argv[2] if len(sys.argv) > 2 else "")
    else:
        query = sys.argv[2] if len(sys.argv) > 2 else ""
        # Alfred may pass only the query when used as an external script
        if mode not in {"search", "kill"}:
            query = mode
        print(json.dumps(items_for(query)))
