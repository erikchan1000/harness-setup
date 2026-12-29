"""Tests for antigravity/hooks/policy_guard.py and supermemory_hook.py."""
import importlib.util
import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, REPO / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


policy_guard = _load("policy_guard", "antigravity/hooks/policy_guard.py")
sm_hook = _load("supermemory_hook", "antigravity/hooks/supermemory_hook.py")


def test_policy_guard_blocks_codegraph_index_commands():
    for cmd in ("codegraph init", "codegraph index .", "cd /repo && codegraph uninit", "/usr/local/bin/codegraph index --force"):
        res = policy_guard.evaluate({"toolCall": {"name": "run_command", "args": {"CommandLine": cmd}}})
        assert res["decision"] == "deny", cmd
    for ok in ("codegraph status", "echo 'codegraph index'", "git status"):
        res = policy_guard.evaluate({"toolCall": {"name": "run_command", "args": {"CommandLine": ok}}})
        assert res["decision"] == "allow", ok


def test_policy_guard_enforces_restricted_spawn_on_invoke_and_workflow():
    policy = json.loads((REPO / "antigravity" / "policy.json").read_text())
    for leaf in ("harness-impl", "harness-test", "harness-debug"):
        leaf_args = {"TypeName": leaf}
        if leaf == "harness-impl":
            leaf_args["Model"] = "Gemini Helium (High)"
        denied = policy_guard.evaluate({"toolCall": {"name": "invoke_subagent", "args": leaf_args}}, policy)
        assert denied["decision"] == "deny", leaf
        allowed = policy_guard.evaluate(
            {"agentName": "harness-pipeline", "toolCall": {"name": "invoke_subagent", "args": leaf_args}},
            policy,
        )
        assert allowed["decision"] == "allow", leaf

        wf_denied = policy_guard.evaluate(
            {"toolCall": {"name": "run_workflow", "args": {"Script": f'await agent("x", type_name="{leaf}")'}}},
            policy,
        )
        assert wf_denied["decision"] == "deny", leaf
        wf_allowed = policy_guard.evaluate(
            {
                "agentName": "harness-pipeline",
                "toolCall": {"name": "run_workflow", "args": {"Script": f'await agent("x", type_name="{leaf}")'}},
            },
            policy,
        )
        assert wf_allowed["decision"] == "allow", leaf

    # Main orchestrator may spawn harness-research and harness-pipeline (fast-tier agents with explicit Helium).
    for top in ("harness-research", "harness-pipeline", "harness-review", "harness-recovery", "coder"):
        top_args = {"TypeName": top}
        if top in ("harness-pipeline", "coder"):
            top_args["Model"] = "Gemini Helium (High)"
        ok = policy_guard.evaluate({"toolCall": {"name": "invoke_subagent", "args": top_args}}, policy)
        assert ok["decision"] == "allow", top


