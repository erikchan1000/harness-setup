---
name: mobile-ui-refactor
description: >-
  Refactors and overhauls mobile app UI for clarity, craft, and usability across
  Native iOS (SwiftUI, WidgetKit, SpriteKit, Rive, Lottie) and Flutter / Material 3.
  Use when redesigning mobile screens, improving layouts, building adaptive
  light/dark themes, polishing spatial/canvas-first apps, adding tokenised mobile
  motion, or when the user asks for a major visual refresh, UI refactor, or
  "make it look better" on mobile.
---

# Mobile UI refactor

## Mindset

- **Favor the greater good:** if a structural restructure (navigation, information architecture, component breakdown) serves users better than surface tweaks, propose and implement it. Layout changes beat colour tweaks.
- **Layout explains (`reputable-design-system` guardrails):** carry the core design-system bar into every mobile refactor — **P1–P8**, **<40 non-data words per touch screen**, one primary action per view, flat surfaces with 1px structure, ≤3 nested boxes, **concentric radii** (`child radius = parent radius − gap`, rounded down to the nearest token; flush children clipped), 4-based spacing, and never badge a default. Run the **6-step Over-Explaining Detector** (echo, same-fact, default-badge, reassurance/mechanics, restatement/eyebrow/legend, persistence/annotation/budget) on every redesigned screen.
- **Mobile-first ergonomics:** thumb zones (primary CTA anchored in the bottom 40%), safe areas, Dynamic Type / font scaling, clear scroll affordances, and one-hand reachability.
- **Adaptive themes (Light/Day + Dark/Night):** design semantic palettes intentionally for both appearances (or the app's deliberate day/night cycle). Never paste a light theme onto dark or vice versa; verify WCAG AA contrast (≥4.5:1 text and placeholders, ≥3:1 controls/boundaries) in every supported appearance, and verify no state relies on colour alone (screen still reads in greyscale).
- **Separation, precision & honest affordance:** separate groups with **space first** (tighter gaps inside groups than between), then surface tone, and hairline borders last; optically centre irregular shapes (play triangles, circular icons, button text) and eliminate near-miss edges/gaps. Everything tappable must look tappable and nothing static may impersonate a control. Design **loading, empty, error, partial, overflow, and finished** states — every error, blocked, or finished state must offer a clear way forward.
- **Register-aware motion:** strict zero-overshoot token curves on B2B/clinical UI and on **all** HUD chrome, sheets, alerts, and navigation; organic spring physics are allowed only on playful/cozy consumer subjects (avatars, pets, eggs, collectibles, spatial world props). Always honour Reduce Motion.

## Design, Asset & Refactor Workflow

1. **Audit** — Capture primary user goals, pain points (density, hierarchy, discoverability), and protected/safety copy that must never be shortened or dropped. Produce a concise **over-explaining ledger** (`before → after` strings) using the 6-step detector.
2. **Reference & Mock (Mobbin + Paper)** — Study proven native flows via the **`mobbin` MCP** (`search_screens`, `search_flows`, `search_sections`; never crawl with headless browsers). For major overhauls, bind tokens and mock key screens in **`paper` MCP** (or inspect existing source specs via **`figma` MCP** in the main session) before rewriting code.
3. **Graphic & Motion Assets (Recraft + Rive + LottieFiles + `image-generator`)** —
   - **`recraft` MCP** (`https://mcp.recraft.ai/mcp`, main-session OAuth): true editable SVG vectors, style-locked 2D art/illustrations/props, background removal, and upscaling.
   - **`image-generator` subagent:** raster stills, atmospheric photography, and textures (`STYLE` + `scene` + `AVOID` prompt contract).
   - **`rive` MCP** (`rive-mcp-server`, free/local): editor-less `.riv` state machines (`riv_import_svg`, `riv_rig_character`, `riv_slice_image`, `riv_lottie_import`), verified with VLM filmstrip critique (**`riv_critique`**) and target-runtime checks (**`riv_preflight`** for iOS/SwiftUI or Flutter), plus local **`riv_studio`**.
   - **`lottiefiles` MCP** (`mcp-server-lottiefiles`, free/local): curated Lottie catalog search/retrieval (`lottie-ios` / Flutter `lottie`) or import into Rive.
4. **Redesign Intent** — State the visual/UX direction in one concise paragraph before editing code (e.g. "full-bleed spatial canvas, minimal floating top pill, bottom thumb-anchored primary action, adaptive daylight/twilight palette").
5. **Implement** — Tokenised colours, type scale, 4-based spacing, concentric radii, modular composable views/widgets, and semantic accessibility.
6. **Verify** — Check Light + Dark contrast (including placeholders and greyscale readability), Dynamic Type / large text, real-content stress (long names, empty fields, dense data, longer translated copy ~30–40%), dynamic-image extremes (pure white, pure black, missing), VoiceOver / TalkBack semantics, touch target sizes, Reduce Motion, and zero overflow on compact widths (375–390pt iOS / 360dp Android).

---

## Platform A — Native iOS (`SwiftUI`, `WidgetKit`, `SpriteKit`, `Rive`, `Lottie`)

- **HIG ergonomics & touch targets:** every interactive control is ≥ **44×44pt** (expand hit regions with `.contentShape(Rectangle())` and `.frame(minWidth: 44, minHeight: 44)`). Anchor the single primary action in the bottom thumb zone respecting safe-area insets.
- **Adaptive Light/Day + Dark/Night palettes:** use semantic color tokens (Asset Catalog dynamic colors / `Color` token enum) that shift cleanly between Light/Day and Dark/Night surfaces; never hardcode raw hexes inside views.
- **Typography & layout:** use Dynamic Type semantic styles (or scaled custom fonts via `Font.custom(_:size:relativeTo:)` and `@ScaledMetric`), `.monospacedDigit()` on counters/timers/money, 4pt-aligned spacing, protected/safety text ≥14pt, and concentric radii (`RoundedRectangle` / `ContainerRelativeShape`).
- **Spatial / canvas-first & `SpriteKit` scenes:** keep 60fps walkable/interactive worlds unobstructed; float only essential HUD chrome inside safe areas with crisp tokenised surfaces; preload `SKTextureAtlas` assets, clamp `update(_:)` delta-time, pause `SKView` when backgrounded, and snap camera tracking when Reduce Motion is enabled.
- **`WidgetKit` surfaces:** extreme glanceability (1–2 core facts, zero helper prose or eyebrow clutter), concentric corner alignment via `ContainerRelativeShape`, clean deep links, and shared semantic palette tokens.
- **Motion & Haptics:** drive transitions from a single `MotionTokens` file (zero bounce/overshoot on HUD chrome/sheets; bounded springs on living consumer subjects only). Integrate `.riv` state machines (`rive-ios`, pre-checked with `riv_preflight` + `riv_critique`), `lottie-ios`, and `.sensoryFeedback(...)` / `CoreHaptics`. Always branch on `@Environment(\.accessibilityReduceMotion)`.
- **Accessibility (`VoiceOver`):** meaningful `.accessibilityLabel`, `.accessibilityElement(children: .combine)` on composite rows, `.accessibilityHidden(true)` on decorative art, and `.accessibilityAddTraits` on custom interactive elements.

---

## Platform B — Flutter / Material 3

- **Touch targets & ergonomics:** enforce ≥ **48×48dp** interactive targets (`kMinInteractiveDimension` / `MaterialTapTargetSize.padded`), thumb-first bottom primary actions, and safe-area padding (`SafeArea`).
- **Theme tokens (Light & Dark):** read from `Theme.of(context)` (`ColorScheme`, `TextTheme`, and typed `ThemeExtension` design tokens) with deliberate Light and Dark `ThemeData` definitions. Avoid scattered hardcoded colours.
- **Material 3 & composition:** match the product's register (crisp enterprise vs. expressive consumer) cleanly. Prefer small composable `StatelessWidget`s over giant `build` methods, and use `const` constructors to prevent unnecessary rebuilds.
- **Motion & vector assets:** centralise durations/curves in `MotionTokens`, integrate `rive` (verified via `riv_preflight` + `riv_critique`) and `lottie`, `dispose()` every `AnimationController`, and honour `MediaQuery.disableAnimationsOf(context)` + `TickerMode`.
- **Accessibility (`Semantics` / TalkBack):** label icon-only controls with `Semantics`, exclude purely decorative art (`ExcludeSemantics`), test with 2× text scaling (`MediaQuery.textScalerOf`), and verify zero `RenderFlex` overflow at 360dp width.

---

## Checklist (major refactors)

- [ ] **Layout explains (P1–P8):** <40 non-data words per screen, zero echo/helper/eyebrow/default-badge clutter (6-step Over-Explaining Detector passed)
- [ ] **Hierarchy & actions:** one clear focal point and ≤1 primary accent action per view, positioned in the thumb zone; destructive/secondary de-emphasized
- [ ] **Geometry & tokens:** 4-based spacing scale, concentric radii, ≤5 type sizes, ≤3 nested boxes, single token source (no stray hexes or literal durations)
- [ ] **Adaptive surfaces:** Light/Day and Dark/Night palettes hit WCAG AA contrast (≥4.5:1 text & placeholders, ≥3:1 controls) and read unambiguously in greyscale (never colour alone)
- [ ] **States:** loading (skeleton), empty (title ≤6 words + ≤1 action), error (one sentence + action), partial, overflow, and finished states handled cleanly — every dead-end offers a way forward
- [ ] **Motion & assets:** Reduce Motion honoured; HUD chrome zero-overshoot; `.riv` files passed `riv_preflight` + `riv_critique`
- [ ] **Accessibility:** ≥44pt (iOS) / ≥48dp (Flutter) tap targets, VoiceOver/TalkBack semantics, Dynamic Type / large text with zero overflow

## Output style

When doing large UI refactors: briefly summarize **what changed and why** (including any over-explaining cuts), then deliver clean, modular code. Offer optional follow-ups (e.g. Rive micro-interactions, WidgetKit companion, Recraft icon/prop pass) only when they fit scope.
