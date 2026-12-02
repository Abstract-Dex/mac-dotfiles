#!/bin/zsh
# Print POSIX path(s). Alfred may pass multiple args or a tab/newline-separated query.
if [[ $# -gt 0 ]]; then
  printf '%s\n' "$@"
else
  cat
fi