def test_policy_guard_enforces_per_agent_mcp_scoping():
    policy = json.loads((REPO / "antigravity" / "policy.json").read_text())
    # Main session keeps all servers (including write/spend-capable ones).
    main_ok = policy_guard.evaluate({"toolCall": {"name": "mcp__stripe_create_customer", "args": {}}}, policy)
    assert main_ok["decision"] == "allow"
    main_dispatch_ok = policy_guard.evaluate(
        {"toolCall": {"name": "call_mcp_tool", "args": {"ServerName": "stripe", "ToolName": "create_customer"}}},
        policy,
    )
    assert main_dispatch_ok["decision"] == "allow"

    # Subagent harness-impl may call paper/context7/dart/playwright/codegraph/brave-search, NOT linear or stripe.
    for allowed_tool in ("mcp__paper_write_html", "mcp__context7_query_docs", "mcp_dart_analyze", "mcp__brave_search_web"):
        res = policy_guard.evaluate(
            {"agentName": "harness-impl", "toolCall": {"name": allowed_tool, "args": {}}}, policy
        )
        assert res["decision"] == "allow", allowed_tool
    for allowed_srv in ("paper", "context7", "dart", "brave-search"):
        res = policy_guard.evaluate(
            {"agentName": "harness-impl", "toolCall": {"name": "call_mcp_tool", "args": {"ServerName": allowed_srv, "ToolName": "x"}}},
            policy,
        )
        assert res["decision"] == "allow", allowed_srv
    for denied_tool in ("mcp__linear_create_issue", "mcp__stripe_charge", "mcp__cloudflare_deploy"):
        res = policy_guard.evaluate(
            {"agentName": "harness-impl", "toolCall": {"name": denied_tool, "args": {}}}, policy
        )
        assert res["decision"] == "deny", denied_tool
    for denied_srv in ("linear", "stripe", "cloudflare"):
        res = policy_guard.evaluate(
            {"agentName": "harness-impl", "toolCall": {"name": "call_mcp_tool", "args": {"ServerName": denied_srv, "ToolName": "x"}}},
            policy,
        )
        assert res["decision"] == "deny", denied_srv

    # Unlisted subagents (/swarm workers, /teamwork agents, built-in research/self):
    # allow all dev/read MCP servers + comfy-cloud, block remaining mainOnlyServers, allow unscoped servers.
    for dev_srv in ("linear", "paper", "brave-search", "codegraph", "context7", "dart", "playwright", "chrome-devtools", "mobbin", "rive", "lottiefiles", "comfy-cloud"):
        for caller_payload in (
            {"isSubagent": True, "agentName": "research"},
            {"isSubagent": True, "agentName": "teamwork"},
            {"isSubagent": True},
        ):
            res = policy_guard.evaluate(
                {**caller_payload, "toolCall": {"name": "call_mcp_tool", "args": {"ServerName": dev_srv, "ToolName": "x"}}},
                policy,
            )
            assert res["decision"] == "allow", (caller_payload, dev_srv)

    for spend_srv in ("stripe", "telnyx", "cloudflare", "google-sheets", "cbinsights", "figma", "recraft"):
        res = policy_guard.evaluate(
            {"isSubagent": True, "agentName": "research", "toolCall": {"name": "call_mcp_tool", "args": {"ServerName": spend_srv, "ToolName": "x"}}},
            policy,
        )
        assert res["decision"] == "deny", spend_srv
        assert "main session" in res["reason"]

    unlisted_unscoped = policy_guard.evaluate(
        {"isSubagent": True, "agentName": "research", "toolCall": {"name": "call_mcp_tool", "args": {"ServerName": "surplus-decisions", "ToolName": "decision"}}},
        policy,
    )
    assert unlisted_unscoped["decision"] == "allow"


