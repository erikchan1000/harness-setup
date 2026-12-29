---
name: mobile-native-feel
description: >-
  Cross-app baseline system for authentic iOS-native mobile feel across Flutter,
  SwiftUI, and React Native apps. Covers Apple HIG, WWDC Fluid Interfaces
  physics (1:1 tracking, 0.998 momentum projection, 0.55 rubber-banding,
  velocity-seeded springs, interruptibility), sheet & drawer archetypes
  (grabber vs. close X, multi-detent drag-and-hold, zero stacked drawers),
  native push navigation & left-edge swipe-back preservation, iOS 18
  card-to-fullscreen zoom expansion, iOS 26 Liquid Glass chrome, cozy/top-craft
  micro-interactions, anti-stagger choreography, phase-synced haptic
  choreography (UIKit + CoreHaptics), WidgetKit/ActivityKit glanceability, and
  the iOS Slop Test. Use when designing, implementing, auditing, or polishing mobile navigation, sheets,
  drawers, transitions, micro-interactions, controls, cards, mini-games, or
  haptics on any mobile app.
license: MIT
---

# Mobile Native Feel (Cross-App iOS-First Baseline)

Apply this baseline to make any mobile app (Flutter, SwiftUI, or React Native)
feel like a fluent, trustworthy native iOS product rather than a web or generic
cross-platform port.

> **Core diagnostic ("The iOS Slop Test"):** *Would a fluent iPhone user trust
> this app immediately, or pause at an off-spec control, dead grabber, or broken
> edge-swipe?* Use familiar iOS patterns wherever they exist so nothing is learned twice; when breaking a convention, the payoff must justify the cost on every repeat use — save novelty for **one signature moment**.

---

## 1. Sheet & Drawer Archetypes (Grabber vs. `×` + Zero-Stacking Law)

Apple HIG separates **drag/resize affordance** (the grabber pill) from
**state-termination** (`×` / `Cancel` / `Done`). Classify every sheet into
exactly one archetype:

| Archetype | Grabber (`36×5pt` iOS 18; `~50–60×5pt` iOS 26) | Explicit `×` / `Cancel` / `Done` | Rules |
| :--- | :--- | :--- | :--- |
| **1. Single-detent dismissible sheet** (quick pickers, composers, confirmations, alerts-as-sheets) | **Show** (must be genuinely draggable to dismiss) | **Omit redundant `×`** — rely on drag-down + scrim tap + VoiceOver dismiss action. Keep `Cancel`/`Stay` row on destructive confirmations (never triple-exit: grabber + `×` + `Cancel`). | Auto-fits content height; scrim dims softly behind it. |
| **2. Multi-detent resizable workspace drawer** (catalogs, wardobes, maps, editors over a live canvas) | **Show** (must support interactive drag-and-hold between detents, e.g. `25% / 55% / 88%`, plus tap-grabber toggle for VoiceOver) | **No floating `×` fighting the grabber inside the sheet header.** If the background canvas is undimmed/interactive, provide one unambiguous stage exit (`Done` or `<` Back — never both). | Set `largestUndimmedDetent` so lower detents leave the live canvas interactive at `0.0` scrim opacity; interpolate scrim only above that detent. |
| **3. Full-screen modal cover / non-dismissible transaction** (paywalls, auth gates, camera, unsaved-edits forms) | **Hide** — never render a dishonest grabber on a non-draggable view | **Required:** top-trailing `×`, or leading `Cancel` + trailing `Done`/`Save`. | Disable interactive dismiss during active payment/mutation (`interactiveDismissDisabled`). |

### Hard Laws for Sheets & Modals
1. **Zero stacked drawers:** Never present a bottom sheet on top of another bottom sheet (max **1 sheet layer** and **1 dim scrim** at any time). Instead:
   - Use **in-sheet navigation** (pushing a step inside the same morphing sheet container) for multi-step flows within one domain, OR
   - Use an **inline contextual banner/CTA** inside the active drawer → dismiss the drawer cleanly → present a dedicated **full-screen modal cover** (ideal for paywalls), OR
   - Promote full interactive sub-flows to **pushed pages** or **card-to-fullscreen zoom routes**.
