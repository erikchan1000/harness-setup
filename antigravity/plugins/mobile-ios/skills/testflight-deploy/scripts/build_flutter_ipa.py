#!/usr/bin/env python3
"""Build a signed release Flutter IPA while preserving live --dart-define values."""

import argparse
import base64
import json
import pathlib
import subprocess
import sys


def load_defines_from_json(path: pathlib.Path) -> list[str]:
    data = json.loads(path.read_text())
    if not isinstance(data, dict):
        raise SystemExit(f"Expected JSON object in {path}")
    return [f"{k}={'' if v is None else v}" for k, v in data.items()]


def load_defines_from_xcconfig(path: pathlib.Path) -> list[str]:
    lines = [
        line for line in path.read_text().splitlines() if line.startswith("DART_DEFINES=")
    ]
    if not lines:
        return []
    raw = lines[0].split("=", 1)[1].strip()
    if not raw:
        return []
    defines: list[str] = []
    for token in raw.split(","):
        token = token.strip()
        if not token:
            continue
        decoded = base64.b64decode(token).decode("utf-8")
        if not decoded.startswith("FLUTTER_"):
            defines.append(decoded)
    return defines


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build a release Flutter IPA with live --dart-define values."
    )
    parser.add_argument(
        "--app-dir",
        default=".",
        help="Path to the Flutter app directory (containing pubspec.yaml).",
    )
    parser.add_argument(
        "--export-options",
        default="ios/ExportOptions.plist",
        help="Path to ExportOptions.plist relative to --app-dir.",
    )
    parser.add_argument(
        "--defines-file",
        default=None,
        help="Explicit JSON dart-defines file (overrides auto-discovery).",
    )
    parser.add_argument(
        "--allow-empty-defines",
        action="store_true",
        help="Allow building with zero --dart-define values.",
    )
    args = parser.parse_args()

    app_dir = pathlib.Path(args.app_dir).resolve()
    if not (app_dir / "pubspec.yaml").exists():
        raise SystemExit(f"No pubspec.yaml found in {app_dir}")

    export_plist = app_dir / args.export_options
    if not export_plist.exists():
        raise SystemExit(f"ExportOptions.plist not found at {export_plist}")

    defines: list[str] = []
    source = ""
    if args.defines_file:
        defines_path = pathlib.Path(args.defines_file).resolve()
        defines = load_defines_from_json(defines_path)
        source = str(defines_path)
    elif (app_dir / ".dart_defines.local.json").exists():
        defines_path = app_dir / ".dart_defines.local.json"
        defines = load_defines_from_json(defines_path)
        source = str(defines_path)
    elif (app_dir / "ios/Flutter/Generated.xcconfig").exists():
        xcconfig = app_dir / "ios/Flutter/Generated.xcconfig"
        defines = load_defines_from_xcconfig(xcconfig)
        source = str(xcconfig)

    if not defines and not args.allow_empty_defines:
        raise SystemExit(
            "No live dart-defines found in .dart_defines.local.json or ios/Flutter/Generated.xcconfig. "
            "Pass --defines-file <path> or --allow-empty-defines."
        )

    cmd = [
        "flutter",
        "build",
        "ipa",
        "--release",
        f"--export-options-plist={args.export_options}",
    ]
    for item in defines:
        cmd.append(f"--dart-define={item}")

    keys = [d.split("=", 1)[0] for d in defines]
    print(
        f"Building release IPA in {app_dir} with {len(defines)} dart-defines "
        f"from {source or 'none'}: {', '.join(keys)}",
        flush=True,
    )
    result = subprocess.run(cmd, cwd=str(app_dir))
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
