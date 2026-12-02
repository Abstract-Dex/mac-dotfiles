#!/usr/bin/env python3
import subprocess, sys
from urllib.parse import quote
q = " ".join(sys.argv[1:]).strip()
if not q:
    sys.exit(1)
url = "https://github.com/search?q=" + quote(q) + "&type=code"
subprocess.run(["open", url], check=False)
