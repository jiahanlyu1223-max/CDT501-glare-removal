"""improve_test2.py -- tune the light-division variant so weak glare stops regressing.

v2 applied the same division everywhere inside the mask, which over-amplifies a
weak reflection (the mask over-covers there: 19.5% detected vs 12.2% true).
Physically the strength should follow the estimated reflection coefficient a, so
the gain is weighted by the *excess brightness* rather than the mask alone.

Variants:
  v2    : original, gain = (ref/tgt)^0.5 uniformly inside the mask
  w030  : soft weight, exponent 0.30
  w045  : soft weight, exponent 0.45
  w060  : soft weight, exponent 0.60
  w045h : soft weight, exponent 0.45, hard cap on gain
"""
from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, r"D:\Deepseek work place\CDT501_glare\src")
import glarelib as G  # noqa: E402

CLEAN = r"D:\Deepseek work place\CDT501_glare\data\clean"
OUT = r"D:\Deepseek work place\CDT501_glare\out\improve2.txt"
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


def v2(img, mask):
    cur, tgt, excess = parts(img, mask)
    out = np.clip(img - excess[..., None], 0, 1)
    ref = float(np.mean(tgt)) + 1e-3
    gain = np.clip((ref / np.maximum(tgt, 0.05)) ** 0.5, 0.6, 2.2)[..., None]
    out = out * (1 - mask[..., None]) + np.clip(out * gain, 0, 1) * mask[..., None]
    return finish(out, mask)


def soft(img, mask, expo, cap=2.2):
    cur, tgt, excess = parts(img, mask)
    out = np.clip(img - excess[..., None], 0, 1)
    ref = float(np.mean(tgt)) + 1e-3
    # weight follows the estimated reflection strength, not the mask area
    w = np.clip(excess / 0.18, 0.0, 1.0) * mask
    gain = np.clip((ref / np.maximum(tgt, 0.05)) ** expo, 0.6, cap)[..., None]
    blended = np.clip(out * gain, 0, 1)
    out = out * (1 - w[..., None]) + blended * w[..., None]
    return finish(out, mask)


VARIANTS = {
    "v2": v2,
    "w030": lambda i, m: soft(i, m, 0.30),
    "w045": lambda i, m: soft(i, m, 0.45),
    "w060": lambda i, m: soft(i, m, 0.60),
    "w045h": lambda i, m: soft(i, m, 0.45, cap=1.8),
}


def main() -> None:
    files = sorted(f for f in os.listdir(CLEAN) if f.endswith(".jpg"))
    lines = []

    def emit(s=""):
        lines.append(s)
        print(s, flush=True)

    emit("light-division variants (15 images, seed 0, 600 px)")
    emit()
    header = f"{'severity':<10}" + "".join(f"{k:>10}" for k in VARIANTS) + f"{'identity':>10}"
    emit(header)
    emit("-" * len(header))

    for sev in SEVS:
        acc = {k: [] for k in VARIANTS}
        idn = []
        for fn in files:
            clean = G.load_rgb(os.path.join(CLEAN, fn), long_edge=LONG_EDGE)
            deg, alpha, _ = G.synth_reflection(clean, severity=sev, seed=0,
                                               return_layers=True)
            mask = G.detect_glare_mask(deg)
            idn.append(G.psnr(deg, clean))
            for name, f in VARIANTS.items():
                acc[name].append(G.psnr(f(deg, mask), clean))
        line = f"{sev:<10}" + "".join(f"{np.mean(acc[k]):>10.2f}" for k in VARIANTS)
        line += f"{np.mean(idn):>10.2f}"
        emit(line)

    emit()
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print(f"written {OUT}")


if __name__ == "__main__":
    main()
