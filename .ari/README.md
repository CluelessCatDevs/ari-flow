# ari Package Architecture

## Package vs Runtime Split

- **`.ari/`** — The portable skill package. Contains skill definitions, templates, and documentation. Distributed to target projects. Checked into version control.
- **`.ari-artifacts/`** — Runtime data. Contains request artifacts, knowledge base, and state. Project-specific, gitignored, created lazily on first skill invocation.

## Skill File Convention (Three-File Pattern)

Each skill lives in `.ari/skills/<skill-name>/` with three files:

| File | Role | Loaded when |
|------|------|------------|
| `CLAUDE.md` | Nav index — points to SKILL.md and README.md with "when to read" guidance | Always (auto-loaded by Claude, kept under 200 tokens) |
| `SKILL.md` | Trigger definition (YAML frontmatter) + step-by-step instructions | Skill is invoked |
| `README.md` | Invisible knowledge — design rationale, edge cases, failure memories | Agent needs deeper understanding |

**Why three files?** CLAUDE.md is always loaded but cheap. SKILL.md is only loaded on invocation. README.md is only loaded when the agent needs context beyond the instructions. This keeps the context window lean.

## ID Scheme

### Request IDs
Format: `REQ-YYYYMMDD-NNN-<slug>`
- `REQ` — type prefix, self-documenting
- `YYYYMMDD` — date of creation
- `NNN` — 3-digit daily sequence (collision-free via `counters.daily` in state)
- `<slug>` — 2-4 word AI-derived summary, lowercase with hyphens

Example: `REQ-20260217-001-auth-flow`

### Sub-Item IDs
Format: `REQ-YYYYMMDD-NNN-D<depth>-<parent_NN>-<seq_NN>-<slug>`
- `D<depth>` — decomposition depth (D1 = first decomposition, D2 = second, etc.)
- `<parent_NN>` — 2-digit parent index within its level
- `<seq_NN>` — 2-digit sequence within this parent
- `<slug>` — sub-item summary

Example: `REQ-20260217-001-D1-01-03-token-refresh` (3rd child of 1st item at depth 1)

## Decomposition Layout (File+Folder DAG)

Sub-items use a sibling-folder convention within the parent's artifact directory:
- **Compound item** = has a sibling folder containing its children
- **Atomic leaf** = no sibling folder (graduates to Loop2)

This keeps the tree navigable without a separate `items/` indirection layer.

## State Management

V1: AI manipulates JSON inline. The state file (`.ari-artifacts/state/requests.json`) tracks all requests and daily counters. Skills read/write this file directly during execution.

Future: Extract to a Python utility for validation and atomic writes.

## Skill Chaining

Skills are manually invoked in V1 (human-gated). Each skill ends with a **breadcrumb** — a message telling the user what just happened and what skill to run next. This creates a guided pipeline without automation.

Future: `/ari-status` dashboard skill for pipeline overview.

## Installing Into a Target Project

Future capability. The `.ari/` directory is designed to be copied or symlinked into any project. `.ari-artifacts/` is always local to the target project and gitignored.
