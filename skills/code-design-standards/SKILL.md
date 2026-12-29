---
name: code-design-standards
description: Enforce modular reuse, explicit contracts, 1,000-line caps, and non-directive comment stripping. Use when designing, refactoring, or auditing Go, TS, SQL, HCL, Docker, or Python/shell code.
license: MIT
---

# Code Design Standards & Non-Directive Comment Policy

Author, refactor, and audit code for structural clarity, canonical reuse, explicit contracts, and zero-noise signal. Eliminate duplicate logic, thin wrapper indirection, defensive fallback masks, sprawling files, and every non-directive comment.

Load the bundled reference on demand when executing a multi-language comment-removal sweep or reconciling line citations:

| Need | Read |
|---|---|
| Language-specific directive regexes, `//line` vs `// line` traps, linter rules, and `doccheck` reconciliation steps | `references/comment-stripping-checklist.md` |

---

## 1. Shared Reusable Modules & Composition Over Duplication

1. **Centralize canonical utilities; ban copy-paste helpers.**
   - Search the repository before writing any helper, parser, codec, validator, or client wrapper. Reuse the existing canonical package rather than introducing a near-duplicate.
   - When two or more siblings need identical behavior (PDF/HTML text extraction, allow-list checks, quote verification, HTTP middleware, rate-limit guards, schema codecs), extract one shared module in the lowest permitted layer (`shared` or `kernel`) and have callers compose it.
   - Keep format encoders, schema strings, and canonical byte codecs in one owning package (for example, RFC 8785 canonical JSON in `internal/canon`, snapshot codecs in `internal/snapshot`). Never hand-roll a second canonicalizer or codec.

2. **Delete thin pass-through wrappers and identity abstractions.**
   - Require every abstraction, interface, or helper layer to earn its keep by hiding real variation, enforcing an invariant, or isolating an external driver/SDK.
   - Inline or delete pass-through functions, single-implementation interfaces that add no seam, and trivial type/field forwarding wrappers that force readers to jump across files without reducing conceptual load.

3. **Compose behavior through clean interfaces and pure cores.**
   - Keep domain logic in pure, clock-free, IO-free functions over explicit data inputs; push network, database, clock, and process boundaries to composition roots (`cmd/*`).
   - Prefer small, composable behavioral seams (function callbacks, strategy interfaces, table-driven dispatchers) over inheritance hierarchies, deep embedding chains, or boolean-mode flags bolted onto shared functions.

---

## 2. Layer & Boundary Ownership

1. **Enforce a strict acyclic dependency DAG.**
   - Respect layer tiers mechanically (for example, `kernel` -> `kernel` only; `shared` -> `kernel | shared`; `cohort/<line>` -> `kernel | shared | cohort/<line>`; `assembly` / `cmd/*` -> any).
   - Never let feature- or cohort-specific logic leak downward into `kernel` or `shared` packages. When `kernel` needs cohort-specific behavior, define a narrow interface in `kernel` and have the cohort or composition root register its implementation.

2. **Isolate vendor SDKs, drivers, and side-effecting stores behind seams.**
   - Confine database drivers, graph/vector clients, and external model/HTTP SDKs to dedicated provider subpackages wired only at `cmd/` composition roots.
   - Keep hot-path or pure-computation packages strictly allow-listed (no database, network, exec, or wall-clock dependencies).
   - Maintain any repo-map or boundary registries (such as package lists in architecture/rules docs or `depguard` rules) in the same change whenever adding, moving, or deleting packages.

3. **Keep related state updates atomic.**
   - Group multi-step mutations that share an invariant inside a single transaction or atomic pointer swap (`atomic.Pointer`) instead of leaving half-applied intermediate state across calls.
   - Parallelize genuinely independent IO/work rather than serializing independent operations without cause.

---

## 3. Cohesive Decomposition & File Size Discipline

1. **Enforce the `<1,000` LOC file cap.**
   - Treat any source file approaching or crossing `1,000` lines as a structural smell; treat pushing a file from `<1,000` to `>=1,000` lines as a presumptive blocker unless a compelling structural reason justifies keeping it monolithic.
   - Split oversized files along cohesive domain seams (e.g., `history.go`, `budget.go`, `dispatch.go`, `loop.go`; or `channels`, `subscriptions`, `deliveries`; or separate contract/API/page/stub submodules in TypeScript/React).

