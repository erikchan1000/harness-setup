# Apple HIG & "iOS Slop Test" Pre-Ship Audit Checklist

Run this checklist before shipping any mobile screen, flow, or native-feel polish pass.

---

## 1. Navigation & Spatial Hierarchy
- [ ] **Zero hamburger menus:** 3–5 top-level sections live in a bottom tab bar / dock (filled icons when selected, outline when unselected).
- [ ] **Back-arrow consistency:** Every screen with a `<` Back chevron pushes right-to-left (`-33%` outgoing parallax) and supports 1:1 left-edge swipe-back (`CupertinoPage` + `push`/`pop`, never `go()` or `CustomTransitionPage`).
- [ ] **Edge-swipe arbitration:** Full-bleed horizontal carousels yield left-edge (`dx < 36pt`) drags to system swipe-back.
- [ ] **No orphaned screens:** Every screen has an unambiguous, iOS-idiomatic exit (`<` Back for pushed views, `×` top-trailing for full-screen covers, drag/scrim for sheets).
- [ ] **State preservation:** Switching tabs or returning from a pushed view preserves scroll position, filters, and form drafts.

## 2. Sheets, Modals & Grabbers
- [ ] **Zero stacked drawers:** Never more than 1 bottom sheet layer and 1 dim scrim on screen simultaneously.
- [ ] **Zero fake grabbers:** Every rendered grabber pill tracks finger drags 1:1 with rubber-banding (`c = 0.55`), velocity projection (`d = 0.998`), and critically-damped spring settle.
- [ ] **Grabber vs. `×` hygiene:** Single-detent dismissible sheets omit redundant `×` (and destructive confirmations never have triple exits: grabber + `×` + `Cancel`). Non-draggable covers hide the grabber and keep top-trailing `×`.
- [ ] **Modality hierarchy:** Alerts reserved for critical interruptions (2–3 buttons max); Action Sheets for contextual choices/destructive confirmations; Sheets for scoped sub-tasks; Full-Screen Covers for immersive/transactional flows.
- [ ] **Scroll handoff:** Inner scroll views inside draggable sheets hand off seamlessly at `scrollOffset == 0` without lifting the finger.

## 3. Ergonomics, Safe Areas & Typography
- [ ] **44×44pt minimum tap targets** on every interactive control (padded hitboxes for smaller visual icons).
- [ ] **Safe areas & keyboard avoidance:** Zero text or controls collide with Dynamic Island, notch, status bar, rounded corners, home indicator, or software keyboard; floating docks hide/yield when `viewInsets.bottom > 0`; scrollable threads dismiss keyboard `onDrag`.
- [ ] **Tabular figures:** All animating timers, streaks, and rolling counters enforce `tabularFigures` / `.monospacedDigit()` so numbers never jitter horizontally.
- [ ] **Thumb zone:** Primary CTA anchored in the bottom 40% / bottom safe area; navigation and secondary actions at top.
- [ ] **Dynamic Type & 200% reflow:** Zero hardcoded font sizes that break scaling; `11pt` absolute floor; horizontal rows reflow cleanly to vertical stacks at Accessibility text sizes without clipping.
- [ ] **Compact to Pro Max widths & real content:** Verified cleanly from `375pt` (SE/mini) through `430pt` (Pro Max) with long names, empty/partial/overflow states, and longer translated copy (`~30–40%` expansion) with zero clipping.
- [ ] **Optical precision:** Zero near-miss edges or gaps; play triangles, icons in circles, and button text are optically centered by eye; highlights and shadows agree on one light source from above.

## 4. Visual Craft, Accessibility & Adaptive Appearances
- [ ] **iOS 26 Liquid Glass hygiene:** System `TabView` / `NavigationSplitView` / `.sheet` keep native Liquid Glass chrome unmodified (no legacy `UIBlurEffect` or custom `.presentationBackground()` overrides); glass is never applied to content rows/cards or stacked glass-on-glass.
- [ ] **Semantic colors, Dark Mode & greyscale:** Deliberate Light and Dark/Night semantic palettes hitting WCAG AA (`≥ 4.5:1` body & placeholder text, `≥ 3:1` controls/large text); zero raw `#000000`/`#FFFFFF` leaks; no state relies on color alone (screen still reads in greyscale).
- [ ] **Honest affordance & dynamic imagery:** Everything tappable looks tappable and nothing static impersonates a control; dynamic/user imagery holds up at pure white (subtle inner hairline), pure black, and missing-image fallback states.
- [ ] **Concentric radii:** Nested containers follow `childRadius = parentRadius - gap` (and `ContainerRelativeShape` in WidgetKit).
- [ ] **VoiceOver & Semantics:** Every icon-only button has an accessibility label; decorative art is excluded; open sheets hide background content from accessibility focus; resizable drawers allow tapping the grabber to toggle detents.
- [ ] **Reduce Motion:** All slides, zooms, 3D flips, staggers, and bounces degrade cleanly to short crossfades or rest poses while preserving 1:1 drag tracking.

## 5. Motion, Interruptibility & Haptics
- [ ] **120Hz ProMotion enabled:** `CADisableMinimumFrameDurationOnPhone = true` in `Info.plist`.
- [ ] **Interruptibility verified:** Mid-flight sheet reversal (30% & 70%), rapid 5× toggle taps, and rapid tab switches settle cleanly with zero jumps or locked input.
- [ ] **Anti-stagger compliance:** Zero parent+child double entrances; zero staggers on high-frequency UI; exits simultaneous and faster than entrances.
- [ ] **Haptics verified on real hardware:** Pre-warmed `.prepare()`, zero scroll-release ghost haptics, zero double-fires, global mute/preference respected, `.soft`/`.rigid`/`.success`/`.warning`/`.error` wired natively on iOS.

## 6. Glanceable Surfaces (WidgetKit & ActivityKit)
- [ ] **Interactive buttons & rolling numbers:** Interactive `AppIntent` widget buttons apply `.invalidatableContent()` for immediate press feedback; rolling counters/timers use `.contentTransition(.numericText())` + `.monospacedDigit()`.
- [ ] **Tinted, Clear & StandBy adaptation (iOS 18/26):** Artwork/photos specify `.widgetAccentedRenderingMode(.desaturated | .accentedDesaturated)` and layouts adapt via `@Environment(\.widgetRenderingMode)`; nested surfaces use `ContainerRelativeShape()` for concentric radii; StandBy views honor `@Environment(\.showsWidgetContainerBackground)` for OLED legibility.
- [ ] **ActivityKit payload & lifetime bounds:** Remote starts support `pushToStartTokenUpdates`; `ContentState` payloads stay `< 1 KB`; Live Activities respect the **8h Dynamic Island / 12h Lock Screen** cap, dim non-essential chrome when `isLuminanceReduced` is `true` (Always-On Display), and verify large-type CarPlay legibility.

## 7. Simulator & Hardware Verification Commands (macOS)
```bash
# Toggle Dark Mode in booted iOS Simulator
xcrun simctl ui booted appearance dark
xcrun simctl ui booted appearance light

# Capture verification screenshot
xcrun simctl io booted screenshot /tmp/ios_verify.png
```
Always validate gesture physics, 120Hz cadence, keyboard avoidance, and Taptic Engine haptics on **physical iPhone hardware** before release.