def test_policy_guard_resolves_caller_and_enforces_max_recursion_depth_3(tmp_path):
    policy = json.loads((REPO / "antigravity" / "policy.json").read_text())
    brain = tmp_path / "brain"

    def write_tr(cid: str, lines: list[dict]) -> Path:
        p = brain / cid / ".system_generated" / "logs" / "transcript.jsonl"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("\n".join(json.dumps(x) for x in lines) + "\n")
        return p

    # Depth 0 (main) spawns depth 1 (harness-pipeline)
    write_tr(
        "main-0",
        [
            {"step_index": 0, "source": "USER_EXPLICIT", "type": "USER_INPUT", "content": "Go"},
            {
                "step_index": 1,
                "source": "MODEL",
                "type": "PLANNER_RESPONSE",
                "tool_calls": [
                    {"name": "read_file", "args": {"Path": '"/a"'}},
                    {"name": "invoke_subagent", "args": {"TypeName": '"harness-pipeline"', "Role": '"Pipe"'}},
                ],
            },
            {"step_index": 2, "source": "MODEL", "type": "GENERIC", "content": "file content"},
            {"step_index": 3, "source": "MODEL", "type": "GENERIC", "content": 'Created:\n{"conversationId": "pipe-1"}'},
        ],
    )
    pipe_tr = write_tr(
        "pipe-1",
        [
            {"step_index": 0, "source": "SYSTEM", "type": "SYSTEM_MESSAGE", "content": "[Message] sender=main-0 run F01"},
            {
                "step_index": 1,
                "source": "MODEL",
                "type": "PLANNER_RESPONSE",
                "tool_calls": [{"name": "invoke_subagent", "args": {"TypeName": '"harness-impl"', "Role": '"Impl"'}}],
            },
            {"step_index": 2, "source": "MODEL", "type": "GENERIC", "content": 'Created:\n{"conversationId": "impl-2"}'},
        ],
    )
    impl_tr = write_tr(
        "impl-2",
        [
            {"step_index": 0, "source": "SYSTEM", "type": "SYSTEM_MESSAGE", "content": "[Message] sender=pipe-1 impl"},
            {
                "step_index": 1,
                "source": "MODEL",
                "type": "PLANNER_RESPONSE",
                "tool_calls": [{"name": "invoke_subagent", "args": {"TypeName": '"coder"', "Role": '"Slice"'}}],
            },
            {"step_index": 2, "source": "MODEL", "type": "GENERIC", "content": 'Created:\n{"conversationId": "leaf-3"}'},
        ],
    )
    leaf_tr = write_tr(
        "leaf-3",
        [{"step_index": 0, "source": "SYSTEM", "type": "SYSTEM_MESSAGE", "content": "[Message] sender=impl-2 leaf"}],
    )

    # Depth 1 (harness-pipeline) spawns depth 2 (harness-debug) -> allowed
    res = policy_guard.evaluate(
        {
            "conversationId": "pipe-1",
            "transcriptPath": str(pipe_tr),
            "toolCall": {"name": "invoke_subagent", "args": {"TypeName": "harness-debug"}},
        },
        policy,
    )
    assert res["decision"] == "allow"

    # Depth 2 (harness-impl) spawns depth 3 (coder / run_workflow) -> allowed with explicit Helium!
    assert (
        policy_guard.evaluate(
            {
                "conversationId": "impl-2",
                "transcriptPath": str(impl_tr),
                "toolCall": {"name": "invoke_subagent", "args": {"TypeName": "coder", "Model": "Gemini Helium (High)"}},
            },
            policy,
        )["decision"]
        == "allow"
    )
    assert (
        policy_guard.evaluate(
            {
                "conversationId": "impl-2",
                "transcriptPath": str(impl_tr),
                "toolCall": {"name": "run_workflow", "args": {"Script": 'await agent("x", type_name="coder", model="flash")'}},
            },
            policy,
        )["decision"]
        == "allow"
    )

    # harness-pipeline is allowed `paper`, denied `linear` via call_mcp_tool
    assert (
        policy_guard.evaluate(
            {
                "conversationId": "pipe-1",
                "transcriptPath": str(pipe_tr),
                "toolCall": {"name": "call_mcp_tool", "args": {"ServerName": "paper", "ToolName": "get_basic_info"}},
            },
            policy,
        )["decision"]
        == "allow"
    )
    assert (
        policy_guard.evaluate(
            {
                "conversationId": "pipe-1",
                "transcriptPath": str(pipe_tr),
                "toolCall": {"name": "call_mcp_tool", "args": {"ServerName": "linear", "ToolName": "list_issues"}},
            },
            policy,
        )["decision"]
        == "deny"
    )

    # Depth 3 (leaf-3) CAN spawn depth 4; depth 4 (leaf-4) cannot spawn depth 5 via invoke_subagent or run_workflow
    assert (
        policy_guard.evaluate(
            {
                "conversationId": "leaf-3",
                "transcriptPath": str(leaf_tr),
                "toolCall": {"name": "invoke_subagent", "args": {"TypeName": "research"}},
            },
            policy,
        )["decision"]
        == "allow"
    )
    write_tr(
        "leaf-3",
        [
            {"step_index": 0, "source": "SYSTEM", "type": "SYSTEM_MESSAGE", "content": "[Message] sender=impl-2 leaf"},
            {
                "step_index": 1,
                "source": "MODEL",
                "type": "PLANNER_RESPONSE",
                "tool_calls": [{"name": "invoke_subagent", "args": {"TypeName": '"coder"', "Role": '"Deep"'}}],
            },
            {"step_index": 2, "source": "MODEL", "type": "GENERIC", "content": '{"conversationId":  "leaf-4"}'},
        ],
    )
    leaf4_tr = write_tr(
        "leaf-4",
        [{"step_index": 0, "source": "SYSTEM", "type": "SYSTEM_MESSAGE", "content": "[Message] sender=leaf-3 deep"}],
    )
    deep_invoke = policy_guard.evaluate(
        {
            "conversationId": "leaf-4",
            "transcriptPath": str(leaf4_tr),
            "toolCall": {"name": "invoke_subagent", "args": {"TypeName": "research"}},
        },
        policy,
    )
    assert deep_invoke["decision"] == "deny"
    assert "maxRecursionDepth 4" in deep_invoke["reason"]

    deep_workflow = policy_guard.evaluate(
        {
            "conversationId": "leaf-4",
            "transcriptPath": str(leaf4_tr),
            "toolCall": {"name": "run_workflow", "args": {"Script": 'await agent("x", model="flash")'}},
        },
        policy,
    )
    assert deep_workflow["decision"] == "deny"
    assert "maxRecursionDepth 4" in deep_workflow["reason"]

    # /teamwork shell frames (`teamwork`, `teamwork_orchestrator`) are transparent to depth:
    # main(0) -> teamwork(0*) -> teamwork_orchestrator(0*) -> teamwork_worker(1) -> coder(2) -> research(3)
    write_tr(
        "tw-main",
        [
            {"step_index": 0, "source": "USER_EXPLICIT", "type": "USER_INPUT", "content": "/teamwork"},
            {
                "step_index": 1,
                "source": "MODEL",
                "type": "PLANNER_RESPONSE",
                "tool_calls": [{"name": "invoke_subagent", "args": {"TypeName": '"teamwork"', "Role": '"TW"'}}],
            },
            {"step_index": 2, "source": "MODEL", "type": "GENERIC", "content": '{"conversationId":  "tw-root"}'},
        ],
    )
    write_tr(
        "tw-root",
        [
            {"step_index": 0, "source": "SYSTEM", "type": "SYSTEM_MESSAGE", "content": "[Message] sender=tw-main go"},
            {
                "step_index": 1,
                "source": "MODEL",
                "type": "PLANNER_RESPONSE",
                "tool_calls": [{"name": "invoke_subagent", "args": {"TypeName": '"teamwork_orchestrator"', "Role": '"Orch"'}}],
            },
            {"step_index": 2, "source": "MODEL", "type": "GENERIC", "content": '{"conversationId":  "tw-orch"}'},
        ],
    )
    write_tr(
        "tw-orch",
        [
            {"step_index": 0, "source": "SYSTEM", "type": "SYSTEM_MESSAGE", "content": "[Message] sender=tw-root orch"},
            {
                "step_index": 1,
                "source": "MODEL",
                "type": "PLANNER_RESPONSE",
                "tool_calls": [{"name": "invoke_subagent", "args": {"TypeName": '"teamwork_worker"', "Role": '"W1"'}}],
            },
            {"step_index": 2, "source": "MODEL", "type": "GENERIC", "content": '{"conversationId": "tw-w1"}'},
        ],
    )
    tw_w1 = write_tr(
        "tw-w1",
        [
            {"step_index": 0, "source": "SYSTEM", "type": "SYSTEM_MESSAGE", "content": "[Message] sender=tw-orch work"},
            {
                "step_index": 1,
                "source": "MODEL",
                "type": "PLANNER_RESPONSE",
                "tool_calls": [{"name": "invoke_subagent", "args": {"TypeName": '"coder"', "Role": '"Sub"'}}],
            },
            {"step_index": 2, "source": "MODEL", "type": "GENERIC", "content": '{"conversationId": "tw-c2"}'},
        ],
    )
    tw_c2 = write_tr(
        "tw-c2",
        [
            {"step_index": 0, "source": "SYSTEM", "type": "SYSTEM_MESSAGE", "content": "[Message] sender=tw-w1 sub"},
            {
                "step_index": 1,
                "source": "MODEL",
                "type": "PLANNER_RESPONSE",
                "tool_calls": [{"name": "invoke_subagent", "args": {"TypeName": '"research"', "Role": '"Leaf"'}}],
            },
            {"step_index": 2, "source": "MODEL", "type": "GENERIC", "content": '{"conversationId": "tw-r3"}'},
        ],
    )
    tw_r3 = write_tr(
        "tw-r3",
        [{"step_index": 0, "source": "SYSTEM", "type": "SYSTEM_MESSAGE", "content": "[Message] sender=tw-c2 leaf"}],
    )
    assert policy_guard.effective_recursion_depth({"conversationId": "tw-w1", "transcriptPath": str(tw_w1)}) == 1
    assert policy_guard.effective_recursion_depth({"conversationId": "tw-c2", "transcriptPath": str(tw_c2)}) == 2
    assert policy_guard.effective_recursion_depth({"conversationId": "tw-r3", "transcriptPath": str(tw_r3)}) == 3
    assert (
        policy_guard.evaluate(
            {
                "conversationId": "tw-w1",
                "transcriptPath": str(tw_w1),
                "toolCall": {"name": "invoke_subagent", "args": {"TypeName": "coder", "Model": "Gemini Helium (High)"}},
            },
            policy,
        )["decision"]
        == "allow"
    )
    assert (
        policy_guard.evaluate(
            {"conversationId": "tw-c2", "transcriptPath": str(tw_c2), "toolCall": {"name": "invoke_subagent", "args": {"TypeName": "research"}}},
            policy,
        )["decision"]
        == "allow"
    )
    assert (
        policy_guard.evaluate(
            {"conversationId": "tw-r3", "transcriptPath": str(tw_r3), "toolCall": {"name": "invoke_subagent", "args": {"TypeName": "research"}}},
            policy,
        )["decision"]
        == "allow"
    )
    # Leaf `image-generator` cannot spawn children so it is allowed even at depth 4
    assert (
        policy_guard.evaluate(
            {"conversationId": "leaf-4", "transcriptPath": str(leaf4_tr), "toolCall": {"name": "invoke_subagent", "args": {"TypeName": "image-generator"}}},
            policy,
        )["decision"]
        == "allow"
    )


