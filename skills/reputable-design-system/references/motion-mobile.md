# Motion on native mobile (iOS & Flutter)

Principle: **motion confirms, it does not perform.** All durations, curves and springs live in a single token file; literal durations or ad-hoc curves in views are defects.

## Two product registers

Pick one register per surface and enforce it strictly:

| Surface / Register | Physics | Ceiling | Examples |
|---|---|---|---|
| **Strict B2B / Clinical / Productivity UI** (and **HUD chrome, sheets, alerts, nav** on every app) | Critically damped / cubic curves only (`bounce: 0`). **Zero overshoot**, no `elastic`, no `bounce`, no hover/press wobble. | ≤ 280–300 ms | Navigation pushes, bottom sheets, dialogs, form validation, toggles, clinical/enterprise screens |
| **Playful / Cozy Consumer subjects** (living canvas, avatars, pets, eggs, collectibles, spatial world props) | Organic spring physics allowed (`response` / `dampingFraction` or `duration` / `bounce`) for tactile life and weight. | Bounded settling ≤ 550 ms (loops calm, ambient, interruptible) | Walking characters, pet reactions, egg wiggles, collectible pickups, spatial world interactions |

**Hard boundary:** even inside a playful/cozy consumer app, **HUD chrome, modals, sheets, settings, and navigation stay on the strict register**. Expressive springs belong on the living subject or canvas, never on system controls.

## Shared token ladder (4-step)

| Token | Value | Use |
|---|---|---|
| `durTap` | 0.10 s (100 ms) | Press, check, selection highlight, Reduce Motion crossfade |
| `durFast` | 0.15 s (150 ms) | Popover, switch, tab indicator, dialog exit |
| `durBase` | 0.20 s (200 ms) | Dialog enter, toast, state change, inline error |
| `durSlow` | 0.28 s (280 ms) | Sheet, drawer (product UI ceiling) |
| `curveOut` | cubic `(0.16, 1, 0.3, 1)` | Enter |
| `curveIn` | cubic `(0.7, 0, 0.84, 0)` | Exit |
| `curveStd` | cubic `(0.4, 0, 0.2, 1)` | State change |
| `springTactile` *(consumer subjects only)* | `response: 0.32, dampingFraction: 0.78` | Interactive prop pickup, card/object settle |
| `springCharacter` *(consumer subjects only)* | `response: 0.42, dampingFraction: 0.68` | Avatar, pet, egg reaction (never HUD chrome) |

## Reduce Motion (non-negotiable)

- **iOS (`SwiftUI` / `UIKit`):** read `@Environment(\.accessibilityReduceMotion)` or `UIAccessibility.isReduceMotionEnabled`.
- **Flutter:** read `MediaQuery.disableAnimationsOf(context)`.
- **Behaviour under Reduce Motion:** remove translation, scale overshoot, spring bounce, and camera smoothing; replace transitions with a fast opacity crossfade (≤ `durTap` / 100 ms); stop ambient loops on a calm resting pose; keep data-driven or gameplay state updates immediate.

## Native iOS

### SwiftUI animation tokens

Define tokens once in `MotionTokens.swift` and call them everywhere:

```swift
import SwiftUI

enum MotionTokens {
    static let durTap: Double = 0.10
    static let durFast: Double = 0.15
    static let durBase: Double = 0.20
    static let durSlow: Double = 0.28

    static let easeOut = Animation.timingCurve(0.16, 1.0, 0.3, 1.0, duration: durBase)
    static let easeIn  = Animation.timingCurve(0.7, 0.0, 0.84, 0.0, duration: durFast)
    static let easeStd = Animation.timingCurve(0.4, 0.0, 0.2, 1.0, duration: durBase)
    static let sheet   = Animation.timingCurve(0.16, 1.0, 0.3, 1.0, duration: durSlow)

    // Consumer living subjects / canvas props only — never HUD chrome or B2B UI
    static let springTactile   = Animation.spring(response: 0.32, dampingFraction: 0.78)
    static let springCharacter = Animation.spring(response: 0.42, dampingFraction: 0.68)

    static func resolve(_ animation: Animation, reduceMotion: Bool) -> Animation {
        reduceMotion ? .linear(duration: durTap) : animation
    }
}
```

- Prefer compositor-friendly `opacity`, `offset`, and `scaleEffect`; avoid animating layout geometry on every frame.
- Gate `matchedGeometryEffect` behind a reduced-motion fallback (simple crossfade).

### SpriteKit (60fps walkable / spatial scenes)

