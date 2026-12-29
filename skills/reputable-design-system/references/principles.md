# Design principles (universal, testable)

Distilled from the originating "Daylight" and "Composed" design-system runs. Define and substitute your product's own protected/safety copy registry in P8 and checklist item 28.

## Principles with pass/fail

| # | Principle | Test from a screenshot |
|---|---|---|
| P1 | **Layout explains.** No subtitle, eyebrow, helper, caption or ⓘ slots. Prose only as typed `Consequence` (≤16 words, irreversible/widening/side-effect only) or registered `Legal`. | Strike every string that is not title, label, value, button, Consequence or registry string. Fail if >80 words remain (web) / >40 (touch), or a struck string restated something visible |
| P2 | **Say each fact once** (count, status, date, actor, name, step). Exempt: identity strip, nav badges, total rows, row verbs, entity names down a table | Tally facts; fail on 2+ |
| P3 | **Colour is for exceptions**; one meaning per hue; ≤2 semantic hues per screen | Fail on colour on a default value, >1 mark per table row |
| P4 | **One primary per view** (dashboards/monitoring views may need 0) | Count accent-filled controls; fail if >1 |
| P5 | **Flat surfaces**: tone + 1px lines; shadow only on floating layers; no blur, gradient, glass, dashed border | Fail on any in-flow shadow/gradient/blur or >3 nested boxes around text |
| P6 | **One voice**: one sans for product; mono only for identifiers/codes; serif only in marketing display | Fail on mono for dates, money, counts, durations |
| P7 | **Thumb first** (touch): one primary sticky at the bottom; targets ≥44 | Primary centre below 60% of height; hit areas ≥44 |
| P8 | **Protected copy stays**: legal, consent, regulatory and safety strings are never shortened, truncated or removed; ≥13px web / ≥14pt touch; render from a registry key | Fail if missing, truncated, undersized, below AA |

Numeric tests: target ≤3 type sizes per section (5 max per product screen; exhaust weight, tone, space and position before adding a size); no gap/padding/margin off the spacing scale; line-heights multiples of 4; ≤3 enclosing boxes; no title smaller than its body; pointer targets ≥24×24 CSS px on web and ≥44pt/dp on touch.

## Rules

**Structure (make over-labelling hard).** Components accept no `subtitle`/`eyebrow`/`description`/`caption`/`info`/`legend` props. Status is a closed enum (mark + word, no fill); `Count` renders nothing at 0; defaults never render. Free-text slots are capped (button ≤3 words, bar title ≤3, tab ≤2, label ≤3, chip ≤2, dialog title ≤5, toast ≤6 words, empty title ≤6 words, error one sentence + action, marketing H1 ≤8 / sub ≤25). Components take typed values (number, date, id, enum), so prose cannot enter as data.

**Layout, grids & precision.** Use an explicit or implicit column grid with **lines of continuation** aligning edges across adjacent regions; treat negative space as placed on purpose, never leftover. Apply proximity: tighter gaps inside a group than between groups. Derive visual weight from tone, surface, space, format and position — not size alone. Match format to content (**lists to scan, cards to group, tables to compare**) and layout to intent (**hunting for one item vs. exploring**); let content lead so filters, toolbars and controls never crowd it, and eliminate unnecessary steps. **Stripped-back clarity test:** the screen's job and hierarchy must still read with surface styling removed. **Precision:** zero near-misses (no edges that *almost* align or gaps that are *almost* equal); apply **optical correction by eye** where geometry looks off (play triangles, icons inside circles, button text cap-height); every padding, border and margin must be explainable in one sentence; check zoomed-in micro-craft (icon-to-label gaps, line breaks, nested corners, hover states).

**Colour.** Strict role separation: each hue is **either structural/read-only or interactive/actionable — never both**. One accent for interactive/selected. Derive product greys from **one base hue** in a matching warm or cool range, with no near-duplicates. One hue per meaning: amber = a human must act; crimson = wrong or past limit; green = success feedback; one reserved hue for a live recording; AI = ink glyph, no hue; everything else is ink/grey. Never a gradient, wash or tinted row (selection is the one tint). **Contrast sets visual depth:** starting targets are `12–21:1` (dark text on light) / `7–12:1` (light text on dark) for primary ink; `4.5–7:1` for supporting text; `≥3:1` for icons, interactive borders and primary buttons; `1.1–1.5:1` for dividers, quiet backgrounds and disabled states — nothing minor should shout, nothing important should fade. Test matrix: every text colour (helper and placeholder included) on every surface `≥4.5:1` (large text `≥24px` or `≥18.7px` bold `≥3:1`); interactive boundaries/icons/accents `≥3:1`; decorative and disabled exempt; publish computed ratios. **Greyscale test:** no state may rely on colour alone — every screen must still read in greyscale.

