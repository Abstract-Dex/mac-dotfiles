#!/bin/zsh
set -euo pipefail
target="${1:-}"
[[ -n "$target" ]] || exit 1
if [[ -f "$target" ]]; then
  target="${target:h}"
fi
if [[ ! -d "$target" ]]; then
  osascript -e "display notification \"Not a folder: $target\" with title \"Open in Rex\""
  exit 1
fi
REX="$HOME/Library/Application Support/com.superlogical.rex/RexServer/Versions/Current/Rex Server.app/Contents/MacOS/rex"
sid=$("$REX" new --keep-open --shell=none -c "$target" --json -- /bin/zsh -lic "exec /bin/zsh" | /usr/bin/sed -n 's/.*"session_id": *"\([^"]*\)".*/\1/p' | head -1)
if [[ -n "$sid" ]]; then
  cid=$("$REX" client ls 2>/dev/null | /usr/bin/awk '$0 ~ / app / {print $NF; exit}')
  [[ -n "$cid" ]] && "$REX" do -C "$cid" session.select session_id="$sid" >/dev/null 2>&1 || true
fi
open -a Rex
