# Non-Directive Comment Stripping & Reconciliation Checklist

Use this reference when running a codebase-wide comment removal sweep or verifying edge cases across Go, TypeScript/React, SQL, HCL, Dockerfiles, and scripts.

## 1. Subtle Language Traps

### Go (`*.go`)
- **`//line` vs `// line`:** The Go compiler directive is strictly `//line <filename>:<line>[:<col>]` with **no space** between `//` and `line`. A comment beginning `// line of the answer...` or `// line reads...` is prose and MUST be removed.
- **`//go:` directives:** Only valid Go compiler/toolchain directives (`//go:build`, `//go:embed`, `//go:generate`, `//go:noinline`, `//go:nosplit`, `//go:linkname`, `//go:wasmimport`, `//go:wasmexport`) stay. Verify exact keyword spelling.
- **`//nolint`:** Keep `//nolint` and `//nolint:<linter1>,<linter2>` directives intact so `golangci-lint` (`depguard`, `exhaustive`, `forbidigo`, `gosec`, `errcheck`, `misspell`) continues to respect intentional suppressions. Confirm `nolintlint` is disabled in `.golangci.yml` if trailing `// reason` prose is also stripped; when uncertain, keep the minimal `//nolint:<linter>` directive intact.
- **`//sumtype:decl`:** Must remain on sum-type interface/type declarations; otherwise `gochecksumtype` stops enforcing exhaustiveness.
- **`// Code generated ... DO NOT EDIT.`:** Keep intact in generated files (and skip `gen/` trees altogether).

### TypeScript / TSX (`*.ts`, `*.tsx`)
- Preserve triple-slash directives (`/// <reference types="..." />`), TypeScript compiler suppressions (`// @ts-expect-error`, `// @ts-ignore`, `// @ts-nocheck`), ESLint suppressions (`// eslint-disable-next-line`, `// eslint-disable-line`, `/* eslint-disable ... */`), bundler hints (`/* @vite-ignore */`), and coverage pragmas (`/* v8 ignore ... */`).
- Strip all JSDoc (`/** ... */`), JSX inline comments (`{/* ... */}`), and trailing `//` comments.
- **String literal guard:** Never strip `//` or `/*` inside string literals, template literals, or regex literals (e.g., URLs `https://...`, glob patterns `/**/*`). Always use an AST/lexer-aware stripper rather than naive line regexes.

### SQL (`*.sql`)
- Strip all `--` single-line comments and `/* ... */` block comments in migration files unless a migration runner explicitly parses a directive (for example `-- +goose Up`).
- **String literal guard:** Never touch `--` or `/*` inside single-quoted SQL string literals (`'...'`) or dollar-quoted PL/pgSQL bodies (`$$...$$`).

### Terraform HCL (`*.tf`, `*.tfvars`)
- Strip all `#`, `//`, and `/* ... */` comments except `# tflint-ignore: ...` or SPDX license headers.
- **String/Heredoc guard:** Do not strip `#` inside quoted strings, JSON `jsonencode(...)` blocks, or `<<EOF ... EOF` heredocs (such as embedded bash scripts inside `terraform_data` unless stripping those scripts separately).

### Shell (`*.sh`, `*.bash`), Python (`*.py`), and Dockerfiles
- Always preserve line-1 shebangs (`#!/usr/bin/env ...`, `#!/bin/bash`, `#!/bin/sh`, `#!/usr/bin/env python3`).
- In Dockerfiles, preserve `# syntax=docker/dockerfile:1` and `# escape=...` parser directives on the leading lines before any blank line or instruction.
- In Shell, preserve `# shellcheck disable=...` directives.
- In Python, preserve `# -*- coding: ... -*-`, `# type: ignore[...]`, `# noqa[...]`, `# fmt: off/on`, and `# pragma: no cover`.
- **String/Heredoc guard:** Never strip `#` inside parameter expansions (`${#var}`), array lengths (`${#arr[@]}`), sed/awk patterns, URLs, or quoted strings.

## 2. Post-Strip `doccheck` Citation Reconciliation Workflow

Because `cmd/doccheck` skips `.go` line checks (enforcing symbol citations instead) **but strictly validates `path:line` and `path:start-end` citations into all non-Go files** (`.sql`, `.tf`, `.tfvars`, `.ts`, `.tsx`, `.sh`, `.py`, `Dockerfile`, `Makefile`):

1. Run `make doccheck` immediately after stripping comments.
2. Inspect every `missing`, `past-end`, and `blank` finding:
   - If the cited line shifted upward because leading header comments were removed, locate the exact target symbol/block in the stripped file and update the `path:line` or `path:start-end` in the Markdown doc.
   - If the doc describes historical code at a past commit rather than `HEAD`, place that section under a `True at <sha>, <date>` stamp per `.claude/rules/20-docs-adr.md`.
3. Re-run `make doccheck` until it reports `0 errors, 0 warnings, 0 unparseable`.

## 3. Linter & Test-Parsed Header Verification

1. Check `.golangci.yml` (`linters.enable`): verify no comment-requiring linters (`godot`, `revive` exported-doc checks, `stylecheck` ST1000) are enabled.
2. Check golden/testdata files parsed by tests (such as `# go list -deps` headers in `deps-linux-amd64.txt`) and confirm test assertions pass without modification.
3. Run `make check` and frontend checks (`make foundry-check`, `make foundry-test`) once serially after all edits finish.
