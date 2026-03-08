---
name: ari-define
description: Classify a request by type and complexity. Use when the user explicitly invokes /ari-define or passes a request ID as arguments.
disable-model-invocation: false
argument-hint: [request-id]
---

# ari-define

Classify a captured request by **type** and **complexity**, producing a `definition.md` artifact.

## 1. Resolve target request

If `$ARGUMENTS` matches a `REQ-*` pattern, use that as the request ID.

Otherwise, read `.ari-artifacts/state/requests.json` and find all requests with `status: "new"`:
- **One match** — auto-select it
- **Multiple matches** — list them and ask the user to choose
- **No matches** — tell the user there are no `new` requests and suggest `/ari-new`

## 2. Read request artifact

Read `.ari-artifacts/artifacts/<request_id>/request.md`. Parse the YAML frontmatter and body content. This is the raw input you will classify.

## 3. Vision discovery (optional)

Search the **target project root** (the codebase root, not `.ari/`) for a `product-vision/` folder:

1. Glob for `**/product-vision/**/*` (any file type — markdown, text, images, whatever the founder put there). The folder may live at project root or nested inside subdirectories like `docs/`, `references/`, `notes/`, etc.
2. If any matches are found, read up to 5 files (prioritize `.md` and `.txt`; skip binary). Synthesize a brief vision context — max 300 tokens capturing purpose, target users, and strategic direction.
3. If no `product-vision/` folder exists anywhere in the project, skip silently. Do not warn, do not fail. Vision is additive context, not a requirement.

Use the vision context (if available) to inform complexity assessment in step 4 — understanding the product's scope and ambitions helps calibrate what "Large" or "Epic" means for this particular product.

---

## 4. Classify

Apply both rubrics below independently. For each dimension, identify the **signals** (specific phrases, patterns, or characteristics from the request) that support your classification.

### Type Rubric

| Type | Signals |
|------|---------|
| Bug | Error reports, "broken", "doesn't work", stack traces, expected-vs-actual |
| Feature | New capability, "add", "create", "I want to be able to" |
| Improvement | Enhancement of existing, "better", "faster", "refactor", UX polish |
| Documentation | Docs, README, guides, "explain", "document" |
| Other | Does not fit above, or meta/process-related |

### Complexity Rubric

| Complexity | Criteria |
|------------|----------|
| Trivial | Single-line or config change, no tests needed |
| Small | Single function/component, few files |
| Medium | Multiple components, moderate test coverage |
| Large | Cross-cutting changes, significant testing, multi-day |
| Epic | Architectural changes, requires decomposition |

## 5. Present for confirmation

Show the user your proposed classification in this format:

```
**Type:** <type>
<1-2 sentence reasoning>

**Complexity:** <complexity>
<1-2 sentence reasoning>

**Signals:**
- <signal 1>
- <signal 2>
- ...
```

Ask: "Does this classification look right, or would you like to adjust the type or complexity?"

If the user adjusts, apply their changes directly — do not re-confirm.

## 6. Write definition artifact

Write `.ari-artifacts/artifacts/<request_id>/definition.md` using the template from `.ari/templates/definition.md`.

Fill in:
- `{{request_id}}` — the request ID
- `{{type}}` — confirmed type (Bug, Feature, Improvement, Documentation, or Other)
- `{{complexity}}` — confirmed complexity (Trivial, Small, Medium, Large, or Epic)
- `{{rationale_summary}}` — one-sentence summary combining type and complexity reasoning
- `{{iso_timestamp}}` — current ISO 8601 timestamp
- `{{type_reasoning}}` — 1-3 sentences explaining the type classification
- `{{complexity_reasoning}}` — 1-3 sentences explaining the complexity classification
- `{{signals_bullet_list}}` — bullet list of evidence from the request

## 7. Update state

Read `.ari-artifacts/state/requests.json`, find the entry matching the request ID, and update:
- `status` → `"defined"`
- `updated_at` → current ISO 8601 timestamp

Write the updated file back.

## 8. Breadcrumb

Confirm the classification and show the artifact path:

```
Classified <request_id> as <type> / <complexity>.
Artifact: .ari-artifacts/artifacts/<request_id>/definition.md

Next: /ari-refine <request_id>
```
