#!/usr/bin/env python3
"""Merge antigravity/hooks.json into ~/.gemini/config/hooks.json safely.

Usage: merge_hooks.py <generated hooks.json> <target hooks.json> [--repo <repo-root>]

Only top-level hook keys present in the generated file are owned (updated in
place on re-runs); any user-defined hook keys in the target file are kept
intact. When `--repo` is supplied, repo-relative `antigravity/hooks/...`
command paths are resolved to absolute paths so hooks execute cleanly when
Antigravity runs them with cwd=`~/.gemini/config/`.
"""
from __future__ import annotations

import copy
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


def resolve_repo_paths(doc: dict[str, Any], repo: Path) -> dict[str, Any]:
    resolved = copy.deepcopy(doc)
    root = str(repo.resolve())

    def rewrite_cmd(cmd: str) -> str:
        return cmd.replace("antigravity/hooks/", f"{root}/antigravity/hooks/")

    for hook_spec in resolved.values():
        if not isinstance(hook_spec, dict):
            continue
        for event, entries in hook_spec.items():
            if not isinstance(entries, list):
                continue
            for item in entries:
                if not isinstance(item, dict):
                    continue
                if isinstance(item.get("command"), str):
                    item["command"] = rewrite_cmd(item["command"])
                nested = item.get("hooks")
                if isinstance(nested, list):
                    for h in nested:
                        if isinstance(h, dict) and isinstance(h.get("command"), str):
                            h["command"] = rewrite_cmd(h["command"])
    return resolved


def merge(generated: dict[str, Any], existing: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    merged = copy.deepcopy(existing)
    changes: list[str] = []
    for name, spec in generated.items():
        if name not in merged:
            merged[name] = copy.deepcopy(spec)
            changes.append(f"added hook {name}")
        elif merged[name] != spec:
            merged[name] = copy.deepcopy(spec)
            changes.append(f"updated hook {name}")
    return merged, changes


def load_object(path: Path, *, allow_empty: bool = False) -> dict[str, Any]:
    raw = path.read_text(encoding="utf-8")
    if allow_empty and not raw.strip():
        return {}
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a JSON object at top level, got {type(data).__name__}")
    return data


def main(argv: list[str]) -> int:
    args = argv[1:]
    repo: Path | None = None
    positional: list[str] = []
    i = 0
    while i < len(args):
        if args[i] == "--repo":
            if i + 1 >= len(args):
                print("ERROR: --repo requires a path", file=sys.stderr)
                return 2
            repo = Path(args[i + 1])
            i += 2
        else:
            positional.append(args[i])
            i += 1
    if len(positional) != 2:
        print("Usage: merge_hooks.py <generated hooks.json> <target hooks.json> [--repo <repo-root>]", file=sys.stderr)
        return 2

    src, target = Path(positional[0]), Path(positional[1])
    generated = load_object(src)
    if repo is not None:
        generated = resolve_repo_paths(generated, repo)

    if target.exists():
        raw = target.read_text(encoding="utf-8")
        current = load_object(target, allow_empty=True)
        was_empty = not raw.strip()
    else:
        current = None
        was_empty = False

    merged, changes = merge(generated, current or {})
    if current is not None and not was_empty and merged == current:
        print(f"  merged {src.name} into {target}")
        print("    (no changes)")
        return 0
    if current is None or was_empty:
        print(f"  writing {target}")
    else:
        backup = target.with_name(f"{target.name}.bak-{datetime.now():%Y%m%d-%H%M%S}")
        shutil.copy2(target, backup)
        print(f"  backed up {target} -> {backup}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8")
    print(f"  merged {src.name} into {target}")
    for line in changes:
        print(f"    {line}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
