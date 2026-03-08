# ari-decompose

| File | What | When to read |
|------|------|-------------|
| SKILL.md | Workflow trigger — launches decompose.py | Invoking /ari-decompose |
| README.md | Design rationale and decomposition criteria | Understanding why decomposition works this way |
| scripts/decompose.py | 6-step workflow (LOAD → DELIBERATE → DECIDE → DECOMPOSE → VALIDATE → FINALIZE) | Debugging or modifying the workflow |
| scripts/dag.py | DAG builder — sub-item scanning, wave computation, cycle detection | Debugging dependency or wave issues |
