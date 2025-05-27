# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository Overview

This is a personal dotfiles repository for macOS that configures a Zsh environment with oh-my-zsh, custom functions, and development tools.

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

The repository follows a flat structure with three main files:
- `.zshrc` - Main Zsh configuration that sources aliases and functions, manages oh-my-zsh, and initializes development environments
- `.zsh_aliases` - Simple command shortcuts and aliases
- `.zsh_functions` - Complex shell functions for various tasks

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