"""run_experiment.py -- synthetic glare-removal benchmark for the CDT501 study.

Usage
-----
  # quick single-image smoke test (writes a contact sheet you can look at)
  python run_experiment.py --limit 1 --severities medium --seeds 0 --figs

  # full sweep
  python run_experiment.py --limit 12 --severities weak,medium,strong --seeds 0,1

Outputs (under --out, default out/):
  results.csv     one row per (image, severity, seed, method)
  summary.md      mean metrics grouped by severity x method
  figures/*.png   contact sheets: clean | degraded | identity | best baseline | ours | oracle
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from glarelib import (  # noqa: E402
    METHODS, SEVERITIES, delta_e76, detect_glare_mask, load_rgb, m_oracle,
    psnr, save_rgb, ssim, synth_reflection,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN_DIR = os.path.join(ROOT, "data", "clean")

METHOD_ORDER = ["identity", "illum_div", "retinex_ssr", "retinex_msr", "clahe_like", "ours", "oracle"]
PRETTY = {
    "identity": "no processing",
    "illum_div": "illum. division",
    "retinex_ssr": "Retinex SSR",
    "retinex_msr": "Retinex MSR",
    "clahe_like": "CLAHE-like",
    "ours": "ours (mask+comp)",
    "oracle": "oracle upper bound",
}


def masked_psnr(a: np.ndarray, b: np.ndarray, mask: np.ndarray) -> float:
    """PSNR restricted to the truly reflected pixels.

    Whole-image PSNR punishes every de-glare method, because outside the glare
    nothing should change and inside it the lost texture cannot be invented.
    This metric isolates the region the method is actually supposed to fix.
    """
    if mask is None or int(mask.sum()) < 100:
        return float("nan")
    d = (a.astype(np.float64) - b.astype(np.float64))[mask]
    mse = float(np.mean(d ** 2))
    if mse <= 1e-12:
        return 99.0
    return float(10.0 * np.log10(1.0 / mse))


def _label(im: Image.Image, text: str) -> Image.Image:
    bar = 22
    out = Image.new("RGB", (im.width, im.height + bar), (12, 12, 14))
    out.paste(im, (0, bar))
    ImageDraw.Draw(out).text((5, 5), text, fill=(235, 235, 235))
    return out


def make_contact_sheet(panels: list[tuple[np.ndarray, str]], path: str, tile_w: int = 420) -> None:
    tiles = []
    for arr, text in panels:
        im = Image.fromarray(np.clip(arr * 255.0 + 0.5, 0, 255).astype(np.uint8))
        s = tile_w / im.width
        im = im.resize((tile_w, max(1, int(im.height * s))), Image.LANCZOS)
        tiles.append(_label(im, text))
    h = max(t.height for t in tiles)
    sheet = Image.new("RGB", (sum(t.width for t in tiles), h), (12, 12, 14))
    x = 0
    for t in tiles:
        sheet.paste(t, (x, 0))
        x += t.width
    sheet.save(path)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="max number of clean images (0 = all)")
    ap.add_argument("--severities", default="weak,medium,strong")
    ap.add_argument("--seeds", default="0")
    ap.add_argument("--long-edge", type=int, default=1000)
    ap.add_argument("--out", default=os.path.join(ROOT, "out"))
    ap.add_argument("--figs", action="store_true", help="write contact sheets")
    ap.add_argument("--save-degraded", action="store_true")
    args = ap.parse_args()

    severities = [s for s in args.severities.split(",") if s]
    for s in severities:
        if s not in SEVERITIES:
            raise SystemExit(f"bad severity {s!r}; choose from {SEVERITIES}")
    seeds = [int(s) for s in args.seeds.split(",") if s]

    files = sorted(f for f in os.listdir(CLEAN_DIR) if f.lower().endswith((".jpg", ".png")))
    if not files:
        raise SystemExit(f"no clean images in {CLEAN_DIR} -- run fetch_met.py first")
    if args.limit:
        files = files[:args.limit]

    os.makedirs(args.out, exist_ok=True)
    fig_dir = os.path.join(args.out, "figures")
    if args.figs:
        os.makedirs(fig_dir, exist_ok=True)
    if args.save_degraded:
        os.makedirs(os.path.join(ROOT, "data", "degraded"), exist_ok=True)

    rows: list[dict] = []
    c3_flags: list[str] = []
    t_start = time.time()

    for fi, fname in enumerate(files, 1):
        clean = load_rgb(os.path.join(CLEAN_DIR, fname), long_edge=args.long_edge)
        h, w = clean.shape[:2]
        print(f"[{fi}/{len(files)}] {fname}  {w}x{h}")

        for sev in severities:
            for seed in seeds:
                t0 = time.time()
                degraded, alpha, reflected = synth_reflection(
                    clean, severity=sev, seed=seed, return_layers=True)
                mask = detect_glare_mask(degraded)
                mask_pct = 100.0 * float(mask.mean())
                true_mask = alpha > 0.15
                true_pct = 100.0 * float(true_mask.mean())

                if args.save_degraded:
                    save_rgb(degraded, os.path.join(
                        ROOT, "data", "degraded", f"{os.path.splitext(fname)[0]}_{sev}_s{seed}.png"))

                outputs = {}
                for name in METHOD_ORDER:
                    if name == "oracle":
                        if sev not in ("medium", "strong") and seed != seeds[0]:
                            continue  # keep the runtime sane: oracle once per severity
                        res = m_oracle(degraded, alpha, reflected)
                    else:
                        res = METHODS[name](degraded)
                    outputs[name] = res
                    rows.append({
                        "file": fname,
                        "severity": sev,
                        "seed": seed,
                        "method": name,
                        "psnr": round(psnr(res, clean), 4),
                        "psnr_glare": round(masked_psnr(res, clean, true_mask), 4),
                        "ssim": round(ssim(res, clean), 5),
                        "de76": round(delta_e76(res, clean), 4),
                        "mask_pct": round(mask_pct, 2),
                        "true_glare_pct": round(true_pct, 2),
                    })

                # C3 (evaluation guard): flag conditions where the method is worse than doing nothing
                if psnr(outputs["ours"], clean) < psnr(outputs["identity"], clean):
                    c3_flags.append(f"{fname}/{sev}/s{seed}")

                best = max(("identity", "illum_div", "retinex_ssr", "retinex_msr", "clahe_like"),
                           key=lambda n: psnr(outputs[n], clean))
                print(f"    {sev:6s} s{seed}  mask {mask_pct:5.1f}% (true {true_pct:5.1f}%)  "
                      f"identity {psnr(outputs['identity'], clean):5.2f}  "
                      f"best-base {best} {psnr(outputs[best], clean):5.2f}  "
                      f"ours {psnr(outputs['ours'], clean):5.2f}  "
                      f"oracle {psnr(outputs['oracle'], clean):5.2f} dB  "
                      f"({time.time() - t0:.1f}s)")

                if args.figs and seed == seeds[0]:
                    panels = [(clean, "clean (ground truth)"),
                              (degraded, f"degraded: {sev} + glare s{seed}"),
                              (outputs["identity"], f"no processing  {psnr(outputs['identity'], clean):.2f} dB")]
                    for nm in ("retinex_ssr", "retinex_msr", "clahe_like"):
                        panels.append((outputs[nm], f"{PRETTY[nm]}  {psnr(outputs[nm], clean):.2f} dB"))
                    panels.append((outputs["ours"], f"{PRETTY['ours']}  {psnr(outputs['ours'], clean):.2f} dB"))
                    panels.append((outputs["oracle"], f"{PRETTY['oracle']}  {psnr(outputs['oracle'], clean):.2f} dB"))
                    make_contact_sheet(
                        panels,
                        os.path.join(fig_dir, f"{os.path.splitext(fname)[0]}_{sev}_s{seed}.png"))

    # ------------------------------------------------------------- results
    csv_path = os.path.join(args.out, "results.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        wr.writeheader()
        wr.writerows(rows)

    lines = ["# Synthetic glare-removal benchmark", "",
             f"images: {len(files)}  severities: {', '.join(severities)}  seeds: {seeds}",
             f"resolution: long edge {args.long_edge}px  |  rows: {len(rows)}", ""]
    header = "| severity | method | PSNR ↑ | PSNR@glare ↑ | SSIM ↑ | ΔE76 ↓ |"
    sep = "|---|---|---|---|---|---|"
    for sev in severities:
        rows_s = [r for r in rows if r["severity"] == sev]
        if not rows_s:
            continue
        lines += [f"### {sev}", "", header, sep]
        for name in METHOD_ORDER:
            sub = [r for r in rows_s if r["method"] == name]
            if not sub:
                continue
            lines.append("| {} | {} | {:.2f} | {:.2f} | {:.4f} | {:.2f} |".format(
                sev, PRETTY[name],
                float(np.mean([r["psnr"] for r in sub])),
                float(np.nanmean([r["psnr_glare"] for r in sub])),
                float(np.mean([r["ssim"] for r in sub])),
                float(np.mean([r["de76"] for r in sub]))))
        lines.append("")
    summary_path = os.path.join(args.out, "summary.md")
    with open(summary_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))

    print("\n" + "\n".join(lines))
    print(f"results -> {csv_path}")
    print(f"summary -> {summary_path}")
    print(f"total time {time.time() - t_start:.1f}s")
    if c3_flags:
        print(f"[C3] {len(c3_flags)}/{len(rows) // len(METHOD_ORDER)} conditions where ours < identity: "
              + ", ".join(c3_flags[:8]) + (" ..." if len(c3_flags) > 8 else ""))
    else:
        print("[C3] no condition where ours < identity")


if __name__ == "__main__":
    main()