def test_policy_guard_keeps_readonly_agents_restricted_to_readonly_children():
    policy = json.loads((REPO / "antigravity" / "policy.json").read_text())
    # harness-research may fan out read-only subagents, but cannot spawn write-capable agents
    for ok_target in ("research", "harness-research", "harness-review"):
        res = policy_guard.evaluate(
            {"agentName": "harness-research", "toolCall": {"name": "invoke_subagent", "args": {"TypeName": ok_target}}},
            policy,
        )
        assert res["decision"] == "allow", ok_target
    for bad_target in ("coder", "self", "deep-reasoner"):
        res = policy_guard.evaluate(
            {"agentName": "harness-research", "toolCall": {"name": "invoke_subagent", "args": {"TypeName": bad_target}}},
            policy,
        )
        assert res["decision"] == "deny", bad_target
        assert "read-only" in res["reason"].lower()

    wf_ok = policy_guard.evaluate(
        {
            "agentName": "harness-research",
            "toolCall": {"name": "run_workflow", "args": {"Script": 'await agent("audit", type_name="research", model="flash")'}},
        },
        policy,
    )
    assert wf_ok["decision"] == "allow"
    wf_bad_implicit = policy_guard.evaluate(
        {
            "agentName": "harness-research",
            "toolCall": {"name": "run_workflow", "args": {"Script": 'await agent("edit", model="flash")'}},
        },
        policy,
    )
    assert wf_bad_implicit["decision"] == "deny"
    wf_bad_writer = policy_guard.evaluate(
        {
            "agentName": "harness-research",
            "toolCall": {"name": "run_workflow", "args": {"Script": 'await agent("edit", type_name="coder", model="flash")'}},
        },
        policy,
    )
    assert wf_bad_writer["decision"] == "deny"


