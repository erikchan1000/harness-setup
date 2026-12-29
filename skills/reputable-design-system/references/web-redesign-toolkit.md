# Web redesign toolkit (distilled craft, specs, motion & banlist)

Distilled from 18 open-source UI, anti-slop, component, motion, color, cartography, and visual-craft repositories for high-trust, high-density B2B/clinical web apps (Next.js, React 19, Tailwind v4, Radix UI).

## 1. Audit & steering workflow (`unslop` + `impeccable`)

Before editing any existing screen, classify its state:
- **Heavy slop:** structural rewrite using the 9-pass redline order below.
- **Light slop (Polish Mode — default for mature design systems):** preserve existing brand tokens and layout geometry; fix only concrete audit defects. Never redesign a healthy screen just to make it look different.
- **No slop:** max 2–3 surgical tweaks, then stop.

### 5-line Direction Lock (write before any redesign)
1. **Product:** who uses it and what job disappears.
2. **Character:** 3 concrete adjectives — ban generic words (`clean`, `modern`, `sleek`, `minimal`, `premium`).
3. **World:** physical material referent (e.g., dense clinical paper, architectural hairline chart).
4. **Moments:** the 1–2 content regions allowed to carry visual richness ("quiet chrome + 1 bright element").
5. **Signature:** 1 consistent craft detail across the product, not 5 competing flourishes.

### 9-Pass Redline Order (`unslop`)
1. **Spacing:** 4px scale only; no arbitrary `mt-[13px]` nudges; tighter gaps inside groups than between; sidebar rows 32–36px.
2. **Color:** one tinted neutral ramp + 1 interactive accent; semantic hues strictly for exceptions.
3. **Icons:** single family, size, and stroke weight; zero emoji nav/status markers; zero `✨` AI sparkles.
4. **Copy:** sentence case; no `Welcome back! 👋`, exclamation marks, or hype; every KPI delta carries a reference baseline (`+12% vs prior 30d`); no trailing periods on labels/buttons.
5. **Typography:** weights 400/500/600; sentence case over tracked ALL-CAPS; tabular lining numerals on all metrics/dates/money; mono strictly for IDs/codes.
6. **Layout:** match format to intent (lists to scan, tables to compare, cards only for bounded interactive units).
7. **Details:** concentric nested radii (`R_inner = R_outer - gap`, rounded down); quiet mono/keycap badges.
8. **Visuals:** honest empty states, zero dummy/sample data, zero nested card-in-card chrome.
9. **Motion:** confirm state changes (`<=280ms`, zero bounce); cut decorative animations.

### Scoped Steering Verbs & Deterministic CI Gate (`impeccable`)
Target one section/component closely rather than vague "make it look better" prompts:
- **Steer:** `quieter` (cut chrome/noise), `distill` (remove redundant controls/copy), `typeset`, `layout`, `animate` (functional transitions only), `clarify` (microcopy). *(Skip `overdrive` and `delight` in clinical/high-stakes B2B UI.)*
- **Verify:** `audit` (technical a11y/perf/theming/responsive ranked **P0–P3**), `critique` (UX heuristics), `harden` (error, empty, overflow, i18n, long-name edge cases), `polish`.
- **Deterministic detector:** run `npx impeccable detect <paths> --sarif` in CI/local QA alongside `axe-core` and visual regression to catch slop tells deterministically with zero LLM cost.

## 2. Component & spec architecture (`shadcn-ui` + `dimensional-drawing` + `looseleaf` + `liquid-glass`)

- **Open-code composition (`shadcn-ui/ui` `skills/shadcn/rules`):**
  - Expose `data-slot` hooks on every primitive for clean styling composition; use `cn()` + CVA variants (`className` for layout, never ad-hoc color/font overrides).
  - Prefer `flex flex-col gap-*` over `space-y-*` / `space-x-*` (avoids margin-collapse bugs).
  - Use `size-*` for equal dimensions and `truncate` shorthand; never hardcode manual `z-index` on Radix overlays.
  - Forms: compose with `FieldGroup` + `Field` + `FieldSet`/`FieldLegend`, setting `data-invalid` on `Field` and `aria-invalid` on the input.
  - Accessibility: always wrap `SelectItem`/`DropdownMenuItem`/`CommandItem` inside `*Group`; always provide `DialogTitle`/`SheetTitle` and `AvatarFallback`.
- **Dimensional Component Spec Sheets (`enesozturk/dimensional-drawing`):**
  - Before implementing complex dense chrome (tables, sticky safety headers, split inboxes, document shells), write a monochrome slot spec declaring `HUG / FLEX / FILL` sizing and formula-derived tokens (e.g., `H1 = 2·S1 + H3`, `R2 = R1 − B − S6` matching concentric radii). Mark unknown dimensions `[TBD]` rather than inventing numbers.