2. **Eliminate spaghetti branching.**
   - Refuse ad-hoc `if` chains, one-off booleans, or nullable mode flags inserted into unrelated execution paths.
   - Replace scattered special-case conditionals with explicit state machines, typed dispatch tables, or dedicated policy modules.

---

## 4. Definitive Contracts Over Defensive Fallbacks

Write code that states what is true. Never mask uncertainty or broken upstream contracts with silent defaults.

1. **Make switches exhaustive.**
   - Annotate Go sum types with `//sumtype:decl` and configure `exhaustive` and `gochecksumtype` with `default-signifies-exhaustive: false`.
   - Use language-native exhaustiveness checks (TypeScript `never` assertions, Go linters). If an unreachable branch exists, fail loudly (`throw` / return explicit error) instead of returning a benign default.

2. **Ban silent fallbacks and defensive coercion.**
   - Delete `?? defaultValue`, `?.field ?? "Unknown"`, and `try { ... } catch (_) { return defaultValue }` on fields or paths that must never fail or be null.
   - Validate and translate untrusted input once at the external boundary (HTTP/gRPC/CLI/parser); trust validated internal types inside the core without repeating defensive truthy guards at every call site.
   - Never short-circuit validators, permission gates, or feature checks to `true`/`false` on missing inputs (`?? true` / `?? false`); fail closed with an explicit typed refusal or error.

3. **Use typed refusals and sealed sensitive values.**
   - Wrap sensitive or request-scoped values in opaque types (such as `Phi[T]`) at decode time, expose them only at the exact consumption line, and keep request values out of error strings, metrics, and unguarded logs.
   - Return typed refusal values for expected domain rejections (e.g., uncovered dates, missing entitlements) and never guess a nearest or latest fallback.

---

## 5. Strict Non-Directive Comment Removal Standard

Treat code structure, clear symbol names, explicit types, and tests as the documentation inside source files. Remove **all** non-directive comments across code, configuration, migrations, and scripts.

### Delete Everything Non-Directive
Remove all of the following across Go (`*.go`), TypeScript/TSX (`*.ts`, `*.tsx`, `*.mts`, `*.mjs`), SQL (`*.sql`), Terraform HCL (`*.tf`, `*.tfvars`), Dockerfiles, shell (`*.sh`, `*.bash`), and Python (`*.py`):
- Prose, narrative, doc-comments, package comments, and inline "what" or "how" explanations.
- Historical notes, PR/ticket/ADR references in code comments, migration rationales, and changelog remarks.
- Section banners (`// ---- Handlers ----`), ASCII boxes, divider lines, and trailing blank comment lines (`#` / `//`).
- `TODO`, `FIXME`, `NOTE`, `HACK`, `XXX` tombstones and commented-out code.
- Stale or drifting comments whose prose repeats or contradicts the implementation.

### Machine-Parsed Directive Whitelist (Preserve ONLY These)
Preserve a comment **only** when a compiler, build tool, linter, typechecker, bundler, runtime loader, or automated repository test parses it:

| Language / File | Exact Preserved Directives | Do NOT Preserve (Trap) |
|---|---|---|
| **Go (`*.go`)** | `//go:build ...`, `// +build ...`, `//go:embed ...`, `//go:generate ...`, `//line <path>:<line>` (no space after `//`), `//export <symbol>`, `//sumtype:decl`, `//exhaustive:ignore`, `//nolint` / `//nolint:<linter>...`, `// Code generated ... DO NOT EDIT.`, `/* ... */` SPDX/copyright license headers | `// line ...` (space after `//` is prose!), `//go:` lookalike prose, package/func doc-comments |
| **TS / TSX / JS** | `/// <reference ... />`, `// @ts-expect-error ...`, `// @ts-ignore ...`, `// @ts-nocheck`, `// eslint-disable-next-line ...`, `// eslint-disable-line ...`, `/* eslint-disable ... */`, `/* @vite-ignore */`, `/* istanbul ignore ... */`, `/* v8 ignore ... */`, `/* ... */` SPDX/copyright license headers | JSDoc `/** ... */`, component prop notes, inline `//` explanations |
| **SQL (`*.sql`)** | Tool-parsed pragmas if required by migration runner (e.g., `-- +goose ...`), `/* ... */` license headers | All `--` prose headers, column notes, ADR/ticket rationales |
| **Terraform (`*.tf`, `*.tfvars`)** | `# tflint-ignore: ...`, `/* ... */` license headers | `#` or `//` resource/variable prose, section dividers |
| **Shell / Python** | Shebang on line 1 (`#!/usr/bin/env ...`, `#!/bin/bash`, `#!/bin/sh`), `# -*- coding: ... -*-`, `# type: ignore[...]`, `# noqa[...]`, `# fmt: off/on`, `# pragma: no cover`, `# shellcheck disable=...` | `#` usage banners, step numbers, prose explanations |
| **Dockerfiles** | `# syntax=...` (BuildKit parser directive on line 1), `# escape=...` | `#` stage descriptions, build-command examples |
| **Test-Parsed Headers & Goldens** | Header lines asserted by repository tests (e.g., `# go list -deps ...` in `testdata/deps-linux-amd64.txt`) | Unparsed fixture prose |

### Scope Exclusions (Do Not Strip)
Leave these untouched during source comment-removal sweeps:
- Generated files owned by codegen (`gen/go/`, `*.pb.go`).
- Checksum-pinned vendored third-party trees guarded by drift tests (`web/`, `apps/foundry/vendor/`).
- Human documentation files (`README.md`, `AGENTS.md`, `docs/**/*.md`, `.claude/rules/**/*.md`).

### Mandatory Post-Strip Verification & Citation Reconciliation
1. **Reconcile non-Go line citations (`doccheck`).**
   - Removing comments shifts line numbers in `.sql`, `.tf`, `.tfvars`, `.ts`, `.tsx`, `.sh`, `.py`, `Dockerfile`, and `Makefile`.
   - Run `make doccheck` (or the repository citation checker) after stripping. Fix every `missing`, `past-end`, and `blank` line finding in Markdown docs (`docs/`, `AGENTS.md`, `README.md`, `.claude/rules/`) — or stamp genuinely historical sections (`True at <sha>, <date>`).
   - Keep Go references in docs as symbol citations (`path/file.go`, `Type.Method`), never line numbers outside stamped sections.
2. **Audit linter rules for comment-free compatibility.**
   - Confirm Go linters do not enable doc-comment rules (`godot`, `revive` exported comments, `stylecheck` ST1000).
   - If `//nolint:<linter> // <reason>` is used, preserve the `//nolint:<linter>` prefix cleanly; strip trailing prose only if no `nolintlint` rule requires an explanation.
   - Verify TypeScript/ESLint configs do not require JSDoc or comment headers.
3. **Run full build, lint, and test gates once serially.**
   - Run `make check` (fmt, vet, lint, doccheck, audit-requirements, tests) and applicable frontend checks (`make foundry-check`, `make foundry-test`) after the sweep completes.

---

## 6. Pairing Workflow with `thermo-nuclear-code-quality-review`

Combine `code-design-standards` (authoring & refactoring rules) with `thermo-nuclear-code-quality-review` (adversarial structural audit) in a three-step loop:

1. **Pre-Implementation & Extraction Pass (`code-design-standards`):**
   - Map target packages against layer boundaries and the `<1,000` LOC cap.
   - Identify duplicated helpers to promote into `shared`/`kernel`, thin wrappers to delete, and defensive fallbacks to replace with explicit contracts.
2. **Adversarial Structural Audit (`thermo-nuclear-code-quality-review`):**
   - Audit the branch or target directories strictly on the structural/maintainability axis: hunt for "code judo" simplifications, files crossing 1k lines, spaghetti branching, layer leaks, and bespoke helpers duplicating canonical utilities.
   - Treat every Approval Bar violation as a presumptive blocker.
3. **Comment Strip & Gate Reconciliation (`code-design-standards`):**
   - Execute the non-directive comment removal pass over touched or target files, keeping only the whitelisted directives.
   - Reconcile non-Go `path:line` citations (`make doccheck`) and verify the full build, lint, and test suite serially.
