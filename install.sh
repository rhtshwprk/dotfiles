#!/usr/bin/env bash
# install.sh — idempotent installer for rohit's dotfiles
#
# Backs up any existing dotfiles, brew-installs missing tools, clones
# external oh-my-zsh plugins, and creates symlinks from this repo into ~.
#
# Safe to re-run: skips already-symlinked files, already-installed brew
# packages, already-cloned plugins, and existing seed files.

set -euo pipefail

DOTFILES="${DOTFILES:-$HOME/dotfiles}"
BACKUP_DIR="$HOME/.dotfiles-backup-$(date +%s)"
ZSH_CUSTOM="${ZSH_CUSTOM:-$HOME/.oh-my-zsh/custom}"

echo "==> Dotfiles installer"
echo "    Source: $DOTFILES"
echo

# ----- 1. Sanity check --------------------------------------------------------
if [[ ! -d "$DOTFILES" ]]; then
    echo "ERROR: $DOTFILES does not exist. Clone the repo first." >&2
    exit 1
fi
if ! command -v brew >/dev/null 2>&1; then
    echo "ERROR: Homebrew is required but not installed. See https://brew.sh" >&2
    exit 1
fi

# ----- 2. Backup existing files (only if they're real files, not symlinks) ----
echo "==> Backing up existing dotfiles to $BACKUP_DIR"
mkdir -p "$BACKUP_DIR"
backup_count=0
for f in \
    "$HOME/.zshrc" \
    "$HOME/.zsh_aliases" \
    "$HOME/.zsh_functions" \
    "$HOME/.claude/settings.json" \
    "$HOME/.claude/statusline-command.sh"
do
    if [[ -e "$f" && ! -L "$f" ]]; then
        cp -a "$f" "$BACKUP_DIR/"
        echo "    backed up: $f"
        backup_count=$((backup_count + 1))
    fi
done
[[ $backup_count -eq 0 ]] && rmdir "$BACKUP_DIR" && echo "    nothing to back up"
echo

# ----- 3. Brew installs -------------------------------------------------------
echo "==> Installing brew packages (skips already installed)"
brew_pkgs=(
    romkatv/powerlevel10k/powerlevel10k
    bat
    yt-dlp
    ncdu
    glow
    ripgrep
    fd
    jq
    fzf
)
for pkg in "${brew_pkgs[@]}"; do
    short="${pkg##*/}"
    if brew list --formula "$short" >/dev/null 2>&1 || brew list --cask "$short" >/dev/null 2>&1; then
        echo "    already installed: $short"
    else
        echo "    installing: $pkg"
        brew install "$pkg"
    fi
done
echo

# ----- 4. External oh-my-zsh plugins -----------------------------------------
echo "==> Cloning external oh-my-zsh plugins"
clone_if_missing() {
    local url="$1" dest="$2"
    if [[ -d "$dest" ]]; then
        echo "    already cloned: $(basename "$dest")"
    else
        echo "    cloning: $(basename "$dest")"
        git clone --depth=1 "$url" "$dest" >/dev/null
    fi
}
mkdir -p "$ZSH_CUSTOM/plugins"
clone_if_missing https://github.com/zsh-users/zsh-autosuggestions          "$ZSH_CUSTOM/plugins/zsh-autosuggestions"
clone_if_missing https://github.com/zsh-users/zsh-syntax-highlighting      "$ZSH_CUSTOM/plugins/zsh-syntax-highlighting"
clone_if_missing https://github.com/zsh-users/zsh-completions              "$ZSH_CUSTOM/plugins/zsh-completions"
clone_if_missing https://github.com/zsh-users/zsh-history-substring-search "$ZSH_CUSTOM/plugins/history-substring-search"
echo

# ----- 5. chmod scripts -------------------------------------------------------
chmod +x "$DOTFILES/.claude/statusline-command.sh"
chmod +x "$DOTFILES/.claude/hooks/explore-model-override.sh"

