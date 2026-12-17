"""TRANSLATE one fitted move into the numbers each program takes. Imported by curves.py; also `python translate.py --selftest`.

Proof level per program (say it in the spec):
  css, gsap          exact (the fit IS a CSS cubic-bezier)
  blender            exact, tested 10 Dec 2026 in Blender 5.2.2: FREE handles at these (frame, value) points, max error 0.0001
  after effects      exact formula, measured on 9 templates 1 Dec 2026 (cache motion/ui-motion.md): influence = x1, speed = avg * y1/x1
  figma              typed into Custom bezier, or Custom spring Physics (stiffness, damping, mass): help.figma.com 41414048690839
  lottie             bodymovin keyframe handles o = out of this key, i = into the next key (convention, page not read this session)
  rive, cavalry      inferred: the same four numbers in their custom cubic / graph handles; check in the app
A spring has no bezier: Figma takes it as is, CSS gets linear() samples, After Effects and Blender get baked keys per frame.
"""
import math


def spring_u(tau, w, z):
    """Normalised step response of a damped spring (0 -> 1). tau in seconds, w natural frequency rad/s, z damping ratio."""
    if tau <= 0: return 0.0
    if z < 1:
        wd = w * math.sqrt(1 - z * z)
        return 1 - math.exp(-z * w * tau) * (math.cos(wd * tau) + z * w / wd * math.sin(wd * tau))
    return 1 - math.exp(-w * tau) * (1 + w * tau)


def settle(w, z, tol=0.001):
    return -math.log(tol) / (z * w)


def translate(fit, fps):
    v0, v1, f0 = fit["v0"], fit["v1"], fit["start"]
    out = {}
    if fit["model"] in ("bezier", "linear"):
        x1, y1, x2, y2 = fit["bezier"] if fit["model"] == "bezier" else (0, 0, 1, 1)
        df = fit["frames"]; dur = df / fps; dv = v1 - v0; avg = dv / dur if dur else 0
        out["css"] = f"cubic-bezier({x1}, {y1}, {x2}, {y2}) {dur * 1000:.0f}ms"
        out["gsap"] = f'CustomEase.create("e", "M0,0 C{x1},{y1} {x2},{y2} 1,1"), duration {dur:.3f}'
        out["figma"] = f"Custom bezier: {x1}, {y1}, {x2}, {y2} | duration {dur * 1000:.0f} ms"
        cl = lambda v: round(min(max(v, 0.1), 100), 2)
        out["after_effects"] = (f"key 1 at frame {f0:.2f} value {v0:.3f}: OUT influence {cl(x1 * 100)} %, speed {avg * y1 / x1 if x1 else 0:.3f}/s | "
                                f"key 2 at frame {f0 + df:.2f} value {v1:.3f}: IN influence {cl((1 - x2) * 100)} %, "
                                f"speed {avg * (1 - y2) / (1 - x2) if x2 < 1 else 0:.3f}/s")
        out["blender"] = (f"keys ({f0:.3f}, {v0:.3f}) and ({f0 + df:.3f}, {v1:.3f}), BEZIER, FREE handles: "
                          f"key 1 handle_right ({f0 + x1 * df:.3f}, {v0 + y1 * dv:.3f}), key 2 handle_left ({f0 + x2 * df:.3f}, {v0 + y2 * dv:.3f})")
        out["lottie"] = f'o: {{"x": [{x1}], "y": [{y1}]}}, i: {{"x": [{x2}], "y": [{y2}]}}'
        out["rive_cavalry"] = f"custom cubic {x1}, {y1}, {x2}, {y2} (inferred, check the graph in the app)"
    else:
        w, z = fit["omega"], fit["zeta"]; T = settle(w, z)
        pts = ", ".join(f"{spring_u(T * i / 40, w, z):.4f}" for i in range(41))
        out["figma"] = f"Custom spring, Physics: mass 1, stiffness {w * w:.1f}, damping {2 * z * w:.2f} (damping ratio {z:.3f})"
        out["css"] = f"linear({pts}) {T * 1000:.0f}ms"
        out["after_effects"] = f"bake: one key per frame from frame {f0:.2f} for {T * fps:.1f} frames (curves.py --bake), or an expression spring w={w:.2f} z={z:.3f}"
        out["blender"] = "bake one key per frame (curves.py --bake), LINEAR interpolation"
        out["swiftui"] = f".spring(response: {2 * math.pi / w:.3f}, dampingFraction: {z:.3f})"
    return out


def selftest():
    fit = dict(model="bezier", bezier=[0.16, 1, 0.3, 1], start=10, frames=24, v0=0, v1=600)
    t = translate(fit, 24)
    assert "influence 16.0" in t["after_effects"] and "handle_right (13.840, 600.000)" in t["blender"], t
    s = translate(dict(model="spring", omega=20.0, zeta=0.4, start=0, frames=0, v0=0, v1=1), 30)
    assert "stiffness 400.0, damping 16.00" in s["figma"], s
    assert abs(spring_u(settle(20, 0.4), 20, 0.4) - 1) < 0.002
    print("translate selftest PASS")


if __name__ == "__main__":
    selftest()
