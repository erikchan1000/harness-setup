#!/usr/bin/env bash
set -euo pipefail

# Upload a signed .ipa to TestFlight via xcrun altool using local App Store Connect API credentials
# stored in ~/.appstoreconnect/config.env and ~/.appstoreconnect/private_keys/AuthKey_<KEY>.p8.

WAIT_STATUS=1
BUNDLE_ID=""
IPA_PATH=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --no-wait-status)
      WAIT_STATUS=0
      shift
      ;;
    --bundle-id)
      BUNDLE_ID="${2:-}"
      shift 2
      ;;
    -h|--help)
      echo "Usage: $(basename "$0") [--no-wait-status] [--bundle-id <id>] <path/to/app.ipa>"
      exit 0
      ;;
    *)
      if [[ -z "$IPA_PATH" ]]; then
        IPA_PATH="$1"
        shift
      else
        echo "Unexpected argument: $1" >&2
        exit 2
      fi
      ;;
  esac
done

if [[ -z "$IPA_PATH" || ! -f "$IPA_PATH" ]]; then
  echo "ERROR: IPA file not found: '${IPA_PATH}'" >&2
  exit 1
fi

CONFIG_FILE="${HOME}/.appstoreconnect/config.env"
if [[ ! -f "$CONFIG_FILE" ]]; then
  echo "ERROR: Missing ${CONFIG_FILE}. Create it with ASC_API_KEY_ID and ASC_API_ISSUER_ID." >&2
  exit 1
fi

# shellcheck disable=SC1090
source "$CONFIG_FILE"

if [[ -z "${ASC_API_KEY_ID:-}" || -z "${ASC_API_ISSUER_ID:-}" ]]; then
  echo "ERROR: ASC_API_KEY_ID and ASC_API_ISSUER_ID must be set in ${CONFIG_FILE}." >&2
  exit 1
fi

KEY_FILE="${HOME}/.appstoreconnect/private_keys/AuthKey_${ASC_API_KEY_ID}.p8"
if [[ ! -f "$KEY_FILE" ]]; then
  echo "ERROR: Missing App Store Connect private key: ${KEY_FILE}" >&2
  exit 1
fi

# Extract CFBundleIdentifier, CFBundleShortVersionString, and CFBundleVersion from the IPA.
META_OUT="$(python3 - "$IPA_PATH" <<'PY'
import plistlib, sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as zf:
    info_entries = [
        n for n in zf.namelist()
        if n.startswith("Payload/") and n.endswith(".app/Info.plist") and n.count("/") == 2
    ]
    if not info_entries:
        raise SystemExit("Could not locate Payload/*.app/Info.plist inside IPA")
    plist = plistlib.loads(zf.read(info_entries[0]))
    print(plist.get("CFBundleIdentifier", ""))
    print(plist.get("CFBundleShortVersionString", ""))
    print(plist.get("CFBundleVersion", ""))
PY
)"

DETECTED_BUNDLE_ID="$(printf '%s\n' "$META_OUT" | sed -n '1p')"
SHORT_VERSION="$(printf '%s\n' "$META_OUT" | sed -n '2p')"
BUILD_VERSION="$(printf '%s\n' "$META_OUT" | sed -n '3p')"
BUNDLE_ID="${BUNDLE_ID:-$DETECTED_BUNDLE_ID}"

echo "Uploading ${IPA_PATH} (${BUNDLE_ID} ${SHORT_VERSION}+${BUILD_VERSION}) via AuthKey_${ASC_API_KEY_ID}.p8..."
UPLOAD_LOG="$(mktemp)"
trap 'rm -f "$UPLOAD_LOG"' EXIT

xcrun altool --upload-app \
  --type ios \
  -f "$IPA_PATH" \
  --apiKey "$ASC_API_KEY_ID" \
  --apiIssuer "$ASC_API_ISSUER_ID" 2>&1 | tee "$UPLOAD_LOG"

DELIVERY_UUID="$(sed -nE 's/.*Delivery UUID: ([0-9a-fA-F-]+).*/\1/p' "$UPLOAD_LOG" | head -n 1)"

if [[ "$WAIT_STATUS" -eq 1 && -n "$DELIVERY_UUID" ]]; then
  echo ""
  echo "Checking App Store Connect build status for delivery ${DELIVERY_UUID}..."
  xcrun altool --build-status \
    --delivery-id "$DELIVERY_UUID" \
    --apiKey "$ASC_API_KEY_ID" \
    --apiIssuer "$ASC_API_ISSUER_ID" || true
fi
