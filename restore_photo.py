"""restore_photo.py -- restore one photograph and write the mask beside it.

    python restore_photo.py path/to/photo.jpg [--long-edge 1200] [--out out/restore]

Writes two files into the output folder:
    <name>_restored.png   the restored image
    <name>_mask.png       the glare mask, white = pixels the method was allowed to touch

The mask is the audit trail: a reviewer can overlay it on the input and see exactly
which pixels changed. Nothing outside it is touched (checked in check/check_env.py).
"""
from __future__ import annotations

import argparse
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))
from glarelib import load_rgb, m_ours, save_rgb  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("photo")
    ap.add_argument("--long-edge", type=int, default=1200)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                  "out", "restore"))
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    img = load_rgb(args.photo, long_edge=args.long_edge)
    restored, mask = m_ours(img, return_mask=True)

    stem = os.path.splitext(os.path.basename(args.photo))[0]
    out_img = os.path.join(args.out, f"{stem}_restored.png")
    out_mask = os.path.join(args.out, f"{stem}_mask.png")
    save_rgb(restored, out_img)
    Image.fromarray((mask * 255).astype(np.uint8), mode="L").save(out_mask)

    outside = float(np.abs(restored - img)[mask < 0.5].max()) if (mask < 0.5).any() else 0.0
    print(f"input    {args.photo}")
    print(f"restored {out_img}")
    print(f"mask     {out_mask}   coverage {100 * float(mask.mean()):.1f}%")
    print(f"max |change| outside the mask: {outside:.6f}")


if __name__ == "__main__":
    main()