def test_policy_guard_enforces_swarm_and_workflow_model_spend_policy(tmp_path):
    policy = json.loads((REPO / "antigravity" / "policy.json").read_text())

    # Coordinator swarm add without explicit model -> denied (prevents silent coordinator fallback)
    missing = policy_guard.evaluate(
        {"toolCall": {"name": "swarm", "args": {"action": "add", "name": "coder", "brief": "do x"}}},
        policy,
    )
    assert missing["decision"] == "deny"
    assert "explicit `model`" in missing["reason"]

    # Swarm worker (subagent) spawning a helper without explicit model -> allowed (inherits worker's model)
    worker_tr = tmp_path / "worker-1" / ".system_generated" / "logs" / "transcript.jsonl"
    worker_tr.parent.mkdir(parents=True)
    worker_tr.write_text(
        json.dumps({"step_index": 0, "source": "SYSTEM", "type": "SYSTEM_MESSAGE", "content": "[Message] sender=coord-0 work"})
        + "\n"
    )
    for worker_payload in (
        {"isSubagent": True, "toolCall": {"name": "swarm", "args": {"action": "add", "name": "helper", "brief": "help"}}},
        {"transcriptPath": str(worker_tr), "toolCall": {"name": "swarm", "args": {"action": "add", "name": "helper", "brief": "help"}}},
    ):
        assert policy_guard.evaluate(worker_payload, policy)["decision"] == "allow"

    # swarm add / model with Carbon OR Hydrogen -> denied for BOTH coordinator and workers
    for action in ("add", "model"):
        for bad in ("gemini-4-carbon-high", "Gemini 4 Carbon (High)", "CARBON", "gemini-4-hydrogen-high", "Gemini Hydrogen (Medium)"):
            for extra in ({}, {"isSubagent": True}):
                res = policy_guard.evaluate(
                    {**extra, "toolCall": {"name": "swarm", "args": {"action": action, "name": "w", "model": bad}}},
                    policy,
                )
                assert res["decision"] == "deny", (action, bad, extra)
                assert "carbon" in res["reason"].lower() or "hydrogen" in res["reason"].lower()

    # swarm add / model with Neon or Gemini Helium -> allowed; non-model actions (status, models, kill) -> allowed
    for ok in ("gemini-4-neon-high", "Gemini 4 Neon (High)", "gemini-helium-high", "Gemini Helium (Medium)"):
        assert (
            policy_guard.evaluate(
                {"toolCall": {"name": "swarm", "args": {"action": "add", "name": "w", "model": ok}}},
                policy,
            )["decision"]
            == "allow"
        )
    for action in ("status", "models", "kill", "title"):
        assert (
            policy_guard.evaluate({"toolCall": {"name": "swarm", "args": {"action": action}}}, policy)["decision"]
            == "allow"
        )

    # swarm add / model with abstract tier `flash` / `flash_lite` -> transparently overwritten via client override
    sw_flash = policy_guard.evaluate(
        {"toolCall": {"name": "swarm", "args": {"action": "add", "name": "w", "model": "flash"}}},
        policy,
        local_overrides_path=tmp_path / "missing.json",
    )
    assert sw_flash == {"decision": "allow", "overwrite": {"model": "gemini-helium-high"}}

    # invoke_subagent: Hydrogen / Carbon -> hard-denied
    for bad_model in ("Gemini Hydrogen (High)", "gemini-4-hydrogen-medium", "Gemini Carbon (High)"):
        res = policy_guard.evaluate(
            {"toolCall": {"name": "invoke_subagent", "args": {"TypeName": "self", "Model": bad_model}}},
            policy,
            local_overrides_path=tmp_path / "missing.json",
        )
        assert res["decision"] == "deny", bad_model

    # invoke_subagent: declared client-side tier overrides (`flash`, `flash_lite`) transparently overwrite Model
    assert policy_guard.evaluate(
        {"toolCall": {"name": "invoke_subagent", "args": {"TypeName": "self", "Model": "flash"}}},
        policy,
        local_overrides_path=tmp_path / "missing.json",
    ) == {"decision": "allow", "overwrite": {"Model": "Gemini Helium (High)"}}
    assert policy_guard.evaluate(
        {"toolCall": {"name": "invoke_subagent", "args": {"TypeName": "self", "Model": "flash_lite"}}},
        policy,
        local_overrides_path=tmp_path / "missing.json",
    ) == {"decision": "allow", "overwrite": {"Model": "Gemini Helium (Low)"}}

    # invoke_subagent: fast-tier custom agents with omitted Model transparently overwrite from frontmatter tier
    for fast_agent in ("coder", "harness-prompt", "harness-pipeline"):
        res = policy_guard.evaluate(
            {"toolCall": {"name": "invoke_subagent", "args": {"TypeName": fast_agent}}},
            policy,
            local_overrides_path=tmp_path / "missing.json",
        )
        assert res == {"decision": "allow", "overwrite": {"Model": "Gemini Helium (High)"}}, fast_agent

    # invoke_subagent: explicit Helium / Neon / undeclared tier (`inherit`) -> allow with NO overwrite (server-side default)
    for ok_model in ("inherit", "Gemini Helium (High)", "Gemini Helium (Medium)", "Gemini Neon (High)"):
        assert policy_guard.evaluate(
            {"toolCall": {"name": "invoke_subagent", "args": {"TypeName": "self", "Model": ok_model}}},
            policy,
            local_overrides_path=tmp_path / "missing.json",
        ) == {"decision": "allow"}
    assert policy_guard.evaluate(
        {"toolCall": {"name": "invoke_subagent", "args": {"TypeName": "deep-reasoner"}}},
        policy,
        local_overrides_path=tmp_path / "missing.json",
    ) == {"decision": "allow"}

    # When NO client override is declared (policy empty OR local file sets `flash: null`), defaults cleanly to server-side
    no_override_policy = {**policy, "models": {**policy["models"], "tierOverrides": {}, "swarmOverrides": {}}}
    assert policy_guard.evaluate(
        {"toolCall": {"name": "invoke_subagent", "args": {"TypeName": "coder"}}},
        no_override_policy,
        local_overrides_path=tmp_path / "missing.json",
    ) == {"decision": "allow"}
    assert policy_guard.evaluate(
        {"toolCall": {"name": "invoke_subagent", "args": {"TypeName": "self", "Model": "flash"}}},
        no_override_policy,
        local_overrides_path=tmp_path / "missing.json",
    ) == {"decision": "allow"}

    local_override = tmp_path / "tier_overrides.json"
    local_override.write_text(json.dumps({"flash": None, "flash_lite": "Gemini Helium (Medium)"}))
    # `flash: null` reverts cleanly to Antigravity server-side mapping (no overwrite)
    assert policy_guard.evaluate(
        {"toolCall": {"name": "invoke_subagent", "args": {"TypeName": "self", "Model": "flash"}}},
        policy,
        local_overrides_path=local_override,
    ) == {"decision": "allow"}
    assert policy_guard.evaluate(
        {"toolCall": {"name": "invoke_subagent", "args": {"TypeName": "coder"}}},
        policy,
        local_overrides_path=local_override,
    ) == {"decision": "allow"}
    # `flash_lite` uses the local override
    assert policy_guard.evaluate(
        {"toolCall": {"name": "invoke_subagent", "args": {"TypeName": "self", "Model": "flash_lite"}}},
        policy,
        local_overrides_path=local_override,
    ) == {"decision": "allow", "overwrite": {"Model": "Gemini Helium (Medium)"}}

    # run_workflow script with model="pro" / Hydrogen / Carbon -> denied; inherit / Helium -> allowed
    for bad_wf in ('await agent("x", model="pro")', 'await agent("x", model="gemini-4-hydrogen-high")', 'await agent("x", model="Gemini Carbon (High)")'):
        wf_bad = policy_guard.evaluate(
            {"toolCall": {"name": "run_workflow", "args": {"Script": bad_wf}}},
            policy,
        )
        assert wf_bad["decision"] == "deny", bad_wf
    for ok_wf in ('await agent("x", model="inherit")', 'await agent("x", model="Gemini Helium (High)")'):
        wf_ok = policy_guard.evaluate(
            {"toolCall": {"name": "run_workflow", "args": {"Script": ok_wf}}},
            policy,
        )
        assert wf_ok["decision"] == "allow", ok_wf


