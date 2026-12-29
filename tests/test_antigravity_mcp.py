"""Tests for antigravity/mcp.py and the local stdio MCP servers (surplus-decisions, supermemory)."""
import importlib.util
import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, REPO / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


mcp_mod = _load("antigravity_mcp", "antigravity/mcp.py")
decisions_mcp = _load("surplus_decisions_mcp", "antigravity/mcp-servers/surplus_decisions_mcp.py")
supermemory_mcp = _load("supermemory_mcp", "antigravity/mcp-servers/supermemory_mcp.py")


def test_generated_mcp_config_has_no_secrets_or_unexpanded_vars():
    raw = (REPO / "antigravity" / "mcp_config.json").read_text()
    assert "${" not in raw
    assert "$HOME" not in raw
    assert "!cat" not in raw
    assert "figd_" not in raw
    assert "sk-ant-" not in raw
    data = json.loads(raw)
    servers = data["mcpServers"]
    assert set(servers) == {
        "cloudflare", "context7", "supermemory-docs", "linear",
        "google-sheets", "brave-search", "cbinsights", "recraft",
        "surplus-decisions", "supermemory",
    }
    assert servers["google-sheets"]["disabled"] is True
    assert not (set(servers) & mcp_mod.PLUGIN_MANAGED_SERVERS)
    # Antigravity-only keys: no `type`, `oauth`, `enabled`, `$schema`.
    assert "$schema" not in data
    allowed = {"command", "args", "env", "cwd", "url", "headers", "disabled"}
    for name, cfg in servers.items():
        assert set(cfg) <= allowed, f"{name}: {set(cfg) - allowed}"


def test_mcp_convert_drops_passthrough_env_and_wraps_file_secret():
    converted = mcp_mod.convert(
        {
            "figma": {"type": "local", "command": ["npx", "-y", "figma"], "env": {"FIGMA_API_KEY": "{env:FIGMA_API_KEY}"}},
            "brave-search": {"type": "local", "command": ["npx", "-y", "brave"], "environment": {"BRAVE_API_KEY": "{file:/secret}"}},
            "off": {"type": "remote", "url": "https://example.test", "enabled": False},
        },
        include_plugin_managed=True,
    )
    assert "env" not in converted["mcpServers"]["figma"]
    assert converted["mcpServers"]["brave-search"]["command"] == "antigravity/mcp-servers/brave_search.sh"
    assert converted["mcpServers"]["off"] == {"url": "https://example.test", "disabled": True}


def test_mcp_convert_excludes_plugin_managed_and_disables_default_disabled():
    converted = mcp_mod.convert(
        {
            "figma": {"type": "local", "command": ["npx", "-y", "figma"]},
            "mobbin": {"type": "remote", "url": "https://api.mobbin.com/mcp"},
            "paper": {"type": "remote", "url": "http://127.0.0.1:29979/mcp"},
            "comfy-cloud": {"type": "remote", "url": "https://cloud.comfy.org/mcp"},
            "google-sheets": {"type": "remote", "url": "https://sheetsmcp.googleapis.com/mcp/v1"},
            "linear": {"type": "remote", "url": "https://mcp.linear.app/mcp"},
        }
    )
    servers = converted["mcpServers"]
    assert "linear" in servers
    assert servers["google-sheets"] == {"url": "https://sheetsmcp.googleapis.com/mcp/v1", "disabled": True}
    for name in ("figma", "mobbin", "paper", "comfy-cloud"):
        assert name not in servers


def test_surplus_decisions_mcp_rpc_initialize_and_list():
    init = decisions_mcp.handle_rpc({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}})
    assert init["result"]["serverInfo"]["name"] == "surplus-decisions"
    listed = decisions_mcp.handle_rpc({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert [t["name"] for t in listed["result"]["tools"]] == ["decision"]


def test_surplus_decisions_question_builders_and_normalizers():
    qs = [
        {"name": "same", "type": "noul", "instructions": "Same?"},
        {"name": "cls", "type": "choice", "instructions": "Pick", "options": ["blocking", "advisory"]},
        {"name": "sev", "type": "score", "instructions": "Rate", "levels": ["low", "high"]},
    ]
    jev_q = decisions_mcp.build_jev_questions(qs)
    assert jev_q["cls"]["criteria"] == {"blocking": "blocking", "advisory": "advisory"}
    oa_q = decisions_mcp.build_openai_questions(qs)
    assert oa_q[0]["type"] == "predicate"
    assert oa_q[1]["choices"] == [{"value": "blocking"}, {"value": "advisory"}]

    norm_oa = decisions_mcp.normalize_openai(
        {
            "answers": [
                {"name": "same", "probability": 0.91},
                {"name": "cls", "choice": "blocking", "probabilities": [{"value": "blocking", "probability": 0.8}], "confidence": 0.8},
                {"name": "sev", "score": 1, "probabilities": [{"label": "high", "probability": 0.7}], "confidence": 0.7},
            ]
        },
        qs,
    )
    assert norm_oa[0]["probability"] == 0.91
    assert norm_oa[1]["choice"] == "blocking"
    assert norm_oa[2]["probabilities"] == {"high": 0.7}


def test_surplus_decisions_validates_bad_inputs():
    with pytest.raises(ValueError, match="Unknown decision model"):
        decisions_mcp.validate_params({"state": "s", "questions": [{"name": "a", "type": "noul", "instructions": "x"}], "model": "bad"})
    with pytest.raises(ValueError, match="needs options"):
        decisions_mcp.validate_params({"state": "s", "questions": [{"name": "a", "type": "choice", "instructions": "x"}]})


def test_supermemory_namespace_scoping_and_private_stripping(tmp_path, monkeypatch):
    monkeypatch.delenv("NO_MEMORY", raising=False)
    monkeypatch.delenv("SUPERMEMORY_CONTAINER_TAG", raising=False)
    home = tmp_path
    scribe = home / "Documents" / "code" / "ai-scribe" / "backend"
    wt = home / "Documents" / "code" / "ai-insurance-worktrees" / "feat-1"
    other = home / "Documents" / "code" / "unrelated"
    for p in (scribe, wt, other):
        p.mkdir(parents=True)

    assert supermemory_mcp.resolve_namespace([str(scribe)], home=home) == "ai-scribe"
    assert supermemory_mcp.resolve_namespace([str(wt)], home=home) == "ai-insurance"
    assert supermemory_mcp.resolve_namespace([str(other)], home=home) is None

    monkeypatch.setenv("NO_MEMORY", "1")
    assert supermemory_mcp.resolve_namespace([str(scribe)], home=home) is None

    assert supermemory_mcp.strip_private("keep <private>secret phi</private> this") == "keep  this"
