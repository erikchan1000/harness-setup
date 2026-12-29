"""Tests for antigravity/install.sh, merge_hooks.py, merge_settings.py, and SKILL.antigravity.md isolation."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent


@pytest.fixture
def sandbox(tmp_path):
    home = tmp_path / "home"
    cfg = tmp_path / "gemini-config"
    cli = tmp_path / "gemini-cli"
    home.mkdir()
    return home, cfg, cli


def run_installer(args, home, cfg=None, cli=None):
    env = {**os.environ, "HOME": str(home), "ANTIGRAVITY_SKIP_BUILD": "1"}
    if cfg is not None:
        env["ANTIGRAVITY_CONFIG_DIR"] = str(cfg)
    else:
        env.pop("ANTIGRAVITY_CONFIG_DIR", None)
    if cli is not None:
        env["ANTIGRAVITY_CLI_DIR"] = str(cli)
    else:
        env.pop("ANTIGRAVITY_CLI_DIR", None)
    return subprocess.run(args, cwd=REPO, env=env, capture_output=True, text=True, check=True)


def assert_antigravity_layout(cfg: Path, cli: Path):
    for p in (REPO / "antigravity" / "agents").glob("*.md"):
        link = cfg / "agents" / p.name
        assert link.is_symlink() and link.resolve() == p.resolve()

    agents_md = cfg / "AGENTS.md"
    assert agents_md.is_symlink() and agents_md.resolve() == (REPO / "antigravity" / "AGENTS.md").resolve()

    plain = cfg / "skills" / "poteto-workflows"
    assert plain.is_symlink() and plain.resolve() == (REPO / "skills" / "poteto-workflows").resolve()

    for plugin in ("game-art", "design-ui", "mobile-ios", "healthcare", "supabase-pack", "quant"):
        link = cfg / "plugins" / plugin
        assert link.is_symlink() and link.resolve() == (REPO / "antigravity" / "plugins" / plugin).resolve(), plugin

    for adapted in ("create-harness", "pr-review", "reputable-design-system", "skill-creator", "skillsmp-discovery", "thermo-nuclear-code-quality-review"):
        copy = cfg / "skills" / adapted
        assert copy.is_dir() and not copy.is_symlink(), adapted
        assert (copy / "SKILL.md").read_text() == (REPO / "skills" / adapted / "SKILL.antigravity.md").read_text(), adapted
        assert not (copy / "SKILL.antigravity.md").exists(), adapted
        assert not (copy / "SKILL.omp.md").exists(), adapted
        assert not list(copy.rglob("__pycache__")), adapted

    mcp = json.loads((cfg / "mcp_config.json").read_text())
    assert "surplus-decisions" in mcp["mcpServers"]
    assert "supermemory" in mcp["mcpServers"]
    assert "linear" in mcp["mcpServers"]
    assert mcp["mcpServers"]["brave-search"]["command"] == str((REPO / "antigravity/mcp-servers/brave_search.sh").resolve())

    hooks = json.loads((cfg / "hooks.json").read_text())
    assert "harness-policy-guard" in hooks
    assert "harness-supermemory" in hooks
    cmd = hooks["harness-policy-guard"]["PreToolUse"][0]["hooks"][0]["command"]
    assert str((REPO / "antigravity/hooks/policy_guard.py").resolve()) in cmd

    settings = json.loads((cli / "settings.json").read_text())
    assert "command(codegraph init *)" in settings["permissions"]["deny"]


def test_full_install_and_idempotent_rerun(sandbox):
    home, cfg, cli = sandbox
    run_installer(["bash", "install.sh", "--antigravity"], home, cfg, cli)
    assert_antigravity_layout(cfg, cli)
    assert not (home / ".gemini").exists()

    first_mcp = (cfg / "mcp_config.json").read_text()
    first_hooks = (cfg / "hooks.json").read_text()
    first_settings = (cli / "settings.json").read_text()

    run_installer(["bash", "install.sh", "--agy"], home, cfg, cli)
    assert (cfg / "mcp_config.json").read_text() == first_mcp
    assert (cfg / "hooks.json").read_text() == first_hooks
    assert (cli / "settings.json").read_text() == first_settings
    assert not list(cfg.glob("*.bak-*"))
    assert not list(cli.glob("*.bak-*"))


def test_install_preserves_existing_user_mcp_hooks_and_settings(sandbox):
    home, cfg, cli = sandbox
    cfg.mkdir(parents=True)
    cli.mkdir(parents=True)
    (cfg / "mcp_config.json").write_text(json.dumps({"mcpServers": {"mine": {"url": "https://mine.test"}, "linear": {"url": "https://custom.linear"}}}))
    (cfg / "hooks.json").write_text(json.dumps({"user-hook": {"Stop": [{"type": "command", "command": "echo hi"}]}}))
    (cli / "settings.json").write_text(json.dumps({"trustedWorkspaces": ["/Users/me"], "permissions": {"deny": ["command(rm -rf *)"]}}))

    run_installer(["bash", "antigravity/install.sh"], home, cfg, cli)

    mcp = json.loads((cfg / "mcp_config.json").read_text())["mcpServers"]
    assert mcp["mine"] == {"url": "https://mine.test"}
    assert mcp["linear"] == {"url": "https://custom.linear"}
    assert "cloudflare" in mcp

    hooks = json.loads((cfg / "hooks.json").read_text())
    assert "user-hook" in hooks and "harness-policy-guard" in hooks

    settings = json.loads((cli / "settings.json").read_text())
    assert settings["trustedWorkspaces"] == ["/Users/me"]
    assert settings["permissions"]["deny"][:3] == [
        "command(codegraph init *)",
        "command(codegraph index *)",
        "command(codegraph uninit *)",
    ]
    assert "command(rm -rf *)" in settings["permissions"]["deny"]


def test_install_handles_empty_zero_byte_mcp_config(sandbox):
    home, cfg, cli = sandbox
    cfg.mkdir(parents=True)
    (cfg / "mcp_config.json").write_text("")
    run_installer(["bash", "antigravity/install.sh"], home, cfg, cli)
    assert_antigravity_layout(cfg, cli)
    assert not list(cfg.glob("mcp_config.json.bak-*"))


def test_opencode_and_omp_installers_hide_skill_antigravity_md(sandbox):
    home, _, _ = sandbox
    omp_dir = home.parent / "omp-agent"
    env_oc = {**os.environ, "HOME": str(home)}
    subprocess.run(["bash", "install.sh"], cwd=REPO, env=env_oc, check=True, capture_output=True)
    for adapted in ("create-harness", "pr-review", "reputable-design-system"):
        target = home / ".config/opencode/skills" / adapted
        assert not (target / "SKILL.antigravity.md").exists(), adapted
        assert not (target / "SKILL.omp.md").exists(), adapted

    env_omp = {**os.environ, "HOME": str(home), "PI_CODING_AGENT_DIR": str(omp_dir), "OMP_SKIP_BUILD": "1"}
    subprocess.run(["bash", "omp/install.sh"], cwd=REPO, env=env_omp, check=True, capture_output=True)
    for adapted in ("create-harness", "pr-review", "reputable-design-system"):
        target = omp_dir / "skills" / adapted
        assert not (target / "SKILL.antigravity.md").exists(), adapted


def test_agy_plugin_validate_accepts_installed_bundle(sandbox):
    """Run Antigravity's real CLI validator over the installed agents, skills, hooks, and MCP config."""
    home, cfg, cli = sandbox
    run_installer(["bash", "antigravity/install.sh"], home, cfg, cli)
    (cfg / "plugin.json").write_text(
        json.dumps({"name": "t", "version": "1.0.0", "description": "Test"})
    )
    (cfg / "rules").mkdir()
    (cfg / "rules" / "AGENTS.md").write_text((cfg / "AGENTS.md").read_text())
    proc = subprocess.run(["agy", "plugin", "validate", str(cfg), "--json"], capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    report = json.loads(proc.stdout)
    expected_agents = len(list((REPO / "antigravity" / "agents").glob("*.md")))
    expected_skills = sum(1 for d in (REPO / "skills").iterdir() if d.is_dir())
    expected_mcp = len(json.loads((REPO / "antigravity" / "mcp_config.json").read_text())["mcpServers"])
    assert report["components"]["agents"] == expected_agents
    assert report["components"]["skills"] == expected_skills
    assert report["components"]["mcpServers"] == expected_mcp
    assert report["components"]["hooks"] == 2
    # Only the expected AGENTS.md root warning (since we also copied it to rules/) and optional logo note.
    non_root_warnings = [
        f for f in report.get("findings", [])
        if f["severity"] in ("error", "warning") and f.get("file") != "AGENTS.md"
    ]
    assert non_root_warnings == [], non_root_warnings
