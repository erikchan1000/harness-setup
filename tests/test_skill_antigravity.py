"""Guards for the Antigravity-native skills (SKILL.antigravity.md)."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CREATE_HARNESS = ROOT / "skills" / "create-harness" / "SKILL.antigravity.md"

FORBIDDEN_IN_CREATE_HARNESS = [
    "local://",
    "agent://",
    "history://",
    "skill://",
    "xd://propose",
    "omp config get",
    "/modelpreset",
    "workpool()",
    "plan/findings",
    "plan/pipelines",
    "plan/objective",
    "plan/scratch",
    "plan/prompts",
    "plan/report",
    "subagent_type",
    "task_id",
    "Task(",
    "${CLAUDE_SKILL_DIR}",
    "todowrite",
    ".config/opencode",
]

ADAPTED_SKILLS = [
    "create-harness",
    "pr-review",
    "reputable-design-system",
    "skill-creator",
    "skillsmp-discovery",
    "thermo-nuclear-code-quality-review",
]


@pytest.mark.parametrize("skill", ADAPTED_SKILLS)
def test_adapted_skill_frontmatter_and_24kb_body_limit(skill):
    path = ROOT / "skills" / skill / "SKILL.antigravity.md"
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n"), skill
    _, fm, body = text.split("---\n", 2)
    assert re.search(rf"^name: {re.escape(skill)}$", fm, re.M), skill
    assert re.search(r"^description:", fm, re.M), skill
    assert len(body.encode("utf-8")) <= 24000, f"{skill} body exceeds Antigravity 24KB limit"


@pytest.mark.parametrize("needle", FORBIDDEN_IN_CREATE_HARNESS)
def test_no_omp_or_opencode_residue_in_create_harness(needle):
    assert needle not in CREATE_HARNESS.read_text(encoding="utf-8")


def test_create_harness_uses_antigravity_primitives_and_verify_at_end():
    text = re.sub(r"\s+", " ", CREATE_HARNESS.read_text(encoding="utf-8"))
    for prim in ("run_workflow", "invoke_subagent", "send_message", "transcript.jsonl", "workspace=\"branch\"", "VERIFY-AT-END"):
        assert prim in text, prim
    assert "Subagents NEVER run anything that compiles, type-checks, lints, builds or executes tests" in text
    assert "ONCE at the end" in text
    assert not re.search(r"\b(claude-(?:opus|sonnet|haiku)|opus|sonnet|haiku|gemini-\d)\b", text, re.I)


def test_create_harness_mentioned_schemas_exist():
    names = set(re.findall(r"[\w-]+\.schema\.json", CREATE_HARNESS.read_text(encoding="utf-8")))
    assert names == {
        "findings.schema.json",
        "pipeline-verdict.schema.json",
        "review-verdict.schema.json",
        "recovery.schema.json",
    }
    for name in names:
        assert (ROOT / "skills" / "create-harness" / "schemas" / name).is_file(), name
