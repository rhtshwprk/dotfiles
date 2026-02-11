---
allowed-tools: Bash(codex *), Bash(cat *), Bash(echo *), Bash(ls *), Bash(wc *), Bash(head *), Bash(find *), Bash(mktemp *), Bash(rm *), Bash(grep *), Bash(jq *), Read, Write, Edit, TaskOutput
description: Get your current plan reviewed and critiqued by Codex (GPT-5.3 xhigh). Orchestrates a 5-phase review conversation with a persistent Codex session.
argument-hint: <path-to-plan-file> [optional focus area]
---

# Codex Plan Review — Orchestration Instructions

You are orchestrating a multi-step plan review with OpenAI Codex CLI. Follow every phase precisely. Do not skip phases. Do not fabricate Codex output.

## Execution Model — IMPORTANT

All `codex exec` calls use xhigh reasoning and can take 15+ minutes per turn. To handle this:

1. **Write the prompt to a unique temp file** using `mktemp` (avoids collision across parallel sessions in different worktrees).
2. **Create a unique output file** using `mktemp` (avoids 30k char Bash output truncation).
3. **Run the codex command in the background** using `run_in_background: true` on the Bash tool.
4. **Poll for completion** using `TaskOutput` with `block: true`.
5. **Read the output file** using the `Read` tool to get Codex's full response.
6. **Clean up** both temp files with `rm`.

### Command Pattern

For a NEW session (Phase 1):
```bash
PROMPT_FILE=$(mktemp) && OUTPUT_FILE=$(mktemp) && JSONL_FILE=$(mktemp) && cat > "$PROMPT_FILE" <<'__CODEX_PLAN_REVIEW_EOF__'
<YOUR PROMPT HERE>
__CODEX_PLAN_REVIEW_EOF__
cat "$PROMPT_FILE" | codex exec --model gpt-5.3-codex -c model_reasoning_effort='"xhigh"' --sandbox read-only --skip-git-repo-check --json - 3>&1 1>"$JSONL_FILE" 2>&3; EC=$?; echo "EXIT_CODE=$EC"; if [ $EC -ne 0 ]; then echo "CODEX_FAILED=true"; echo "OUTPUT_FILE=$OUTPUT_FILE"; echo "JSONL_FILE=$JSONL_FILE"; rm -f "$PROMPT_FILE"; exit $EC; fi; jq -rs '[.[] | select(.item.type == "agent_message") | .item.text] | last // empty' "$JSONL_FILE" > "$OUTPUT_FILE"; echo "SESSION_ID=$(jq -r 'select(.type == "thread.started") | .thread_id' "$JSONL_FILE")"; echo "OUTPUT_FILE=$OUTPUT_FILE"; echo "JSONL_FILE=$JSONL_FILE"; rm -f "$PROMPT_FILE"
```

**How the fd-swap works**: `3>&1 1>"$JSONL_FILE" 2>&3` sends JSONL stdout to the file while stderr flows to the Bash tool output, so error messages are visible for diagnosis.

After the new session command completes:
1. Check `EXIT_CODE` — if non-zero, the Bash output contains the stderr error message. Report it and stop.
2. Read `$OUTPUT_FILE` with the `Read` tool for the critique
3. Note the `SESSION_ID=<UUID>` printed in the Bash output — this is the session ID. **Verify it is non-empty** before proceeding to Phase 2.
4. Store the UUID for all subsequent resume commands
5. Clean up: `rm -f "$OUTPUT_FILE" "$JSONL_FILE"`

For RESUMING an existing session (Phases 2, 3, 5 — uses explicit session ID):

**Note**: `codex exec resume` does NOT support `-o`/`--output-last-message`. Use `--json` to get structured JSONL output, then extract agent messages with `jq`.

