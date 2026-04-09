# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository Overview

Personal dotfiles repository for macOS (forked from `akshatbaranwal/dotfiles`). Configures a Zsh environment with oh-my-zsh + Powerlevel10k, manages Claude Code configuration, and ships Rohit-specific helpers like a daily-log + Obsidian knowledge-base workflow. Files are symlinked from this repo into `~` via `install.sh`.

Upstream remote points at the original repo so future updates can be pulled with `git fetch upstream && git rebase upstream/main`.

## Structure

```
.zshrc                                  → ~/.zshrc
.zsh_aliases                            → ~/.zsh_aliases
.zsh_functions                          → ~/.zsh_functions
.zsh/completions/_lv                    → ~/.zsh/completions/_lv
.claude/settings.json                   → ~/.claude/settings.json
.claude/statusline-command.sh           → ~/.claude/statusline-command.sh
.claude/hooks/explore-model-override.sh → ~/.claude/hooks/explore-model-override.sh
.claude/commands/codex-plan-review.md   → ~/.claude/commands/codex-plan-review.md
.claude/commands/eod.md                 → ~/.claude/commands/eod.md
.claude/commands/kb-update.md           → ~/.claude/commands/kb-update.md
ec2_list.py                             (kept upstream — NOT symlinked, not used)
install.sh                              (idempotent installer)
```

State files NOT tracked here (per-machine):

```
~/.zsh_worktrees                          (seeded by install.sh, managed via mkwt/rmwt)
~/journal/                                (created by install.sh, local git, no remote)
~/vaults/stimuler/Daily Log.md            (seeded by install.sh)
~/vaults/stimuler/Architecture.md         (seeded by install.sh)
~/.p10k.zsh                               (run `p10k configure` after install)
```

## Claude Code Configuration

- `settings.json` — Curated permissions baseline (git/python/curl/grep/etc.), agent teams enabled, p10k statusline, hook bindings
- `hooks/explore-model-override.sh` — PreToolUse hook that overrides Explore subagent model from haiku → opus
- `commands/codex-plan-review.md` — `/codex-plan-review` slash command (5-phase review with Codex GPT-5.3 xhigh — requires `codex` CLI installed)
- `commands/eod.md` — `/eod` slash command, appends today's commits + PRs + narrative to `~/vaults/stimuler/Daily Log.md`
- `commands/kb-update.md` — `/kb-update` slash command, creates/updates Obsidian KB pages and the Architecture MOC
- `statusline-command.sh` — Status line: `user@host  cwd  (branch*)  [model]  (ctx: X%)`

## Key Commands

Run `cheat` in the shell for the full categorized cheatsheet. Highlights:

### Git Worktrees
- `gwa <branch>` — create + switch to a git worktree under `.worktrees/`
- `gwd` — remove the current worktree, return to main

### Directory Shortcut Manager
- `mkwt <name> <dir>` — register a directory shortcut with autocomplete (e.g. `mkwt fl ~/stimuler/flutter-app`)
- `rmwt <name>` — remove a shortcut
- `lswt` — list registered shortcuts
- Shortcuts live in `~/.zsh_worktrees`. Default seed: `fl` → flutter-app, `bk` → backend-api.

### Manual Journal (vim-based)
- `jl [+/-N]` — open today's journal in vim (or N days offset). Auto-git-commits on save.
- `jls [N]` — list last N journal entries
- `jlg [from] [to] 'term'` — grep journal entries within a date range
- Journal lives at `~/journal/` with a local git repo (no remote).

### Daily Log + Knowledge Base (Claude slash commands)
- `/eod` — appends today's commits/PRs/narrative to `~/vaults/stimuler/Daily Log.md` (one rolling file, headings per day)
- `/kb-update [topic]` — creates/updates feature deep-dive pages in the Obsidian vault and links them from `Architecture.md`

## Architecture Notes

The repository mirrors the home directory structure. `install.sh` is the single source of truth for symlink layout.

### Zsh
- `.zshrc` — main config: oh-my-zsh + Powerlevel10k, plugin list, sources `.zsh_functions` + `.zsh_aliases`. Tools-not-installed (pyenv, nvm, chruby, sdkman, cargo, ZVM, Postgres.app, gcloud SDK) are commented out — uncomment as you install them.
- `.zsh_aliases` — directory shortcuts, fvm wrappers, common command aliases
- `.zsh_functions` — ~85kb of functions: journal, git worktrees, directory shortcut manager, media downloads, file ops, the `cheat` command

### Path conventions
- Stimuler dirs: `~/stimuler/flutter-app`, `~/stimuler/backend-api`
- Obsidian vault: `~/vaults/stimuler/`
- Manual journal: `~/journal/`
- fvm: `~/fvm/bin/`

## Important Functions

### Media Download (clipboard URL)
- `ym` — download audio from YouTube URL on clipboard (yt-dlp)
- `yv` — download video

### File Operations
- `gc` — clone git repo from clipboard URL into organized directory structure
- `mkd` — create directory and cd into it
- `files` — analyze file types and media duration in current directory
- `trimFilenames` — remove common prefix/suffix from multiple filenames

### Development
- Flutter/Dart commands use `fvm` wrapper (`alias flutter='fvm flutter'`)
- `rbenv` for Ruby version management
- `bun` for JS package management

## Notes

- Journal entries are in `~/journal/` with auto-commit (no remote until you create one)
- Git worktrees are created under `.worktrees/` in the working repo
- The configuration uses Powerlevel10k — run `p10k configure` after the first `install.sh`
- Backups of pre-existing dotfiles are stored at `~/.dotfiles-backup-<timestamp>/`

## Pulling upstream updates

```bash
cd ~/dotfiles
git fetch upstream
git checkout main && git merge upstream/main
git checkout rohit-customizations && git rebase main
# resolve any conflicts manually
```
