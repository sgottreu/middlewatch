#!/usr/bin/env bash
# Starts the dispatcher plus one Remote Control window per repo in ~/agents/repos.txt.
# Run on the Lightsail server as the agent user. Reboot start: @reboot /home/agent/bin/start-agents.sh
# repos.txt format, one repo per line:  folder|alias|capacity|what it is
set -euo pipefail
export PATH="$HOME/.local/bin:$PATH"
REPOS_FILE="$HOME/agents/repos.txt"

tmux has-session -t agents 2>/dev/null && { echo "already running"; exit 0; }
tmux new-session -d -s agents -n dispatch \
  "cd $HOME/dispatch && claude remote-control --name lightsail-dispatch --spawn same-dir --capacity 1; exec bash"

grep -v '^\s*#' "$REPOS_FILE" | grep -v '^\s*$' | while IFS='|' read -r dir alias cap desc; do
  tmux new-window -t agents -n "$alias" \
    "cd $HOME/src/$dir && claude remote-control --name lightsail-$alias --spawn worktree --capacity $cap; exec bash"
done
