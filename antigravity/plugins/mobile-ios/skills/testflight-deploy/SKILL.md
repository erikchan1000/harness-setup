---
name: testflight-deploy
description: End-to-end iOS TestFlight release workflow for Flutter and native iOS apps. Use when the user asks to build, archive, bump build number, upload, or deploy a new TestFlight build, or verify an App Store Connect build status. Automatically loads local App Store Connect API credentials from ~/.appstoreconnect/config.env and ~/.appstoreconnect/private_keys/AuthKey_<KEY>.p8, preserves live --dart-define values, prevents duplicate build numbers across git worktrees, builds the signed IPA, uploads via xcrun altool, and validates processing status.
license: MIT
---

# TestFlight Deploy

Automates building, signing, uploading, and validating iOS TestFlight releases without re-asking for App Store Connect API Key or Issuer IDs.

## Credentials & Auth Discovery (NEVER ask before checking)

Local App Store Connect API credentials live outside git at:
- Config: `~/.appstoreconnect/config.env` (`ASC_API_KEY_ID`, `ASC_API_ISSUER_ID`, `APPLE_TEAM_ID`)
- Private key: `~/.appstoreconnect/private_keys/AuthKey_${ASC_API_KEY_ID}.p8`

Always read credentials from `~/.appstoreconnect/config.env` (via `scripts/upload_testflight.sh`) rather than `xcodebuild -exportArchive` (which depends on interactive Xcode Apple ID keychain tokens that expire) and rather than asking the user for Key/Issuer IDs. Only ask the user if `~/.appstoreconnect/config.env` or the referenced `.p8` file is actually missing.

## Step-by-Step Release Procedure

### 1. Serial Verification Gate
Run verification checks **one at a time** (never in parallel on a laptop):
1. `flutter analyze lib test` — must report `No issues found!`.
2. Affected Flutter unit/widget tests (`flutter test ...`) — must be 100% green.
3. Native iOS widget/extension tests (when present, e.g. `NooklyWidgetsTests`) via `xcodebuild test -workspace Runner.xcworkspace -scheme <Scheme> -destination "platform=iOS Simulator,id=<SIM_UDID>" CODE_SIGNING_ALLOWED=NO`.

### 2. Compute Next Build Number (Prevent Duplicate Build Rejection)
Before editing `pubspec.yaml` (or `Info.plist` / `project.pbxproj`), check the highest build number across **all** git worktrees and existing IPA artifacts:
```bash
git worktree list --porcelain | awk '/^worktree /{print $2}' | while read -r wt; do
  grep -H "^version:" "$wt/app/pubspec.yaml" "$wt/pubspec.yaml" 2>/dev/null || true
done
```
Bump `version: X.Y.Z+N` to strictly `max(all_worktrees) + 1` so App Store Connect never rejects a duplicate `CFBundleVersion`.

### 3. Build Signed Release IPA with Live `--dart-define`s
**Never** build a TestFlight IPA without live environment defines (shipping an unconfigured or demo build breaks auth/backend).
Run the bundled builder script from the Flutter app directory (it reads `.dart_defines.local.json` first, or falls back to decoding non-`FLUTTER_*` entries from `ios/Flutter/Generated.xcconfig`):
```bash
python3 ~/.gemini/config/skills/testflight-deploy/scripts/build_flutter_ipa.py \
  --app-dir <path/to/app> \
  --export-options ios/ExportOptions.plist
```
Confirm the output prints the expected `Version Number`, `Build Number`, `Bundle Identifier`, and `✓ Built IPA to build/ios/ipa`.

### 4. Upload to TestFlight & Verify Build Status
Run the bundled upload script (automatically loads `~/.appstoreconnect/config.env`, uploads via `xcrun altool --upload-app`, and checks `xcrun altool --build-status`):
```bash
~/.gemini/config/skills/testflight-deploy/scripts/upload_testflight.sh \
  <path/to/app>/build/ios/ipa/*.ipa
```
Optional flags:
- `--no-wait-status`: return immediately after `UPLOAD SUCCEEDED` without checking `xcrun altool --build-status --delivery-id <UUID>`.

### 5. Report Cleanly
Include in the final summary:
- Exact `version+build` and git branch/commit
- IPA path & size
- Delivery UUID from `xcrun altool --upload-app`
- `xcrun altool --build-status` verdict (`VALID` / `PROCESSING` / `IS-ON-APP-STORE-CONNECT`)

## Troubleshooting
- **Duplicate build number (`ERROR ITMS-90189` / `bundle version must be higher`):** Another worktree or earlier upload already used that `+N`. Bump `pubspec.yaml` to `+N+1`, rebuild with `build_flutter_ipa.py`, and re-upload.
- **`Missing Xcode-Token` / `exportArchive Failed to Use Accounts`:** Do not use `xcodebuild -exportArchive` with `destination: upload`; always use `scripts/upload_testflight.sh` (`xcrun altool --upload-app` with JWT API key auth).
- **Missing `~/.appstoreconnect/config.env`:** Create it (`chmod 600`) with `ASC_API_KEY_ID`, `ASC_API_ISSUER_ID`, and `APPLE_TEAM_ID`, ensuring `~/.appstoreconnect/private_keys/AuthKey_${ASC_API_KEY_ID}.p8` exists.
