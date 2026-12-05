"""analyze_real_stats.py -- the no-reference measurements quoted in Section 6.

Definitions (all on the 1200-pixel renders in eval_pack_v2img/images):

  luma L      = 0.299 R + 0.587 G + 0.114 B          (Rec.601, on sRGB [0,1])
  saturation S= (max(R,G,B) - min(R,G,B)) / max(R,G,B)
  glare-like  = fraction of pixels with L > 0.70 AND S < 0.15
  contrast    = standard deviation of L over the image
  saturation  = mean of S over the image

Each photograph contributes one value; the reported figure is the mean of those
ten per-image values (not a pixel-pooled statistic).

Usage:  python analyze_real_stats.py [eval_pack_v2img]
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
from PIL import Image

METHODS = ("original", "division", "ours")


def stats(path: str) -> dict:
    with Image.open(path) as im:
        a = np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0
    luma = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
    mx, mn = a.max(-1), a.min(-1)
    sat = (mx - mn) / np.maximum(mx, 1e-3)
    return {
        "glare": 100.0 * float(((luma > 0.70) & (sat < 0.15)).mean()),
        "contrast": float(luma.std()),
        "saturation": float(sat.mean()),
        "luma": float(luma.mean()),
    }


def main() -> None:
    pack = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(
        os.path.abspath(__file__)), "eval_pack_v2img")
    mapping = json.load(open(os.path.join(pack, "mapping.json"), encoding="utf-8"))

    rows = []
    for rec in mapping:
        inv = {v: k for k, v in rec["versions"].items()}
        per = {m: stats(os.path.join(pack, "images", f"{rec['photo']}_{inv[m]}.jpg")) for m in METHODS}
        rows.append((rec["photo"], per))

    print(f"{'photo':6s} {'glare% orig':>11s} {'division':>9s} {'ours':>7s} | "
          f"{'contrast orig':>13s} {'ours':>7s} | {'sat orig':>9s} {'ours':>7s}")
    for ph, per in rows:
        print(f"{ph:6s} {per['original']['glare']:11.2f} {per['division']['glare']:9.2f} "
              f"{per['ours']['glare']:7.2f} | {per['original']['contrast']:13.4f} "
              f"{per['ours']['contrast']:7.4f} | {per['original']['saturation']:9.3f} "
              f"{per['ours']['saturation']:7.3f}")

    print("\nmean over the ten photographs")
    for key in ("glare", "contrast", "saturation", "luma"):
        o = np.mean([p["original"][key] for _, p in rows])
        d = np.mean([p["division"][key] for _, p in rows])
        w = np.mean([p["ours"][key] for _, p in rows])
        rel = 100.0 * (w - o) / o if o else float("nan")
        print(f"  {key:11s} original {o:8.3f} | division {d:8.3f} | ours {w:8.3f} "
              f"| ours vs original {rel:+6.1f}%")


if __name__ == "__main__":
    main()