**Spacing.** Base 4. Scale `4 · 8 · 12 · 16 · 20 · 24 · 32 · 48 · 64 · 96`; 2, 6, 10, 14, 18 are defects (strokes and component dimensions excepted).

**Type.** Target ≤3 sizes per section (≤5 per screen); reach for weight, tone, space or position before adding a size. Give every text element **one role** (title, body, label, value, action, metadata), styled identically everywhere, and keep long prose to a comfortable line length. Line-heights multiples of 4; weights 400/500/600; tabular lining numerals on tables, KPIs, timers, money; no ligatures or faux bold; product scale is nearly flat (hierarchy from weight and tone), marketing display:body up to 4×. Floors: meta 12, protected/safety data ≥13px web / ≥14pt touch, public pages ≥16.

**Copy.** Sentence case; plainspoken, present tense; no "please", "just", "oops", exclamation marks. Buttons are verbs, ≤3 words (object only when the page has >1 candidate). Titles carry the object (`Delete record?`), the button repeats the verb (`Delete`). Placeholders never repeat the label; forms ask only for what is needed and show progress on multi-step flows. One term per concept (publish a vocabulary table with retired terms). One format per data type (publish a table: dates, times, legal timestamps, money, phone, duration, IDs). Errors are sentences: `Couldn't <verb> <noun>.` + action. Empty = title + ≤1 action. A full sentence ends with a period; fragments do not.

**Never badge a default.** No chip/mark for Active, Signed (in a list), Manual, Accepted, Recommended, `From …`. Mark only values that differ from a column's declared default.

**Affordance, dismissal & responsibility.** Keep 2–3 clear action tiers; action weight matches consequence — forward progress is strongest, destructive actions are serious and spatially set apart. **Honest affordance:** everything interactive looks interactive, and nothing static impersonates a control. Design every reachable control state (hover, focus, pressed, loading, error — and disabled only where platform-required) so action, progress and result stay visible. Cancel xor ✕. Confirm only irreversible or widening actions; reversible deletes use an Undo toast. One feedback level per event. A failed save is never a toast. Buttons are never disabled: show inline errors or hide what the user may not use. Design **empty, loading, error, partial and overflow** states; stress-test with real content (long names, empty fields, dense data, longer translated text); every error, blocked or **finished** state must offer a way forward; keep product-chosen defaults visible and changeable.

**Borders, elevation, light & icons.** **Separation order:** use space first, surface tone second, and borders last — keep borders as light as legible. 1px `line` structure; 1px `line-strong` (≥3:1) controls; 2px only for focus, selection bar, tab underline, selected choice. Draw each border once. Three elevation levels: e0 tone + line; e1 popover/menu/toast; e2 dialog/drawer/sheet. **Single light source:** highlights and shadows must agree on one light source from above. **Icons:** share one size, stroke and style across the product; use an icon only when clearer than a word or already universally known.

## Radius: concentric rule (owner rule)

Ladder example: `r0` 0 · `r1` 4 · `r2` 8 · `r3` 12 · `r4` 20 · `r-full`.

- **child radius = parent radius − gap**, where gap = padding + border between parent edge and child edge; then **round down to the nearest radius token**.
- If **gap ≥ parent radius**, the child keeps its own radius but **never exceeds the parent's**.
- **Flush children** (gap 0, e.g. an image or table inside a card) are **clipped by the parent** (`overflow: hidden`); they carry no radius of their own.
- Examples (ladder above): card `r3` 12 with 4 padding + 1 border → 7 → `r1` 4. Dialog `r3` 12 with 24 padding → gap ≥ radius → child buttons keep `r2` 8 (≤ 12). Sheet `r4` 20 with 8 gap → 12 → `r3`.
- No squircles unless the platform provides them for free.

## Over-explaining detector (run in order, ~2 min)

1. **Echo**: a helper, tooltip, subtitle or caption sharing ≥2 content words with its label/title/neighbour fails.
2. **Same-fact**: any value shown twice fails (P2 exemptions).
3. **Default-badge**: a mark or chip reading Active, Signed (in a list), Manual, Accepted, Required, Recommended, `From …`, Transcribed fails.
4. **Reassurance and mechanics**: "nothing / everything / always / saved automatically / click / tap / use this to / lets you / will" fails unless it is a registry string or states an irreversible consequence.
5. **Restatement, eyebrow, legend & AI-slop tells**: `N of N`, footer count + header count, caption repeating its label, uppercase text, monospaced eyebrow text, `STEP n OF m`, legend for self-evident glyphs, any ⓘ, left accent borders on rounded corners, stacked overlays, or static chips styled like buttons fail.
6. **Persistence, annotation, budget**: a banner or checklist repeating the rail/header; spec text, ticket IDs, file paths, snake_case, HTTP codes; non-data words over budget fail.