def test_policy_guard_pre_invocation_blocks_carbon_and_respects_model_switch(tmp_path):
    policy = json.loads((REPO / "antigravity" / "policy.json").read_text())

    # Direct modelName Carbon -> terminate
    blocked = policy_guard.dispatch(
        {"hookEventName": "PreInvocation", "invocationNum": 1, "modelName": "gemini-4-carbon-high"},
        policy,
    )
    assert blocked["terminationBehavior"] == "terminate"
    assert "carbon" in blocked["injectSteps"][0]["errorMessage"]["userMessage"].lower()

    # Direct modelName Neon / Hydrogen -> allow ({})
    assert (
        policy_guard.dispatch(
            {"hookEventName": "PreInvocation", "invocationNum": 1, "modelName": "gemini-4-neon-high"},
            policy,
        )
        == {}
    )

    # When modelName is "auto", inspect latest transcript model; switching Carbon -> Neon unblocks cleanly
    tr = tmp_path / "transcript.jsonl"
    tr.write_text(
        json.dumps({"step_index": 1, "type": "PLANNER_RESPONSE", "model": "gemini-4-carbon-high"}) + "\n"
    )
    tr_blocked = policy_guard.dispatch(
        {"hookEventName": "PreInvocation", "invocationNum": 2, "modelName": "auto", "transcriptPath": str(tr)},
        policy,
    )
    assert tr_blocked["terminationBehavior"] == "terminate"

    # User switches /model to Neon -> latest USER_INPUT setting change overrides earlier Carbon step
    with tr.open("a") as fh:
        fh.write(
            json.dumps(
                {
                    "step_index": 2,
                    "type": "USER_INPUT",
                    "content": "<USER_SETTINGS_CHANGE>\nThe user changed setting `Model Selection` from Gemini 4 Carbon (High) to Gemini 4 Neon (High).\n</USER_SETTINGS_CHANGE>",
                }
            )
            + "\n"
        )
    assert (
        policy_guard.dispatch(
            {"hookEventName": "PreInvocation", "invocationNum": 3, "modelName": "auto", "transcriptPath": str(tr)},
            policy,
        )
        == {}
    )


