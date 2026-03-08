# ari-define — Design Rationale

## Why separate type and complexity?

Type and complexity are orthogonal dimensions. A Bug can be Trivial (typo in an error message) or Epic (race condition across distributed services). A Feature can be Small (add a button) or Large (new auth system). Collapsing them into a single priority score loses information that downstream skills need.

## Why a rubric?

Free-form classification drifts. The rubric ensures consistent, calibrated judgments across requests and sessions. It also makes the classification explainable — you can point to which row matched and why.

## Why show signals explicitly?

Signals prevent rubber-stamp confirmation. When the user sees "I classified this as a Bug because of: 'doesn't work', stack trace in description, expected-vs-actual framing," they can meaningfully agree or disagree. Without signals, confirmation is just "trust me." The signals also feed into ari-retro for auditing classification accuracy over time.

## Why auto-select single new request?

The common case is: user just ran `/ari-new`, there's exactly one `new` request, and they want to define it. Requiring them to copy-paste the ID adds friction without value. When there are multiple `new` requests, the skill lists them so the user can choose — no silent assumptions.

## Why no re-confirmation after adjustment?

If the user says "actually, this is Medium not Small," re-asking "are you sure?" is sycophantic. The human made a deliberate choice. Apply it and move on. This keeps the interaction tight and respects the user's judgment.

## Why optional vision discovery at classification time?

Vision context helps calibrate complexity — a feature that sounds "Small" in isolation may be "Large" when the product vision reveals it touches a strategic surface area. The vision folder (`product-vision/`) is freeform and founder-maintained, so discovery is best-effort: read what's there, synthesize, and use it as context. If the folder doesn't exist, skip silently — most classifications don't need vision to be accurate. This is the lightest touch of the three exploration skills that consult vision (ari-extend and ari-challenge go deeper).

## Why `product-vision/` and not individual files like `PRODUCT.md`?

The folder approach accommodates messy, evolving product thinking. Founders don't write a single canonical vision document — they accumulate notes, competitive analyses, user stories, and strategic memos. A folder lets them throw things in without conforming to a schema. The agent's job is to explore and extract, not to expect a format.

## Why search the entire project tree for `product-vision/`?

The folder doesn't have a fixed location. It might live at root, inside `docs/`, `references/`, `notes/`, or wherever the founder's project structure puts conceptual documents. Using `**/product-vision/**/*` finds it anywhere without requiring a convention on placement — only on naming.

## Edge cases

- **URL-only requests** — Classify based on any surrounding text. If the URL is the entire request, type is likely Feature or Other; complexity is hard to judge, so lean toward Medium and note the uncertainty.
- **Screenshots** — The `source_type: screenshot` from ari-new signals visual content. Classify based on any text content; note that deeper analysis happens in ari-extend.
- **Very short requests** — A two-word request ("fix login") still has signals ("fix" → Bug). Classify with what you have; complexity defaults toward Small unless context suggests otherwise.
- **Multi-intent requests** — If a request contains multiple distinct asks, classify based on the dominant intent. Note the secondary intents in the signals section — ari-refine may split them later.
