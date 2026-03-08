# ari-setup — Design Rationale

## Purpose

Bridge from Loop1 (specification) to Loop2 (execution). After ari-decompose determines a request is atomic (or produces atomic sub-items from a compound request), ari-setup creates isolated git worktrees so each atomic task has its own working environment.

This skill transitions requests from `decomposed:atomic` to `setup` status, making them ready for ari-plan.

## Why git worktrees?

Each atomic task gets an isolated working copy of the repository:
- **Parallel execution**: Multiple tasks can be worked on simultaneously without branch-switching
- **Clean state**: Each worktree starts from a known base commit
- **Dependency isolation**: Tasks don't see each other's in-progress changes until explicit rebase

## Worktree conventions

- **Path**: `.worktrees/<task_id>/` at repo root
- **Branch**: `ari/<request_id>/<task_id>`
- **Base**: All worktrees branch from HEAD at scaffold time
- **Gitignore**: `.worktrees/` is git-ignored (verified before creation)
- **Env files**: `.env*` (except `.env.example`) auto-copied from main repo to each worktree

## Why Pattern B (workflow script)?

Setup involves git operations, filesystem scaffolding, state validation, and conditional routing (single vs batch). These are exactly the cases where script orchestration prevents drift:

- **Mode branching**: Single mode (1 atomic request) vs batch mode (N atomic sub-items from a compound) — script routes cleanly via `--mode` argument
- **Git safety**: Dirty-tree detection, gitignore verification, and idempotent worktree creation are safety-critical and must not be skipped
- **State transitions**: Status must change from `decomposed:atomic` to `setup` with proper artifact paths — script enforces the exact sequence

## Why batch scaffolding with deferred rebase?

When scaffolding all worktrees at once (batch mode), dependency branches haven't had work done yet. All worktrees branch from the same base. This is intentional:

- **Speed**: Creating all worktrees in one pass is faster than ariting for dependencies to complete
- **Simplicity**: One setup invocation handles the entire compound request
- **Correctness**: ari-plan begins by rebasing onto the dependency branch before starting work

The rebase protocol is documented in each dependent task's `setup.md`, making it impossible for ari-plan to miss.

## Why rebase, not merge?

Rebase produces a linear history within each task branch:
- Clean `git log` per task
- No merge commits cluttering the task's history
- Easier to review changes in isolation

## Rebase strategies by dependency shape

Not all dependency relationships are the same. Setup classifies each task's dependency shape and emits the correct rebase protocol:

### `none` — Wave 1, no dependencies
No rebase needed. ari-plan begins immediately.

### `linear` — Single dep or all deps at different waves
Rebase onto the highest-wave dependency branch. Because dependencies form a chain (wave 1 → wave 2 → ...), the highest-wave branch transitively includes all lower-wave changes.

```
Wave 1:  A ──→ Wave 2:  B ──→ Wave 3:  C
C rebases onto B (which already includes A's changes)
```

### `fan-in` — Multiple deps at the same wave
Sibling branches that diverged from the same base. Rebasing onto one misses the other(s). Solution: create a temporary integration branch that merges all dependency branches, then rebase onto that.

```
Wave 1:  A ──┐
             ├──→ Wave 2:  C
Wave 1:  B ──┘

1. Create:  integrate-C from base
2. Merge A into integrate-C
3. Merge B into integrate-C
4. Rebase C onto integrate-C
5. Delete integrate-C
```

The integration branch is ephemeral — created before rebase, deleted after. Conflicts between A and B are resolved during integration (step 3), separate from C's own work.

**Edge case**: If C depends on A (wave 1), B (wave 1), and D (wave 2 — which itself depends on A and B), then D transitively includes A and B. Use `linear` strategy (rebase onto D). The setup.md instructions tell ari-plan to check the DAG for this case.

## Artifacts stay in main repo

`.ari-artifacts/` lives in the main working tree, not in worktrees. Worktrees are for code changes only. ari-plan and ari-execute write artifacts back to `.ari-artifacts/` in the main repo.

## Recursive decomposition handling

For compound requests whose sub-items further decompose, ari-setup only scaffolds leaf-level atomic items. It traverses `requests.json` to find all descendants at `decomposed:atomic` status with matching parent lineage.

## Idempotency

Re-running ari-setup on an already-setup request skips existing worktrees and branches rather than failing. This allows interrupted setups to be resumed safely.

## Project setup auto-detection

After creating a worktree, the script detects project type and suggests appropriate setup commands:
- `package.json` → npm/yarn/pnpm install
- `requirements.txt` → pip install
- `pyproject.toml` → poetry/pip install
- `Cargo.toml` → cargo build
- `go.mod` → go mod download

## Reference implementations

Design informed by awesome-cc references:
- **EveryInc** worktree-manager.sh: `.worktrees/` at git root, auto-gitignore, auto-copy `.env` files
- **Crystal** worktreeManager.ts: `hasChangesToRebase()` and `checkForRebaseConflicts()` via `git merge-tree` dry-run
- **Superpowers** SKILL.md: Safety-first `git check-ignore -q` verification before creation

## Failure Memories

_(Empty — populated by Tier 2 retro curation after real usage)_

## Rationalization Guardrails

_(Empty — populated by Tier 2 retro curation after real usage)_
