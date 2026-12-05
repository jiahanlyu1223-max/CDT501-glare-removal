"""run_all.py -- one entry point for PyCharm (and for the marker).

Right-click -> Run 'run_all' in PyCharm. It

  1. runs the six-gate self-check (check/check_env.py),
  2. runs the full 15-painting benchmark (15 x 3 severities, seed 0, 600 px),
  3. prints where the results went.

Expected wall time: about 3 minutes on one CPU core.
Expected numbers (out/run_all/summary.md):
    ours  PSNR  weak 22.41 | medium 19.86 | strong 16.47 dB
"""
from __future__ import annotations

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))


def run(cmd: list[str]) -> int:
    print(f"\n$ {' '.join(cmd)}", flush=True)
    return subprocess.call(cmd, cwd=ROOT)


def main() -> int:
    py = sys.executable
    print(f"interpreter: {py}")
    print(f"project    : {ROOT}")

    rc = run([py, os.path.join("check", "check_env.py")])
    if rc != 0:
        print("\nself-check FAILED - fix the environment before running the benchmark.")
        return rc

    rc = run([py, os.path.join("src", "run_experiment.py"),
              "--severities", "weak,medium,strong", "--seeds", "0",
              "--long-edge", "600", "--out", os.path.join("out", "run_all")])
    if rc != 0:
        return rc

    print("\nresults: out/run_all/summary.md")
    print("expected: ours = 22.41 / 19.86 / 16.47 dB (weak / medium / strong)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
