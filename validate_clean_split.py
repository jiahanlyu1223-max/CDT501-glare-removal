"""validate_clean_split.py -- is the improvement real, or did we tune on the test set?

We swept five rounds of parameters on all 15 paintings, which is exactly the
protocol our own leakage experiment criticises. This script redoes the selection
properly:

  * split by PAINTING (not by sample): 10 paintings to tune, 5 held out
  * choose (pct_bright, exponent) on the tuning paintings only
  * report the held-out paintings -- that number is what the report may quote

A 5-fold painting-wise rotation is also run, so the estimate does not depend on a
single lucky split.
"""
from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, r"D:\Deepseek work place\CDT501_glare\src")
import glarelib as G  # noqa: E402

CLEAN = r"D:\Deepseek work place\CDT501_glare\data\clean"
OUT = r"D:\Deepseek work place\CDT501_glare\out\validate.txt"
LONG_EDGE = 600
SEVS = ("weak", "medium", "strong")
GRID = [(78, 0.50), (78, 0.60), (78, 0.70), (74, 0.60), (82, 0.60)]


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
    n = len(files)
    lines = []

    def emit(s=""):
        lines.append(s)
        print(s, flush=True)

    # cache clean / degraded once per (painting, severity)
    cache = {}
    for sev in SEVS:
        for fn in files:
            clean = G.load_rgb(os.path.join(CLEAN, fn), long_edge=LONG_EDGE)
            deg, _, _ = G.synth_reflection(clean, severity=sev, seed=0, return_layers=True)
            cache[(sev, fn)] = (clean, deg)

    def score(setting, subset_files, sev):
        p, e = setting
        vals = []
        for fn in subset_files:
            clean, deg = cache[(sev, fn)]
            mask = G.detect_glare_mask(deg, pct_bright=p)
            vals.append(G.psnr(divide_variant(deg, mask, e), clean))
        return float(np.mean(vals))

    def total(setting, subset_files):
        return sum(score(setting, subset_files, s) for s in SEVS)

    emit("painting-wise validation (no parameter chosen on a painting it is tested on)")
    emit(f"paintings={n}  grid={GRID}")
    emit()

    # ---------- single split: first 10 tune, last 5 held out
    tune = files[:10]
    held = files[10:]
    best = max(GRID, key=lambda g: total(g, tune))
    emit(f"single split: tune on {len(tune)} paintings, hold out {len(held)}")
    emit(f"  chosen on tuning set : pct_bright={best[0]}, exponent={best[1]:.2f}")
    emit()
    emit(f"  {'severity':<10}{'held-out ours':>15}{'identity':>11}{'illum_div':>11}{'gain vs ident':>15}")
    for sev in SEVS:
        o = score(best, held, sev)
        idn = float(np.mean([G.psnr(cache[(sev, f)][1], cache[(sev, f)][0]) for f in held]))
        ill = float(np.mean([G.psnr(G.m_illum_div(cache[(sev, f)][1]), cache[(sev, f)][0])
                             for f in held]))
        emit(f"  {sev:<10}{o:>15.2f}{idn:>11.2f}{ill:>11.2f}{o - idn:>+15.2f}")
    emit()

    # ---------- 5-fold rotation
    emit("5-fold painting-wise rotation (each fold holds out 3 paintings)")
    emit(f"  {'fold':<6}{'chosen':<18}{'weak':>8}{'medium':>9}{'strong':>9}")
    fold_scores = {s: [] for s in SEVS}
    k = 5
    for i in range(k):
        held_i = [files[j] for j in range(n) if j % k == i]
        tune_i = [files[j] for j in range(n) if j % k != i]
        b = max(GRID, key=lambda g: total(g, tune_i))
        sc = {s: score(b, held_i, s) for s in SEVS}
        for s in SEVS:
            fold_scores[s].append(sc[s])
        emit(f"  {i + 1:<6}{f'{b[0]}/{b[1]:.2f}':<18}"
             f"{sc['weak']:>8.2f}{sc['medium']:>9.2f}{sc['strong']:>9.2f}")
    emit()
    emit(f"  {'mean':<24}{np.mean(fold_scores['weak']):>8.2f}"
         f"{np.mean(fold_scores['medium']):>9.2f}{np.mean(fold_scores['strong']):>9.2f}")
    emit(f"  {'std':<24}{np.std(fold_scores['weak']):>8.2f}"
         f"{np.std(fold_scores['medium']):>9.2f}{np.std(fold_scores['strong']):>9.2f}")

    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print(f"\nwritten {OUT}")


if __name__ == "__main__":
    main()
