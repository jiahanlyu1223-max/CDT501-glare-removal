"""improve_test4.py -- exploit the diagnosis: shrink the mask, since mask accuracy
is worth only ~0.1 dB but a false positive costs a real dB on weak glare.

Reasoning chain:
  * diagnose_bottleneck.py showed a perfect mask buys only +0.09 (medium) and
    +0.14 dB (strong)  -> mask recall is NOT the bottleneck
  * at weak glare the detector over-covers (19.5% detected vs 12.2% true)
  * dividing the illumination inside a wrongly-included patch amplifies detail
    that was never degraded, which is why weak glare regressed

So: keep the fixed 0.50 division exponent (best on medium/strong) and sweep the
brightness threshold upward to suppress false positives.
"""
from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, r"D:\Deepseek work place\CDT501_glare\src")
import glarelib as G  # noqa: E402

CLEAN = r"D:\Deepseek work place\CDT501_glare\data\clean"
OUT = r"D:\Deepseek work place\CDT501_glare\out\improve4.txt"
LONG_EDGE = 600
SEVS = ("weak", "medium", "strong")
PCT_BRIGHT = (78, 84, 88, 92)


def parts(img, mask, iters=30):
    filled = G._diffuse_fill(img, mask, iters=iters)
    cur, tgt = G.to_gray(img), G.to_gray(filled)
    excess = np.clip(cur - tgt, 0.0, None) * mask
    return cur, tgt, excess


def divide_variant(img, mask, expo=0.50):
    cur, tgt, excess = parts(img, mask)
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

    emit("mask brightness threshold sweep, fixed division exponent 0.50")
    emit()
    header = f"{'severity':<10}" + "".join(f"{'P%d' % p:>10}" for p in PCT_BRIGHT) \
             + f"{'identity':>10}{'illum_div':>11}"
    emit(header)
    emit("-" * len(header))

    for sev in SEVS:
        acc = {p: [] for p in PCT_BRIGHT}
        idn, ill = [], []
        cover = {p: [] for p in PCT_BRIGHT}
        for fn in files:
            clean = G.load_rgb(os.path.join(CLEAN, fn), long_edge=LONG_EDGE)
            deg, _, _ = G.synth_reflection(clean, severity=sev, seed=0, return_layers=True)
            idn.append(G.psnr(deg, clean))
            ill.append(G.psnr(G.m_illum_div(deg), clean))
            for p in PCT_BRIGHT:
                mask = G.detect_glare_mask(deg, pct_bright=p)
                cover[p].append(100.0 * float(mask.mean()))
                acc[p].append(G.psnr(divide_variant(deg, mask), clean))
        line = f"{sev:<10}" + "".join(f"{np.mean(acc[p]):>10.2f}" for p in PCT_BRIGHT)
        line += f"{np.mean(idn):>10.2f}{np.mean(ill):>11.2f}"
        emit(line)
        emit(f"{'  cover%':<10}" + "".join(f"{np.mean(cover[p]):>10.1f}" for p in PCT_BRIGHT))
        emit()

    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print(f"written {OUT}")


if __name__ == "__main__":
    main()
