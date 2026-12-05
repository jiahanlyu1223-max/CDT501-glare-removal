"""compute_winrates.py -- per-image win/loss counts for the full benchmark.

The summary table only reports means. A mean can hide the fact that a method wins
on one image and loses on fourteen, so the report needs the per-image counts.

Usage:
    python compute_winrates.py out/full/results.csv
"""
from __future__ import annotations

import csv
import os
import sys
from collections import defaultdict

PATH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    "out", "full", "results.csv")

rows = list(csv.DictReader(open(PATH, encoding="utf-8")))
sev_of = {}
for r in rows:
    sev_of[(r["file"], r["severity"])] = r["severity"]

# key -> {method: psnr}
table = defaultdict(dict)
for r in rows:
    table[(r["file"], r["severity"])][r["method"]] = float(r["psnr"])

BASE = ["identity", "illum_div", "retinex_ssr", "retinex_msr", "clahe_like"]
SEVS = ["weak", "medium", "strong"]

# per severity, count wins against each baseline
stats = {s: {"n": 0, "vs": {b: 0 for b in BASE}, "vs_all": 0} for s in SEVS}
# same for PSNR@glare
stats_g = {s: {"n": 0, "vs": {b: 0 for b in BASE}, "vs_all": 0} for s in SEVS}

glare = {}
for r in rows:
    try:
        glare[(r["file"], r["severity"], r["method"])] = float(r["psnr_glare"])
    except (KeyError, ValueError):
        pass

for (f, s), m in table.items():
    if "ours" not in m:
        continue
    stats[s]["n"] += 1
    won_all = True
    for b in BASE:
        if b not in m:
            continue
        if m["ours"] > m[b]:
            stats[s]["vs"][b] += 1
        else:
            won_all = False
    if won_all:
        stats[s]["vs_all"] += 1

for (f, s, meth), v in glare.items():
    if meth != "ours":
        continue
    key = (f, s)
    if key not in table:
        continue
    stats_g[s]["n"] += 1
    won_all = True
    for b in BASE:
        bv = glare.get((f, s, b))
        if bv is None:
            continue
        if v > bv:
            stats_g[s]["vs"][b] += 1
        else:
            won_all = False
    if won_all:
        stats_g[s]["vs_all"] += 1

PRETTY = {"identity": "no processing", "illum_div": "illum. division",
          "retinex_ssr": "Retinex SSR", "retinex_msr": "Retinex MSR",
          "clahe_like": "CLAHE-like"}

print(f"source: {PATH}")
print(f"images per severity: {stats['weak']['n']}")
print()
for metric_name, st in (("PSNR", stats), ("PSNR@glare", stats_g)):
    print("=" * 72)
    print(f"ours beats <baseline>  [count of images, metric = {metric_name}]")
    print("=" * 72)
    head = f"{'severity':<10}" + "".join(f"{PRETTY[b][:13]:>15}" for b in BASE) + f"{'all 5':>9}"
    print(head)
    for s in SEVS:
        d = st[s]
        n = d["n"]
        line = f"{s:<10}"
        for b in BASE:
            line += f"{d['vs'][b]:>8}/{n:<6}"
        line += f"{d['vs_all']:>6}/{n:<3}"
        print(line)
    print()
