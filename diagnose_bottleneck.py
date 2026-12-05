"""diagnose_bottleneck.py -- is the limitation the MASK or the RESTORATION?

Three variants on the same degraded image:
  A. detected mask (what we ship)                      -> current performance
  B. ORACLE mask  (true alpha > 0.15)                  -> if detection were perfect
  C. oracle layers (true alpha and R, algebraically undone) -> the model's ceiling

If B >> A, detection is the bottleneck -> improve the mask.
If B ~= A but C >> B, restoration is the bottleneck -> improve stage 3/4.
"""
from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, r"D:\Deepseek work place\CDT501_glare\src")
import glarelib as G  # noqa: E402

CLEAN = r"D:\Deepseek work place\CDT501_glare\data\clean"
OUT = r"D:\Deepseek work place\CDT501_glare\out\diagnose.txt"
LONG_EDGE = 600
SEVS = ("weak", "medium", "strong")


def ours_with_mask(img: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Stage 3-5 with an externally supplied mask (same code as m_ours)."""
    if float(mask.mean()) < 1e-4:
        return img.copy()
    filled = G._diffuse_fill(img, mask, iters=30)
    cur, tgt = G.to_gray(img), G.to_gray(filled)
    excess = np.clip(cur - tgt, 0.0, None) * mask
    out = np.clip(img - excess[..., None], 0.0, 1.0)
    local = G.gaussian_blur(G.to_gray(out), 5.0)[..., None]
    out = np.clip(out + 0.30 * (out - local) * mask[..., None], 0.0, 1.0)
    return out.astype(np.float32)


def main() -> None:
    files = sorted(f for f in os.listdir(CLEAN) if f.endswith(".jpg"))
    lines = []

    def emit(s=""):
        lines.append(s)
        print(s, flush=True)

    emit("bottleneck diagnosis: mask vs restoration")
    emit(f"images={len(files)}  long edge={LONG_EDGE}px")
    emit()

    for sev in SEVS:
        rows = {"identity": [], "A_detected": [], "B_oracle_mask": [],
                "C_oracle_layers": [], "mask_cov": [], "mask_true": []}
        for fn in files:
            clean = G.load_rgb(os.path.join(CLEAN, fn), long_edge=LONG_EDGE)
            deg, alpha, reflected = G.synth_reflection(
                clean, severity=sev, seed=0, return_layers=True)

            mask_det = G.detect_glare_mask(deg)
            mask_true = (alpha > 0.15).astype(np.float32)

            a_det = ours_with_mask(deg, mask_det)
            b_orc = ours_with_mask(deg, mask_true)
            c_lay = G.m_oracle(deg, alpha, reflected)
            idn = deg

            rows["identity"].append(G.psnr(idn, clean))
            rows["A_detected"].append(G.psnr(a_det, clean))
            rows["B_oracle_mask"].append(G.psnr(b_orc, clean))
            rows["C_oracle_layers"].append(G.psnr(c_lay, clean))
            rows["mask_cov"].append(100.0 * float(mask_det.mean()))
            rows["mask_true"].append(100.0 * float(mask_true.mean()))

        m = {k: float(np.mean(v)) for k, v in rows.items()}
        emit(f"### {sev}")
        emit(f"  mask coverage : detected {m['mask_cov']:.1f}%  |  true {m['mask_true']:.1f}%"
             f"   (recall {100.0 * m['mask_cov'] / max(m['mask_true'], 1e-6):.0f}%)")
        emit(f"  no processing : {m['identity']:.2f} dB")
        emit(f"  A detected    : {m['A_detected']:.2f} dB")
        emit(f"  B oracle mask : {m['B_oracle_mask']:.2f} dB   "
             f"(gain over A: {m['B_oracle_mask'] - m['A_detected']:+.2f})")
        emit(f"  C oracle lyr  : {m['C_oracle_layers']:.2f} dB   "
             f"(gain over B: {m['C_oracle_layers'] - m['B_oracle_mask']:+.2f})")
        emit()

    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print(f"written {OUT}")


if __name__ == "__main__":
    main()