2. **Zero fake grabbers & UIKit auto-hide hygiene:** Every rendered grabber pill must respond 1:1 to vertical drag. On `UISheetPresentationController`, grabbers auto-hide in **compact height full expansion**, **stacked modals**, and **fixed single non-resizable detents** — never force a decorative grabber onto those states.
3. **Scroll-to-sheet handoff & undimmed canvas pairing:** Dragging up on an inner scroll view at a lower detent expands the sheet before scrolling content; dragging down when `scrollOffset == 0` pulls/dismisses the sheet without lifting the finger.
   - **SwiftUI / UIKit:** Pair `largestUndimmedDetentIdentifier = .medium` (`.presentationBackgroundInteraction(.enabled(upThrough: .medium))`) with `prefersScrollingExpandsWhenScrolledToEdge = false` when scrolling at `.medium` should take priority over sheet expansion.
   - **Flutter pitfall:** `BouncingScrollPhysics` absorbs downward overscroll at `scrollOffset == 0` unless explicitly intercepted via `NotificationListener<ScrollNotification>` (`OverscrollNotification` / boundary `ScrollUpdateNotification`) or a dedicated sheet scroll controller.
4. **iOS 26 Liquid Glass sheets (system-first rule):** On iOS 26, partial `.medium` sheets float as translucent Liquid Glass platters and morph seamlessly into opaque edge-attached `.large` sheets on expansion. **Strip custom `.presentationBackground()` and legacy `UIBlurEffect` overrides** on system `.sheet` presentations so native morphing works cleanly.

---

## 2. WWDC Fluid Interfaces Physics (Track vs. Release)

Split every continuous gesture into two strictly separated phases (see
`references/fluid-interfaces-and-sheets.md` for full equations & Flutter/SwiftUI
code):

### Track Phase (Finger Down)
- **Strict 1:1 tracking:** Zero easing, zero duration, zero spring lag, zero heavy widget-tree rebuilds per move frame. Drive transforms directly from a value/controller.
- **Respect grab offset:** Never snap an element's center to the finger on touch-down.
- **Single-source linked visuals:** Derive scrim opacity, background scale (`1.0 → 0.92–0.94`), and corner radius directly from the drag progress scalar so everything stays locked together on reversal.
- **Rubber-banding past bounds:** Never hard-clamp at `0` or max height. Apply Apple's asymptotic resistance curve (`c = 0.55`, `D` = viewport/container dimension):
  ```text
  visualDelta = (rawDelta * D * 0.55) / (D + 0.55 * abs(rawDelta))
  ```

### Release Phase (Finger Lifted)
- **Momentum projection (not position-only):** Compute the projected rest offset from release velocity $v_0$ (pt/s) using iOS normal deceleration $d = 0.998$ (`0.99` for snappier cards):
  ```text
  projectedOffset = currentOffset + (v0 / 1000) * (d / (1 - d))
  ```
  Pick the nearest detent or dismiss target from `projectedOffset` (or dismiss when flicked downward `> 700–1000 pt/s` or dragged `> 35–40%` past min detent).
- **Velocity-seeded spring settle:** Hand $v_0$ directly into a spring (`SpringSimulation` in Flutter / SwiftUI spring).
  - **Default UI / HUD / sheets / nav (Register A):** Critically damped, **zero overshoot** (`bounce = 0.0`, `duration = 0.35–0.45s`, `dampingRatio = 1.0`).
  - **Playful/momentum-driven consumer objects (Register B):** Add light bounce (`bounce = 0.10–0.25`, `dampingRatio ≈ 0.75–0.85`) **only** when carried by physical gesture momentum or on living consumer subjects (avatars, cards, rewards). Button-triggered closes never bounce.
