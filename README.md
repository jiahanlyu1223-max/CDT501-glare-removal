# CDT501 Group Project — Glare-Aware Restoration of Behind-Glass Artwork Photos
# CDT501 小组项目 — 隔展柜玻璃拍摄的文物照片去反光复原

**Status / 状态**: report submitted (5 December 2026); prototype and benchmark reproducible
／ 报告已提交（2026-12-05）；原型与基准可复现

This public repository is the code link cited in Appendix A of the group report.
／ 本公开仓库即小组报告 Appendix A 中给出的代码链接。

---

## What this repository is / 这是什么

**EN.** A working prototype that removes the reflection layer from photographs of
museum artefacts taken through display-case glass. Reflections are modelled as an
additive light field over the scene; the method detects a glare mask and removes
only the *excess* luminance, keeping the paint texture underneath.

**中文.** 一个能跑的原型：去掉隔着展柜玻璃拍摄文物照片时叠上去的反光层。把反光
建模成叠加在场景上的光场；方法先检测反光掩码，再**只减去超出量**，保留底下画作
原有的纹理。

---

## Quick start / 快速开始

```bash
# 0) dependencies: only numpy + Pillow are required (no GPU, no training)
python -m pip install numpy pillow

# 1) self-check — must print "all 6 checks passed"
python check/check_env.py

# 2) fetch the public-domain painting corpus (Met Open Access API, CC0)
python src/fetch_met.py

# 3) run the benchmark.  --limit 3 = quick smoke test (3 images).
#    NUMBERS QUOTED IN THE REPORT MUST COME FROM --limit 0 (all 15 images, ~3 min).
#    --limit 3 是快速冒烟；报告里引用的数字必须来自 --limit 0（全部 15 幅，约 3 分钟）
python src/run_experiment.py --limit 0 --severities weak,medium,strong --seeds 0 --long-edge 600
python compute_winrates.py out/final/results.csv

# 4) duplicate-detection study (used by the individual paper / 个人论文用)
python analyze_training_set.py
python dedup_eval_gt.py
python leakage_experiment.py
```

`python check/check_env.py` 是**唯一必须跑的一条命令**：环境、数据、指标、
端到端流程、回归全部自检，不通过就直接编译/提交免谈。

---

## Repository layout / 目录结构

| Path / 路径 | What / 内容 |
|---|---|
| `AGENTS.md` | how the coding agent was used, and the four real agent errors / 编码代理使用说明与四个真实错误 |
| `src/glarelib.py` | **the method**: synthetic reflection model, glare mask, excess suppression, metrics / 核心算法与指标 |
| `src/fetch_met.py` | builds the clean-painting corpus from the Met open API / 抓公有领域画作 |
| `src/run_experiment.py` | runs all methods × severities, writes CSV/Markdown/figures / 跑全套实验 |
| `check/check_env.py` | one-command self-check (6 gates) / 一键自检 |
| `data/clean/` | 15 public-domain paintings (CC0) / 15 幅公有领域画作 |
| `data/real/` | 37 group-taken museum photos (see licensing note) / 37 张组员实拍 |
| `out/` | results, contact sheets, the pipeline figure / 结果、对比图、流程图 |
| `docs/` | handover notes for the team / 给队友的交接文档 |

---

## The method in one table / 方法一览

| Stage / 阶段 | What happens / 做什么 | Key parameter / 关键参数 |
|---|---|---|
| 1. Input | one phone photo behind glass / 一张隔玻璃拍摄的手机照片 | — |
| 2. Glare mask | low-frequency luminance high **and** saturation low / 低频亮度高**且**饱和度低 | P74 / P45 |
| 3. Scene estimate | multi-scale diffusion fill of the masked area / 掩码区多尺度扩散填充 | radii 16,8,4,2,1 |
| 4. Excess suppression | `out = img − max(luma − luma_est, 0)·mask` / 只减超出量 | — |
| **5. Illumination division** | **`out × (ref / luma_est)^p`, inside the mask — restores the 1/(1−a) contrast gain the glass destroyed** / **掩码内按归一化光照做除法，恢复被削弱 1/(1−a) 的对比度** | **p = 0.60** |
| 6. Contrast restore | unsharp term, **inside the mask only** / 锐化项，**仅限掩码内** | 0.30 |
| 7. Output | restored image + mask (audit trail) / 复原图 + 掩码 | — |

