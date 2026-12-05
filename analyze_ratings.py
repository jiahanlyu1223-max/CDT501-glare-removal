"""analyze_ratings.py -- turn the completed blind-rating sheets into report numbers.

Expects one .xlsx per rater in eval_pack/ratings/, e.g. rater1.xlsx .. rater5.xlsx.
Each sheet must keep the layout of eval_pack/ratings.xlsx (photos in rows, three
versions per photo, two rating columns).

Outputs (to eval_pack/analysis/):
  summary.md   mean +/- SD per method and dimension, plus Wilcoxon tests
  ratings_long.csv  tidy data (rater, photo, letter, method, q1, q2)

Statistics are implemented with numpy only (no scipy): Wilcoxon signed-rank with a
normal approximation and tie correction, which is adequate for n >= 6 pairs.
"""
from __future__ import annotations

import glob
import json
import math
import os
import sys

import numpy as np
from openpyxl import load_workbook

ROOT = r"D:\Deepseek work place\CDT501_glare"
PACK = os.path.join(ROOT, "eval_pack")
INBOX = os.path.join(PACK, "ratings")
OUTDIR = os.path.join(PACK, "analysis")
MAPPING = os.path.join(PACK, "mapping.json")

METHODS = ["original", "division", "ours"]
PRETTY = {"original": "no processing", "division": "illum. division", "ours": "ours"}


# --------------------------------------------------------------- statistics
def rankdata(a: np.ndarray) -> np.ndarray:
    """Average ranks, ties handled."""
    a = np.asarray(a, dtype=float)
    order = a.argsort()
    ranks = np.empty(len(a), dtype=float)
    ranks[order] = np.arange(1, len(a) + 1, dtype=float)
    # average ties
    sorted_a = a[order]
    i = 0
    while i < len(sorted_a):
        j = i
        while j + 1 < len(sorted_a) and sorted_a[j + 1] == sorted_a[i]:
            j += 1
        if j > i:
            ranks[order[i:j + 1]] = np.mean(ranks[order[i:j + 1]])
        i = j + 1
    return ranks


def wilcoxon(x: np.ndarray, y: np.ndarray) -> tuple[float, float, int]:
    """Two-sided Wilcoxon signed-rank test, normal approximation.

    Returns (W, p, n_used). Zero differences are dropped.
    """
    d = np.asarray(x, float) - np.asarray(y, float)
    d = d[d != 0]
    n = len(d)
    if n < 6:
        return float("nan"), float("nan"), n
    r = rankdata(np.abs(d))
    w_plus = float(r[d > 0].sum())
    mu = n * (n + 1) / 4.0
    sigma = math.sqrt(n * (n + 1) * (2 * n + 1) / 24.0)
    if sigma == 0:
        return w_plus, float("nan"), n
    z = (w_plus - mu) / sigma
    p = 2.0 * (1.0 - 0.5 * (1.0 + math.erf(abs(z) / math.sqrt(2.0))))
    return w_plus, min(p, 1.0), n


# ------------------------------------------------------------------- loading
def load_sheets() -> list[dict]:
    files = sorted(glob.glob(os.path.join(INBOX, "*.xlsx")))
    if not files:
        sys.exit(f"no rating sheets in {INBOX}\n"
                 f"put one .xlsx per rater there (rater1.xlsx, rater2.xlsx, ...)")

    recs = []
    for path in files:
        rater = os.path.splitext(os.path.basename(path))[0]
        wb = load_workbook(path, data_only=True)
        ws = wb["ratings"] if "ratings" in wb.sheetnames else wb.active
        rows = list(ws.iter_rows(min_row=2, values_only=True))
        n_ok = 0
        for r in rows:
            if not r or not r[0]:
                continue
            photo = str(r[0]).strip()
            letter = str(r[1]).strip().lower()
            try:
                q1 = float(r[2]) if r[2] not in (None, "") else None
                q2 = float(r[3]) if r[3] not in (None, "") else None
            except (TypeError, ValueError):
                continue
            recs.append({"rater": rater, "photo": photo, "letter": letter,
                         "q1": q1, "q2": q2})
            if q1 is not None and q2 is not None:
                n_ok += 1
        print(f"  {rater}: {n_ok} complete rows")
    return recs


