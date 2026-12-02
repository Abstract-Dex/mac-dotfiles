#!/bin/zsh
set -euo pipefail
action="${1:-}"
case "$action" in
  dark)
    osascript -e 'tell application "System Events" to tell appearance preferences to set dark mode to true'
    ;;
  light)
    osascript -e 'tell application "System Events" to tell appearance preferences to set dark mode to false'
    ;;
  toggle)
    osascript -e 'tell application "System Events" to tell appearance preferences to set dark mode to not dark mode'
    ;;
  hidden)
    current="$(defaults read com.apple.finder AppleShowAllFiles 2>/dev/null || echo 0)"
    case "$current" in
      1|true|TRUE|YES|Yes) next=false; msg="Hidden files hidden" ;;
      *) next=true; msg="Hidden files visible" ;;
    esac
    defaults write com.apple.finder AppleShowAllFiles -bool "$next"
    killall Finder >/dev/null 2>&1 || true
    printf '%s\n' "$msg"
    ;;
  *)
    echo "Unknown action: $action" >&2
    exit 1
    ;;
esac