Banned pattern examples (before → after): summary sentence → delete; `NOTES AWAITING SIGNATURE / 14 awaiting` → tab `Awaiting signature 14`; `Open review queue →` → the widget is the link; `Saved 10:42 · changes save as you type` → `Saved 10:42`; `Couldn't save record retention. The period is still 5 years. Try again.` → `Couldn't save. Still 5 years.` + `Retry`; dialog essay → one consequence sentence; `Recording` beside the dot → delete.

## Mock-writing contract (prepend to any LLM screen-generation prompt)

> Build only what the user must see or do. No subtitles, eyebrows, ⓘ, helper text, reassurance, legends or annotations. State each fact once. Colour only exceptions: amber = needs a human, crimson = wrong or past its limit, one reserved hue = recording only; never mark a default. One accent primary per view; buttons are never disabled. Sentence case; buttons are verbs; errors are sentences (`Couldn't load records.`); empty = title ≤6 words + ≤1 action. One sans face; mono only for IDs and codes; use the published date formats. Never shorten protected copy. Only 4-based spacing; ≤5 type sizes; ≤3 nested boxes; concentric radii; flat surfaces; sentence-case labels. Use only names from the fixture sheet.

Fixture sheet: define one fictional org, a fixed "today", and 4–24 named records so mocks agree on data. Mocks name layers by token (`DS / <area> / <name>`), bind every fill/stroke/text to a variable, include no annotation text inside frames.

## 30-item screenshot checklist (template)

Procedure: one light screenshot (web 1440 or touch 390), no source, with an overlay (4px grid, guides at left/right content edges, colour readout, text-height ruler). Mark each P / F / N/A. `[V]` by eye, `[O]` with overlay, `[S]` safety. **Ship: 0 F on `[S]` items and on items 1, 4, 5, 11, 12 and detector steps 1–6; ≤2 F elsewhere.**

**Structure:** 1 [V] one Bar, no icon/eyebrow/subtitle/ⓘ/breadcrumb · 2 [O] one lane; bar and tabs start at the same left edge · 3 [V] ≤3 enclosing boxes · 4 [V] ≤1 accent fill · 5 [V] ≤1 tab row, ≤1 view toggle; each fact once · 6 [O] gaps on the scale · 7 [V] overlay geometry; Cancel xor ✕; Save/Discard in one place.
**Type:** 8 [O] ≤5 sizes; protected text ≥13px · 9 [V] one voice · 10 [V] no eyebrow, ALL CAPS, Title Case, ellipsis; period rule.
**Colour:** 11 [O] ≤2 semantic hues, ≤1 mark per table row, bounded marks elsewhere; structural vs interactive hues never overlap · 12 [V] no mark/chip on a default; no provenance chip · 13 [V] reserved recording hue only on the recording dot · 14 [O] 3 text/placeholder pairs ≥4.5:1, 2 control boundaries ≥3:1, status dots ≥3:1; screen reads in greyscale · 15 [V] no gradient, blur, in-flow shadow, dashed border, tinted row, or left border on rounded corners.
**Components:** 16 [V] status = mark + word, ≤1 per row · 17 [O] tables: header, row heights, numerics right-aligned · 18 [V] no disabled button; honest affordance (nothing static looks tappable) · 19 [V] one feedback level per event · 20 [V] skeleton for loading; empty = title + ≤1 action; partial/overflow/finished states offer a way forward · 21 [V] AI content shows provenance only until reviewed · 22 [V] agent/automation rows per spec · 23 [V] forms: labels above, placeholders don't repeat labels, optional marked, `line-strong` borders, field notes for errors · 24 [V] marketing: ≤8-word H1, one primary, ≤1 dark band, no eyebrow or NEW pill, ≤2 overlays.
**Copy:** 25 [V] data formats · 26 [V] verbs, nouns, nav names from the vocabulary · 27 [V] slot caps and Consequence budget.
**Safety `[S]`:** 28 [V] protected strings complete; product-defined identity/context strip and critical-safety line present on every high-stakes record surface · 29 [O] touch: targets ≥44, input text ≥16, primary in bottom 40% · 30 [V] live-capture / recording screens: ≤3 words per control, hue only on the live dot, destructive only behind `⋯` + native alert with the safe action focused.

## Gates (automate what you can)

`no-hex` + token-only (colour, spacing, radius, font size, duration, line-height ×4); `no-disabled-button`; `single-primary`; `protected-key-only`; `no-info-icon` + `no-subtitle-prop` + slot caps; reserved-hue allowlist; closed status enum; `no-serif-in-product`; `copy-lint` (caps, ellipsis, detector #4 words, repeated strings); `contrast-matrix` generated from the token source in light and dark. Single `tokens.json` generates CSS, SwiftUI, Dart and design-tool variables.
