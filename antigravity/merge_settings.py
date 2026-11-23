#!/usr/bin/env python3
"""Merge antigravity/settings.fragment.json into ~/.gemini/antigravity-cli/settings.json.

Usage: merge_settings.py <fragment.json> <target settings.json>

Only unions `permissions.deny` entries (putting the fragment's deny rules
first, deduplicated, preserving any existing user deny rules and every other
key such as `trustedWorkspaces`, `model`, `permissions.allow`, etc.).
"""
from __future__ import annotations

import copy
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


def merge(fragment: dict[str, Any], current: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    merged = copy.deepcopy(current)
    changes: list[str] = []

    # Owned scalar preferences (e.g. showThinking); user-owned keys not in fragment stay untouched.
    for key, val in fragment.items():
        if key == "permissions":
            continue
        if merged.get(key) != val:
            merged[key] = copy.deepcopy(val)
            changes.append(f"{key}: set to {val!r}")

    frag_perms = fragment.get("permissions")
    if not isinstance(frag_perms, dict):
        return merged, changes

    perms = merged.setdefault("permissions", {})
    if not isinstance(perms, dict):
        raise ValueError(f"'permissions' must be an object, got {type(perms).__name__}")

    frag_deny = frag_perms.get("deny", [])
    if not isinstance(frag_deny, list):
        raise ValueError("'permissions.deny' in fragment must be a list")

    existing_deny = perms.get("deny", [])
    if not isinstance(existing_deny, list):
        raise ValueError(f"'permissions.deny' must be a list, got {type(existing_deny).__name__}")

    combined = list(frag_deny) + [entry for entry in existing_deny if entry not in frag_deny]
    if combined != existing_deny:
        perms["deny"] = combined
        added = [e for e in frag_deny if e not in existing_deny]
        if added:
            changes.append(f"permissions.deny: added {', '.join(added)}")
        else:
            changes.append("permissions.deny: reordered deny rules first")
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
    if len(argv) != 3:
        print("Usage: merge_settings.py <fragment.json> <target settings.json>", file=sys.stderr)
        return 2
    src, target = Path(argv[1]), Path(argv[2])
    fragment = load_object(src)
    if target.exists():
        raw = target.read_text(encoding="utf-8")
        current = load_object(target, allow_empty=True)
        was_empty = not raw.strip()
    else:
        current = None
        was_empty = False

    merged, changes = merge(fragment, current or {})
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
