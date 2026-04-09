---
allowed-tools: Read, Write, Edit, Glob, Grep
description: Create or update a feature/architecture page in the Obsidian KB at ~/vaults/stimuler/
argument-hint: [topic]  (e.g. "roadmap pagination" — optional, auto-detects from session if omitted)
---

# /kb-update — Knowledge base update

Create or update a feature/architecture page in `~/vaults/stimuler/` and link it from `Architecture.md`.

## Steps

1. **Resolve the target page name from `$ARGUMENTS`.**
   - "roadmap pagination" → `Roadmap Pagination.md`
   - "bloc migration" → `BLoC Migration.md`
   - If `$ARGUMENTS` is empty, auto-detect from the current session: pick the most prominent feature/topic discussed. If you cannot infer one, ask the user.

2. **Read the existing page** at `~/vaults/stimuler/<Page>.md` (if it exists) **plus** `~/vaults/stimuler/Architecture.md`. The goal is to avoid duplicating content already captured.

3. **Synthesize new content from the current session.** Include:
   - Code paths with `file:line` references (use absolute or repo-relative paths so they remain navigable)
   - Architectural decisions made and the reasoning behind them
   - Gotchas, dead ends, things tried that didn't work
   - Links to related KB pages via `[[wiki-links]]`

   Aim for durable knowledge — not a play-by-play of today's session. Future-Rohit should be able to read this in 6 months and understand the system.

4. **Show a unified diff to the user before writing.** Wait for explicit approval. If they reject, ask what to change and re-propose.

5. **Write the page** to `~/vaults/stimuler/<Page>.md`.

6. **If the page is new**, add a `[[<Page>]]` link to `Architecture.md` under the relevant section:
   - Feature deep-dives → `## Features`
   - Cross-cutting concerns → `## Cross-cutting`
   - Create the section if it doesn't exist.

7. **If the update captures a decision**, append a one-line dated bullet to `Architecture.md`'s `## Decisions` section, linking back to the deep-dive:
   ```markdown
   - 2026-04-09 — Bidirectional pagination uses CustomScrollView center key. See [[Roadmap Pagination]].
   ```

8. **Tell the user what changed**: which page was created/updated, which sections of `Architecture.md` were touched, and the file paths.
