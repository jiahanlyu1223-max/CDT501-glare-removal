# AGENTS.md — How the coding agent was used in this project
# AGENTS.md — 本项目中编码代理（AI 助手）的使用说明

> Bilingual on purpose: the submitted report is in English; this file is for the
> team and the marker to read quickly.
> 中英对照是刻意的：正式报告用英文，这份文件方便队友和阅卷人快速理解。

---

## 1. Project in one paragraph / 项目一句话说明

**EN.** We restore photographs of museum artefacts taken through display-case
glass. A reflection is modelled as an additive light layer over the scene,
`I_obs = (1-a)·I + a·R`. The pipeline detects a glare mask from two photometric
cues (high low-frequency luminance, low saturation), subtracts the excess
luminance above a diffused scene estimate, and then **divides by the normalised
illumination inside the mask** to restore the `1/(1-a)` contrast gain that the
glass destroyed. Nothing outside the mask is touched.

**中文.** 我们复原隔着展柜玻璃拍摄的文物照片。把反光建模成叠加在场景上的光层
`I_obs = (1-a)·I + a·R`。流程用两个光度线索（低频亮度高、饱和度低）检测反光掩码，
减去超出"扩散场景估计"的那部分亮度，然后**在掩码内按归一化光照做除法**，把玻璃削掉
的 `1/(1-a)` 对比度增益补回来。掩码之外的像素一个都不动。

---

## 2. The coding agent and its role / 编码代理及其角色

| Item / 项目 | Value / 值 |
|---|---|
| Agent / 代理 | DeepSeek Harness (CLI + Web GUI) / DeepSeek Harness（命令行 + 网页界面） |
| Underlying model / 底层模型 | `deepseek-flash` |
| What it produced / 它产出了什么 | `src/glarelib.py`, `src/fetch_met.py`, `src/run_experiment.py`, `check/check_env.py`, analysis scripts, English drafts / 上述全部代码、分析脚本、英文草稿 |
| What humans decided / 人决定了什么 | the framing of the technical problem, which baselines to compare, the split of work between group and individual reports, whether a result was believable / 技术问题的表述、对比哪些基线、组报告与个人报告的分工、某个结果是否可信 |

**EN.** The agent wrote code and prose; it did not decide what the project is
about, which numbers to trust, or how to interpret a failure. Every number in the
report came from a script a human chose to run and then checked against a second
run.

**中文.** 代理写代码和文字，但不决定项目做什么、哪个数字可信、失败该怎么解释。
报告里每个数字都来自人选择运行的脚本，并且都做过第二次运行核对。

---

## 3. Human review points / 人工审查点

| # | Where / 位置 | What the human checked / 人核对了什么 |
|---|---|---|
| 1 | `data/clean/` | 15 paintings are public domain (CC0) and correctly licensed / 15 幅画作是公有领域（CC0），授权正确 |
| 2 | `data/real/` | 37 photos are genuinely taken by the group, not downloaded / 37 张照片确为组员实拍，非网络下载 |
| 3 | `dedup_annotation.xlsx` | **every duplicate group confirmed by eye**, not by the algorithm / **每一组重复都由人眼确认**，而非用算法结果自证 |
| 4 | `out/` numbers | re-ran the experiment and compared the CSV / 重跑实验并比对 CSV |
| 5 | report claims | every claim traceable to a number in `out/` / 每条论断都能追到 `out/` 里的数字 |

---

## 4. Four real agent errors that were caught / 捕获到的四个真实代理错误

The report's Section 7 requires at least three *real* errors — ones that would
have changed a result or broken the prototype. These four are real and are kept
in the repository history. / 报告第 7 节要求至少三个**真实**错误——会改变结果或让原型
崩掉的那种。下面四个都是真的。

### E1 — Swapped API version, endless 404s / 接口版本用错，无限 404

- **Symptom / 现象**: 60 consecutive `HTTP Error 404` during data fetch / 抓数据时连续 60 次 404
- **Cause / 原因**: the agent put `/objects/{id}` under `v1.1`, but only `/search` moved to `v1.1`; `objects/` is still served by `v1` / 代理把 `/objects/{id}` 拼到了 `v1.1` 下，但只有 `/search` 迁到了 `v1.1`
- **Fix / 修正**: split into `API_SEARCH` and `API_OBJECT`; 404 no longer retried / 拆成两个基址；404 不再重试
- **Check / 复验**: a single object fetch returns a JSON payload / 单次请求能正常返回 JSON

