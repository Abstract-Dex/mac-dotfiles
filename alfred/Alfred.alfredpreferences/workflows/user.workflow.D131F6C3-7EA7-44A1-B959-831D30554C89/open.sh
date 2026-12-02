#!/bin/bash
# Open an SSH host or a Rex stored host in Rex.
set -euo pipefail
ARG="${1-}"
REX="$HOME/Library/Application Support/com.superlogical.rex/RexServer/Versions/Current/Rex Server.app/Contents/MacOS/rex"
if [ -z "$ARG" ]; then
  exit 0
fi
open -a Rex
kind="${ARG%%:*}"
target="${ARG#*:}"
if [ "$kind" = "rex" ]; then
  exec "$REX" -S "$target" new
elif [ "$kind" = "ssh" ]; then
  exec "$REX" new "$target" --keep-open --interactive -- ssh "$target"
else
  exec "$REX" new --keep-open --interactive -c ~ -- "$ARG"
fi
