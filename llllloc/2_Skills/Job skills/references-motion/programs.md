# programs: the same move in every program

`curves.py` prints these lines for every fit (`translate.py`). This file says what each line means and how sure it is.
A fit gives: start frame f0, frames df, from v0, to v1, cubic-bezier (x1, y1, x2, y2), or a spring (omega, damping ratio zeta, mass 1).

| Program | How the curve goes in | Proof level |
|---|---|---|
| CSS | `cubic-bezier(x1, y1, x2, y2)` and the duration in ms. A spring: `linear(...)` with 41 samples over the settle time | exact: the fit is a CSS curve |
| GSAP | `CustomEase.create("e", "M0,0 C x1,y1 x2,y2 1,1")`, duration in s. Stagger: `each` or `amount`, `from` | exact |
| After Effects | key 1 OUT influence = x1 x 100, speed = average speed x y1 / x1. Key 2 IN influence = (1 - x2) x 100, speed = average speed x (1 - y2) / (1 - x2). Average speed = (v1 - v0) / duration in s. Influence stays between 0.1 and 100. A spring: bake one key per frame (`curves.py --bake`) or an expression | exact formula, measured on 9 templates (1 Dec 2026, cache `jobs/motion/ui-motion.md`) |
| Figma (Motion and prototypes) | Easing menu, Custom bezier: type the four numbers. Custom spring, Physics: stiffness = omega squared, damping = 2 x zeta x omega, mass 1 (Android takes stiffness and damping ratio) | help.figma.com article 41414048690839 and 360051748654 (read 10 Dec 2026); value ranges not stated there |
| Blender | Two keys (f0, v0) and (f0 + df, v1), interpolation BEZIER, FREE handles: key 1 handle_right = (f0 + x1 df, v0 + y1 (v1 - v0)), key 2 handle_left = (f0 + x2 df, v0 + y2 (v1 - v0)). A spring: baked keys, LINEAR | exact, tested in Blender 5.2.2 on 10 Dec 2026: max error 0.0001 |
| Lottie | keyframe `o` = out handle of this key {x: [x1], y: [y1]}, `i` = in handle of the next {x: [x2], y: [y2]}, `t` = f0 | bodymovin convention (the old skill and the Lottie spec's bezier properties); the docs page was not reachable on 10 Dec 2026 |
| Rive, Cavalry | the same four numbers in the custom cubic or the graph handles | inferred: check the curve in the app's graph against `proof.py`'s chart |
| SwiftUI | `.spring(response: 2 pi / omega, dampingFraction: zeta)` | from the WWDC23 spring model (stiffness = (2 pi / duration) squared, mass 1) |

## Rules

- Keep the fitted numbers. A named or system curve is written beside them, never instead, unless the difference is under 0.03.
- The clock goes with the curve. A move fitted on the 15 fps grid is keyed at 15 fps steps: After Effects Posterize Time (or `posterizeTime(15)` in an expression), Blender a Stepped F-curve modifier, CSS `steps()` only when the reference really steps.
- A move with overshoot keeps its y outside 0 to 1. Figma, CSS, GSAP, Blender and Lottie accept it. In After Effects the speed handles carry it.
- Text stagger in After Effects: one keyed move on a slider and an Expression Selector with `valueAtTime(time + offset * textIndex)`, or a Range Selector with Offset keyed, Based On words or characters, the measured order.
- Colour swaps: the space matters. After Effects and Lottie mix in sRGB. A swap measured in OKLab needs a middle key (or 3 to 5 keys) in After Effects to look the same.