- **120Hz ProMotion:** On iOS cross-platform builds (Flutter/RN), set `CADisableMinimumFrameDurationOnPhone = true` in `Info.plist`.

---

## 3. Navigation & Transition Taxonomy

Choose the exact transition that matches spatial hierarchy:

| Transition | Exact Native Mechanic | Use For | Never Use For |
| :--- | :--- | :--- | :--- |
| **Push (R → L)** | Incoming slides `100% → 0%` with soft left edge shadow; outgoing parallaxes `0% → -33%` + `~10%` dim; left `20pt` edge supports 1:1 interactive swipe-back (`>50%` or fling commits). | Hierarchical drill-down with a `<` Back arrow (Settings → Sub-setting, List → Detail, Thread, Onboarding steps). | Peer bottom-tab switches; modal transactions with `×`. |
| **Bottom Sheet (B → T)** | Drag-and-hold detents, scroll handoff, velocity-seeded spring. | Self-contained contextual tasks or live-canvas tool drawers. | Stacked sheet-over-sheet flows. |
| **Card-to-Fullscreen Zoom** (iOS 18 `.zoom`) | Tapped visual card lifts, morphs bounds + corner radius into full-screen page; vertical drag-down or edge-swipe collapses smoothly back into the source card slot. | Rich visual cards with distinct artwork/media (Mini-Game cards, Polaroids/Photos, Daily Prompt cards, Editorial cards). | Plain settings rows, text lists, utility confirmations. |
| **Full-Screen Cover (B → T, opaque)** | `fullscreenDialog: true` / `.fullScreenCover`; explicit `×` top-trailing, no edge-swipe pop. | Paywalls, auth/onboarding gates, camera/capture, immersive modes. | Quick contextual pickers. |
| **Cross-Dissolve (`140–220ms`)** | Fast opacity fade, zero spatial slide. | Peer bottom-tab switches; Reduce Motion replacement for slides/zooms; skeleton → content swaps (`240ms`). | Hierarchical drill-downs. |

### Critical Cross-Platform Navigation Guards & iOS 26 Liquid Glass Chrome
1. **Flutter `GoRouter`:** Always use `CupertinoPage(key: state.pageKey, child: ...)` for push routes. **Never use `CustomTransitionPage`** for standard back-arrow routes — it silently strips `_CupertinoBackGestureDetector` and kills edge-swipe-back.
2. **Never use `context.go()` for push screens:** Calling `go()` replaces the stack, killing both the slide transition and swipe-back. Use `push()` + `canPop() ? pop() : go(fallback)` on every back-arrow screen.
3. **Carousel vs. Back-Swipe Arbitration:** Wrap full-bleed horizontal carousels in a left-edge (`dx < 36pt`) yield guard so the system edge-swipe-back recognizer always wins at the left bezel.
4. **Hide root tab bar/dock on pushed detail composers** (e.g., reply threads with keyboard input), and **never** use hamburger drawers on iOS.
5. **Flutter `ZoomCardPageRoute` & `CupertinoSheetRoute` cautions:** In custom `Hero` card-to-fullscreen routes, interpolate `BorderRadius` explicitly in `flightShuttleBuilder` and avoid wrapping the hero subtree in an unclipped/hard-clipped `Material` widget that breaks rounded-corner morphing. For standard full-height sheets, `CupertinoSheetRoute` applies the native `~8%` (`0.92`) background scale-down automatically.
6. **iOS 26 Liquid Glass Chrome (System-First Rule):**
   - **Glass is for floating navigation/control chrome only** — **never** apply `.glassEffect` to content rows/cards, and **never** stack glass-on-glass.
   - Strip legacy `UIBlurEffect` / custom background overrides on system `TabView`, `NavigationSplitView`, and `.sheet` so iOS 26 glass transitions render natively.
   - Use `TabView` `.tabBarMinimizeBehavior(.onScrollDown)` + `.tabViewBottomAccessory` for floating status/player bars; group floating controls inside `GlassEffectContainer` with `.glassEffect(_:in:)`, `.glassEffectID(_:in:)` (morphing), and `.interactive()`, and choose `ScrollEdgeEffectStyle` (`.soft` vs. `.hard`) intentionally under scrolled bars.

