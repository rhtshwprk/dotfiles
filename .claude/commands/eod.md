---
allowed-tools: Bash(git log:*), Bash(git -C:*), Bash(gh pr list:*), Bash(date:*), Read, Write, Edit
description: Append today's work (commits + PRs + narrative) to ~/vaults/stimuler/Daily Log.md
argument-hint: (no arguments)
---

# /eod — End of Day log

Append today's work to `~/vaults/stimuler/Daily Log.md` under a new `## YYYY-MM-DD` heading.

## Steps

1. **Compute today's date.** Run `date +%Y-%m-%d`. Use the result everywhere a date is needed below.

2. **Collect commits.** For each Stimuler repo, run:
   - `git -C /Users/rohit/stimuler/flutter-app log --since="midnight" --all --author=Rohit --pretty=format:"%h %s [%D]"`
   - `git -C /Users/rohit/stimuler/backend-api log --since="midnight" --all --author=Rohit --pretty=format:"%h %s [%D]"` (skip if the dir doesn't exist)

   Skip merge commits. If no commits today, the section will be omitted from the output.

3. **Collect PR activity.** Run:
   - `gh pr list --repo stimuler/flutter-app --author @me --search "updated:>=YYYY-MM-DD" --state all --json number,title,state,url`

   Treat any failure (no auth, repo not found) as "no PR activity" and continue.

4. **Synthesize a 2–4 sentence narrative** from the current Claude session. Cover what was tackled and *why* — the motivation, not just the diff. If there is no live session context (e.g., the user is invoking `/eod` after a fresh start), say so honestly: "Session context not available — narrative skipped."

5. **Read** `~/vaults/stimuler/Daily Log.md`.
   - If the file doesn't exist, create it with a `# Daily Log` title and the boilerplate `Daily work captured by /eod. Newest entries first.`
   - If today's `## YYYY-MM-DD` heading already exists, **update it in place**: merge new commits (de-duplicate by SHA), append to narrative if the new content adds something, and merge open questions.
   - Otherwise, **prepend** a new section directly under the title.

6. **Section template:**

   ```markdown
   ## YYYY-MM-DD

   ### Worked on
   <2-4 sentence narrative>

   ### Commits
   - `abc1234` <subject> _[branch]_  ← flutter-app
   - `def5678` <subject> _[branch]_  ← backend-api

   ### PRs
   - #1801 `[open]` <title> — <url>

   ### Open questions / next
   - <pulled from session, or "—" if none>

   ### KB updated
   - [[Roadmap Pagination]]
   ```

   Drop any section that has no content (e.g., omit `### PRs` entirely if there were none).

7. **Tell the user** what was added/updated and link the file path: `~/vaults/stimuler/Daily Log.md`.
