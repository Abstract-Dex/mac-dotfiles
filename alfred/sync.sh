#!/usr/bin/env bash
# Copy the live iCloud Alfred preferences into this repo so they can be
# tracked in git. Run this before committing Alfred changes.
# Does not copy clipboard databases or caches. Does not commit.
set -euo pipefail

SRC="${ALFRED_SYNC_SRC:-$HOME/Library/Mobile Documents/com~apple~CloudDocs/Alfred/Alfred.alfredpreferences}"
DEST="$(cd "$(dirname "$0")" && pwd)/Alfred.alfredpreferences"

if [ ! -d "$SRC" ]; then
  echo "Alfred preferences not found at:" >&2
  echo "  $SRC" >&2
  exit 1
fi

mkdir -p "$DEST"
rsync -a --delete \
  --exclude '.DS_Store' \
  --exclude '.git/' \
  --exclude '*.alfdb' \
  --exclude '*.alfdb-shm' \
  --exclude '*.alfdb-wal' \
  --exclude 'cache/' \
  --exclude '**/cache/' \
  --exclude '__pycache__/' \
  --exclude '*.pyc' \
  "$SRC/" "$DEST/"

echo "Synced Alfred preferences -> $DEST"
