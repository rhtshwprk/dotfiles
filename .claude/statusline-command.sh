#!/bin/bash

# Read JSON input from stdin
input=$(cat)

# Extract values from JSON
cwd=$(echo "$input" | jq -r '.workspace.current_dir')
model=$(echo "$input" | jq -r '.model.display_name')
used_pct=$(echo "$input" | jq -r '.context_window.used_percentage // empty')

# Get username and hostname
user=$(whoami)
host=$(hostname -s)

# Start building the prompt
prompt=""

# User@host in cyan
prompt+=$(printf "\033[36m%s@%s\033[0m" "$user" "$host")

# Current directory in blue
prompt+=$(printf " \033[33m%s\033[0m" "$cwd")

# Git information (if in a git repo)
if git -C "$cwd" rev-parse --git-dir > /dev/null 2>&1; then
    branch=$(git -C "$cwd" --no-optional-locks branch --show-current 2>/dev/null || echo "detached")
    if ! git -C "$cwd" --no-optional-locks diff --quiet 2>/dev/null || \
       ! git -C "$cwd" --no-optional-locks diff --cached --quiet 2>/dev/null; then
        prompt+=$(printf " \033[33m(%s*)\033[0m" "$branch")
    else
        prompt+=$(printf " \033[32m(%s)\033[0m" "$branch")
    fi
fi

# Model name in magenta
prompt+=$(printf " \033[35m[%s]\033[0m" "$model")

# Context usage if available
if [ -n "$used_pct" ]; then
    used_rounded=$(printf "%.1f" "$used_pct")
    prompt+=$(printf " \033[90m(ctx: %s%%)\033[0m" "$used_rounded")
fi

echo "$prompt"
