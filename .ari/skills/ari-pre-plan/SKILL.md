---
name: ari-pre-plan
description: Prepare a task's worktree for planning by integrating dependency branches. Handles linear rebasing, fan-in integration branches (shared and persistent), and worktree verification. Use when the user explicitly invokes /ari-pre-plan or passes a task ID as arguments.
disable-model-invocation: false
argument-hint: --task-id REQ-...
---

# ari-pre-plan

Prepare a task's worktree for planning by integrating dependency branches into the working tree. This is the mandatory first step before `/ari-plan`.

**State transition:** `setup` → `rebased`

---

## 1. Input handling

Extract the task ID from `$ARGUMENTS`. Accept `--task-id REQ-...` or a bare `REQ-...` pattern.

Read `.ari-artifacts/state/requests.json`.

If `.ari-artifacts/` doesn't exist, fail: "No pipeline state found. Run `/ari-new` to capture a request first."

Find the matching task entry. If not found, fail: "Task not found in pipeline state."

## 2. State validation

Check the task's `status` field:
- `setup` → proceed
- `rebased` → fail: "Task already pre-planned. Run `/ari-plan <task_id>` to continue."
- `plan-design:done`, `plan-code:done`, `plan-docs:done` → fail: "Task already planned."
- `executed`, `reviewed:*`, `completed` → fail: "Task is past the planning phase."
- Any other → fail: "Unexpected status `<status>` for pre-planning."

## 3. Read setup.md

Determine the `request_id`:
- If `parent_id` is null or absent → `request_id` = task ID
- Otherwise → walk up the `parent_id` chain in `requests.json` to find the root request whose `source_type` is `"file"` (not `"decomposition"`). That root ID is the `request_id`.

Read `.ari-artifacts/artifacts/<request_id>/tasks/<task_id>/setup.md`.

Parse frontmatter fields:
- `rebase_strategy`: `none` | `linear` | `fan-in`
- `depends_on`: array of dependency task IDs
- `dependency_branches`: array of dependency branch names
- `worktree_path`: path to the task's worktree
- `base_commit`: the commit the worktree was created from
- `branch`: the task's branch name

## 4. Verify worktree

Verify the worktree exists:
```bash
test -d <worktree_path>
```

Verify it's on the correct branch:
```bash
git -C <worktree_path> branch --show-current
```

If the branch doesn't match the `branch` field from frontmatter → STOP with error.

Verify the worktree is clean (no uncommitted changes):
```bash
git -C <worktree_path> status --porcelain
```

If dirty → STOP: "Worktree has uncommitted changes. Investigate before proceeding."

## 5. Verify dependency completion

Skip this step if `rebase_strategy` is `none` and `depends_on` is empty.

For each task ID in `depends_on`:
- Look up its `status` in `requests.json`
- It must be at `completed` (or at minimum `reviewed:pass` or later)
- If ANY dependency is not ready → STOP: "Dependency `<dep-id>` is at status `<status>`, expected `completed`."

## 6. Execute rebase strategy

### Strategy: none

No dependencies, no rebase needed. Skip to step 7.

### Strategy: linear

Single dependency branch. Rebase directly in the task's worktree:

```bash
cd <worktree_path>
git rebase <dependency_branches[0]>
```

If rebase conflicts arise, resolve them manually, then:
```bash
git rebase --continue
```

Verify the rebase succeeded:
```bash
git -C <worktree_path> log --oneline -5
```

The log should show the dependency branch's commits in the history.

### Strategy: fan-in

Multiple dependency branches need integration via a shared integration branch.

**a. Compute the canonical integration branch name:**

The name is deterministic from the dependency set — tasks sharing the same dependencies reuse the same integration branch.

```bash
# Sort dependency branches alphabetically, compute SHA256
SORTED_DEPS=$(echo '<dependency_branches>' | tr ',' '\n' | sort)
HASH8=$(echo "$SORTED_DEPS" | shasum -a 256 | cut -c1-8)
INTEGRATION_BRANCH="ari/<request_id>/integrate-${HASH8}"
```

Concretely — sort the `dependency_branches` array alphabetically, join with newlines, SHA256 hash, take the first 8 hex characters. Prefix with `ari/<request_id>/integrate-`.

**b. Check if the integration branch already exists:**

```bash
git branch --list "$INTEGRATION_BRANCH"
```

**c. If it does NOT exist — create it using a temporary worktree:**

This avoids touching the main repo's HEAD, preventing conflicts with other git operations.

```bash
# Create temporary worktree with new integration branch starting at base_commit
git worktree add .worktrees/.tmp-integrate-${HASH8} <base_commit> -b "$INTEGRATION_BRANCH"

# Merge each dependency branch (in sorted order for determinism)
cd .worktrees/.tmp-integrate-${HASH8}
git merge <dep_branch_1> --no-edit
git merge <dep_branch_2> --no-edit
# ... repeat for ALL dependency branches in sorted order

# Return to repo root
cd <repo_root>

# Remove the temporary worktree — the integration BRANCH persists
git worktree remove .worktrees/.tmp-integrate-${HASH8}
```

If any merge produces conflicts, resolve them before continuing to the next merge.

**d. If it already exists — verify it is current:**

Confirm every dependency branch is an ancestor of the integration branch:

```bash
for DEP_BRANCH in <each dependency_branch>; do
  git merge-base --is-ancestor "$DEP_BRANCH" "$INTEGRATION_BRANCH" || echo "STALE: $DEP_BRANCH"
done
```

If any dependency is NOT an ancestor, the integration branch is stale (a dependency went through re-entry and its tip moved). Delete and recreate:

```bash
git branch -D "$INTEGRATION_BRANCH"
# Then redo step (c)
```

**e. Rebase the task's branch onto the integration branch:**

```bash
cd <worktree_path>
git rebase "$INTEGRATION_BRANCH"
```

If rebase conflicts arise, resolve them.

## 7. Update pipeline state

Update `.ari-artifacts/state/requests.json`:
- Set the task's `status` to `"rebased"`
- Set `updated_at` to the current ISO 8601 timestamp
- For fan-in tasks, add `"integration_branch": "<INTEGRATION_BRANCH>"` to the task entry

Write the file back with proper JSON formatting.

## 8. Report

Output a summary:

```
## ari-pre-plan complete

- **Task:** <task_id>
- **Strategy:** none | linear | fan-in
- **Integration branch:** <branch name> (created | reused) — fan-in only
- **Rebase result:** clean | conflicts resolved
- **Status:** setup → rebased
```

---

## Edge cases

**Empty worktree (fresh from setup):** Normal for first pre-plan. The task branch has no commits beyond `base_commit`. For linear, the rebase is a fast-forward. For fan-in, the rebase applies the integration commits.

**Re-entry does NOT use ari-pre-plan:** When a task re-enters from `reviewed:major`, the worktree is already rebased from the first pass. `/ari-plan` handles re-entry directly — no need to re-run `/ari-pre-plan`. The rebase only happens once per task.

**Integration branch persistence:** Integration branches are NOT deleted after use. They persist until final project cleanup (when all tasks are `completed` and worktrees are removed). This prevents duplicate merge work for tasks sharing the same dependency set.

**Staleness after dependency re-entry:** If a dependency task goes through a re-entry cycle (re-plan → re-execute → pass), its branch tip changes. This should not happen in practice because all tasks within a wave complete fully before the next wave starts. The verification in step 6d catches this edge case as a safety net.