### E2 — Inpainting inside the mask cost 8 dB / 掩码内整块涂抹，掉了 8 dB

- **Symptom / 现象**: PSNR 14.80 dB vs 22.27 dB for doing nothing, on a single test image / 单张测试图上 14.80 dB，"不处理"是 22.27 dB
- **Cause / 原因**: the first method replaced the whole glare region with a diffused colour, destroying the texture that was still there / 第一版方法用扩散出的颜色整块替换反光区，把还在的纹理毁了
- **Fix / 修正**: keep the pixels, subtract only the excess luminance / 保留原像素，只减去超出量
- **Check / 复验**: full 15-image benchmark — `ours > identity` on medium 13/15 and strong 15/15 (the pre-division version scored medium 14/15, strong 15/15, so stage 3 trades one medium image for +1.6 dB at strong); the 3-image smoke test inside `check_env.py` is 3/3 / 15 图全量：medium 13/15、strong 15/15（未加除法的旧版是 medium 14/15、strong 15/15，说明第 3 步用一张 medium 换了 strong 的 +1.6 dB）；`check_env.py` 的 3 图快速测试 3/3

### E3 — Global percentile stretch poisoned 88% of pixels / 全局百分位拉伸污染了 88% 的像素

- **Symptom / 现象**: gain shrank from +0.5 dB to below zero / 增益从 +0.5 dB 掉到负值
- **Cause / 原因**: a contrast stretch applied to the *whole* image, while only ~12% was degraded / 对**整幅图**做对比度拉伸，而真正退化的只有约 12%
- **Fix / 修正**: the stretch is applied strictly inside the mask / 拉伸严格限制在掩码内
- **Check / 复验**: `test that every unmasked pixel keeps its original value` — this is now check C4 in the flowchart / 断言"掩码外像素与原图完全一致"，现为流程图中的检查 C4

### E4 — `flat` cue failed as a glare detector / 用"局部平坦"判据检测反光失效

- **Symptom / 现象**: mask covered 24% while the true glare covered 61% / 掩码覆盖 24%，真实反光占 61%
- **Cause / 原因**: with `a < 1` the paint texture still shows through, so the region is **not** flat / `a < 1` 时画作纹理仍会透出，该区域**并不**平坦
- **Fix / 修正**: replaced with low-frequency luminance + low saturation / 改为低频亮度 + 低饱和度
- **Check / 复验**: mask coverage rises to the true order of magnitude; documented in the notebook / 覆盖率达到真实量级，过程记录在笔记本里

> A fifth, smaller one: piping the experiment through `Select-Object -First N`
> killed the Python process and silently truncated the run. / 另有一个小的：用
> `Select-Object -First N` 截断输出，导致 Python 进程被杀、实验被静默截断。

---

## 5. Reproduction / 复现

```bash
# 1. environment (only numpy + Pillow are required)
python check/check_env.py                    # must print: all checks passed

# 2. data (public-domain paintings from the Met Open Access API)
python src/fetch_met.py                      # -> data/clean/*.jpg + data/manifest.json

# 3. the benchmark -- ALWAYS use --limit 0 (all 15 images) for numbers quoted in the report
#    报告里引用的数字必须用 --limit 0（全部 15 幅）；--limit 3 只用于快速冒烟
python src/run_experiment.py --limit 0 --severities weak,medium,strong \
       --seeds 0 --long-edge 600            # -> out/final/results.csv, out/final/summary.md
python compute_winrates.py out/final/results.csv   # per-image win/loss counts

# 4. duplicate study (individual paper)
python analyze_training_set.py
python dedup_eval_gt.py
python leakage_experiment.py
```

All seeds and thresholds are fixed in the scripts. / 所有随机种子与阈值都固定在脚本里。

---

## 6. Boundaries — what the agent did NOT do / 代理没有做的事

- It did not take the 37 real photographs. / 没有拍摄那 37 张真实照片。
- It did not confirm the duplicate groups; the human filled
  `dedup_annotation.xlsx` by eye. / 没有确认重复分组，是人眼填的标注表。
- It did not choose the project topic or the split between the two reports.
  / 没有决定选题，也没有决定两份报告的分工。
- It did not verify the patents' legal status; publication numbers were taken
  from Google Patents and should be re-checked before submission.
  / 没有核实专利的法律状态；公开号来自 Google Patents，提交前应再核一次。
