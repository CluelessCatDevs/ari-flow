---
name: ari-new
description: Capture a new request into the ari flow. Use when the user explicitly invokes /ari-new or passes a request description as arguments.
disable-model-invocation: false
argument-hint: [request description]
---

# ari-new

Capture the user's raw request and store it as the first pipeline artifact.

Input is `$ARGUMENTS` if provided, otherwise ask: "What would you like to build, fix, or improve?"

Classify `source_type` as `text`, `file`, `url`, `screenshot`, or `paste` based on the input content.

## Generate request ID

Read `.ari-artifacts/state/requests.json`. If `.ari-artifacts/` doesn't exist, create it:

```
.ari-artifacts/{artifacts,knowledge,state}/
state/requests.json → {"requests":[],"counters":{"daily":{}}}
```

**ID format:** `REQ-YYYYMMDD-NNN-<slug>`
- `NNN` = `counters.daily["YYYYMMDD"]` + 1, zero-padded to 3 digits
- `slug` = 2-4 word summary, lowercase, hyphenated (e.g. `auth-flow`, `fix-login-bug`)

Confirm the generated ID with the user — they may override the slug.

## Write artifacts

**Directory:** `.ari-artifacts/artifacts/<request_id>/`

**`request.md`** — use template from `.ari/templates/request.md`:

```yaml
---
id: <request_id>
created_at: <ISO 8601>
status: new
source_type: <source_type>
---

<raw user input, verbatim>
```

**`requests.json`** — append to `requests` array, update counter:

```json
{
  "id": "REQ-20260218-001-auth-flow",
  "status": "new",
  "created_at": "2026-02-18T10:30:00Z",
  "updated_at": "2026-02-18T10:30:00Z",
  "source_type": "text",
  "artifact_path": ".ari-artifacts/artifacts/REQ-20260218-001-auth-flow/"
}
```

## Breadcrumb

Confirm the request ID, show the artifact path, and tell the user to run `/ari-define` next.
