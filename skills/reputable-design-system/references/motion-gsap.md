# Motion with GSAP (CSS-first, lazy-loaded)

Principle: **motion confirms, it does not perform.** Product UI ≤ 280–300 ms. All durations and easings are tokens; literals are linted.

## Bundle-budget & CSS-first gate

GSAP (now 100% free via Webflow including `Flip`, `ScrollTrigger`, `CustomEase`, and `SplitText`) adds ~24 kB gz core (~30+ kB gz with `Flip`).
- **Default (0 kB JS):** Handle routine popovers, dialogs, drawers, hover/press states, and simple accordions in pure CSS (`@starting-style`, `transition-behavior: allow-discrete`, `grid-template-rows: 0fr -> 1fr`).
- **Lazy GSAP (`next/dynamic` only):** Never statically import GSAP in shared app shells or layouts on budget-gated web apps. Load dynamically only for `Flip` layout transitions (day-focus expansion, drag-reparent settles, tab underline glides), multi-step triage row-clear choreography, or marketing `ScrollTrigger` reveals.
- **Always `clearProps: "transform"`** on completion of entrance/layout tweens so residual `transform` matrices never trap fixed/sticky descendants or create stacking-context bugs.

## Tokens (from Daylight §9; tune per brand, keep the structure)

| Token | Value | Use |
|---|---|---|
| `dur-tap` | 0.10 s | Press, hover, check, row hover |
| `dur-fast` | 0.15 s | Popover, switch, tab underline, dialog exit |
| `dur-base` | 0.20 s | Dialog enter, toast, shake, accept fade |
| `dur-slow` | 0.28 s | Drawer, sheet (product ceiling) |
| `dur-marketing` | 0.40 s | Hero fade-up, marketing reveals only |
| `loop-skeleton` / `loop-record` | 1.2 s / 1.6 s | Skeleton pulse / record dot |
| `ease-out` | `cubic-bezier(0.16,1,0.3,1)` | Enter |
| `ease-in` | `cubic-bezier(0.7,0,0.84,0)` | Exit |
| `ease-std` | `cubic-bezier(0.4,0,0.2,1)` | State change |

Register once with `CustomEase` (or `gsap.registerEase` with `CustomEase.create("out", "0.16,1,0.3,1")`) and export `DUR` and `EASE` constants from a single `motion.ts`. Never write a literal duration or ease in a component.

## What may animate

Opacity, colour, `transform` (translate ≤8px, scale 0.98→1), accordion height. Prefer **transforms and opacity**; they are compositor-friendly. Never animate `width/height/top/left` except accordion height.

**Must not (product UI):** count-ups, route transitions on web, hover lift, list reorders, parallax, scroll-triggered reveals, autoplay with sound, springs, **bounce or overshoot** (no `back`, `elastic`, `bounce` eases).

Patterns: dialog fade + scale 0.98→1; drawer/sheet `xPercent` 100→0; popover fade + 4px; toast fade + 8px; skeleton opacity 0.55↔1; record dot opacity 1→0.5 + scale 1→1.25; waveform data-driven only.

## Reduced motion: `gsap.matchMedia`

```ts
import gsap from "gsap";
import { DUR, EASE } from "./motion";

const mm = gsap.matchMedia();

mm.add(
  { motion: "(prefers-reduced-motion: no-preference)", reduce: "(prefers-reduced-motion: reduce)" },
  (ctx) => {
    const { reduce } = ctx.conditions!;
    // dialog enter
    gsap.fromTo(
      dialog,
      { opacity: 0, scale: reduce ? 1 : 0.98 },
      { opacity: 1, scale: 1, duration: reduce ? DUR.tap : DUR.base, ease: EASE.out }
    );
    // loops stop under reduce
    if (!reduce) {
      gsap.to(dot, { opacity: 0.5, scale: 1.25, duration: 0.8, ease: "sine.inOut", yoyo: true, repeat: -1 });
    }
    return () => {}; // matchMedia reverts all tweens/ScrollTriggers created here on change
  }
);
```

Reduced motion: translate and scale removed; fades ≤ `dur-tap`; loops stop (dot solid, skeleton static); data-driven visuals (waveform) still update.

## Lifecycle: kill tweens on unmount

React: scope with `gsap.context` (or `useGSAP`) and revert on unmount; this kills tweens and ScrollTriggers created inside.

```tsx
useLayoutEffect(() => {
  const ctx = gsap.context(() => {
    gsap.from(".row", { opacity: 0, y: 8, duration: DUR.base, ease: EASE.out, stagger: 0.03 });
  }, rootRef);
  return () => ctx.revert();
}, []);
```

Outside React, store the tween and call `tween.kill()`; call `ScrollTrigger.getAll().forEach(t => t.kill())` on page teardown. Use `overwrite: "auto"` on interruptible state tweens. Set `gsap.defaults({ duration: DUR.base, ease: EASE.std })`.

## Marketing reveals (ScrollTrigger)

Allowed on marketing only; once per element; transforms/opacity; ≤ `dur-marketing`; no scrub parallax on text.

```ts
gsap.registerPlugin(ScrollTrigger);
mm.add("(prefers-reduced-motion: no-preference)", () => {
  gsap.utils.toArray<HTMLElement>("[data-reveal]").forEach((el) => {
    gsap.from(el, {
      opacity: 0, y: 8, duration: DUR.marketing, ease: EASE.out,
      scrollTrigger: { trigger: el, start: "top 85%", once: true },
    });
  });
});
```

Under reduced motion the `[data-reveal]` elements render in final state (no tween created, so no hidden-until-animated flash: set initial hidden state with a class added only inside the `mm.add` block).

Hero: single fade-up at `dur-marketing`; intro sequences ≤ 1.2 s, once per session, skippable.

## Checks

Grep the code for `duration:` literals, `back.`/`elastic.`/`bounce.` eases, `repeat: -1` outside the loop allowlist, tweens without a `context`/`kill`, and animations of layout properties.