---

## 4. Choreography, Interruptibility & Micro-Interactions

### Frequency Gate & Anti-Stagger Laws
- **100+ times/day** (repeated tab switches, search filters, command menus): **zero or near-zero animation**.
- **Occasional** (sheets, cards, drawers): crisp `140–300ms` transitions.
- **Rare / celebratory** (onboarding, first reveal, mini-game win): earned delight budget.
- **One entrance per container:** Never animate a sheet/page sliding in *and* stagger its child rows.
- **No uniform mechanical staggers:** Avoid `delay = i * 100ms` across long lists. When first-run choreography is warranted, keep gaps `30–60ms`, total group budget `≤ 300ms`, cap to the first ~4–6 visible items, and make exits **simultaneous and faster** than entrances.
- **Origin-aware popovers:** Anchor menus/tooltips to their trigger edge starting at `scale(0.92–0.97) + opacity: 0` — **never `scale(0)`**. Never use `ease-in` on entrances.

### Mandatory Interruptibility Rules
1. **Animate from live on-screen value** — never reset to a logical start value on mid-flight reversal.
2. **Never lock input during transitions** — zero `isAnimating` click guards.
3. **Mutate state immediately on trigger**, never inside `onAnimationEnd`.
4. **Release hit-testing immediately on dismiss** so taps pass through to underlying controls while an overlay fades out.
5. **QA stress tests:** Reverse a sheet at 30% & 70% open; tap a toggle 5× in 1s; grab a closing drawer mid-flight and fling it back open; switch tabs A → B → C rapidly.

### Reduce Motion Contract
Always check `accessibilityReduceMotion` / `MediaQuery.disableAnimationsOf(context)` (plus any in-app comfort toggle). When enabled:
- Replace slides, 3D flips, zoom expansions, staggers, and spring bounce with short opacity crossfades (`120–180ms`) or instant state swaps.
- **Keep 1:1 finger tracking** (it is user-driven direct manipulation, not autonomous motion).
- **Keep deterministic linear progress feedback** on hold-to-confirm controls (e.g. a linear ring/fill) while locking scale to `1.0` and suppressing breathe/echo/bounce.

### 2026/27 Custom Hold & Tap Tactile Patterns (Beyond Default `scale(0.95)`)
Avoid generic Material ripples or flat uniform scale-down on modern iOS-native apps. Design a cohesive **5-tier brand-aligned tactile language** at **60–120 Hz** with zero `saveLayer` overhead:
1. **Tier 1 — CTAs & Glass Chrome (Touch-Point Specular Sheen + Letterpress Sink):** Pair crisp `70–90ms` press-down (`0.96–0.985` scale) with a `1–1.5pt` shadow compression/sink and a **touch-point radial specular/lensing sheen** (`normalizedLocalTouch` + directional rim highlight, using warm/brand tint in dark/bedtime themes — never harsh `#FFFFFF`). Release via a **critically damped Register-A spring** (zero overshoot). Under Reduce Motion, replace scale/sink with a crisp `120ms` tonal press wash + `1.5pt` rim.
2. **Tier 2 — Rich Cards & Keepsakes (2.5D Touch-Coordinate Tilt):** Apply subtle perspective tilt (`Matrix4..setEntry(3, 2, 0.0012)` with `2.2°–3.8°` max tilt toward finger coordinates) + opposite-edge specular rim + directional shadow shift; settle via an **organic Register-B spring**. Cancel cleanly on scroll drag (`> 12pt` slop).
3. **Tier 3 — Hold-to-Confirm / Hold-to-Charge:** Drive progress strictly on `Curves.linear` (never ease-in/out — users must judge exact time remaining) with a continuous progress arc/border, subtle `±1.2%` organic micro-breathe, `CoreHaptics` intensity ramp, brief `30–40ms` hitstop + release pop + single echo ring on commit, and a **brisk `140ms` abort snap-back** on early release (never leave a lingering partial fill).
4. **Tier 4 — Floating Pills, Docks & Toggles (Volume-Preserving Elastic Stretch):** On rapid slide/switch, apply GPU-only `Matrix4.diagonal3Values(sx, sy, 1)` where `sx = 1 + clamp(|vx| / 2800, 0, 0.14)` and `sy = 1 / sqrt(sx)` (zero layout thrash), settling via critically damped spring.
5. **Tier 5 — Characters, Pets & Playful Game Objects (Pillow-Clay Squash):** Cap squash-and-stretch at `≤ 8–9%` pivoted at the ground/foot anchor (`Alignment(0, 0.65)`) so grounded subjects stay planted while reacting smoothly at 60–120 Hz around any lower-fps cel art. Always initialize `AnimationController`s eagerly in `initState()` (never lazy `late final = AnimationController(...)`, which throws `createTicker` during `dispose()` if unmounted untouched).