- **CSS-Driven States & Density (`kevintngo/looseleaf` architecture only — reject hand-drawn skin):**
  - Keep hover/press/focus/selected states strictly in CSS (`data-state`, `:hover`, `:focus-visible`) with zero React re-renders.
  - Support explicit density tiers via `data-density="compact" | "default" | "comfortable"` mapped to tokens, and verify Windows `forced-colors` (`outline: 2px solid`, never `box-shadow`-only focus rings).
- **One-Verb Primitive Taxonomy (`bilalgursen/liquid-glass` naming discipline only — reject WebGL glass):**
  - Maintain a crisp **"Use for / Do not use for"** table for every shared primitive so agents never spawn duplicate wrapper components.

## 3. Motion & live numerics (CSS-first + lazy GSAP + `sfinterface-numbers`)

1. **Tier 1 — 0 kB CSS Default:** Use Tailwind v4 `@starting-style`, `transition-behavior: allow-discrete`, and `grid-template-rows: 0fr -> 1fr` for popovers, dialogs, drawers, row hover/press, and accordions (`<=280ms`, zero overshoot).
2. **Tier 2 — Lazy GSAP (`next/dynamic` only):** Core GSAP (~24 kB gz, now 100% free via Webflow including `Flip`, `ScrollTrigger`, `CustomEase`) must **never** enter static shell/layout chunks when routes have tight bundle budgets. Load dynamically only for:
   - `Flip` layout-state choreography (calendar day-focus expand, drag-reparent settles, tab underline glides)
   - Multi-step interactive timelines (split-inbox triage row-clear collapse, drawer choreography)
   - Marketing pages (`ScrollTrigger` reveals, once-only).
   - Always use `gsap.matchMedia()` + `gsap.context()` / `useGSAP()`, `duration <= 0.28`, `power2.out`/`power3.out`, zero `back`/`elastic`/`bounce`, and `clearProps: "transform"`.
3. **Tier 3 — Accessible Live KPI Counters (`wheresryan22/sfinterface-numbers` pattern):**
   - For live-updating dashboard KPI tiles only (never static table cells), render visual per-digit rolling columns inside `aria-hidden="true"` backed by a single formatted `Intl.NumberFormat` string for screen readers. Cap at `<=200ms`, `tick` transition, `blur={false}`, `tabular-nums`, instant swap under `prefers-reduced-motion`.

## 4. Offline color, cartography & visual asset tooling (0 kB runtime JS)

- **Pigment-Harmonized Token Synthesis (`rvanwijnen/spectral.js` — offline build-time only):** Use Kubelka-Munk + OKLab/OKLCh offline to generate harmonious avatar, chart, or territory color ramps without muddy sRGB gray midpoints; verify every pair against WCAG AA (`>=4.5:1` text, `>=3:1` strokes/dots) and freeze as static CSS tokens. Never import at runtime.
- **Minimalist Cartographic Hierarchy (`originalankur/maptoposter` — static assets & basemap spec):** Strip commercial POIs/highway shields; let subtle road-class hairlines and muted water/canvas planes stay quiet so operational pins and routes own 100% of contrast. Export static theme-matched SVG/WebP maps for marketing and geo empty states.
- **Hairline & Geometric Accents (`lucasmarkes/hairline`, `wheresryan22/anatomy`, offline `css-doodle` SVG export):** Restrict strictly to marketing pages, architecture docs, auth brand panels, or low-frequency empty states as static `<svg>` or lazy client islands — never inside dense operational tables or forms.

## 5. Clinical / high-stakes B2B product UI banlist

Never install or ship any of the following in product `/app` bundles:
- **WebGL / WebGPU / 3D / Fragment Shaders** (`three.js`, `glsl-studies`, `bilalgursen/liquid-glass`, `DavidHDev/canvas-ui`, `xikhar/pixelcore`) — including no swirling WebGL "AI orbs" over chat/agent headers; degrades text legibility, WCAG contrast, VDI/laptop thermals, and route bundle budgets.
- **DOM-Distorting Canvas Overlays** (`canvas-ui` fluid/glass/fire effects over live HTML/PHI).
- **Animated ASCII Art / Terminal Gimmicks** (`bas3line/ascii`) — reserve monospace strictly for IDs/codes.
- **Stroke Handwriting Engines** (`gkurt/tegaki` / HarfBuzz WASM) or **Hand-Drawn Sketchbook Skins** (`looseleaf` visuals).
- **Runtime Generative Web Components** (`<css-doodle>`) or **Runtime Color-Mixing Libraries** (`spectral.js` in client JS).
- **Retro Pixel Art** (`pixelcore`) on either product or institutional marketing surfaces.
