# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository Overview

This is a personal dotfiles repository for macOS. It configures a Zsh environment with oh-my-zsh and custom functions, and manages Claude Code configuration. Files are symlinked from this repo into `~`.

## Structure

```
.zshrc                              → ~/.zshrc
.zsh_aliases                        → ~/.zsh_aliases
.zsh_functions                      → ~/.zsh_functions
.zsh/completions/_lv                → ~/.zsh/completions/_lv
.claude/settings.json               → ~/.claude/settings.json
.claude/settings.local.json         → ~/.claude/settings.local.json
.claude/statusline-command.sh       → ~/.claude/statusline-command.sh
.claude/hooks/explore-model-override.sh → ~/.claude/hooks/explore-model-override.sh
.claude/commands/codex-plan-review.md   → ~/.claude/commands/codex-plan-review.md
ec2_list.py                         (standalone script)
```

## Claude Code Configuration

- `settings.json` — Main config: permissions, hook bindings, env vars (agent teams enabled), status line config
- `settings.local.json` — Machine-specific permission overrides
- `hooks/explore-model-override.sh` — PreToolUse hook that overrides the Explore subagent model from haiku to opus
- `commands/codex-plan-review.md` — Custom `/codex-plan-review` slash command that orchestrates a 5-phase plan review with OpenAI Codex (GPT-5.3 xhigh)
- `statusline-command.sh` — Custom status line showing user@host, cwd, git branch, model name, and context usage

## Key Commands

### Git Worktree Management
- `gwa <branch>` - Creates and switches to a git worktree for the specified branch
- `gwd` - Removes the current worktree and returns to the main branch

### Journal System
- `jl [+/-days]` - Opens journal entry in vim (defaults to today, auto-commits to git)
- `jls [num]` - Lists recent journal entries (default: 30)
- `jlg [date_range] 'term'` - Searches journal entries

### AWS EC2 Management
- `ec2ls` - Lists all EC2 instances across regions with metadata
- `ec2start <name> <region>` - Starts an EC2 instance
- `ec2stop <name> <region>` - Stops an EC2 instance
- `ec2reboot <name> <region>` - Reboots an EC2 instance

## Architecture

The repository mirrors the home directory structure. All files are manually symlinked to `~`.

### Zsh
- `.zshrc` - Main Zsh configuration that sources aliases and functions, manages oh-my-zsh, and initializes development environments
- `.zsh_aliases` - Simple command shortcuts and aliases
- `.zsh_functions` - Complex shell functions for various tasks

### Claude Code
- `.claude/` - Claude Code settings, hooks, custom commands, and status line script (see Claude Code Configuration above)

## Important Functions

### Media Download
- `ym` - Downloads audio from YouTube URL in clipboard using yt-dlp
- `yv` - Downloads video from YouTube URL in clipboard

### File Operations
- `gc` - Clones git repository from clipboard URL into organized directory structure
- `mkd` - Creates directory and changes into it
- `files` - Analyzes file types and media duration in current directory
- `trimFilenames` - Removes common prefix/suffix from multiple filenames

### Development
- Flutter/Dart commands use `fvm` wrapper for version management
- Multiple language version managers: pyenv (Python), nvm (Node.js), rbenv (Ruby)
- Docker, Kubernetes, and Google Cloud CLI tools are configured

## Navigation Shortcuts

Key project directories are aliased:
- `sl` → ~/stimuler
- `fl` → ~/stimuler/flutt
- `bk` → ~/stimuler/backend

## Notes

- Journal entries are stored in `~/journal/` with git auto-commit functionality
- Git worktrees are created under `.worktrees/` in the repository root
- The configuration uses Powerlevel10k theme with custom prompt settings