**Why stage 5 exists / 第 5 步为什么必须存在**：removing a reflection is not just
"take away brightness". The glass multiplies the scene by `(1−a)`, so the contrast
must be divided back. The **pre-division** version scored 18.58 / 14.87 dB
(medium / strong); with the division it is 19.86 / 16.47 dB. A diagnosis on oracle
masks showed the mask is worth only +0.09 dB while the missing division was worth
~7 dB (`out/diagnose.txt`).
／ 去反光不只是"把亮度减掉"：玻璃把场景乘了 `(1−a)`，所以对比度必须除回来。
**未加除法的第一版**基准是 18.58 / 14.87 dB（medium / strong），加上之后是
19.86 / 16.47 dB。上帝掩码实验表明掩码只值 +0.09 dB，而缺掉的除法值约 7 dB
（`out/diagnose.txt`）。

Hard constraint / 硬约束: **no pixel outside the mask may change.**
／ 掩码之外的像素一个都不许变。

---

## Headline numbers / 主要数字

Synthetic benchmark: **15 paintings × 3 glare levels × seed 0, long edge 600 px**
(191 s, fully deterministic). Source: `out/final/summary.md`, `out/final/results.csv`.
／ 合成基准：**15 幅 × 3 档 × seed 0，长边 600 px**（191 秒，完全确定性）。
数据来源：`out/final/summary.md`、`out/final/results.csv`。

**PSNR ↑ / PSNR@glare ↑ / SSIM ↑ / ΔE76 ↓（15 图平均）**

| Glare | Method | PSNR | PSNR@glare | SSIM | ΔE76 |
|---|---|---|---|---|---|
| weak | No processing | **24.51** | 21.86 | **0.9457** | **5.92** |
| weak | illum. division | 19.35 | 17.88 | 0.9236 | 19.82 |
| weak | CLAHE-like | 18.88 | 16.10 | 0.6791 | 10.06 |
| weak | **Ours** | 22.41 | **22.27** | 0.9182 | 7.02 |
| weak | Oracle | 29.14 | 31.86 | 0.9641 | 3.20 |
| medium | No processing | 18.27 | 17.05 | **0.7781** | 11.74 |
| medium | illum. division | 18.45 | 17.58 | 0.7733 | 20.15 |
| medium | CLAHE-like | 16.52 | 15.74 | 0.6123 | 14.32 |
| medium | **Ours** | **19.86** | **19.30** | 0.7610 | **10.67** |
| medium | Oracle | 25.81 | 25.72 | 0.8381 | 4.76 |
| strong | No processing | 14.69 | 14.30 | **0.6399** | 17.36 |
| strong | illum. division | 16.25 | 15.90 | 0.6434 | 21.75 |
| strong | CLAHE-like | 14.75 | 14.46 | 0.5627 | 18.08 |
| strong | **Ours** | **16.47** | **16.20** | 0.6309 | **15.36** |
| strong | Oracle | 22.80 | 22.65 | 0.6579 | 7.30 |

**Per-image win counts (15 images per level) / 逐图胜负**

| Level | vs no processing | vs illum. division | beats **all five** baselines |
|---|---|---|---|
| weak | 0/15 | 13/15 | **0/15** |
| medium | 13/15 | 13/15 | **12/15** |
| strong | 15/15 | 9/15 | **7/15** |

### What the numbers actually say / 数字到底说明什么

**EN.** The honest summary has three parts.

(1) **Inside the glare region we win everywhere.** `PSNR@glare` beats every
baseline at all three levels, including `illum_div` (+4.39 / +1.72 / +0.30 dB).
That is the region the method is supposed to fix.

(2) **Globally we win at medium and strong, and lose at weak.** Global PSNR is
19.86 and 16.47 dB (vs 18.27 / 14.69 for doing nothing), beating `illum_div` by
+1.41 / +0.22 dB. At weak glare we fall to 22.41 versus 24.51: when only a small
area is degraded, touching the rest of the frame costs more than the correction
gains — the mask over-covers there (19.5% detected vs 12.2% true).

(3) **Colour is preserved.** ΔE76 is *lower than doing nothing* at medium and
strong (10.67 / 15.36 vs 11.74 / 17.36), because the white veil is gone. The
global-division baseline reaches 20.15 / 21.75 — its PSNR is bought by shifting
the colour of the whole painting, which is unacceptable for archiving.