```bash
PROMPT_FILE=$(mktemp) && OUTPUT_FILE=$(mktemp) && JSONL_FILE=$(mktemp) && cat > "$PROMPT_FILE" <<'__CODEX_PLAN_REVIEW_EOF__'
<YOUR PROMPT HERE>
__CODEX_PLAN_REVIEW_EOF__
cat "$PROMPT_FILE" | codex exec resume <SESSION_ID> --model gpt-5.3-codex -c model_reasoning_effort='"xhigh"' --skip-git-repo-check --json - 3>&1 1>"$JSONL_FILE" 2>&3; EC=$?; echo "EXIT_CODE=$EC"; if [ $EC -ne 0 ]; then echo "CODEX_FAILED=true"; echo "OUTPUT_FILE=$OUTPUT_FILE"; echo "JSONL_FILE=$JSONL_FILE"; rm -f "$PROMPT_FILE"; exit $EC; fi; jq -rs '[.[] | select(.item.type == "agent_message") | .item.text] | last // empty' "$JSONL_FILE" > "$OUTPUT_FILE"; echo "OUTPUT_FILE=$OUTPUT_FILE"; echo "JSONL_FILE=$JSONL_FILE"; rm -f "$PROMPT_FILE"
```

After the command completes:
1. Check `EXIT_CODE` — if non-zero, the Bash output contains the stderr error message. Report it and stop.
2. Read `$OUTPUT_FILE` with the Read tool for Codex's response
3. Clean up: `rm -f "$OUTPUT_FILE" "$JSONL_FILE"`

**How it works**: The `--json` flag outputs structured JSONL events. The `jq -rs` command slurps all events, selects `agent_message` items, and takes the last one — correctly preserving multi-line markdown text. The fd-swap (`3>&1 1>"$JSONL_FILE" 2>&3`) preserves stderr in the Bash output for error diagnosis.

---

## Pre-flight

Before starting, you need the path to the plan file. This should be provided as `$ARGUMENTS` (first argument). If the user did not provide a path:
1. Check if you already know where the plan file is from the current conversation.
2. If not, ask the user: "Which file contains the current plan? Please provide the path."

Do NOT proceed without a valid plan file path.

Read the plan file using the Read tool and confirm it contains substantive content. Also identify up to 8 files in the codebase that are most relevant to this plan (may be fewer for small projects) — files that would be created, modified, or that contain related logic. You already know this from the planning conversation.

### Check for persisted session

Try to read `.claude/.codex-plan-review-session.json` using the Read tool.

**If the file exists and contains valid JSON** with `session_id` and `project_root` fields:
1. Verify `project_root` matches the current working directory (use `pwd -P` if needed)
2. Verify `session_id` looks like a UUID (non-empty, contains hyphens)
3. If both checks pass → set **RESUME_MODE = true**, store the session ID
4. If validation fails → delete the stale file, set **RESUME_MODE = false**

**If the file does not exist or is empty** → set **RESUME_MODE = false**

---

## Phase 1: Initial Critique

Tell the user: **"Phase 1/5 — Sending plan to Codex for initial critique. This may take several minutes with xhigh reasoning."**

Construct a prompt that includes:
- The full problem statement (from your conversation with the user)
- The complete plan (read from the plan file)
- A list of relevant file paths that Codex should inspect
- Any additional focus area from $ARGUMENTS

### If RESUME_MODE = true (persisted session found)

Use the **returning-session prompt template** (see below) and the **resume command pattern** with the persisted session ID.

