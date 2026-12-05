"""improve_test.py -- try four restoration strategies against the diagnosed bottleneck.

Diagnosis said: a perfect mask only buys +0.09..0.14 dB, but algebraically undoing
the superposition buys +7 dB. The missing ingredient is the contrast gain 1/(1-a),
which the current "subtract excess luminance" step never applies.

v0  current : out = img - excess, plus a 0.30 unsharp inside the mask
v1  sharper : same, but a stronger unsharp (0.70) inside the mask
v2  divide  : inside the mask, divide by a normalised low-frequency illumination
v3  invert  : estimate a per pixel, then out = (img - a*R)/(1-a) with R assumed white

All variants keep the same hard rule: nothing outside the mask changes.
"""
from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, r"D:\Deepseek work place\CDT501_glare\src")
import glarelib as G  # noqa: E402

CLEAN = r"D:\Deepseek work place\CDT501_glare\data\clean"
OUT = r"D:\Deepseek work place\CDT501_glare\out\improve.txt"
LONG_EDGE = 600
SEVS = ("weak", "medium", "strong")


def base_parts(img, mask, iters=30):
    filled = G._diffuse_fill(img, mask, iters=iters)
    cur, tgt = G.to_gray(img), G.to_gray(filled)
    excess = np.clip(cur - tgt, 0.0, None) * mask
    return filled, cur, tgt, excess


def v0(img, mask):
    _, _, _, excess = base_parts(img, mask)
    out = np.clip(img - excess[..., None], 0, 1)
    local = G.gaussian_blur(G.to_gray(out), 5.0)[..., None]
    return np.clip(out + 0.30 * (out - local) * mask[..., None], 0, 1).astype(np.float32)


def v1(img, mask):
    _, _, _, excess = base_parts(img, mask)
    out = np.clip(img - excess[..., None], 0, 1)
    local = G.gaussian_blur(G.to_gray(out), 4.0)[..., None]
    return np.clip(out + 0.70 * (out - local) * mask[..., None], 0, 1).astype(np.float32)


def v2(img, mask):
    """Light-division inside the mask: recover the contrast lost to transmission."""
    filled, cur, tgt, excess = base_parts(img, mask)
    out = np.clip(img - excess[..., None], 0, 1)
    ref = float(np.mean(tgt)) + 1e-3
    gain = (ref / np.maximum(tgt, 0.05)) ** 0.5          # gentle, masked only
    gain = np.clip(gain, 0.6, 2.2)[..., None]
    out = out * (1.0 - mask[..., None]) + np.clip(out * gain, 0, 1) * mask[..., None]
    local = G.gaussian_blur(G.to_gray(out), 5.0)[..., None]
    return np.clip(out + 0.30 * (out - local) * mask[..., None], 0, 1).astype(np.float32)


def v3(img, mask):
    """Estimate a (reflection strength) per pixel, then invert the superposition."""
    filled, cur, tgt, excess = base_parts(img, mask)
    # excess = a*(R - I), assume R ~ 1 (white light) -> a ~ excess / (1 - I)
    a_hat = np.clip(excess / np.maximum(1.0 - tgt, 0.10), 0.0, 0.80) * mask
    out = (img - a_hat[..., None]) / np.maximum(1.0 - a_hat, 0.20)[..., None]
    out = np.clip(out, 0, 1)
    out = img * (1.0 - mask[..., None]) + out * mask[..., None]   # hard: outside untouched
    local = G.gaussian_blur(G.to_gray(out), 5.0)[..., None]
    return np.clip(out + 0.30 * (out - local) * mask[..., None], 0, 1).astype(np.float32)


VARIANTS = {"v0 current": v0, "v1 sharper": v1, "v2 divide": v2, "v3 invert": v3}


def main() -> None:
    files = sorted(f for f in os.listdir(CLEAN) if f.endswith(".jpg"))
    lines = []

    def emit(s=""):
        lines.append(s)
        print(s, flush=True)

    emit("variant comparison (15 images, seed 0, 600 px)")
    emit()
    header = f"{'severity':<10}" + "".join(f"{k:>14}" for k in VARIANTS) + f"{'identity':>11}"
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
            for name, fn_v in VARIANTS.items():
                acc[name].append(G.psnr(fn_v(deg, mask), clean))
        line = f"{sev:<10}" + "".join(f"{np.mean(acc[k]):>14.2f}" for k in VARIANTS)
        line += f"{np.mean(idn):>11.2f}"
        emit(line)

    emit()
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print(f"written {OUT}")


if __name__ == "__main__":
    main()