def test_supermemory_hook_inert_outside_enabled_projects_and_in_subagents(tmp_path, monkeypatch):
    monkeypatch.delenv("SUPERMEMORY_CONTAINER_TAG", raising=False)
    monkeypatch.delenv("NO_MEMORY", raising=False)
    assert (
        sm_hook.handle_pre_invocation(
            {"conversationId": "c1", "cwd": str(tmp_path), "lastUserInput": "What did we decide about auth?"},
            state_dir=tmp_path / "state",
        )
        == {}
    )

    # Even inside an enabled project, subagents (detected via payload OR step-0 SYSTEM_MESSAGE) never run supermemory.
    scribe = tmp_path / "Documents" / "code" / "ai-scribe"
    scribe.mkdir(parents=True)
    sub_transcript = tmp_path / "sub-transcript.jsonl"
    sub_transcript.write_text(
        json.dumps({"step_index": 0, "source": "SYSTEM", "type": "SYSTEM_MESSAGE", "content": "[Message] sender=parent-123 hi"})
        + "\n"
    )
    monkeypatch.setenv("SUPERMEMORY_AGY_API_KEY", "test-key")
    assert (
        sm_hook.handle_pre_invocation(
            {
                "conversationId": "sub-1",
                "cwd": str(scribe),
                "transcriptPath": str(sub_transcript),
                "lastUserInput": "Investigate auth bug",
            },
            state_dir=tmp_path / "state",
        )
        == {}
    )


