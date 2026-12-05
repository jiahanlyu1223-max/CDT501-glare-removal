"""analyze_eval_pack.py -- correct analysis of a blind rating pack.

Works with the packs produced by make_eval_pack.py / build_eval_v2img.py:
  <pack>/mapping.json        answer key (letter -> method, per photo)
  <pack>/ratings/*.xlsx      one sheet per rater (header row 1, data from row 3)

Outputs <pack>/analysis/summary.md and ratings_long.csv.

Why this exists: an earlier version of this analysis assumed the letters meant
the same method in every photo and silently dropped the fourth version. That
produced a summary that no longer matched the sheets. This one always goes
through mapping.json and refuses rows it cannot map.
"""
from __future__ import annotations

import glob
import json
import math
import os
import re

import numpy as np
from openpyxl import load_workbook

METHODS = ["original", "division", "ours"]
LABELS = {"original": "no processing", "division": "illum. division", "ours": "ours"}


# ------------------------------------------------------------------ stats
def _rank(v):
    v = np.asarray(v, dtype=float)
    order = v.argsort()
    r = np.empty_like(order, dtype=float)
    r[order] = np.arange(1, len(v) + 1)
    for val in np.unique(v):
        idx = np.where(v == val)[0]
        if len(idx) > 1:
            r[idx] = r[idx].mean()
    return r


def friedman(blocks):
    b = [x for x in blocks if None not in x]
    if len(b) < 2:
        return float("nan"), float("nan"), float("nan")
    a = np.asarray(b, dtype=float)
    n, k = a.shape
    ranks = np.vstack([_rank(row) for row in a])
    R = ranks.sum(axis=0)
    chi2 = 12.0 / (n * k * (k + 1)) * float((R ** 2).sum()) - 3.0 * n * (k + 1)
    W = chi2 / (n * (k - 1)) if k > 1 else float("nan")
    return chi2, p_chi2(chi2, k - 1), W


def p_chi2(x, df):
    if x <= 0 or df <= 0:
        return 1.0
    a, z = df / 2.0, x / 2.0
    if z < a + 1:
        s, ap, d = 1.0 / a, a, 1.0 / a
        for _ in range(300):
            ap += 1
            d *= z / ap
            s += d
            if abs(d) < abs(s) * 1e-12:
                break
        return 1.0 - s * math.exp(-z + a * math.log(z) - math.lgamma(a))
    b, c, dd = z + 1 - a, 1e300, 1.0 / (z + 1 - a)
    h = dd
    for i in range(1, 300):
        an = -i * (i - a)
        b += 2
        dd = an * dd + b
        if abs(dd) < 1e-300:
            dd = 1e-300
        c = b + an / c
        if abs(c) < 1e-300:
            c = 1e-300
        dd = 1.0 / dd
        de = dd * c
        h *= de
        if abs(de - 1) < 1e-12:
            break
    return math.exp(-z + a * math.log(z) - math.lgamma(a)) * h


def wilcoxon(diffs):
    """Two-sided Wilcoxon signed-rank test, normal approximation."""
    d = np.asarray([x for x in diffs if x != 0], dtype=float)
    if len(d) < 6:
        return float("nan"), float("nan"), len(d)
    r = _rank(np.abs(d))
    w_plus = float(r[d > 0].sum())
    n = len(d)
    mu = n * (n + 1) / 4.0
    sd = math.sqrt(n * (n + 1) * (2 * n + 1) / 24.0)
    if sd == 0:
        return w_plus, float("nan"), n
    z = (w_plus - mu) / sd
    p = 2 * (1 - 0.5 * (1 + math.erf(abs(z) / math.sqrt(2))))
    return w_plus, min(1.0, p), n


# ------------------------------------------------------------------ io
def load_pack(pack):
    key = json.load(open(os.path.join(pack, "mapping.json"), encoding="utf-8"))
    letter2method = {r["photo"]: r["versions"] for r in key}
    records, issues = [], []
    files = [f for f in sorted(glob.glob(os.path.join(pack, "ratings", "*.xlsx")))
             if not os.path.basename(f).startswith("~$")]
    for path in files:
        wb = load_workbook(path, data_only=True)
        ws = wb["ratings"]
        rid = ws["B2"].value or os.path.splitext(os.path.basename(path))[0]
        for r in range(1, ws.max_row + 1):
            ph, ver = ws.cell(r, 1).value, ws.cell(r, 2).value
            if not isinstance(ph, str) or not re.fullmatch(r"[Pp]\d{2}", ph.strip()) or not ver:
                continue
            ph = ph.strip().upper()
            ver = str(ver).strip().lower()
            q1, q2 = ws.cell(r, 3).value, ws.cell(r, 4).value
            if ph not in letter2method or ver not in letter2method[ph]:
                issues.append(f"{rid}: {ph}-{ver} not in mapping")
                continue
            if q1 is None or q2 is None:
                issues.append(f"{rid}: {ph}-{ver} blank")
                continue
            if not (1 <= float(q1) <= 5 and 1 <= float(q2) <= 5):
                issues.append(f"{rid}: {ph}-{ver} out of range ({q1},{q2})")
                continue
            records.append(dict(rater=str(rid), photo=ph, letter=ver,
                                method=letter2method[ph][ver],
                                q1=float(q1), q2=float(q2)))
    return records, issues, key


