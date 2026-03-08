# ari-new — Design Rationale

## Why the REQ- prefix?

The prefix is self-documenting. When you see `REQ-20260217-001-auth-flow` in a log, state file, or conversation, you immediately know it's a request — not a task, not a sub-item. This matters when IDs appear in mixed contexts.

## Why AI-derived slug with user override?

Automation for speed, human override for control. The AI generates a reasonable slug from the request content so the user doesn't have to think of one. But the user can override it because they know their project's naming conventions and may prefer a different framing.

## Why capture source_type?

Downstream skills may need to handle different input types differently:
- A URL might need fetching during ari-extend
- A screenshot might need visual analysis during ari-refine
- Text vs paste distinction helps ari-define gauge how structured the input already is

Capturing this at intake means downstream skills don't have to re-classify.

## Why confirm the ID with the user?

V1 is human-in-the-loop throughout. Confirming the ID serves two purposes:
1. The user sees exactly what identifier will track their request
2. They can correct a bad slug before it propagates to artifact paths and state entries

## Why lazy creation of .ari-artifacts/?

The `.ari-artifacts/` directory is runtime data — it's project-specific and gitignored. Pre-scaffolding it would mean every project that installs `.ari/` would also need a setup step. Instead, ari-new creates the structure on first use, which means zero setup friction: install the package, invoke `/ari-new`, everything just works.

## Why store raw input verbatim?

The request.md body is the user's exact words, unmodified. Refinement happens in ari-refine. Keeping the raw input means:
- Nothing is lost in translation
- ari-define can classify based on the user's actual framing
- The user can always go back to what they originally said
