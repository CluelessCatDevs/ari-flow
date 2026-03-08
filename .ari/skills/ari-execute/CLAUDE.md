# ari-execute

| File | What | When to read |
|------|------|-------------|
| SKILL.md | Workflow trigger — launches execute.py | Invoking /ari-execute |
| README.md | Design rationale, orchestrator pattern, reconciliation | Understanding why execution works this way |
| scripts/execute.py | 7-step workflow (LOAD → RECONCILE → CODE-EXECUTE → CODE-QR → DOCS-EXECUTE → DOCS-QR → FINALIZE) | Debugging or modifying the workflow |
| agents/code-executor.md | Code application subagent | Understanding how code changes are applied |
| agents/docs-executor.md | Documentation application subagent | Understanding how docs changes are applied |
| agents/qr-code-reviewer.md | Code execution QR reviewer | Understanding code execution QR criteria |
| agents/qr-docs-reviewer.md | Docs execution QR reviewer | Understanding docs execution QR criteria |