# ----- 6. Create symlinks -----------------------------------------------------
echo "==> Creating symlinks"
mkdir -p \
    "$HOME/.claude/hooks" \
    "$HOME/.claude/commands" \
    "$HOME/.zsh/completions"

link() {
    local src="$1" dst="$2"
    if [[ -L "$dst" && "$(readlink "$dst")" == "$src" ]]; then
        echo "    already linked: $dst"
    else
        ln -sf "$src" "$dst"
        echo "    linked: $dst -> $src"
    fi
}

link "$DOTFILES/.zshrc"                                   "$HOME/.zshrc"
link "$DOTFILES/.zsh_aliases"                             "$HOME/.zsh_aliases"
link "$DOTFILES/.zsh_functions"                           "$HOME/.zsh_functions"
link "$DOTFILES/.zsh/completions/_lv"                     "$HOME/.zsh/completions/_lv"
link "$DOTFILES/.claude/settings.json"                    "$HOME/.claude/settings.json"
link "$DOTFILES/.claude/statusline-command.sh"            "$HOME/.claude/statusline-command.sh"
link "$DOTFILES/.claude/hooks/explore-model-override.sh"  "$HOME/.claude/hooks/explore-model-override.sh"
link "$DOTFILES/.claude/commands/codex-plan-review.md"    "$HOME/.claude/commands/codex-plan-review.md"
link "$DOTFILES/.claude/commands/eod.md"                  "$HOME/.claude/commands/eod.md"
link "$DOTFILES/.claude/commands/kb-update.md"            "$HOME/.claude/commands/kb-update.md"
echo

# ----- 7. Initialize ~/journal -----------------------------------------------
echo "==> Initializing ~/journal"
if [[ ! -d "$HOME/journal" ]]; then
    mkdir -p "$HOME/journal"
    ( cd "$HOME/journal" && git init -q && git commit --allow-empty -m "init journal" -q )
    echo "    created ~/journal with empty git repo"
else
    echo "    ~/journal already exists"
fi
echo

# ----- 8. Seed ~/.zsh_worktrees ----------------------------------------------
echo "==> Seeding ~/.zsh_worktrees"
if [[ ! -f "$HOME/.zsh_worktrees" ]]; then
    cat > "$HOME/.zsh_worktrees" <<EOF
fl:$HOME/stimuler/flutter-app
bk:$HOME/stimuler/backend-api
EOF
    echo "    seeded with fl + bk"
else
    echo "    already exists, leaving alone"
fi
echo

# ----- 9. Seed Obsidian vault files ------------------------------------------
echo "==> Seeding Obsidian vault skeletons"
mkdir -p "$HOME/vaults/stimuler"
if [[ ! -f "$HOME/vaults/stimuler/Daily Log.md" ]]; then
    cat > "$HOME/vaults/stimuler/Daily Log.md" <<'EOF'
# Daily Log

Daily work captured by `/eod`. Newest entries first.
EOF
    echo "    created Daily Log.md"
else
    echo "    Daily Log.md already exists, leaving alone"
fi

if [[ ! -f "$HOME/vaults/stimuler/Architecture.md" ]]; then
    cat > "$HOME/vaults/stimuler/Architecture.md" <<'EOF'
# Stimuler Flutter App — Architecture

A map of feature deep-dives, architecture notes, and decisions. Built incrementally via `/kb-update`.

## Features
_Empty — populated by `/kb-update` as feature pages are created._

## Cross-cutting
_State management, code generation, testing patterns, etc._

## Decisions
_Dated, one-line entries linking to the deep-dive page that explains them._
EOF
    echo "    created Architecture.md"
else
    echo "    Architecture.md already exists, leaving alone"
fi
echo

# ----- 10. Done ---------------------------------------------------------------
cat <<EOF
==> Done.

Next steps:
  1. Restart your shell:    exec zsh
  2. Configure p10k:        p10k configure
  3. Try the cheatsheet:    cheat
  4. Try the worktree shortcuts:  fl, bk
EOF

if [[ -d "$BACKUP_DIR" ]]; then
    echo "  5. Backups stored at:     $BACKUP_DIR"
fi