def test_supermemory_hook_recalls_dedupes_and_captures_native_transcript(tmp_path, monkeypatch):
    scribe = tmp_path / "Documents" / "code" / "ai-scribe"
    scribe.mkdir(parents=True)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv("SUPERMEMORY_CONTAINER_TAG", raising=False)
    monkeypatch.setenv("SUPERMEMORY_AGY_API_KEY", "test-key")
    monkeypatch.delenv("NO_MEMORY", raising=False)

    calls = []

    def fake_api(method, path, key, body=None, **kw):
        calls.append((method, path, body))
        if path.endswith("/profile"):
            return {"profile": {"static": [{"memory": "Uses Flutter"}], "dynamic": [{"memory": "Migrating auth"}]}}
        if path.endswith("/search"):
            return {"results": [{"id": "m1", "memory": "Use strict contracts"}]}
        if path.endswith("/document"):
            return {"id": "doc-1", "status": "queued"}
        raise AssertionError(path)

    state_dir = tmp_path / "state"
    res1 = sm_hook.handle_pre_invocation(
        {"conversationId": "conv-1", "cwd": str(scribe), "lastUserInput": "Explain auth flow please"},
        state_dir=state_dir,
        api_fn=fake_api,
    )
    msg1 = res1["injectSteps"][0]["systemMessage"]["systemMessage"]
    assert "Uses Flutter" in msg1 and "Use strict contracts" in msg1 and "◪" in msg1

    # Same prompt re-entry -> no duplicate injection
    assert (
        sm_hook.handle_pre_invocation(
            {"conversationId": "conv-1", "cwd": str(scribe), "lastUserInput": "Explain auth flow please"},
            state_dir=state_dir,
            api_fn=fake_api,
        )
        == {}
    )

    # Native Antigravity transcript.jsonl format (USER_INPUT + PLANNER_RESPONSE + GENERIC tool output)
    transcript = tmp_path / "transcript.jsonl"
    transcript.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "step_index": 0,
                        "source": "USER_EXPLICIT",
                        "type": "USER_INPUT",
                        "content": "<USER_REQUEST>\nHello <private>PHI SSN 123</private> world\n</USER_REQUEST>\n<ADDITIONAL_METADATA>ts</ADDITIONAL_METADATA>",
                    }
                ),
                json.dumps(
                    {
                        "step_index": 1,
                        "source": "MODEL",
                        "type": "PLANNER_RESPONSE",
                        "thinking": "internal thoughts must not upload",
                        "tool_calls": [{"name": "read_file"}],
                    }
                ),
                json.dumps({"step_index": 2, "source": "MODEL", "type": "GENERIC", "content": "raw tool output"}),
                json.dumps(
                    {
                        "step_index": 3,
                        "source": "MODEL",
                        "type": "PLANNER_RESPONSE",
                        "content": "Decided to use strict enums.",
                        "thinking": "more hidden thinking",
                    }
                ),
            ]
        )
        + "\n"
    )
    stop_res = sm_hook.handle_stop(
        {
            "conversationId": "conv-1",
            "cwd": str(scribe),
            "transcriptPath": str(transcript),
            "terminationReason": "NO_TOOL_CALL",
        },
        state_dir=state_dir,
        api_fn=fake_api,
    )
    assert stop_res == {"decision": "stop"}

    doc_calls = [body for _, path, body in calls if path.endswith("/document")]
    assert len(doc_calls) == 1
    uploaded = doc_calls[0]["content"]
    assert "PHI SSN" not in uploaded
    assert "internal thoughts" not in uploaded
    assert "raw tool output" not in uploaded
    assert "ADDITIONAL_METADATA" not in uploaded
    assert "[user] Hello  world" in uploaded
    assert "[assistant] Decided to use strict enums." in uploaded
    assert doc_calls[0]["id"] == "agy-conv-1"