def main(pack=None):
    pack = pack or os.path.dirname(os.path.abspath(__file__))
    pack = os.path.abspath(pack)
    records, issues, key = load_pack(pack)
    if not records:
        raise SystemExit(f"no usable ratings under {os.path.join(pack, 'ratings')}")

    out = os.path.join(pack, "analysis")
    os.makedirs(out, exist_ok=True)
    import csv
    with open(os.path.join(out, "ratings_long.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["rater", "photo", "letter", "method", "q1", "q2"])
        w.writeheader()
        w.writerows(records)

    raters = sorted({r["rater"] for r in records})
    photos = sorted({r["photo"] for r in records})
    n_ver = len(key[0]["versions"])
    lines = ["# Blind subjective evaluation", "",
             f"raters: {len(raters)} ({', '.join(raters)})",
             f"photos: {len(photos)}   versions per photo: {n_ver}",
             f"complete ratings: {len(records)} / {len(raters) * len(photos) * n_ver}", ""]

    lines += ["## Mean +/- SD", "", "| method | Q1 glare suppressed | Q2 colour & detail | n |",
              "|---|---|---|---|"]
    for m in METHODS:
        v1 = [r["q1"] for r in records if r["method"] == m]
        v2 = [r["q2"] for r in records if r["method"] == m]
        if v1:
            lines.append(f"| {LABELS[m]} | {np.mean(v1):.2f} +/- {np.std(v1, ddof=1):.2f} "
                         f"| {np.mean(v2):.2f} +/- {np.std(v2, ddof=1):.2f} | {len(v1)} |")
    lines.append("")

    for q, qn in (("q1", "Q1 glare"), ("q2", "Q2 colour")):
        blocks = []
        for rid in raters:
            for ph in photos:
                row = []
                for m in METHODS:
                    v = [r[q] for r in records if r["rater"] == rid and r["photo"] == ph and r["method"] == m]
                    if not v:
                        break
                    row.append(v[0])
                if len(row) == len(METHODS):
                    blocks.append(row)
        chi2, p, W = friedman(blocks)
        if not math.isnan(chi2):
            lines.append(f"**Friedman {qn}**: chi2({len(METHODS) - 1}) = {chi2:.2f}, "
                         f"p = {p:.4g}, Kendall's W = {W:.3f} (n = {len(blocks)} blocks)")
    lines.append("")

    lines += ["## Wilcoxon signed-rank (paired by rater x photo)", "",
              "| comparison | dimension | mean diff | W | p | n pairs |", "|---|---|---|---|---|---|"]
    for a, b in [("ours", "original"), ("ours", "division"), ("division", "original")]:
        for q, qn in (("q1", "Q1 glare"), ("q2", "Q2 colour")):
            diffs = []
            for rid in raters:
                for ph in photos:
                    va = [r[q] for r in records if r["rater"] == rid and r["photo"] == ph and r["method"] == a]
                    vb = [r[q] for r in records if r["rater"] == rid and r["photo"] == ph and r["method"] == b]
                    if va and vb:
                        diffs.append(va[0] - vb[0])
            Wv, p, n = wilcoxon(diffs)
            if n:
                lines.append(f"| {LABELS[a]} vs {LABELS[b]} | {qn} | {np.mean(diffs):+.2f} "
                             f"| {Wv:.1f} | {p:.4f} | {n} |")
    lines.append("")

    if issues:
        lines += ["## Data issues", ""] + [f"- {i}" for i in issues[:40]] + [""]

    with open(os.path.join(out, "summary.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print("\n".join(lines))
    print(f"\n-> {os.path.join(out, 'summary.md')}")


if __name__ == "__main__":
    import sys
    main(sys.argv[1] if len(sys.argv) > 1 else None)
