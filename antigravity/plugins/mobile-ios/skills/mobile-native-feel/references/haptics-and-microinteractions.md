# Haptics, Control Micro-Interactions, Cards & Mini-Game Juice

Reference companion to `mobile-native-feel/SKILL.md`.

---

## 1. Native iOS Haptics Bridge for Flutter (`MethodChannel`)

Flutter's built-in `HapticFeedback` is missing iOS's `.soft`, `.rigid`, and all
`UINotificationFeedbackGenerator` styles (`.success`, `.warning`, `.error`).
Expose a small native channel on iOS with pre-warmed UIKit generators:

```swift
final class NativeHapticsChannel {
  private lazy var soft = UIImpactFeedbackGenerator(style: .soft)
  private lazy var light = UIImpactFeedbackGenerator(style: .light)
  private lazy var medium = UIImpactFeedbackGenerator(style: .medium)
  private lazy var rigid = UIImpactFeedbackGenerator(style: .rigid)
  private lazy var heavy = UIImpactFeedbackGenerator(style: .heavy)
  private lazy var selection = UISelectionFeedbackGenerator()
  private lazy var notification = UINotificationFeedbackGenerator()

  func handle(_ call: FlutterMethodCall, result: @escaping FlutterResult) {
    let args = call.arguments as? [String: Any]
    DispatchQueue.main.async {
      switch call.method {
      case "prepare":
        self.generator(for: args?["style"] as? String)?.prepare()
        result(nil)
      case "impact":
        let style = args?["style"] as? String ?? "light"
        let intensity = CGFloat((args?["intensity"] as? Double) ?? 1.0)
        self.impactGenerator(for: style).impactOccurred(intensity: min(max(intensity, 0), 1))
        result(nil)
      case "selection":
        self.selection.selectionChanged()
        result(nil)
      case "notification":
        let type = args?["type"] as? String ?? "success"
        let feedback: UINotificationFeedbackGenerator.FeedbackType = switch type {
          case "warning": .warning
          case "error": .error
          default: .success
        }
        self.notification.notificationOccurred(feedback)
        result(nil)
      default:
        result(FlutterMethodNotImplemented)
      }
    }
  }
}
```

### CoreHaptics Recipes (`CHHapticEngine` + `CHHapticPattern`)
Use `CHHapticEngine` for continuous tension/charge curves, heartbeats, or textured glass/mechanical micro-impacts:
1. **Hardware check & graceful fallback:** Always check `CHHapticEngine.capabilitiesForHardware().supportsHaptics`. When `false` (older devices, simulator, low-power edge cases), fall back cleanly to `UIImpactFeedbackGenerator(style: .soft/.medium/.rigid)` so interactions never go silent or throw.
2. **Lifecycle hygiene:** Wire `stoppedHandler` (backgrounding/audio interruption) and `resetHandler` (restart engine cleanly), and call `engine.stop()` when idle to preserve battery.
3. **Sharpness register calibration:**
   - **Warm / Cozy (`hapticSharpness` `0.1–0.3`):** Cushioned thuds, two-beat heartbeats (`t = 0.0s` intensity `0.55`, `t = 0.14s` intensity `0.85`), and soft dual-hold crescendos.
   - **Crisp Glass / Mechanical (`hapticSharpness` `0.8–1.0`):** Short `CHHapticEvent(eventType: .hapticTransient, ...)` ticks (`intensity 0.45–0.75`) for dial detents, glass pill locks, and slot snaps.
4. **Continuous crescendo (`CHHapticParameterCurve`):** Drive hold-to-charge or dual-press warmth using a `.hapticContinuous` event modulated by `CHHapticParameterCurve(parameterID: .hapticIntensityControl, ...)` ramping smoothly from `0.15 → 0.90` over `0.6–1.2s` (ending with a crisp `.hapticTransient` commit pop on threshold).