### Cozy & Top-Craft Product Patterns
- **Non-blocking celebration law (Duolingo):** Update state optimistically on action; never trap users behind unskippable completion cutscenes — allow instant tap-through or swipe dismissal at any frame.
- **Non-punitive absence & streak empathy (Finch / Paired):** Zero dead pets, zero guilt copy, and zero harsh red alarms on missed days; greet returning users with warm welcome-back states and humane streak protection.
- **Asymmetric blind-lock reveal choreography (Paired):** Breathable sealed/blurred partner card → `80ms` anticipation dip (`scale 0.97`) → unblur (`sigma 14 → 0`, `420ms easeOutCubic`) + lock pop + inline quick-react pills.
- **Drag-and-hold slot-parting physics (Things 3):** Sibling list/board slots part smoothly around a dragged item with critically-damped elasticity (`200–250ms`) and `.selectionChanged` ticks only on discrete slot index change.
- **Tabular figures & keyboard avoidance:** Enforce `FontFeature.tabularFigures()` / `.monospacedDigit()` on all animating timers and rolling counters so digits never jitter horizontally; hide or yield floating docks whenever the keyboard opens (`viewInsets.bottom > 0`); use `onDrag` keyboard dismissal on scrollable threads.

---

## 5. Phase-Synced Haptic Choreography

Visual feedback is always primary (`< 100ms`); haptics reinforce physical causality on the **exact causal frame** (never delayed to `onAnimationEnd`).

| Generator / Style | Physical Feel | Canonical Moment |
| :--- | :--- | :--- |
| `impact(.soft)` | Cushioned, organic thud | Cozy/consumer button press, card lift, gentle settle |
| `impact(.light)` | Crisp light tap | Standard control tap, drag start (past `2pt` dead-zone), soft detent catch |
| `impact(.medium)` | Balanced click | Toggle commit, midpoint/snap crossing, context menu pop |
| `impact(.rigid)` | Sharp mechanical lock | Pull-to-refresh threshold (`55pt`), hard boundary hit, record start/stop |
| `impact(.heavy)` | Weighty thud | Irreversible commit, heavy drop, destructive confirmation |
| `selectionChanged` | Subtle micro-tick | Segmented control switch, slider step, picker tick, carousel index change |
| `notification(.success)` | Rising double-pulse | Save/submit/purchase succeeded, streak/reveal unlocked, mini-game win |
| `notification(.warning)` | Cautionary double-pulse | Timer warning (`≤ 5s`), approaching limit |
| `notification(.error)` | Rapid triple-pulse | Validation failure (paired with `±6pt` horizontal shake), rejected action |
| `CoreHaptics` (`CHHapticEngine`) | Custom transient / continuous curve | Low sharpness (`0.1–0.3`) for warm cozy thuds, heartbeats & dual-hold crescendos; high sharpness (`0.8–1.0`) for crisp glass/mechanical ticks; `CHHapticParameterCurve` (`hapticIntensityControl`) for continuous charge swells; graceful `UIImpactFeedbackGenerator` fallback when `supportsHaptics == false` |

