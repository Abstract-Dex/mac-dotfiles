# Alfred

Alfred 6 Powerpack settings for this machine.

The **live** preferences folder is in iCloud Drive, so the same setup can
follow you to another Mac:

`~/Library/Mobile Documents/com~apple~CloudDocs/Alfred/Alfred.alfredpreferences`

This package is a git-trackable snapshot of those prefs, not a Stow package.
Alfred writes its own plist/JSON files, so don't hand-edit them while Alfred
is running.

## Sync into the repo

After you change something in Alfred Preferences:

```bash
~/DotConfig/alfred/sync.sh
```

The script rsyncs the iCloud prefs here and excludes caches and clipboard
databases (`rsync --delete`). It does not commit; commit yourself when you're ready.

## What's configured

- Alfred appears on **⌘Space** (disable Raycast's ⌘Space or the two will clash)
- Clipboard history on **⌘⇧C** (text kept 3 months, images and files 1 month; Bitwarden ignored)
- **App Hotkeys** workflow: Option+letter app launchers, plus keyword `cl` for Claude. Triggers use “Pass through modifier keys (Fastest)”
- **GitHub** workflow (`gh`, by Gregor Harlan) — run `gh > login` in Alfred once
- **Caffeine Dose** (`caff` to toggle, `cfs 1h` / `cfs d` to start or stop a timed session)
- **Timer** — `pomo` (25 minutes), `timer [duration]`, `timers` to list or cancel, `intervals`
- **Spotify Mini Player** (`spot_mini`) — needs a Spotify Developer app and login
- **Bitwarden** (`.bw` search, `.bwauth` to log in/unlock) — uses `bw` at `/opt/homebrew/bin/bw`; log in yourself
- **SSH / Devbox** (`ssh`) — lists `~/.ssh/config` and Rex hosts, opens them in Rex
- Built-in system commands: `lock`, `sleep`, `shutdown`, `restart`, `eject`, `quit`, and the rest
- Alfred's `>` terminal commands run in **Rex**

The GitHub and Spotify Mini Player workflows need PHP 8.2+ (`brew install php`).