def main() -> None:
    mapping = json.load(open(MAPPING, encoding="utf-8"))
    key = {m["photo"]: m["versions"] for m in mapping}

    recs = load_sheets()
    if not recs:
        sys.exit("no usable rows found")

    # attach the method name from the hidden answer key
    long_rows = []
    for r in recs:
        if r["photo"] not in key:
            print(f"  !! unknown photo {r['photo']} from {r['rater']}, skipped")
            continue
        method = key[r["photo"]].get(r["letter"])
        if method is None:
            print(f"  !! unknown letter {r['letter']} for {r['photo']}")
            continue
        r["method"] = method
        long_rows.append(r)

    os.makedirs(OUTDIR, exist_ok=True)
    with open(os.path.join(OUTDIR, "ratings_long.csv"), "w", encoding="utf-8") as fh:
        fh.write("rater,photo,letter,method,q1,q2\n")
        for r in long_rows:
            fh.write(f"{r['rater']},{r['photo']},{r['letter']},{r['method']},"
                     f"{'' if r['q1'] is None else r['q1']},"
                     f"{'' if r['q2'] is None else r['q2']}\n")

    # completeness
    raters = sorted({r["rater"] for r in long_rows})
    expected = len(mapping) * 3
    complete = sum(1 for r in long_rows if r["q1"] is not None and r["q2"] is not None)
    total_expected = expected * len(raters)

    lines = ["# Blind subjective evaluation", ""]
    lines.append(f"raters: {len(raters)} ({', '.join(raters)})")
    lines.append(f"photos: {len(mapping)}   versions per photo: 3")
    lines.append(f"complete ratings: {complete} / {total_expected} "
                 f"({100.0 * complete / max(total_expected, 1):.1f}%)")
    lines.append("")

    # per-method means
    lines += ["## Mean +/- SD", "",
              "| method | Q1 glare suppressed | Q2 colour & detail | n |",
              "|---|---|---|---|"]
    per_method = {}
    for m in METHODS:
        subs = [r for r in long_rows if r["method"] == m
                and r["q1"] is not None and r["q2"] is not None]
        q1 = np.array([r["q1"] for r in subs], dtype=float)
        q2 = np.array([r["q2"] for r in subs], dtype=float)
        per_method[m] = {"q1": q1, "q2": q2}
        if len(q1):
            lines.append(f"| {PRETTY[m]} | {q1.mean():.2f} +/- {q1.std(ddof=1):.2f} | "
                         f"{q2.mean():.2f} +/- {q2.std(ddof=1):.2f} | {len(q1)} |")
        else:
            lines.append(f"| {PRETTY[m]} | n/a | n/a | 0 |")
    lines.append("")

    # paired tests: pair by (rater, photo)
    def paired(a_method: str, b_method: str, dim: str):
        A, B = [], []
        for r in raters:
            for ph in key:
                va = next((x for x in long_rows if x["rater"] == r and x["photo"] == ph
                           and x["method"] == a_method), None)
                vb = next((x for x in long_rows if x["rater"] == r and x["photo"] == ph
                           and x["method"] == b_method), None)
                if va and vb and va[dim] is not None and vb[dim] is not None:
                    A.append(va[dim])
                    B.append(vb[dim])
        return np.array(A), np.array(B)

    lines += ["## Wilcoxon signed-rank tests (paired by rater x photo)", "",
              "| comparison | dimension | mean diff | W | p | n pairs |",
              "|---|---|---|---|---|---|"]
    for a, b in (("ours", "original"), ("ours", "division"),
                 ("division", "original")):
        for dim, name in (("q1", "Q1 glare"), ("q2", "Q2 colour")):
            A, B = paired(a, b, dim)
            if len(A) < 6:
                lines.append(f"| {PRETTY[a]} vs {PRETTY[b]} | {name} | n/a | n/a | n/a | {len(A)} |")
                continue
            w, p, n = wilcoxon(A, B)
            diff = float(np.mean(A) - np.mean(B))
            lines.append(f"| {PRETTY[a]} vs {PRETTY[b]} | {name} | {diff:+.2f} | "
                         f"{w:.1f} | {p:.4f} | {n} |")
    lines.append("")

    with open(os.path.join(OUTDIR, "summary.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print("\n".join(lines))
    print(f"\nwritten {os.path.join(OUTDIR, 'summary.md')}")


if __name__ == "__main__":
    main()
