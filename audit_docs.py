"""audit_docs.py -- check that the numbers in the docs match the actual results.

This exists because a single-image result was once quoted as a 15-image average.
The audit is mechanical so it can be re-run after every edit:

  1. parse out/final/summary.md -> per (severity, method) means
  2. recompute per-image win counts from out/final/results.csv
  3. scan the markdown files for stale or wrong numbers
  4. fail loudly if anything disagrees

Run:  python audit_docs.py
"""
from __future__ import annotations

import csv
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SUMMARY = os.path.join(ROOT, "out", "final", "summary.md")
CSV = os.path.join(ROOT, "out", "final", "results.csv")
DOCS = ["README.md", "AGENTS.md", os.path.join("docs", "GROUP_HANDOVER.md")]

SEVS = ("weak", "medium", "strong")
BASES = ["identity", "illum_div", "retinex_ssr", "retinex_msr", "clahe_like"]

problems: list[str] = []
notes: list[str] = []


def fail(msg: str) -> None:
    problems.append(msg)


# ---------------------------------------------------------------- 1. summary
if not os.path.exists(SUMMARY):
    sys.exit(f"missing {SUMMARY} -- run src/run_experiment.py --limit 0 first")

text = open(SUMMARY, encoding="utf-8").read()
m = re.search(r"images:\s*(\d+)", text)
if not m:
    sys.exit("cannot find the 'images:' header in summary.md")
n_images = int(m.group(1))
if n_images != 15:
    fail(f"summary.md says images: {n_images}, expected 15")

means: dict[tuple[str, str], dict[str, float]] = {}
for line in text.splitlines():
    if not line.startswith("|"):
        continue
    cells = [c.strip() for c in line.strip("|").split("|")]
    if len(cells) != 6 or cells[0] not in SEVS:
        continue
    sev, method = cells[0], cells[1]
    try:
        means[(sev, method)] = {
            "psnr": float(cells[2]),
            "glare": float(cells[3]),
            "ssim": float(cells[4]),
            "de": float(cells[5]),
        }
    except ValueError:
        continue

OURS = "ours (mask+comp)"     # display name used in summary.md
OURS_CSV = "ours"             # method key used in results.csv
IDN = "no processing"
IDN_CSV = "identity"
if not means:
    fail("parsed no rows from summary.md")

# the three headline numbers must exist
expect_psnr = {"weak": 22.41, "medium": 19.86, "strong": 16.47}
for sev, want in expect_psnr.items():
    got = means.get((sev, OURS), {}).get("psnr")
    if got is None:
        fail(f"missing ours/{sev} in summary.md")
    elif abs(got - want) > 0.02:
        fail(f"ours/{sev} PSNR = {got}, docs claim {want}")

# ------------------------------------------------------------ 2. win counts
rows = list(csv.DictReader(open(CSV, encoding="utf-8")))
if len(rows) != n_images * len(SEVS) * 7:
    notes.append(f"results.csv has {len(rows)} rows "
                 f"(15 x 3 x 7 = 315 expected; extra rows are the oracle duplicates)")

tbl: dict[tuple[str, str], dict[str, float]] = {}
for r in rows:
    tbl.setdefault((r["file"], r["severity"]), {})[ r["method"] ] = float(r["psnr"])

wins = {s: {"idn": 0, "illum": 0, "all5": 0, "n": 0} for s in SEVS}
for (f, s), meth in tbl.items():
    if OURS_CSV not in meth:
        continue
    wins[s]["n"] += 1
    if IDN_CSV in meth and meth[OURS_CSV] > meth[IDN_CSV]:
        wins[s]["idn"] += 1
    if "illum_div" in meth and meth[OURS_CSV] > meth["illum_div"]:
        wins[s]["illum"] += 1
    if all(b in meth and meth[OURS_CSV] > meth[b] for b in BASES):
        wins[s]["all5"] += 1

expect_all5 = {"weak": 0, "medium": 12, "strong": 7}
for sev, want in expect_all5.items():
    got = wins[sev]["all5"]
    if got != want:
        fail(f"all-5-baselines wins at {sev} = {got}, docs claim {want}")

# ---------------------------------------------------------- 3. scan the docs
STALE = ["18.58", "14.87", "23.79"]          # pre-division numbers
ALLOW_STALE = ["第一版", "pre-division", "first method", "scored 18.58",
               "未加除法", "旧版"]
FULL_PATH = re.compile(r"out[/\\]full")

for rel in DOCS:
    path = os.path.join(ROOT, rel)
    if not os.path.exists(path):
        fail(f"missing doc: {rel}")
        continue
    body = open(path, encoding="utf-8").read()
    lines = body.splitlines()
    for i, line in enumerate(lines, 1):
        for st in STALE:
            if st in line and not any(a in line for a in ALLOW_STALE):
                fail(f"{rel}:{i} uses the stale number {st} without a correction note")
        if FULL_PATH.search(line):
            fail(f"{rel}:{i} still points at out/full/ (should be out/final/)")

# the headline numbers should appear in the docs at all
for rel in DOCS:
    path = os.path.join(ROOT, rel)
    if not os.path.exists(path):
        continue
    body = open(path, encoding="utf-8").read()
    if rel == "AGENTS.md":
        continue                      # AGENTS.md is about process, not results
    for v in ("19.86", "16.47"):
        if v not in body:
            fail(f"{rel} never mentions the current headline value {v}")

# ------------------------------------------------------------------ report
print("=" * 70)
print("DOCUMENTATION AUDIT")
print("=" * 70)
print(f"images in summary      : {n_images}")
print(f"ours PSNR (weak/med/str): "
      f"{means.get((('weak'), OURS), {}).get('psnr', float('nan')):.2f} / "
      f"{means.get(('medium', OURS), {}).get('psnr', float('nan')):.2f} / "
      f"{means.get(('strong', OURS), {}).get('psnr', float('nan')):.2f}")
for s in SEVS:
    w = wins[s]
    print(f"wins @{s:<7}: vs none {w['idn']}/{w['n']}, "
          f"vs illum {w['illum']}/{w['n']}, all five {w['all5']}/{w['n']}")
print()
for nt in notes:
    print(f"note: {nt}")
if problems:
    print(f"\nFAILED ({len(problems)}):")
    for p in problems:
        print("  - " + p)
    sys.exit(1)
print("\nOK: every checked number matches out/final/")
