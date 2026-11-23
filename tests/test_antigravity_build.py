"""Tests for antigravity/build.py: freshness, frontmatter, tools, schemas, and residue."""
import importlib.util
import json
import re
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("antigravity_build", REPO / "antigravity" / "build.py")
build = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build)

AGY = REPO / "antigravity"
LEFTOVER = re.compile(r"Task\(|task_id|subagent_type|SendMessage|opencode|todowrite|Agent tool|(?i:scratchpad)|plan/")
VALID_MODELS = {"pro", "flash", "flash_lite", "inherit"}
VALID_TOOLS = set(build.BASE_TOOLS) | set(build.ORCHESTRATION_TOOLS)


def frontmatter(path: Path) -> dict:
    return yaml.safe_load(path.read_text().split("---\n")[1])


def agent_docs() -> dict[str, dict]:
    return {p.stem: frontmatter(p) for p in sorted((AGY / "agents").glob("*.md"))}


def test_generated_files_are_current():
    outputs = build.render_all()
    stale = [str(p.relative_to(REPO)) for p, text in outputs.items() if not p.exists() or p.read_text() != text]
    assert not stale, f"out of date, run `python3 antigravity/build.py`: {stale}"
    assert build.main(["--check"]) == 0


def test_no_orphaned_antigravity_agents():
    expected = {p.name for p in (REPO / "agents").glob("*.md")}
    actual = {p.name for p in (AGY / "agents").glob("*.md")}
    assert actual == expected


def test_frontmatter_and_model_tiers_match_roles_yaml():
    docs = agent_docs()
    roles_yaml = yaml.safe_load((REPO / "roles.yaml").read_text())["agents"]
    for name, fm in docs.items():
        assert fm["name"] == name
        assert fm["description"].strip()
        assert fm["subagent"] is True
        assert fm["mainAgent"] is False
        assert fm["model"] in VALID_MODELS, f"{name}: {fm['model']}"
        if name in roles_yaml:
            assert fm["model"] == build.ROLE_TO_TIER[roles_yaml[name]], name
        else:
            assert fm["model"] == "inherit", name
        assert set(fm["tools"]) <= VALID_TOOLS, name
        assert "send_message" in fm["tools"], name
        assert "ask_question" not in fm["tools"], name


def test_structured_agents_reference_their_schema_files():
    for agent, schema in build.OUTPUT_SCHEMAS.items():
        text = (AGY / "agents" / f"{agent}.md").read_text()
        assert f"schemas/{schema}.schema.json" in text, agent
        assert (REPO / "skills" / "create-harness" / "schemas" / f"{schema}.schema.json").is_file()


def test_only_pipeline_has_orchestration_tools_and_no_edit_tools():
    docs = agent_docs()
    for name, fm in docs.items():
        tools = set(fm["tools"])
        if name == "harness-pipeline":
            assert set(build.ORCHESTRATION_TOOLS) <= tools
            assert not (tools & {"edit_file", "write_file"})
        else:
            assert not (tools & set(build.ORCHESTRATION_TOOLS)), name


def test_read_only_agents_omit_edit_tools():
    docs = agent_docs()
    for name in ("harness-research", "harness-debug", "harness-review", "hipaa-privacy-reviewer"):
        tools = set(docs[name]["tools"])
        assert not (tools & {"edit_file", "write_file"}), name
    # harness-recovery writes revised prompt files to <scratch>/prompts/, never edits code.
    rec_tools = set(docs["harness-recovery"]["tools"])
    assert "write_file" in rec_tools and "edit_file" not in rec_tools
    assert "search_web" not in set(docs["scribe-test-engineer"]["tools"])
    assert "pr-review" in docs["harness-review"].get("skills", [])


def test_agents_md_under_24kb_limit_and_has_principles_and_routing():
    raw = (AGY / "AGENTS.md").read_text()
    assert len(raw.encode("utf-8")) <= 24000
    assert "# Global engineering principles" in raw
    assert "# Strength-based model routing" in raw
    assert "invoke_subagent" in raw and "run_workflow" in raw
    assert not re.search(r"claude-|opus|sonnet|haiku", raw, re.I)


def test_no_opencode_mechanics_left_in_agents_or_routing():
    for path in (AGY / "agents").glob("*.md"):
        _, _, body = path.read_text().split("---\n", 2)
        fm = frontmatter(path)
        assert not LEFTOVER.search(body), path.name
        assert not LEFTOVER.search(fm["description"]), path.name
    assert not LEFTOVER.search((AGY / "AGENTS.md").read_text())


def test_policy_matches_omp_policy_semantics():
    agy_pol = json.loads((AGY / "policy.json").read_text())
    omp_pol = json.loads((REPO / "omp" / "extension" / "policy.json").read_text())
    assert agy_pol["mcp"]["servers"] == omp_pol["mcp"]["servers"]
    assert agy_pol["mcp"]["agents"] == omp_pol["mcp"]["agents"]
    assert agy_pol["mcp"]["mainOnlyServers"] == list(build.MAIN_ONLY_MCP_SERVERS)
    assert agy_pol["spawn"] == omp_pol["spawn"]
    assert "task" not in agy_pol
    assert agy_pol["models"] == {
        "deny": ["carbon"],
        "requireSwarmModel": "coordinator",
        "denyWorkflowTiers": ["pro"],
    }


def test_no_custom_agent_uses_pro_tier():
    docs = agent_docs()
    for name, fm in docs.items():
        assert fm["model"] != "pro", f"{name} must use inherit or flash, never server-mapped pro"
    assert docs["deep-reasoner"]["model"] == "inherit"
    assert docs["harness-research"]["model"] == "inherit"
    assert docs["harness-test"]["model"] == "inherit"
    assert docs["coder"]["model"] == "flash"
    assert docs["harness-impl"]["model"] == "flash"
    assert docs["harness-pipeline"]["model"] == "flash"


def test_settings_fragment_has_codegraph_denies_and_show_thinking():
    frag = json.loads((AGY / "settings.fragment.json").read_text())
    assert frag["showThinking"] is False
    assert frag["permissions"]["deny"] == [
        "command(codegraph init *)",
        "command(codegraph index *)",
        "command(codegraph uninit *)",
    ]
