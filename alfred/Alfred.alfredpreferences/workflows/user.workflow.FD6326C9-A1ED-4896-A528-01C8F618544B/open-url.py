#!/usr/bin/env python3
import re, subprocess, sys
q = " ".join(sys.argv[1:]).strip()
if not q:
    sys.exit(1)
if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", q):
    q = "https://" + q
subprocess.run(["open", q], check=False)
