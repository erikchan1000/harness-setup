#!/usr/bin/env sh
# Wrapper for Brave Search MCP server so no secret is stored in mcp_config.json.
set -eu
KEY_FILE="${BRAVE_API_KEY_FILE:-$HOME/.config/opencode/brave-api-key}"
if [ -z "${BRAVE_API_KEY:-}" ] && [ -r "$KEY_FILE" ]; then
    BRAVE_API_KEY="$(tr -d '\r\n' < "$KEY_FILE")"
    export BRAVE_API_KEY
fi
exec npx -y @brave/brave-search-mcp-server "$@"
