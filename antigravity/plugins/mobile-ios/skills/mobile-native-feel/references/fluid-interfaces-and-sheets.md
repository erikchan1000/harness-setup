# Fluid Interfaces, Sheet Physics & Native Navigation Recipes

Reference companion to `mobile-native-feel/SKILL.md`. Contains exact equations
and cross-framework recipes for Flutter and SwiftUI.

---

## 1. WWDC Fluid Interfaces Exact Math

### Momentum Projection (WWDC18 Session 803)
Use Apple's exponential-decay projection (NOT constant-deceleration $v^2 / 2a$)
to predict where a dragged sheet, card, or pager will rest:

```dart
/// Projects final offset from current velocity (logical px/s).
/// decelerationRate: 0.998 (UIScrollView.normal) or 0.990 (snappier cards/sheets).
double projectVelocity(double velocityPxPerSec, {double decelerationRate = 0.998}) {
  return (velocityPxPerSec / 1000.0) * decelerationRate / (1.0 - decelerationRate);
}
```

Choose the nearest detent from `currentOffset + projectVelocity(releaseVelocity)`,
then hand `releaseVelocity` directly into the settle `SpringSimulation`.

### Boundary Rubber-Banding
Prevent hard dead-stops when dragging past the top detent or a non-dismissible
bottom limit:

```dart
/// Progressive iOS boundary resistance (c = 0.55 matches UIScrollView).
double rubberBand(double overshoot, double dimension, {double c = 0.55}) {
  if (overshoot == 0 || dimension <= 0) return 0;
  final sign = overshoot.sign;
  final d = overshoot.abs();
  return sign * (d * dimension * c) / (dimension + c * d);
}
```

### WWDC23 Spring Presets (Response / Duration + Bounce)
Always specify explicit parameters — never bare `.spring()`:

| Preset | Duration / Response | Bounce / DampingRatio | Use For |
| :--- | :--- | :--- | :--- |
| **Smooth (Register A)** | `0.40–0.50s` | `bounce: 0.0` (`dampingRatio: 1.0`) | Sheets, navigation, calm reveals, button-triggered closes |
| **Snappy** | `0.30–0.45s` | `bounce: 0.12–0.15` (`dampingRatio: ~0.85`) | Buttons, segmented pills, card returns, momentum flicks |
| **Bouncy (Register B)** | `0.40–0.50s` | `bounce: 0.25–0.30` (`dampingRatio: ~0.70`) | Playful consumer rewards, sticker pops, mini-game impacts |
| **Drag-Cancel Snap-Back** | `0.28–0.35s` | `bounce: 0.0` | Cancelled sheet or swipe-back drags (must feel brisk, never sluggish) |

Flutter built-in spring:
```dart
final sim = SpringSimulation(
  SpringDescription.withDurationAndBounce(
    duration: const Duration(milliseconds: 400),
    bounce: 0.0, // critically damped for sheets/chrome
  ),
  currentOffset,
  targetOffset,
  releaseVelocityPxPerSec,
);
controller.animateWith(sim);
```

---

## 2. Flutter Native Navigation & Sheet Recipes

### A. Preserving Native Push & Left-Edge Swipe-Back (`GoRouter`)
- **Rule:** Use `CupertinoPage` in `GoRoute.pageBuilder`. Never wrap standard push screens in `CustomTransitionPage` (it strips `_CupertinoBackGestureDetector`).
- **Rule:** Open back-arrow screens with `context.push(...)` (never `context.go(...)`), and exit with `context.canPop() ? context.pop() : context.go(fallbackRoute)`.
- **Full-screen modal covers** (paywalls, auth): `CupertinoPage(key: state.pageKey, fullscreenDialog: true, child: ...)`.

### B. Left-Edge Yield Guard (Preventing Horizontal Carousels From Stealing Back-Swipe)
When a screen contains a full-bleed `PageView` or horizontal `ListView`, detect pointer-downs within `36pt` of the left screen edge and temporarily yield horizontal scrolling so `CupertinoPageRoute`'s `20pt` edge recognizer wins the Gesture Arena cleanly.

### C. Flutter Sheet Stack & Scroll-Handoff Pitfalls
1. **Built-in `showCupertinoSheet` / `CupertinoSheetRoute`** (Flutter 3.27+): Authentic iOS 18+ full-height modal sheet (`_kTopGapRatio = 0.08` → `~8%` background scale-down to `~0.92`, scrollable handoff). Best for full-height single-detent modal tasks.
2. **`smooth_sheets` (`pub.dev`)**: Best choice for partial/multi-detent sheets (`CupertinoModalSheetPage` for `GoRouter`, `SheetSnapGrid`, `SheetPhysics` rubber-banding + momentum projection, `NavigationSheet` for in-sheet push with animated height morph).
3. **Pure-Flutter Custom Drag Host & `BouncingScrollPhysics` Trap:** `BouncingScrollPhysics` absorbs downward overscroll at `scrollOffset == 0` into rubber-band bounce instead of bubbling to a parent sheet drag host. Intercept downward drags at `metrics.extentBefore <= 0` via `NotificationListener<ScrollNotification>` (`OverscrollNotification` / boundary `ScrollUpdateNotification`) or a dedicated sheet scroll controller + `ClampingScrollPhysics` at the top boundary, combined with `rubberBand(rawDy, height)`, `projectVelocity(v)`, and `SpringSimulation`.