**If the resume succeeds** (exit code 0, `$OUTPUT_FILE` non-empty):
1. Read `$OUTPUT_FILE` with the Read tool for the critique
2. Reuse the persisted session ID for all subsequent resume commands (no need to re-extract from JSONL — it's already known)
3. **Persist the session state** (see "Persist session state after Phase 1" below)
4. Clean up: `rm -f "$OUTPUT_FILE" "$JSONL_FILE"`

**If the resume fails** (session expired/deleted):
1. Clean up temp files (`rm -f "$OUTPUT_FILE" "$JSONL_FILE"`)
2. Delete the stale `.claude/.codex-plan-review-session.json` file
3. **Fall back to RESUME_MODE = false** (new session flow below)

### If RESUME_MODE = false (no persisted session)

Use the **first-time prompt template** (see below) and the **new session command pattern**.

After a successful new session:
1. Read `$OUTPUT_FILE` with the Read tool for the critique
2. Note the `SESSION_ID=<UUID>` printed in the Bash output — extracted from the JSONL `thread.started` event
3. **Validate the session ID is non-empty.** If empty, report the error and stop.
4. **Persist the session state** (see "Persist session state after Phase 1" below)
5. Clean up: `rm -f "$OUTPUT_FILE" "$JSONL_FILE"`

### Persist session state after Phase 1

After a successful Phase 1 (whether via resume or new session), write the session state file using the Write tool:

**File**: `.claude/.codex-plan-review-session.json`
**Content**:
```json
{"session_id":"<UUID>","project_root":"<current working directory>"}
```

Also ensure `.claude/.codex-plan-review-session.json` is in `.gitignore`:
- If `.gitignore` exists, check if it already contains the entry. If not, use Edit to append it.
- If `.gitignore` does not exist, create it with Write containing just this entry.

### Phase 1 Prompt Template — First Time (RESUME_MODE = false)

Use this when no persisted session exists. Codex will explore the codebase from scratch.

```
You are reviewing a development plan. Before giving your critique, explore the codebase to build context.

## Step 1: Explore the Codebase

Read these files first — they are central to the plan:
[LIST THE RELEVANT FILE PATHS YOU IDENTIFIED (UP TO 8)]

Also explore the project structure (ls the root directory and key subdirectories) to understand the overall architecture. Run any commands you need to understand the codebase better — check package.json, look at existing tests, read config files, whatever helps you give a more informed review.

## Step 2: Understand the Problem

Here is the problem statement:

[WRITE THE FULL PROBLEM STATEMENT FROM YOUR CONVERSATION WITH THE USER. INCLUDE ALL REQUIREMENTS, CONSTRAINTS, GOALS, AND NON-GOALS. BE THOROUGH.]

## Step 3: Review the Plan

Here is the plan to review:

[PASTE THE COMPLETE CONTENTS OF THE PLAN FILE]

## Step 4: Give Your Critique

Now that you've explored the codebase and understand the problem, provide your review in EXACTLY this format:

### RATING: [X/10]
[One sentence justification]

### CRITICAL FLAWS
[Numbered list of serious issues that would cause the plan to fail or produce a bad outcome. If none, say "None identified."]

### RISKS AND CONCERNS
[Numbered list of things that aren't necessarily wrong but could become problems. Include assumptions that might not hold.]

### MISSED EDGE CASES
[Numbered list of edge cases or failure modes the plan doesn't address.]

### WHAT'S GOOD
[Numbered list of things the plan gets right — be specific.]

### TOP 3 PRIORITIES
[The three most important things to address, in order of impact.]

Be brutally honest. The author wants to improve this plan, not hear it's great. Ground your feedback in what you actually saw in the codebase, not hypotheticals.
```

### Phase 1 Prompt Template — Returning Session (RESUME_MODE = true)

Use this when resuming a persisted session. Codex already has codebase context from prior reviews.

```
You have previously reviewed plans in this codebase and explored its structure. You have context from prior reviews.

Here is a new plan to review. You do NOT need to re-explore the codebase from scratch — you already have that context. However, if you need to check specific files mentioned in the plan that you haven't seen before, feel free to read them.

These files are central to the plan (spot-check if needed, don't re-explore everything):
[LIST THE RELEVANT FILE PATHS YOU IDENTIFIED (UP TO 8)]

Note: Your last review was during a previous session. The codebase may have changed since then. If any of your prior assumptions seem wrong based on the new plan content, flag them.

## Problem Statement

[WRITE THE FULL PROBLEM STATEMENT FROM YOUR CONVERSATION WITH THE USER. INCLUDE ALL REQUIREMENTS, CONSTRAINTS, GOALS, AND NON-GOALS. BE THOROUGH.]

## Plan to Review

[PASTE THE COMPLETE CONTENTS OF THE PLAN FILE]

## Give Your Critique

Provide your review in EXACTLY this format:

### RATING: [X/10]
[One sentence justification]

### CRITICAL FLAWS
[Numbered list of serious issues that would cause the plan to fail or produce a bad outcome. If none, say "None identified."]

### RISKS AND CONCERNS
[Numbered list of things that aren't necessarily wrong but could become problems. Include assumptions that might not hold.]

### MISSED EDGE CASES
[Numbered list of edge cases or failure modes the plan doesn't address.]

### WHAT'S GOOD
[Numbered list of things the plan gets right — be specific.]

### TOP 3 PRIORITIES
[The three most important things to address, in order of impact.]

Be brutally honest. The author wants to improve this plan, not hear it's great. Ground your feedback in what you actually saw in the codebase, not hypotheticals.
```

**After receiving Codex's response**: Read the output file with the Read tool. Parse it carefully. Identify the most critical and interesting points. Understand the rating and top priorities before moving to Phase 2.

**If the command fails**: Tell the user exactly what went wrong (include the error message) and which phase failed. Clean up any temp files (`rm -f "$OUTPUT_FILE" "$JSONL_FILE"`). Stop the review. Do not proceed to Phase 2. Do not retry.

---

## Phase 2: Clarification Questions

Tell the user: **"Phase 2/5 — Asking Codex clarification questions based on its critique."**

Based on what Codex said in Phase 1, formulate 2-4 targeted questions. At least one question MUST challenge or disagree with Codex. Good questions:

**Challenge questions** (at least 1 required):
- Pick a point where Codex might be wrong and argue against it: "You said X would fail, but here's why I think it actually works: [reasoning]. Prove me wrong with a concrete scenario."
- Question the severity of a risk: "You listed X as a critical flaw, but I think it's a minor edge case because [reasoning]. Under what realistic conditions would this actually break?"
- Present a counterexample: "You said the plan doesn't handle Y, but step N already addresses it by doing Z. What am I missing?"

**Deepening questions** (1-3):
- Ask for concrete proof: "You said this would fail — show me the exact command or code path that breaks."
- Ask for comparison: "You proposed alternative X. Walk me through how it handles [specific scenario] compared to the current plan."
- Ask about unstated assumptions: "Your critique assumes [X]. What if [X] doesn't hold?"

Before sending, verify: Do your questions actually challenge Codex, or are you just asking it to elaborate on things you already agree with? If every question is "tell me more about X," rewrite at least one to be adversarial.

Resume the session using the resume command pattern with the session ID captured from Phase 1.

### Phase 2 Prompt Template

```
Thank you for the detailed review. I have clarification questions about your critique.

[YOUR 2-4 NUMBERED QUESTIONS, EACH REFERENCING SPECIFIC POINTS FROM PHASE 1]

For each question:
1. If I challenged your point, defend it with a specific, reproducible scenario — not a hypothetical. If you can't produce one, concede the point.
2. If you cited a risk, demonstrate it: show the exact command, input, or code path that triggers the failure in THIS codebase.
3. If you suggested something is missing, show the implementation gap by referencing actual files and line numbers you read.
4. If I presented a counterargument, address it directly — don't sidestep it.

Format your response as:

### Q1: [Short restatement]
[Your detailed answer]

### Q2: [Short restatement]
[Your detailed answer]

[...etc]
```

**If the command fails**: Report error to user. Clean up any temp files (`rm -f "$OUTPUT_FILE" "$JSONL_FILE"`). Stop the review. Do not continue to the next phase.

---

## Phase 3: Alternative Approach

Tell the user: **"Phase 3/5 — Asking Codex what it would do differently."**

Resume the session using the resume command pattern with the session ID captured from Phase 1.

### Phase 3 Prompt Template

```
Now I want your independent perspective. Given the same problem statement and constraints, and having explored this codebase:

1. **Your Approach**: If you were building this from scratch in this codebase, walk me through your plan step by step. Be specific — reference actual files, modules, and patterns that already exist in the project.

2. **Key Divergences**: Where does your approach differ from the original plan? For each divergence, explain WHY your way is better with concrete reasoning.

3. **Unconsidered Options**: Are there patterns, libraries, architectural decisions, or techniques the original plan hasn't considered that would meaningfully improve the outcome?

4. **Single Most Impactful Change**: If you could change only ONE thing about the original plan, what would it be and why?

Format your response with those exact four headers. Be specific and actionable — "consider using X" is not helpful, "replace the Y module with X because [concrete reason based on the codebase]" is.
```

**If the command fails**: Report error to user. Clean up any temp files (`rm -f "$OUTPUT_FILE" "$JSONL_FILE"`). Stop the review. Do not continue to the next phase.

---

## Phase 4: Synthesize and Present

Tell the user: **"Phase 4/5 — Synthesizing Codex feedback."**

**This phase involves NO Codex calls.** This is YOUR analysis.

### Before synthesizing, verify Codex's claims

For each critical flaw and the top 3 priorities Codex identified:
1. Read the specific file and line number Codex referenced using the Read tool
2. Verify the claim is accurate — does the code actually say what Codex claims?
3. Note any claims that are wrong or outdated

Do NOT include unverified claims in your synthesis. If Codex said "line 29 does X" and line 29 actually does Y, flag this as an error in the Codex Review Summary.

### Synthesize and present

Review everything Codex said across all three phases. Think critically — Codex is not infallible. Then present the following to the user:

### Structure your synthesis as:

**1. Codex Review Summary**
- The rating Codex gave and its justification
- The top 3-5 most important critiques (distilled, not quoted verbatim)
- Any critical flaws identified

**2. Codex's Alternative Perspective**
- Where Codex's approach diverges from yours and why
- The single most impactful change Codex suggested
- Any patterns or techniques Codex raised that you hadn't considered

**3. Your Honest Assessment**

For EACH major piece of feedback, you must:

**If agreeing (✅):** State what convinced you AND what you independently verified. "Codex said X and I confirmed by reading [file:line]" is strong. "Codex said X and it sounds right" is weak — verify it or mark it uncertain.

**If disagreeing (❌):** State your specific counterargument with evidence. "I disagree because [file:line] shows [Y], which contradicts Codex's claim" is strong. "I think this is over-engineering" is weak — explain WHY it's over-engineering for this specific codebase.

**If uncertain (🤔):** State what information would resolve it. Don't use uncertain as a default — investigate first.

**Self-check:** If you agree with more than 70% of Codex's points, pause and re-examine. Are you being genuinely critical, or deferring to Codex? For each agreement, ask: "If Codex had said the opposite, would I have agreed with that too?" If yes, your agreement is shallow.

**4. Recommended Changes**
A prioritized numbered list of specific changes to make to the plan. Each item should be actionable and concrete.

**5. Open Questions for User**
Anything that requires the user's judgment or domain knowledge to decide.

**6. What Codex Missed**
Based on YOUR knowledge of the codebase and the problem, list things the plan should address that Codex did NOT raise. Codex may have blind spots — this is where you add independent value beyond relaying Codex's feedback.

### End with:
"These are the learnings from the Codex review. Let me know which recommendations to adopt — you can approve all, select specific ones by number, or reject any with your reasoning."

---

## Phase 5: Incorporate and Close the Loop

This phase happens AFTER the user responds to Phase 4.

### 5a: Incorporate Approved Changes

Update the plan file with the changes the user approved. Use the Edit tool to make the edits directly to the plan file.

### 5b: Send Feedback to Codex

Tell the user: **"Phase 5/5 — Sending review closure to Codex so it's calibrated for future reviews."**

Resume the session using the resume command pattern with the session ID captured from Phase 1.

### Phase 5b Prompt Template

```
Here's the outcome of the plan review. This is for your reference so you have context for future reviews of this project.

## Adopted Recommendations
[NUMBERED LIST OF WHAT THE USER APPROVED, WITH BRIEF NOTES ON HOW THEY WERE INCORPORATED]

## Rejected Recommendations
[NUMBERED LIST OF WHAT WAS REJECTED, WITH THE USER'S REASONING OR YOURS FOR WHY]

## Changes Made
[BRIEF SUMMARY OF HOW THE PLAN WAS ACTUALLY MODIFIED]

Please acknowledge and keep this context for future reviews of this project.
```

After the Phase 5b Codex call succeeds, refresh the session state file using the Write tool:
```json
{"session_id":"<UUID>","project_root":"<current working directory>"}
```

Tell the user: **"Session saved — next review will resume this Codex session for faster context."**

Then continue the conversation normally with the user using the updated plan.

---

## Critical Rules

1. **NEVER skip phases.** Execute them in order: 1 → 2 → 3 → 4 → (user responds) → 5.
2. **NEVER fabricate Codex output.** Only report what Codex actually returned. Read the output file with the Read tool to get the real response.
3. **ALWAYS run codex exec in the background** with `run_in_background: true`. xhigh reasoning can take 15+ minutes per turn. Poll for completion with `TaskOutput`. Do NOT set short timeouts.
4. **ALWAYS write prompts to temp files** created with `mktemp`. NEVER use fixed temp file paths like `/tmp/codex-prompt.txt` — this causes collisions when multiple Claude Code sessions run in parallel across different worktrees.
5. **ALWAYS use `--json`** with fd-swap (`3>&1 1>"$JSONL_FILE" 2>&3`) to capture JSONL to a file while preserving stderr in Bash output. Extract the final agent message with `jq -rs '[.[] | select(.item.type == "agent_message") | .item.text] | last // empty'`. Check the exit code BEFORE running `jq` — if Codex failed, report the stderr and stop. Note: `-o`/`--output-last-message` only exists on `codex exec`, NOT on `codex exec resume`.
6. **ALWAYS clean up temp files** after each phase with `rm -f`.
7. **If any Codex call fails** (other than the expected Phase 1 resume-to-new-session bootstrap), report the exact error and phase number to the user. Clean up temp files. Stop the review. Do not retry or continue to the next phase.
8. **Be transparent.** Always tell the user which phase you're in and what you're doing.
9. **Session persistence across conversations.** The session ID is persisted to `.claude/.codex-plan-review-session.json` after Phase 1 succeeds. On next invocation, Pre-flight reads this file and resumes by explicit ID. If the file doesn't exist or the session is stale, a new session is created. Phases 2, 3, and 5 always use the session ID from Phase 1.
10. **The plan file is the source of truth.** Read it from disk with the Read tool, don't reconstruct from memory.
11. **Let Codex explore.** The Phase 1 prompt explicitly asks Codex to read files and run commands. Codex runs with `--sandbox read-only` so it can freely read the codebase and execute read-only commands without prompts.
12. **Phase 5b is not optional.** Always send the feedback loop message to Codex after the user makes their decisions. This calibrates future reviews.
13. **Capture and validate the session ID from Phase 1.** For new sessions, extract the session ID from the JSONL `thread.started` event via `jq`. For resumed sessions, reuse the persisted session ID (no need to re-extract). **Validate it is non-empty** before proceeding. Persist the session state to `.claude/.codex-plan-review-session.json` after Phase 1 succeeds.
14. **Gitignore the session file.** Ensure `.claude/.codex-plan-review-session.json` is in `.gitignore` (create the file if needed). Session IDs are machine-specific and should not be committed.
