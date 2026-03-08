# Source Evaluation Framework

## TRAAP Framework

Evaluate every source against five criteria. Score each 0-1, sum for total (0-5).

| Criterion | Question | Score 1 | Score 0 |
|-----------|----------|---------|---------|
| **T**imeliness | Is the information current enough for the topic? | Published within relevant timeframe | Outdated, superseded |
| **R**elevance | Does it directly address the research angle? | Directly on-topic | Tangential, generic |
| **A**uthority | Is the author/source credible for this domain? | Domain expert, peer-reviewed, official docs | Anonymous, unverified, SEO content |
| **A**ccuracy | Is the information verifiable and consistent? | Cross-verified, cites sources, internally consistent | Unverified claims, contradicts known facts |
| **P**urpose | Is the source objective or does it have bias? | Informational, educational, balanced | Promotional, clickbait, single-vendor advocacy |

### TRAAP Score Interpretation

| Score | Label | Usage |
|-------|-------|-------|
| 5 | Authoritative | Anchor claims on this source |
| 4 | Strong | Reliable, minor caveats |
| 3 | Adequate | Useful with corroboration |
| 2 | Weak | Use only if nothing better exists |
| 0-1 | Unreliable | Do not cite; note if it contradicts stronger sources |

## Confidence Rubric

Per-finding confidence levels based on source corroboration:

| Level | Criteria | When to assign |
|-------|----------|---------------|
| `verified` | 3+ independent sources agree, at least 2 with TRAAP >= 4 | Strong consensus across authoritative sources |
| `high` | 2 independent sources agree, at least 1 with TRAAP >= 4 | Two reliable sources corroborate |
| `medium` | Single source with TRAAP >= 4, or 2+ sources with TRAAP 3 | One authoritative source, or multiple adequate ones |
| `low` | Single source with TRAAP < 4, or conflicting sources | Weak evidence or active disagreement |

### Overall Confidence Calculation

The artifact's `overall_confidence` is the **lowest** confidence across the five dimensions, capped:
- If any dimension has coverage `none`: overall = `low`
- If any dimension has coverage `thin`: overall capped at `medium`
- Otherwise: minimum of per-dimension confidence levels

## Source Types

When logging sources in the bibliography, classify as:

| Type | Examples |
|------|---------|
| `docs` | Official documentation, API references, specs |
| `paper` | Academic papers, whitepapers, RFCs |
| `article` | Blog posts, tutorials, news articles |
| `video` | YouTube videos, conference talks (via transcript) |
| `repo` | GitHub repositories, code examples |
| `forum` | Stack Overflow, Reddit, HN discussions |
| `local` | Files found in the workspace or .ari-artifacts/knowledge/ |