```swift
// Example: Continuous dual-hold crescendo (warm low sharpness 0.2 -> commit pop)
guard CHHapticEngine.capabilitiesForHardware().supportsHaptics else {
  UIImpactFeedbackGenerator(style: .soft).impactOccurred()
  return
}
let swell = CHHapticEvent(
  eventType: .hapticContinuous,
  parameters: [
    CHHapticEventParameter(parameterID: .hapticIntensity, value: 0.2),
    CHHapticEventParameter(parameterID: .hapticSharpness, value: 0.2),
  ],
  relativeTime: 0,
  duration: 0.85
)
let curve = CHHapticParameterCurve(
  parameterID: .hapticIntensityControl,
  controlPoints: [
    .init(relativeTime: 0.0, value: 0.15),
    .init(relativeTime: 0.65, value: 0.65),
    .init(relativeTime: 0.85, value: 1.0),
  ],
  relativeTime: 0
)
let pop = CHHapticEvent(
  eventType: .hapticTransient,
  parameters: [
    CHHapticEventParameter(parameterID: .hapticIntensity, value: 0.9),
    CHHapticEventParameter(parameterID: .hapticSharpness, value: 0.85),
  ],
  relativeTime: 0.85
)
let pattern = try CHHapticPattern(events: [swell, pop], parameterCurves: [curve])
```

### Phase-Sync & Fatigue Guardrails
- **Pre-warm** on pointer-down / gesture start (never synchronously on the line immediately before firing).
- **Cancel tap haptic on scroll/drag:** If pointer travel exceeds `10–12pt`, suppress release haptic and restore press scale immediately.
- **Gate-and-rearm thresholds:** Fire once when crossing `threshold`, rearm only if the finger retreats back across `threshold`, reset on gesture end.
- **Index-diff ticks:** Round continuous drag/scroll progress to nearest step index and fire `selectionChanged` only when `newIndex != lastIndex`.
- **Discrete phase ticks on frame loops:** Never fire haptics inside `t >= threshold` on a 60/120Hz ticker — reduce to a discrete state enum and fire only on state transitions.
- **Global gate:** Route every haptic through one singleton respecting system settings and in-app comfort preferences.

---

## 2. Dan Saffer Microinteraction Diagnostic (Target ≥ 9/10)

Audit every high-frequency control or signature moment across 4 parts
(**Trigger → Rules → Feedback → Loops & Modes**) using 8 binary checks:
1. Clear, discoverable trigger (invisible gestures have visible fallbacks)?
2. Trigger communicates current state (`default`, `pressed`, `disabled`, `loading`)?
3. Rules feel deterministic and match iOS conventions?
4. Immediate visual response (`< 100ms`)?
5. Feedback proportional to stakes (Minimum Feedback Rule: animate the control itself before spawning toasts)?
6. Progressive reduction on repeat use (retires hints after N uses)?
7. Free of hidden or ambiguous modes?
8. Learnable on first use without instructional prose?

**Waiting-time feedback ladder:**
- `0–100ms`: instant state change (no spinner).
- `100–300ms`: smooth transition.
- `300ms–1s`: inline spinner or layout-matched skeleton.
- `1–5s`: skeleton / determinate progress; `> 5s` progress bar + estimate; `> 30s` allow backgrounding + completion notification.

---

## 3. Control-by-Control Native Animation Grammar

| Control | Exact Visual Parameters | Haptic |
| :--- | :--- | :--- |
| **Buttons / Tappable Cards** | Press-down scale `0.97` (wide cards/rows) or `0.92–0.96` (buttons/pills) in `90–120ms easeOut`; subtle shadow compression; spring release (`250–300ms`). Never scale below `0.90` on large surfaces. | `.soft` or `.light` on confirmed tap (not scroll) |
| **Switch / Toggle** | Thumb elongates horizontally while pressed (`scaleX ≈ 1.15–1.20` anchored toward active side), track cross-fades fill (`~220ms`), thumb slides with critically-damped spring (`240ms`). | `selectionChanged` or `.medium` on flip |
| **Segmented Control** | Single sliding pill thumb (`350–410ms` snappy spring, `bounce 0.10`), thumb press shrink `0.95`, smooth label color cross-fade (`200ms`). | `selectionChanged` on index change |
| **Filter Chips / Pills** | Fill/border cross-fade `180ms easeOutCubic`, subtle press scale `0.96`. | `selectionChanged` |
| **Bottom Tab Bar / Glass Dock** | Sliding active pill (`220–350ms`), active icon micro-bounce (`1.0 → 1.10 → 1.0`, `260ms`) or Rive trigger, inactive opacity `0.55 → 1.0`. | `selectionChanged` |
| **Pull-to-Refresh** | Trigger threshold `55pt`, held indicator height `60pt`, custom indicator reveal `Interval(0.4, 0.8)`. | `.rigid` once at `55pt` threshold |
| **Context Menu / Peek** | Initial press-up preview over first 25% of hold, then blurred backdrop + floating menu (`250–300ms`). | `.medium` on pop |
| **List Insert / Remove** | Insert: height expand (`250ms`) + fade (`200ms` delayed `50ms`). Remove: fade (`150ms`) + simultaneous gap collapse (`220ms`). | None (unless user-triggered swipe-delete → `.heavy`) |
| **Skeleton → Content** | Low-contrast tonal shimmer (`1200–1500ms` linear), swap via `240ms easeOut` `AnimatedSwitcher` crossfade. | None |