- Drive movement and scene logic from clamped delta-time in `update(_ currentTime:)` (`dt = min(rawDt, 1.0 / 30.0)`) so tab-switches never teleport characters.
- Preload `SKTextureAtlas` / sprite sheets before presenting the scene to hold a steady 60fps with zero decode stalls.
- Share duration tokens with `SKAction` helpers (e.g., `MotionTokens.durFast`, `durBase`).
- Smooth `SKCameraNode` tracking normally; snap directly to the target position when `UIAccessibility.isReduceMotionEnabled` is true.
- Pause the `SKView` (`isPaused = true`) when backgrounded or covered by a full modal to preserve battery and thermals.

### Rive (`.riv` state machines via `rive` MCP)

Use the local, free `rive` MCP (`rive-mcp-server`) for editor-less interactive vector and rigged-character animation across iOS (`rive-ios` / SwiftUI), Flutter (`rive`), and Web:

1. **Create / import:** author directly or ingest assets via `riv_import_svg` (from `recraft` SVGs), `riv_slice_image` (from 2D raster props), `riv_rig_character` (for characters/pets/avatars), or `riv_lottie_import` (upgrading linear Lottie clips into interactive state machines).
2. **State machine contract:** drive all transitions through typed State Machine inputs (`Boolean`, `Trigger`, `Number`) matching app state — never duplicate animation timing in Swift/Dart timers. Bind colours to palette tokens where supported (`riv_design_tokens`).
3. **Mandatory visual critique:** render frames/filmstrips (`riv_render_frame`, `riv_render_gif`, `riv_play_state_machine`) and run VLM filmstrip/onion-skin motion critique via **`riv_critique`** to verify silhouette clarity, timing arcs, easing, and loop seams before shipping.
4. **Mandatory runtime preflight:** run **`riv_preflight`** (and `riv_lint`) targeting the shipping runtime (`iOS/SwiftUI`, `Flutter`, or `Web`) to catch unsupported features, oversized assets, or broken state-machine inputs. Use local **`riv_studio`** for interactive inspection when needed.
5. **Reduce Motion:** expose a `reduceMotion` boolean input (or pause on the resting state/frame) so `.riv` animations honour OS settings.

### Lottie (`lottie-ios` + `lottiefiles` MCP)

- Use the local, free `lottiefiles` MCP (`mcp-server-lottiefiles`: `search_animations`, `get_animation_details`) to source clean vector animations for one-shot confirmations or lightweight loops.
- Upgrade a Lottie clip into Rive via `riv_lottie_import` whenever interactive state transitions, smaller binary size, or runtime colour/input control is needed.
- Under Reduce Motion, pause Lottie views on a meaningful static frame (`currentProgress = 1` for confirmations, resting frame for loops).

### CoreHaptics & sensory feedback

- Pair crisp physical feedback with meaningful state changes using SwiftUI `.sensoryFeedback(...)`, `UIImpactFeedbackGenerator`, `UINotificationFeedbackGenerator`, or custom `CHHapticEngine` patterns (light tap for selection/footsteps, medium for catches/confirmations, notification for errors or milestones).
- Never fire continuous haptics on scroll ticks or passive ambient loops.
- Call `.prepare()` ahead of latency-sensitive transient bursts, and gracefully degrade on devices without haptic hardware.

## Flutter / Material 3

- Export one `MotionTokens` class mirroring the shared ladder (`durTap` 100 ms, `durFast` 150 ms, `durBase` 200 ms, `durSlow` 280 ms; `Cubic(0.16, 1, 0.3, 1)` enter, `Cubic(0.7, 0, 0.84, 0)` exit, `Cubic(0.4, 0, 0.2, 1)` standard).
- Use `SpringSimulation` / `CurvedAnimation` with bounce **only** on playful consumer subjects, never on B2B UI or HUD chrome.
- Prefer `AnimatedOpacity`, `FadeTransition`, `SlideTransition`, and `ScaleTransition` over layout-thrashing animations; always `dispose()` every `AnimationController`.
- Gate ambient tickers with `TickerMode` and `MediaQuery.disableAnimationsOf(context)`.
- Use `rive` / `lottie` Flutter packages with the same `riv_preflight` + `riv_critique` gate above.

## Checks

- Grep for hardcoded `duration:` / `Duration(milliseconds:` outside `MotionTokens`.
- Grep for `bounce`, `elastic`, or `dampingFraction < 1` inside HUD chrome, sheets, dialogs, or B2B screens.
- Verify every `SpriteKit` view, `Rive` state machine, `Lottie` view, and `AnimationController` checks Reduce Motion and pauses/disposes cleanly off-screen.
- Confirm every shipped `.riv` file passed `riv_preflight` and `riv_critique`.