**中文.** 诚实的三句话：

(1) **在反光区域内部我们全面领先**：`PSNR@glare` 三档都是第一，包括对
`illum_div`（+4.39 / +1.72 / +0.30 dB）。那才是方法该修的地方。

(2) **全局 PSNR 在 medium/strong 赢、weak 输**：19.86 / 16.47 dB（不处理是
18.27 / 14.69），对 `illum_div` 还高 +1.41 / +0.22 dB。但弱反光档只有 22.41，
低于不处理的 24.51——因为只有一小块退化时，动到别处比修那块的收益还贵；弱反光档
掩码过检（检出 19.5%，真实 12.2%）。

(3) **色彩保住了**：medium/strong 的 ΔE76 比"不处理"还低（10.67 / 15.36 vs
11.74 / 17.36），因为白雾被去掉了。而全局光照除法的 ΔE 高达 20.15 / 21.75——它是
靠改掉整幅画的颜色换来的 PSNR，对档案用途不可接受。

> ⚠️ **更正记录 / Correction log**
> 1. 早期版本把 15.53 / 16.01 / 21.84 标成"15 幅平均"，实际是**单张图**（`--limit 1`）。
> 2. 第一版方法（只减 excess、无除法）在 15 图上是 18.58 / 14.87；加入掩码内光照
>    除法后升到 19.86 / 16.47。参数由**按画作分组**的 5 折交叉验证选定
>    （`out/validate.txt`），留出集均值 19.84 ± 1.21 / 16.47 ± 1.02。
> ／ (1) The single-image numbers were mislabelled as 15-image averages.
> (2) The first method scored 18.58 / 14.87; adding the masked illumination
> division raised it to 19.86 / 16.47. Parameters were chosen by painting-wise
> 5-fold CV (`out/validate.txt`); held-out means 19.84 ± 1.21 / 16.47 ± 1.02.

Duplicate study / 重复检测研究（vs 人工金标准）：

| Detector / 检测器 | F1 |
|---|---|
| `sha256` (naive baseline / 天真基线) | 0.471 |
| **`dHash`** | **0.977** |

Leakage experiment / 泄漏实验: naive split over-states by **+0.97 dB**, while the
method's true gain is only **+0.48 dB** / 天真的随机切分会让指标虚高 **+0.97 dB**，
而方法真实增益只有 **+0.48 dB**。

---

## Data and licensing / 数据与许可

- `data/clean/`: 15 paintings from **The Met Open Access** (public domain, CC0).
  Each file's source URL is recorded in `data/manifest.json`.
  ／ 15 幅取自大都会博物馆开放数据（公有领域 CC0），来源记录在 `manifest.json`。
- `data/real/`: 37 photographs taken by group members inside a museum, used
  **only for this coursework**, no flash, in accordance with venue rules.
  These files must **not** be redistributed outside the course.
  ／ 37 张由组员在博物馆内实拍，**仅用于本课程**，未使用闪光灯、遵守场馆规定。
  **不得**在课程之外再分发。
- The 15 real-world photos are visibly different shots after de-duplication;
  see `dedup_annotation.xlsx` for the human-confirmed grouping.
  ／ 去重后为 29 个独立镜头（详见人工确认的 `dedup_annotation.xlsx`）。

---

## Known limitations / 已知局限

1. The synthetic reflection is a simplified linear superposition; real glass adds
   scattering and slight chromatic aberration. ／ 合成反光用了简化的线性叠加模型，
   真实玻璃还有散射与轻微色差。
2. The real set comes from one museum, one day, one case type. ／ 真实数据仅来自
   一家博物馆、一天、一类展柜。
3. The glare mask is a photometric heuristic; it fails when bright paint and
   reflection coincide. ／ 掩码是光度启发式，当"画中亮部"与反光重合时会误判。
4. No training is involved, so the method cannot adapt to a new domain.
   ／ 未涉及训练，因此无法自适应新场景。

---

## Team / 组员

| Name / 姓名 | Student ID / 学号 | Contribution / 贡献 |
|---|---|---|
| （待填 / to fill） | | |

(See the group report's contribution table; every entry needs a file or an
experiment as evidence. / 见小组报告贡献表，每条都要有文件或实验作证据。)