---

## 4. Card Choreography & Cozy/Consumer Mini-Game Juice

### Card Patterns & Cozy/Top-Craft App Patterns (60/120Hz)
- **3D Y-Axis Flip:** `Matrix4.identity()..setEntry(3, 2, 0.0012)..rotateY(angle)`, swap front/back cleanly at `π/2` with back counter-rotated `π`, subtle lift `scale 1.0 → 1.04 → 1.0` peaking at `π/2`, `.soft` haptic at midpoint. Wrap in `RepaintBoundary` and avoid `Clip.antiAliasWithSaveLayer`.
- **Swipeable Card Stack:** Tie rotation to drag (`angle = (dx / width) * 0.22`, clamped `±12–15°`, invert sign when grabbed in bottom half); continuously interpolate under-card `scale: 0.94 → 1.0` and `translateY: 12pt → 0pt` from drag progress; commit if `|dx| > 35%` width or `|v| > 800 pt/s`, else velocity-seeded spring return (`420ms, bounce 0.22`).
- **Asymmetric Blind-Lock Reveal (Paired):** Render a breathable sealed/blurred partner card → on answer/unlock trigger `80ms` anticipation dip (`scale 0.97`) → unblur (`sigma 14 → 0` over `420ms easeOutCubic`) + lock-icon pop (`0.9 → 1.08 → 1.0`) + inline quick-react pills + `notification(.success)`.
- **Non-Blocking Celebration Law (Duolingo):** Update progression/streak state optimistically on submit; never lock users behind unskippable completion cutscenes or modal confetti curtains — allow instant tap-through or swipe dismissal at any frame.
- **Non-Punitive Absence & Streak Empathy (Finch / Paired):** Zero dead pets, zero guilt-tripping copy, and zero harsh red alarms on missed days. Use warm welcome-back states, gentle recovery framing, and humane streak protection (freezes/grace windows).
- **Drag-and-Hold Slot-Parting Physics (Things 3):** When reordering cards or tasks, sibling slots part smoothly around the dragged target using critically-damped elasticity (`200–250ms`) while firing `selectionChanged` ticks strictly on discrete slot index transitions (`newSlot != lastSlot`).
- **Tabular Figures & Keyboard Avoidance:** Apply `FontFeature.tabularFigures()` (Flutter) / `.monospacedDigit()` (SwiftUI) to all animating countdowns, streak counters, and timers; hide or yield floating bottom docks/tab accessories when the software keyboard opens (`viewInsets.bottom > 0`); use `ScrollViewKeyboardDismissBehavior.onDrag` / `.scrollDismissesKeyboard(.interactively)` on scrollable threads.

### Playful / Cozy Mini-Game Juice Budget
Deliver tactile delight without arcade harshness or breaking calm brand palettes:
- **Anticipation:** `30–40ms` subtle wind-up (`scale 0.94` or `translateY +3pt`) before popping open a tile, card, or jar.
- **Volume-Preserving Squash & Stretch:** `(scaleX: 1.08, scaleY: 0.92)` on tap/landing impact, rebounding via bouncy spring (`400ms, bounce 0.25–0.30`). Keep max deformation `≤ 10%`.
- **Micro-Hitstop:** `30–50ms` (2–4 frames) brief pause on a matched pair, bullseye convergence, or reward bloom, paired synchronously with `.rigid` or `.soft` haptic before particles launch.
- **Floating Score / Reaction Popups:** Rise `32–48pt` with `±6pt` organic drift, spring scale `0.6 → 1.08 → 1.0` in `180ms`, hold `350ms`, fade out `280ms`.
- **Rive vs. Lottie at 120Hz:** Use **Rive (`.riv`)** state machines for interactive game elements and reactions; cap celebratory confetti/sparkle particles at `≤ 30–40` fading cleanly within `1.2–1.6s`.
- **Urgency & Loss Restraint:** Shift countdown timers smoothly only in the last `20% / 5s` (single `.warning` haptic at `5s`); on loss/miss, use empathetic motion + `.soft` haptic (never punitive harsh buzzers unless genuinely an error).