### D. Card-to-Full-Screen Zoom Transition (iOS 18 `.zoom` Equivalent in Flutter)
For rich visual cards (Mini-Games, Photos/Polaroids, Editorial Cards):
- Use a custom `ZoomCardPageRoute` + `Hero` (with `RectTween` + `flightShuttleBuilder` interpolating `BorderRadius` explicitly from card radius `20–24pt` to device bezel / `0pt`) driven by a critically-damped spring (`380–420ms`).
- **Avoid `Material` clipping bugs during Hero flight:** Wrapping a Hero child in an unclipped or hard-edged `Material` widget breaks corner-radius interpolation (`ClipRRect` / `ShapeDecoration` snapshots snap to square corners mid-flight). Keep radius interpolation on a single clipped container inside `flightShuttleBuilder` and avoid `Clip.antiAliasWithSaveLayer`.
- **Card inside a sheet → full-screen page:** Supported cleanly when the source sheet is tall (`~85–90%` viewport height) and the destination is an opaque **full-screen route** (never zoom into another bottom sheet). Keep the underlying sheet mounted (subtle `1.0 → 0.96` scale + dim) so dismissal collapses smoothly back into the live card slot preserving scroll offset.
- **Scope interactive dismiss on interactive/game screens (`interactiveDismissShouldBegin` pattern):** On reading/photo views, full-surface vertical drag-to-dismiss works great; on interactive canvases/mini-games (sliders, dials, drawing), scope interactive dismiss strictly to the **top header bar (~88–100pt) + left `24pt` edge swipe** plus an explicit top-trailing `×` close button so gameplay drags are never hijacked.
- **Avoid Material `OpenContainer`** for iOS-first apps — its Material easing and non-interruptible pop feel distinctly non-native on iPhone.
- Under Reduce Motion, degrade cleanly to a `120–160ms` cross-fade.

### E. Live Try-On Before Paywall (Locked Items Inside a Workspace Drawer)
Never stack a paywall sheet on top of an active tool/wardrobe/filter drawer:
1. Let users **preview/try on locked items live** on the undimmed canvas behind the drawer (Endowment Effect).
2. Cross-fade the drawer's primary action bar (`Save`) into a contextual inline upgrade CTA (`Unlock with Pro`).
3. Tapping the inline CTA presents a dedicated **full-screen paywall cover** (either via card-to-fullscreen zoom from the CTA or clean `fullscreenDialog: true`), preserving the drawer's exact scroll & preview state if dismissed.

---

## 3. SwiftUI / UIKit Native Notes (iOS 18 & iOS 26 Liquid Glass)

### A. Sheets, Grabbers & Scroll Priority (`UISheetPresentationController`)
- **Detents & undimmed canvas pairing:** `.presentationDetents([.fraction(0.28), .medium, .large])` + `.presentationBackgroundInteraction(.enabled(upThrough: .medium))` (`largestUndimmedDetentIdentifier = .medium` in UIKit). Always pair `largestUndimmedDetentIdentifier = .medium` with `prefersScrollingExpandsWhenScrolledToEdge = false` when inner scrolling at `.medium` must scroll content rather than immediately expanding the sheet to `.large`.
- **Grabber auto-hide conditions:** `.presentationDragIndicator(.visible)` (`prefersGrabberVisible = true`) only renders when the sheet is actually resizable/draggable. UIKit automatically hides the grabber in three states:
  1. Compact-height full-screen expansion (e.g., iPhone landscape),
  2. Stacked modal presentation (sheet on top of a sheet),
  3. Fixed single non-resizable detent.
  Never render a custom fake pill in any of these states.
- **iOS 18 Zoom Transition:** Pair `.matchedTransitionSource(id: item.id, in: namespace)` on the source card with `.navigationTransition(.zoom(sourceID: item.id, in: namespace))` on the destination view — automatically includes interactive drag/pinch-to-dismiss and spring interruptibility.

### B. iOS 26 Liquid Glass Chrome & System-First Rule
- **Floating platter → opaque edge-attached morph:** On iOS 26, `.medium` sheets present as floating translucent Liquid Glass platters and morph smoothly into opaque edge-attached `.large` sheets when expanded. **System-first rule:** strip custom `.presentationBackground()` and legacy `UIBlurEffect` overrides on system `TabView`, `NavigationSplitView`, and `.sheet` so native Liquid Glass transitions and legibility work unmodified.
- **Hard HIG boundary (chrome only):** Glass is strictly for **floating navigation and control chrome** (`TabView`, toolbars, floating action bars, popovers). **Never** apply `.glassEffect` to content rows, feed cards, or list cells, and **never** stack glass-on-glass (two blurred/glass layers overlapping).
- **Tab bars & scroll edges:**
  - Use `TabView` `.tabBarMinimizeBehavior(.onScrollDown)` to collapse chrome during content reading and `.tabViewBottomAccessory` for persistent floating mini-players/status bars.
  - Set `ScrollEdgeEffectStyle` (`.soft` for gradual fade beneath floating glass controls; `.hard` for crisp hairline separation on dense tables/editors) rather than drawing custom gradient scrims under bars.
- **Grouping & interactive glass:**
  ```swift
  GlassEffectContainer(spacing: 12) {
    HStack(spacing: 12) {
      Button(action: onReact) { Image(systemName: "heart.fill") }
        .glassEffect(.regular.interactive(), in: .capsule)
        .glassEffectID("react", in: glassNamespace)
    }
  }
  ```
  - Keep sibling spacing `> containerSpacing + 6pt` inside `GlassEffectContainer` so adjacent pills do not fuse unintentionally at rest.
  - Never apply live `.glassEffect()` to fast-dragged or rapidly animating views (continuous backdrop resampling makes the surface visually pulse/grow); swap to a clean static translucent fill during high-velocity motion.
- **120Hz ProMotion in `Info.plist`:**
  ```xml
  <key>CADisableMinimumFrameDurationOnPhone</key>
  <true/>
  ```
