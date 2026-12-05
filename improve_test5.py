"""improve_test5.py -- final parameter check before freezing the method.

Two knobs left: the division exponent and the brightness percentile. Everything
else has been pinned by the diagnosis:
  * mask recall is not the bottleneck  -> keep P78
  * soft weighting hurt                -> divide the whole mask
  * shrinking the mask hurt            -> P78 is optimal

This sweep is the last one; the winning combination is then validated with a
painting-wise split so the reported number is not tuned on the test set.
"""
from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, r"D:\Deepseek work place\CDT501_glare\src")
import glarelib as G  # noqa: E402

CLEAN = r"D:\Deepseek work place\CDT501_glare\data\clean"
OUT = r"D:\Deepseek work place\CDT501_glare\out\improve5.txt"
LONG_EDGE = 600
SEVS = ("weak", "medium", "strong")
GRID = [(78, 0.50), (78, 0.60), (78, 0.70), (74, 0.50), (74, 0.60), (82, 0.60)]


def divide_variant(img, mask, expo):
    filled = G._diffuse_fill(img, mask, iters=30)
    cur, tgt = G.to_gray(img), G.to_gray(filled)
    excess = np.clip(cur - tgt, 0.0, None) * mask
    out = np.clip(img - excess[..., None], 0, 1)
    ref = float(np.mean(tgt)) + 1e-3
    gain = np.clip((ref / np.maximum(tgt, 0.05)) ** expo, 0.6, 2.4)[..., None]
    out = out * (1 - mask[..., None]) + np.clip(out * gain, 0, 1) * mask[..., None]
    local = G.gaussian_blur(G.to_gray(out), 5.0)[..., None]
    return np.clip(out + 0.30 * (out - local) * mask[..., None], 0, 1).astype(np.float32)


def main() -> None:
    files = sorted(f for f in os.listdir(CLEAN) if f.endswith(".jpg"))
    lines = []

    def emit(s=""):
        lines.append(s)
        print(s, flush=True)

    # cache degraded inputs so the sweep is fast
    cache = {}
    for sev in SEVS:
        for fn in files:
            clean = G.load_rgb(os.path.join(CLEAN, fn), long_edge=LONG_EDGE)
            deg, _, _ = G.synth_reflection(clean, severity=sev, seed=0, return_layers=True)
            cache[(sev, fn)] = (clean, deg)

    emit("final sweep: (pct_bright, exponent) x severity, 15 images each")
    emit()
    header = f"{'severity':<10}" + "".join(f"{f'{p}/{e}':>10}" for p, e in GRID) + f"{'identity':>10}"
    emit(header)
    emit("-" * len(header))

    totals = {g: 0.0 for g in GRID}
    for sev in SEVS:
        acc = {g: [] for g in GRID}
        idn = []
        for fn in files:
            clean, deg = cache[(sev, fn)]
            idn.append(G.psnr(deg, clean))
            for (p, e) in GRID:
                mask = G.detect_glare_mask(deg, pct_bright=p)
                acc[(p, e)].append(G.psnr(divide_variant(deg, mask, e), clean))
        line = f"{sev:<10}" + "".join(f"{np.mean(acc[g]):>10.2f}" for g in GRID)
        line += f"{np.mean(idn):>10.2f}"
        emit(line)
        for g in GRID:
            totals[g] += float(np.mean(acc[g]))

    emit()
    emit("sum over the three levels (higher is better; used only to pick one setting)")
    for g in GRID:
        emit(f"  pct_bright={g[0]}, expo={g[1]:.2f}  ->  {totals[g]:.2f}")

    best = max(totals, key=totals.get)
    emit()
    emit(f"BEST: pct_bright={best[0]}, exponent={best[1]:.2f}  (sum {totals[best]:.2f})")

    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print(f"written {OUT}")


if __name__ == "__main__":
    main()