### Non-Negotiable Haptic Engineering Rules
1. **Flutter gap warning:** Flutter's built-in `HapticFeedback` lacks `.soft`, `.rigid`, and ALL `UINotificationFeedbackGenerator` styles (`.success`/`.warning`/`.error`). Always add a lightweight native Swift `MethodChannel` (pre-warmed UIKit generators) on iOS rather than settling for `lightImpact` everywhere.
2. **Pre-warm with `.prepare()`:** Call `.prepare()` on pointer-down / gesture-start so the Taptic Engine is awake before the threshold crosses.
3. **Never fire on scroll release or every drag frame:** Track pointer travel (`> 10–12pt` cancels tap haptic); gate drag thresholds with a `didCrossThreshold` boolean (rearm only if finger retreats); fire scroll/slider ticks only on discrete index changes (`newIndex != lastIndex`).
4. **Single fire & global mute:** Never double-fire a button wrapper haptic AND an `onTap` haptic. Gate every haptic through one global service honoring system & in-app haptic preferences.
5. **Skip haptics** on passive entrances, loading spinners, auto-loops, and routine continuous scrolling.

---

## 6. Glanceable Surfaces Baseline (WidgetKit & ActivityKit) & References

When extending the app to Home Screen, Lock Screen, StandBy, Dynamic Island, or CarPlay:
- **Interactive & live updates:** Add `.invalidatableContent()` on interactive `AppIntent` buttons for immediate press feedback; pair rolling counters/timers with `.contentTransition(.numericText())` + `.monospacedDigit()`.
- **Tinted, Clear & StandBy rendering (iOS 18/26):** Set `.widgetAccentedRenderingMode(.desaturated | .accentedDesaturated)` on photos/artwork, branch cleanly via `@Environment(\.widgetRenderingMode)`, use `ContainerRelativeShape()` for concentric corner radii, and respect `@Environment(\.showsWidgetContainerBackground)` for StandBy OLED dark-room legibility.
- **ActivityKit hard bounds:** Support `pushToStartTokenUpdates` for remote initiation, keep `ContentState` payloads strictly `< 1 KB` (and image assets under widget memory limits), respect the **8h Dynamic Island / 12h Lock Screen** lifetime cap, dim non-essential chrome when `isLuminanceReduced` is active (Always-On Display), and verify large-type CarPlay legibility.

Load these deep-dive references on demand when implementing or auditing a specific layer:
- **`references/fluid-interfaces-and-sheets.md`** — Exact WWDC projection/rubber-band math, Flutter (`SpringSimulation`, `CupertinoPage`, `ZoomCardPageRoute`, `CupertinoSheetRoute`, `smooth_sheets`, carousel edge-guard) and SwiftUI (`UISheetPresentationController`, `.zoom`, iOS 26 Liquid Glass Chrome) implementation recipes.
- **`references/haptics-and-microinteractions.md`** — Complete iOS Swift `MethodChannel` + concrete `CoreHaptics` (`CHHapticPattern` / `CHHapticParameterCurve`) recipes, Dan Saffer's 8-point microinteraction diagnostic, exact control animation specs, cozy/top-craft patterns (Duolingo/Finch/Paired/Things 3), and mini-game juice budgets.
- **`references/ios-hig-audit-checklist.md`** — Pre-ship "iOS Slop Test" and Apple HIG audit scorecard (navigation, modality, safe areas, Dynamic Type 200% reflow, 44pt targets, Dark Mode, WidgetKit/ActivityKit glanceability, simulator/hardware verification commands).

> **Companion skills:** Pair with `widgetkit` and `activitykit` for Home Screen / Lock Screen / StandBy / Dynamic Island surfaces, `motion-design` for Disney animation principles & emotional choreography, and `animations` for Flutter animation architecture hygiene. Avoid triggering Dribbble/neon glassmorphism skills on calm or native-register iOS apps.
