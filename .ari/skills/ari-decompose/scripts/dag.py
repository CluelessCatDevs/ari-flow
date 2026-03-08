#!/usr/bin/env python3
"""DAG utilities for ari-decompose.

Scans sub-item directories under a request's artifact folder, builds a
dependency DAG from YAML frontmatter, computes execution waves via
topological sort, and validates the graph.

Sub-item folder convention (from release spec):
    .ari-artifacts/artifacts/<request_id>/
      <sub_item_id>/          <- sub-item directory
        request.md            <- frontmatter with depends_on

Sub-item ID format:
    REQ-YYYYMMDD-NNN-D<depth>-<parent_NN>-<seq_NN>-<slug>

Usage:
    python3 dag.py --artifact-dir .ari-artifacts/artifacts/REQ-20260218-001-auth-flow

Output (JSON):
    {
      "sub_items": [{"id": "...", "name": "...", "depends_on": [...], "path": "..."}],
      "dag": {"id1": ["dep1"], "id2": []},
      "waves": [["id2"], ["id1"]],
      "wave_count": 2,
      "valid": true,
      "error": null
    }
"""

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path


_FM_RE = re.compile(r"^---\n(.*?\n)---\n", re.DOTALL)
_SUB_ITEM_RE = re.compile(r"^REQ-\d{8}-\d{3}-D\d+-")

# PyYAML is optional — fall back to a simple frontmatter parser
try:
    import yaml

    def _parse_yaml(text: str) -> dict:
        return yaml.safe_load(text) or {}

except ImportError:

    def _parse_yaml(text: str) -> dict:
        """Minimal YAML-like parser for frontmatter key: value pairs."""
        result = {}
        for line in text.strip().splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if ":" in line:
                key, _, value = line.partition(":")
                key = key.strip()
                value = value.strip()
                if value.startswith("[") and value.endswith("]"):
                    # Simple list: [a, b, c]
                    inner = value[1:-1].strip()
                    result[key] = [v.strip().strip("'\"") for v in inner.split(",") if v.strip()] if inner else []
                elif value.startswith("'") or value.startswith('"'):
                    result[key] = value.strip("'\"")
                elif value.lower() in ("true", "false"):
                    result[key] = value.lower() == "true"
                elif value.lower() == "null":
                    result[key] = None
                else:
                    try:
                        result[key] = int(value)
                    except ValueError:
                        result[key] = value
        return result


def _read_frontmatter(path: Path) -> dict:
    """Read YAML frontmatter from a markdown file."""
    try:
        text = path.read_text(encoding="utf-8")
    except (FileNotFoundError, PermissionError):
        return {}
    m = _FM_RE.match(text)
    if not m:
        return {}
    return _parse_yaml(m.group(1))


def find_sub_items(artifact_dir: Path) -> list[dict]:
    """Find all sub-item directories under the artifact directory.

    A sub-item directory matches the pattern REQ-...-D<depth>-... and
    contains a request.md file.

    Returns:
        Sorted list of dicts with keys: id, name, depends_on, path, depth.
    """
    if not artifact_dir.is_dir():
        return []

    sub_items = []
    for entry in sorted(artifact_dir.iterdir()):
        if not entry.is_dir():
            continue
        if not _SUB_ITEM_RE.match(entry.name):
            continue
        request_md = entry / "request.md"
        if not request_md.exists():
            continue

        fm = _read_frontmatter(request_md)
        item_id = fm.get("id", entry.name)

        depends_on = fm.get("depends_on", [])
        if isinstance(depends_on, str):
            depends_on = [depends_on]

        depth = fm.get("decomposition_depth", 0)
        if isinstance(depth, str):
            try:
                depth = int(depth)
            except ValueError:
                depth = 0

        sub_items.append({
            "id": item_id,
            "name": fm.get("name", entry.name),
            "depends_on": depends_on,
            "path": str(entry),
            "depth": depth,
        })

    return sub_items


def build_dag(sub_items: list[dict]) -> dict[str, list[str]]:
    """Build a DAG from sub-item dependency declarations.

    Only keeps edges between siblings (IDs present in the sub-items list).

    Returns:
        Dict mapping item_id to list of dependency item_ids.
    """
    known_ids = {item["id"] for item in sub_items}
    dag: dict[str, list[str]] = {}
    for item in sub_items:
        deps = [d for d in item["depends_on"] if d in known_ids]
        dag[item["id"]] = deps
    return dag


def compute_waves(dag: dict[str, list[str]]) -> list[list[str]]:
    """Compute execution waves via topological sort.

    Items in the same wave have no dependencies on each other and can
    execute in parallel. Wave N+1 starts after wave N completes.

    Raises:
        ValueError: If the DAG contains cycles.
    """
    if not dag:
        return []

    in_degree: dict[str, int] = {node: len(deps) for node, deps in dag.items()}

    dependents: dict[str, list[str]] = defaultdict(list)
    for node, deps in dag.items():
        for dep in deps:
            dependents[dep].append(node)

    waves: list[list[str]] = []
    remaining = dict(in_degree)

    while remaining:
        wave = [node for node, deg in remaining.items() if deg == 0]
        if not wave:
            raise ValueError(
                f"Cycle detected in DAG. Remaining nodes: {list(remaining.keys())}"
            )
        wave.sort()
        waves.append(wave)

        for node in wave:
            del remaining[node]
            for dependent in dependents.get(node, []):
                if dependent in remaining:
                    remaining[dependent] -= 1

    return waves


def validate_and_report(artifact_dir: Path) -> dict:
    """Run full DAG analysis and return a JSON-serializable report."""
    sub_items = find_sub_items(artifact_dir)

    if not sub_items:
        return {
            "sub_items": [],
            "dag": {},
            "waves": [],
            "wave_count": 0,
            "valid": True,
            "error": None,
        }

    dag = build_dag(sub_items)

    try:
        waves = compute_waves(dag)
        error = None
        valid = True
    except ValueError as e:
        waves = []
        error = str(e)
        valid = False

    # Strip non-serializable fields
    clean_items = [
        {"id": s["id"], "name": s["name"], "depends_on": s["depends_on"], "path": s["path"]}
        for s in sub_items
    ]

    return {
        "sub_items": clean_items,
        "dag": dag,
        "waves": waves,
        "wave_count": len(waves),
        "valid": valid,
        "error": error,
    }


def main():
    parser = argparse.ArgumentParser(
        description="DAG utilities for ari-decompose — scan sub-items, build DAG, compute waves."
    )
    parser.add_argument(
        "--artifact-dir",
        required=True,
        help="Path to the request artifact directory (e.g., .ari-artifacts/artifacts/REQ-...)",
    )
    args = parser.parse_args()

    report = validate_and_report(Path(args.artifact_dir))
    print(json.dumps(report, indent=2))

    if not report["valid"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
