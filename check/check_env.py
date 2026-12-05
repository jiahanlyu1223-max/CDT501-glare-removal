#!/usr/bin/env python3
"""check_env.py -- one-command self-check for the CDT501 glare project.

    python check/check_env.py

What it verifies (and why each matters):
  1. ENVIRONMENT   python + numpy + Pillow importable, versions reported
  2. DATA          data/clean/*.jpg exists and is readable
  3. CORE          glarelib imports and the synthetic model is deterministic
  4. METRICS       PSNR/SSIM behave on known cases (identical -> PSNR=99)
  5. PIPELINE      one image end-to-end: synth -> identity -> ours -> numbers
  6. REGRESSION    "ours" must beat identity on medium glare for this image
                   (guards against silently breaking the method)

Exit code 0 = all pass, 1 = at least one failure.
Nothing is written outside out/check/.
"""
from __future__ import annotations

import os
import sys
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
DATA = os.path.join(ROOT, "data", "clean")
OUTDIR = os.path.join(ROOT, "out", "check")
sys.path.insert(0, SRC)

results: list[tuple[str, bool, str]] = []


def check(name: str):
    def deco(fn):
        try:
            msg = fn()
            results.append((name, True, msg or ""))
        except Exception as exc:  # noqa: BLE001
            results.append((name, False, f"{type(exc).__name__}: {exc}"))
            traceback.print_exc()
        return fn
    return deco


# ------------------------------------------------------------------ 1
@check("1. ENVIRONMENT")
def env_check() -> str:
    import numpy as np
    import PIL
    assert sys.version_info >= (3, 8), "need python >= 3.8"
    return f"python {sys.version.split()[0]}, numpy {np.__version__}, Pillow {PIL.__version__}"


# ------------------------------------------------------------------ 2
@check("2. DATA")
def data_check() -> str:
    if not os.path.isdir(DATA):
        raise FileNotFoundError(f"missing {DATA} -- run src/fetch_met.py first")
    files = sorted(f for f in os.listdir(DATA) if f.lower().endswith(".jpg"))
    if not files:
        raise FileNotFoundError(f"no .jpg in {DATA} -- run src/fetch_met.py first")
    from PIL import Image
    with Image.open(os.path.join(DATA, files[0])) as im:
        size = im.size
    return f"{len(files)} images, first {files[0]} {size[0]}x{size[1]}"


# ------------------------------------------------------------------ 3
@check("3. CORE / determinism")
def core_check() -> str:
    import numpy as np
    from glarelib import load_rgb, synth_reflection
    f = sorted(x for x in os.listdir(DATA) if x.endswith(".jpg"))[0]
    img = load_rgb(os.path.join(DATA, f), long_edge=256)
    a = synth_reflection(img, severity="medium", seed=0)
    b = synth_reflection(img, severity="medium", seed=0)
    assert np.allclose(a, b), "synth_reflection is not deterministic for a fixed seed"
    c = synth_reflection(img, severity="medium", seed=1)
    assert not np.allclose(a, c), "different seeds produced identical output"
    return "same seed -> identical, different seed -> different (as required)"


# ------------------------------------------------------------------ 4
@check("4. METRICS")
def metrics_check() -> str:
    import numpy as np
    from glarelib import psnr, ssim, delta_e76
    x = np.random.default_rng(0).random((64, 64, 3)).astype(np.float32)
    p_same = psnr(x, x)
    assert p_same >= 90, f"PSNR(x,x) should be ~99, got {p_same}"
    y = np.clip(x + 0.05, 0, 1)
    assert 10 < psnr(x, y) < 40, f"PSNR on a small perturbation looks wrong: {psnr(x, y)}"
    s_same = ssim(x, x)
    assert s_same > 0.99, f"SSIM(x,x) should be ~1, got {s_same}"
    assert delta_e76(x, x) < 1e-3, "delta_e76(x,x) should be ~0"
    return f"PSNR(x,x)={p_same:.1f}, SSIM(x,x)={s_same:.4f}, dE76(x,x)={delta_e76(x, x):.5f}"


# ------------------------------------------------------------------ 5
@check("5. PIPELINE end-to-end")
def pipeline_check() -> str:
    import numpy as np
    from glarelib import (load_rgb, synth_reflection, m_identity, m_ours,
                          detect_glare_mask, psnr, ssim)
    f = sorted(x for x in os.listdir(DATA) if x.endswith(".jpg"))[0]
    clean = load_rgb(os.path.join(DATA, f), long_edge=320)
    deg, alpha, reflected = synth_reflection(clean, severity="medium", seed=0,
                                             return_layers=True)
    mask = detect_glare_mask(deg, pct_bright=74.0)   # same setting m_ours uses internally
    cov = 100.0 * float(mask.mean())
    assert cov > 0.5, f"glare mask is empty ({cov:.2f}%)"
    idn = m_identity(deg)
    ours = m_ours(deg)
    # C4: no pixel outside the mask may change
    outside = float(np.abs(ours - deg)[mask < 0.5].max())
    assert outside == 0.0, f"pixels outside the mask changed by {outside}"
    for arr, nm in ((idn, "identity"), (ours, "ours")):
        assert arr.shape == clean.shape, f"{nm} changed the image shape"
        assert arr.dtype == np.float32, f"{nm} changed dtype"
        assert 0.0 <= float(arr.min()) and float(arr.max()) <= 1.0, f"{nm} out of range"
    os.makedirs(OUTDIR, exist_ok=True)
    return (f"mask {cov:.1f}% | C4 outside-mask delta {outside:.1f} | identity {psnr(idn, clean):.2f} dB "
            f"| ours {psnr(ours, clean):.2f} dB | SSIM ours {ssim(ours, clean):.4f}")


# ------------------------------------------------------------------ 6
@check("6. REGRESSION (ours > identity on medium glare)")
def regression_check() -> str:
    import os as _os
    from glarelib import (load_rgb, synth_reflection, m_identity, m_ours, psnr)
    wins = 0
    total = 0
    lines = []
    for f in sorted(x for x in _os.listdir(DATA) if x.endswith(".jpg"))[:3]:
        clean = load_rgb(_os.path.join(DATA, f), long_edge=320)
        deg = synth_reflection(clean, severity="medium", seed=0)
        p_i = psnr(m_identity(deg), clean)
        p_o = psnr(m_ours(deg), clean)
        total += 1
        if p_o > p_i:
            wins += 1
        lines.append(f"{f[:18]}: id {p_i:.2f} vs ours {p_o:.2f}")
    assert wins >= 2, f"ours lost on medium glare ({wins}/{total}) -- method regressed"
    return f"ours wins {wins}/{total} | " + "; ".join(lines)


def main() -> int:
    print("=" * 74)
    print("CDT501 glare-removal project :: self-check")
    print("=" * 74)
    for name, ok, msg in results:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}")
        if msg:
            print(f"       {msg}")
    failed = [r for r in results if not r[1]]
    print("-" * 74)
    if failed:
        print(f"RESULT: {len(failed)} of {len(results)} checks FAILED")
        return 1
    print(f"RESULT: all {len(results)} checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
