# Running this project in PyCharm

## 1. Open the project

`File > Open` -> `D:\CDT501`. PyCharm will index it; no build step is needed.

## 2. Set the interpreter

`Settings > Project: CDT501 > Python Interpreter` -> `Add Interpreter > System Interpreter`:

```
C:\Users\14550\AppData\Local\Programs\Python\Python312\python.exe
```

That interpreter already has everything the project needs (verified 2025-11-22):

```
numpy 2.5.3 | Pillow 12.3.0 | openpyxl 3.1.5
```

So no install step is required. If you re-create the environment somewhere else,
`python -m pip install -r requirements.txt` reproduces it; only the evaluation
Workbook scripts need openpyxl, the benchmark and self-check need just numpy + Pillow.

## 3. Run

Right-click `run_all.py` -> **Run 'run_all'**.

That executes the six-gate self-check and then the full benchmark (~3 min on one CPU core).
Expected tail of the output:

```
| medium | ours (mask+comp) | 19.86 | 19.30 | 0.7610 | 10.67 |
| strong | ours (mask+comp) | 16.47 | 16.20 | 0.6309 | 15.36 |
```

Results land in `out/run_all/summary.md`.

## 4. Individual entry points

| What | Run configuration / command |
|---|---|
| Self-check (6 gates, must all pass) | `python check/check_env.py` |
| Full benchmark | `python src/run_experiment.py --severities weak,medium,strong --seeds 0 --long-edge 600 --out out/run_all` |
| Quick smoke (3 images) | `python src/run_experiment.py --limit 3 --long-edge 600 --out out/smoke` |
| Subjective pack (new renders) | `python analyze_eval_pack.py eval_pack_v2img` |
| Four-version panel (6 sheets) | `python analyze_ratings.py --pack <pack with key.csv>` |
| Document-number audit | `python audit_docs.py` |
| Painting-wise validation | `python validate_clean_split.py` |

## 5. What is *not* in the archive

`data/real/` (37 photographs, ~169 MB) is excluded. Only scripts that need them
(`make_eval_pack.py`, `build_eval_v2img.py`) fail without it; the benchmark uses
`data/clean/` and works out of the box.

## 6. Known-good environment used for the numbers in the report

```
Python 3.12.14
numpy 2.3.5
Pillow 12.3.0
openpyxl 3.1.5
```

315 method runs (15 paintings x 3 severities x 7 methods) in 164 s, single core.
