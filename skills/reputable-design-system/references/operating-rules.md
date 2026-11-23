# Operating rules (learned in the originating run)

1. **Reference inspection goes through the Mobbin MCP** (`search_screens`, `search_flows`, `search_sections`). Do **not** spawn headless Chrome or any crawler to scrape reference sites; the owner stopped that. Chrome is used **only** for ChatGPT image generation (`imagery.md`).
2. **State Mobbin coverage gaps; never invent.** In the originating run Mobbin had no usable coverage for Factory, Decagon, Fireworks, Baseten and Scale. They were listed under "Evidence gaps" and never cited. Do the same: write the gap, do not fabricate a distillation, mark inferences `[INFERENCE]`.
3. **Propose before mocking when asked.** If the owner says "propose", deliver a written system proposal only: no repo, design-tool or image changes, no generation.
4. **Subagents never run builds, type-checks, lints, formatters or tests in parallel runs.** They write, then verify by reading the diff. The orchestrator verifies once, serially, at the end. Put this sentence in every subagent prompt.
5. **One writer per file.** Message a sibling before editing a file it may own.
6. **Do not edit the product repo** during design research unless the assignment says so.
7. **Rejections are binding.** The owner rejected a first round of 10 concept marks as bad and rejected a three-skewed-bar mark as too close to a competitor's. Record rejections in the brief given to later agents.
8. **Confirm surface scope before proposing system-wide changes.** A redesign may target one client (web) while another (native mobile) gets only a light-touch list: copy rules, colour semantics, safety lines, concentric radii. Navigation, shell, typeface, accent, shapes, layout and motion stay unchanged on the light-touch surface.
