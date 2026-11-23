"""Tests for omp/surplus.py: catalog -> omp models.yml mapping and the merge.

Offline: the live catalog is never fetched here (`surplus.py check` does that).
"""

import sys
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "omp"))
import surplus  # noqa: E402


def row(**over):
    base = {
        "id": "m1",
        "name": "Model One",
        "context_length": 200000,
        "architecture": {"input_modalities": ["text"], "output_modalities": ["text"]},
        "pricing": {
            "prompt": "0.0000030000",
            "completion": "0.0000150000",
            "input_cache_read": "0.0000003000",
            "input_cache_write": "0.0000037500",
        },
        "top_provider": {"max_completion_tokens": 64000},
        "supported_features": ["streaming", "tools"],
    }
    base.update(over)
    return base


def test_pricing_is_converted_from_per_token_to_per_million():
    cost = surplus.model_entry(row())["cost"]
    assert cost == {"input": 3.0, "output": 15.0, "cacheRead": 0.3, "cacheWrite": 3.75}


def test_missing_cache_pricing_is_zero():
    pricing = {"prompt": "0.0000001", "completion": "0.0000002"}
    cost = surplus.model_entry(row(pricing=pricing))["cost"]
    assert cost == {"input": 0.1, "output": 0.2, "cacheRead": 0.0, "cacheWrite": 0.0}


def test_max_tokens_is_clamped_to_context_window():
    entry = surplus.model_entry(row(context_length=100000, top_provider={"max_completion_tokens": 128000}))
    assert entry["contextWindow"] == 100000
    assert entry["maxTokens"] == 100000


@pytest.mark.parametrize(
    "features, modalities, expected",
    [
        (["tools"], ["text"], ["text"]),
        (["tools", "vision"], ["text"], ["text", "image"]),  # catalog flags vision only in features
        (["tools"], ["text", "image"], ["text", "image"]),  # ... or only in input_modalities
    ],
)
def test_image_input_comes_from_vision_feature_or_input_modalities(features, modalities, expected):
    entry = surplus.model_entry(
        row(supported_features=features, architecture={"input_modalities": modalities, "output_modalities": ["text"]})
    )
    assert entry["input"] == expected


def test_reasoning_and_tool_support_follow_declared_features():
    assert surplus.model_entry(row(supported_features=["tools", "reasoning"]))["reasoning"] is True
    with_tools = surplus.model_entry(row(supported_features=["tools"]))
    assert with_tools["reasoning"] is False
    assert "supportsTools" not in with_tools
    # No `tools` feature: omp must not send native tool calls.
    assert surplus.model_entry(row(supported_features=["streaming"]))["supportsTools"] is False


@pytest.mark.parametrize(
    "over, chat",
    [
        ({}, True),
        ({"context_length": 0}, False),  # transcription rows: text output, no context
        ({"architecture": {"input_modalities": ["text"], "output_modalities": ["video"]}}, False),
        ({"architecture": {"input_modalities": ["text"], "output_modalities": ["image"]}}, False),
        ({"architecture": {"input_modalities": ["text"], "output_modalities": ["embedding"]}}, False),
        ({"architecture": {"input_modalities": ["text"], "output_modalities": ["decisions"]}}, False),
    ],
)
def test_only_chat_rows_are_emitted(over, chat):
    assert surplus.is_chat(row(**over)) is chat


def test_render_sorts_by_id_and_rejects_duplicates():
    models = surplus.chat_models([row(id="b"), row(id="a")])
    assert [m["id"] for m in models] == ["a", "b"]
    with pytest.raises(ValueError, match="duplicate"):
        surplus.render(surplus.chat_models([row(id="a"), row(id="a")]))


def test_rendered_fragment_declares_surplus_provider_without_a_secret():
    fragment = yaml.safe_load(surplus.render(surplus.chat_models([row()])))
    provider = fragment["providers"]["surplus"]
    assert provider["baseUrl"] == "https://api.surplusintelligence.ai/v1"
    assert provider["api"] == "openai-completions"
    # Resolved by command at request time; the literal key must never be written.
    assert provider["apiKey"].startswith("!")
    assert [m["id"] for m in provider["models"]] == ["m1"]


def test_committed_fragment_is_well_formed():
    provider = yaml.safe_load((REPO / "omp" / "models.fragment.yml").read_text())["providers"]["surplus"]
    ids = [m["id"] for m in provider["models"]]
    assert ids == sorted(set(ids))
    for m in provider["models"]:
        assert 0 < m["maxTokens"] <= m["contextWindow"], m["id"]


def test_merge_replaces_surplus_whole_and_keeps_other_providers():
    fragment = {"providers": {"surplus": {"baseUrl": "u", "models": [{"id": "new"}]}}}
    current = {
        "providers": {
            "anthropic": {"apiKey": "k"},
            "surplus": {"baseUrl": "old", "models": [{"id": "old"}, {"id": "new"}]},
        },
        "other": 1,
    }
    merged, changes = surplus.merge(fragment, current)
    assert merged["providers"]["anthropic"] == {"apiKey": "k"}
    assert merged["providers"]["surplus"] == fragment["providers"]["surplus"]
    assert merged["other"] == 1
    assert changes == ["providers.surplus: 1 models (+0 -1)"]
    assert current["providers"]["surplus"]["baseUrl"] == "old"  # input not mutated


def test_merge_is_idempotent():
    fragment = {"providers": {"surplus": {"baseUrl": "u", "models": [{"id": "a"}]}}}
    merged, _ = surplus.merge(fragment, {})
    again, changes = surplus.merge(fragment, merged)
    assert again == merged
    assert changes == []


def test_merge_cli_creates_backs_up_and_rejects_non_mapping(tmp_path):
    fragment = tmp_path / "frag.yml"
    fragment.write_text(yaml.safe_dump({"providers": {"surplus": {"baseUrl": "u", "models": [{"id": "a"}]}}}))
    target = tmp_path / "models.yml"
    assert surplus.merge_into(fragment, target) == 0
    assert yaml.safe_load(target.read_text())["providers"]["surplus"]["models"] == [{"id": "a"}]

    target.write_text(yaml.safe_dump({"providers": {"anthropic": {"apiKey": "k"}}}))
    surplus.merge_into(fragment, target)
    assert len(list(tmp_path.glob("models.yml.bak-*"))) == 1
    assert yaml.safe_load(target.read_text())["providers"]["anthropic"] == {"apiKey": "k"}

    target.write_text("- not\n- a mapping\n")
    with pytest.raises(ValueError, match="mapping"):
        surplus.merge_into(fragment, target)
    assert target.read_text() == "- not\n- a mapping\n"
