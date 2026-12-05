"""improve_test3.py -- make the division exponent adapt to the estimated glare level.

Why v2 wins on medium/strong but loses on weak: one fixed exponent is applied
regardless of how strong the reflection is. Weak glare has a small excess, so a
fixed 0.5 exponent over-corrects. The exponent should follow the observed excess.

This script (a) prints the excess statistics per severity so the mapping is
data-driven, and (b) compares a fixed exponent against two adaptive rules.

NOTE: this is exploratory tuning on the full set. The chosen rule must later be
validated with a painting-wise split (see leakage_experiment.py) before it is
quoted in the report.
"""
from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, r"D:\Deepseek work place\CDT501_glare\src")
import glarelib as G  # noqa: E402

CLEAN = r"D:\Deepseek work place\CDT501_glare\data\clean"
OUT = r"D:\Deepseek work place\CDT501_glare\out\improve3.txt"
LONG_EDGE = 600
SEVS = ("weak", "medium", "strong")


def parts(img, mask, iters=30):
    filled = G._diffuse_fill(img, mask, iters=iters)
    cur, tgt = G.to_gray(img), G.to_gray(filled)
    excess = np.clip(cur - tgt, 0.0, None) * mask
    return cur, tgt, excess


def finish(out, mask):
    local = G.gaussian_blur(G.to_gray(out), 5.0)[..., None]
    return np.clip(out + 0.30 * (out - local) * mask[..., None], 0, 1).astype(np.float32)


def run_variant(img, mask, expo):
    cur, tgt, excess = parts(img, mask)
    out = np.clip(img - excess[..., None], 0, 1)
    ref = float(np.mean(tgt)) + 1e-3
    gain = np.clip((ref / np.maximum(tgt, 0.05)) ** expo, 0.6, 2.4)[..., None]
    out = out * (1 - mask[..., None]) + np.clip(out * gain, 0, 1) * mask[..., None]
    return finish(out, mask)


def adaptive_expo(excess, mask, lo=0.15, hi=0.60, scale=0.35):
    sel = mask > 0.5
    if not np.any(sel):
        return lo
    e = float(np.mean(excess[sel]))
    return float(np.clip(e / scale, lo, hi))


VARIANTS = {
    "fix0.50": lambda i, m, e: run_variant(i, m, 0.50),
    "fix0.35": lambda i, m, e: run_variant(i, m, 0.35),
    "adA": lambda i, m, e: run_variant(i, m, e),
    "adB": lambda i, m, e: run_variant(i, m, e * 0.75),
}


def main() -> None:
    files = sorted(f for f in os.listdir(CLEAN) if f.endswith(".jpg"))
    lines = []

    def emit(s=""):
        lines.append(s)
        print(s, flush=True)

    emit("excess statistics per severity (what the adaptive rule sees)")
    emit(f"{'severity':<10}{'mean excess in mask':>22}{'mask cover %':>15}")
    emit("-" * 48)
    stats = {}
    for sev in SEVS:
        es, cs = [], []
        for fn in files:
            clean = G.load_rgb(os.path.join(CLEAN, fn), long_edge=LONG_EDGE)
            deg, _, _ = G.synth_reflection(clean, severity=sev, seed=0, return_layers=True)
            mask = G.detect_glare_mask(deg)
            _, _, excess = parts(deg, mask)
            sel = mask > 0.5
            es.append(float(np.mean(excess[sel])) if np.any(sel) else 0.0)
            cs.append(100.0 * float(mask.mean()))
        stats[sev] = (float(np.mean(es)), float(np.mean(cs)))
        emit(f"{sev:<10}{stats[sev][0]:>22.4f}{stats[sev][1]:>15.1f}")
    emit()

    emit("variant comparison")
    header = f"{'severity':<10}" + "".join(f"{k:>10}" for k in VARIANTS) + f"{'identity':>10}"
    emit(header)
    emit("-" * len(header))
    for sev in SEVS:
        acc = {k: [] for k in VARIANTS}
        idn = []
        for fn in files:
            clean = G.load_rgb(os.path.join(CLEAN, fn), long_edge=LONG_EDGE)
            deg, _, _ = G.synth_reflection(clean, severity=sev, seed=0, return_layers=True)
            mask = G.detect_glare_mask(deg)
            _, _, excess = parts(deg, mask)
            e = adaptive_expo(excess, mask)
            idn.append(G.psnr(deg, clean))
            for name, f in VARIANTS.items():
                acc[name].append(G.psnr(f(deg, mask, e), clean))
        line = f"{sev:<10}" + "".join(f"{np.mean(acc[k]):>10.2f}" for k in VARIANTS)
        line += f"{np.mean(idn):>10.2f}"
        emit(line)

    emit()
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print(f"written {OUT}")


if __name__ == "__main__":
    main()
