"""make_eval_pack.py -- build a blind subjective-evaluation pack for the real photos.

Why: the real photographs have no clean ground truth, so PSNR cannot be computed.
A blind rating study is the only way to put a number on real-world performance.

What it produces (under eval_pack/):
  images/      30 images, randomised names like P03_b.jpg
  ratings.xlsx scoring sheet (no method information)
  mapping.json the answer key -- keep this away from the raters

Design:
  * 10 photos chosen to span the glare range (weak / medium / strong)
  * 3 versions each: original, illumination division, ours
  * the letter a/b/c is shuffled *independently per photo*
  * images resized to 1200 px long edge so raters see detail but files stay small
"""
from __future__ import annotations

import glob
import json
import os
import random
import shutil

import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from PIL import Image

ROOT = r"D:\Deepseek work place\CDT501_glare"
SRC = os.path.join(ROOT, "data", "real")
OUT = os.path.join(ROOT, "eval_pack")
IMGDIR = os.path.join(OUT, "images")
LONG_EDGE = 1200
N_PHOTOS = 10
SEED = 20261120

import sys  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "src"))
import glarelib as G  # noqa: E402


def glare_score(path: str) -> float:
    with Image.open(path) as im:
        im = im.convert("RGB").resize((320, 320), Image.LANCZOS)
    a = np.asarray(im, dtype=np.float32) / 255.0
    luma = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
    mx, mn = a.max(-1), a.min(-1)
    sat = (mx - mn) / np.maximum(mx, 1e-3)
    return float(((luma > 0.70) & (sat < 0.15)).mean())


def main() -> None:
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(IMGDIR)

    files = sorted(glob.glob(os.path.join(SRC, "*.jpg")))
    if not files:
        raise SystemExit(f"no photos in {SRC}")

    scored = sorted(((glare_score(f), f) for f in files), reverse=True)
    # pick 10 spanning weak -> strong: take from the top, middle and bottom
    n = len(scored)
    picks = []
    for i in range(N_PHOTOS):
        idx = int(round(i * (n - 1) / (N_PHOTOS - 1)))
        picks.append(scored[idx])
    # de-duplicate while keeping order
    seen = set()
    uniq = []
    for s, f in picks:
        if f in seen:
            continue
        seen.add(f)
        uniq.append((s, f))
    picks = uniq[:N_PHOTOS]

    rng = random.Random(SEED)
    mapping = []
    for k, (score, path) in enumerate(picks, 1):
        img = G.load_rgb(path, long_edge=LONG_EDGE)
        versions = {
            "original": img,
            "division": G.m_illum_div(img),
            "ours": G.m_ours(img),
        }
        letters = ["a", "b", "c"]
        rng.shuffle(letters)
        rec = {"photo": f"P{k:02d}",
               "source": os.path.basename(path),
               "glare_proxy": round(score * 100, 1),
               "versions": {}}
        for letter, (name, arr) in zip(letters, versions.items()):
            fn = f"P{k:02d}_{letter}.jpg"
            G.save_rgb(arr, os.path.join(IMGDIR, fn))
            rec["versions"][letter] = name
        mapping.append(rec)

    with open(os.path.join(OUT, "mapping.json"), "w", encoding="utf-8") as fh:
        json.dump(mapping, fh, ensure_ascii=False, indent=2)

    # ---------------- scoring sheet (no method names!)
    wb = Workbook()
    ws = wb.active
    ws.title = "ratings"
    headers = ["photo (图片编号)", "version (版本)",
               "Q1 glare suppressed? 反光抑制 (1-5)",
               "Q2 colour & detail natural? 色彩与细节 (1-5)",
               "notes 备注"]
    ws.append(headers)
    for c in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=c)
        cell.font = Font(bold=True)
        cell.fill = PatternFill("solid", fgColor="DDEBF7")
        cell.alignment = Alignment(wrap_text=True, vertical="center")

    guide = [
        "1 = clearly bad / 明显很差",
        "2 = poor / 较差",
        "3 = acceptable / 可以接受",
        "4 = good / 好",
        "5 = hard to see any problem / 几乎看不出问题",
        "",
        "Q1: is the reflection removed? / 反光是否被去掉",
        "Q2: are colours and paint detail preserved? / 颜色与画作细节是否保住",
        "",
        "Do NOT compare across photos. Rate each image on its own. /",
        "不要跨图片比较，每张单独打分。",
    ]
    for i, row in enumerate(mapping):
        for letter in ("a", "b", "c"):
            ws.append([f"P{i + 1:02d}", letter.upper(), "", "", ""])
    ws2 = wb.create_sheet("instructions")
    ws2.append(["Rating guide / 评分说明"])
    ws2.cell(row=1, column=1).font = Font(bold=True, size=14)
    for line in guide:
        ws2.append([line])
    ws2.column_dimensions["A"].width = 60
    for col, w in zip("ABCDE", (12, 14, 26, 30, 24)):
        ws.column_dimensions[col].width = w
    ws.freeze_panes = "A2"
    wb.save(os.path.join(OUT, "ratings.xlsx"))

    print(f"written {OUT}")
    print(f"  images : {len(os.listdir(IMGDIR))} files")
    print(f"  photos : {len(mapping)}")
    print(f"  glare range: {mapping[0]['glare_proxy']}% .. {mapping[-1]['glare_proxy']}%")
    print("  -> give raters: images/ + ratings.xlsx  (NOT mapping.json)")


if __name__ == "__main__":
    main()
