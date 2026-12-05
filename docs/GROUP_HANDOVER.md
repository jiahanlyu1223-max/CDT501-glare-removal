# Team Handover — CDT501 Group Project (Section 1, Group 3)
# 小组交接文档 — CDT501 小组项目（Section 1 第 3 组）

> **Purpose / 用途**：give every member the same picture of what is done, what is
> left, and who does what before **26 Nov 2026, 08:30, MBG06**.
> ／ 让每位组员对"已完成什么、还差什么、谁做什么"有一致认识。**展示时间：2026 年
> 11 月 26 日（周四）08:30，MBG06**。

---

## 0. One-minute summary / 一分钟速览

**EN.** We built a working prototype that removes the glass-reflection layer from
photographs of museum artefacts. Input: one phone photo taken through a display
case. Output: the same photo with the glare suppressed but the paint texture kept.
Nothing is trained — the whole pipeline is deterministic and runs on CPU with only
numpy + Pillow.

**中文.** 我们做了一个能跑的原型：去掉"隔展柜玻璃拍摄文物照片"上的反光层。输入是
一张手机照片，输出是反光被压掉、但画作纹理保留的同一张照片。**全程不训练模型**，
整条流水线是确定性的，只用 numpy + Pillow，CPU 就能跑。

**EN.** Current status: prototype ✅, benchmark ✅, real-photo set ✅, pipeline
figure ✅, three patents verified ✅, self-check script ✅. Left: report text,
slides, and the member-contribution table.

**中文.** 现在状态：原型 ✅、基准实验 ✅、真实照片集 ✅、流程图 ✅、三篇专利已核实 ✅、
自检脚本 ✅。还差：报告正文、slides、成员贡献表。

---

## 1. What the course actually asks for / 课程到底要什么

From Lecture 12 (p.46) / 摘自 Lecture 12 第 46 页：

| Requirement / 要求 | Detail / 细节 | Our status / 我们的状态 |
|---|---|---|
| Presentation / 展示 | 12 min talk + 3 min Q&A / 12 分钟讲 + 3 分钟问答 | slides 未做 / not yet |
| Report / 报告 | **at most 8 pages**; show what each member did, **with examples** / **最多 8 页**；说明每人做了什么，**要有例子** | 初稿未写 / not yet |
| AI use / AI 使用 | use it, say what it did, cite it / 用了就要写明它做了什么并引用 | ✅ `AGENTS.md` 已写好 |
| Submission / 提交 | slides + report on Moodle / 交到 Moodle | 11/25 前 / before 11/25 |

> ⚠️ **No training is required.** The "AI agent" in the course material means the
> *coding assistant* you used, not a model you must train. The report's Section 5
> is literally titled "Implementation with the **coding agent**", and Section 7 asks
> for "real **agent errors**" with screenshots of "**agent conversations**".
> ／ ⚠️ **不需要训练模型。** 课程说的 "AI agent" 指的是**你用的编程助手**，不是要你
> 训一个模型。报告第 5 节标题就是"Implementation with the coding agent"，第 7 节要
> "真实的 agent 错误"和"agent 对话截图"。

---

## 2. Report structure and who writes what / 报告结构与分工

Eight sections, 8 pages maximum. Suggested split for 4–5 members — **swap freely,
but keep one owner per section**.
／ 共 8 节、最多 8 页。下面是 4–5 人的建议分工——**可以随便换，但每节只留一个负责人**。

| § | Section / 章节 | Owner / 负责人 | What it must contain / 必须包含 | Material ready / 现成素材 |
|---|---|---|---|---|
| 1 | Introduction | ① | real problem, intended users, prototype, **main measured result** / 真实问题、目标用户、原型、**主结果** | `551/563` 那张瓷碗照片；medium **19.86** vs 18.27 dB（15 图平均）＋ ΔE76 **10.67** vs 20.15（illum_div） |
| 2 | Background & prior art | ② | **three patents** + comparison table / **三篇专利** + 对比表 | 见 §3 专利表，已核实公开号 |
| 3 | Technical problem | ① | inputs, outputs, conditions, constraints, difficulty, success measure / 输入输出、条件、约束、难点、成功判据 | oracle 上界 21.84 dB 是难点证据 |
| 4 | Technical solution | ② | how it works + **labelled flowchart** / 原理 + **带标注流程图** | `out/fig_pipeline.png` 已画好 |
| 5 | Implementation with coding agent | ③ | tools, data, parameters, human interventions, reproduction commands, **which agent and its role** / 工具、数据、参数、人工干预、复现命令、**用了哪个代理及其角色** | `AGENTS.md` 可直接摘 |
| 6 | Evidence of effect | ③ | baseline comparison, sample size, metrics, units, **failures and costs** / 基线对比、样本量、指标、单位、**失败与代价** | `out/summary.md` + `out/figures/` |
| 7 | Human decisions | ④ | **three real agent errors**: symptom → cause → fix → re-check / **三个真实 agent 错误**：现象→原因→修正→复验 | `AGENTS.md` 里有 4 个现成的 |
| 8 | Summary & limitations | ④ | demonstrated effect, limits, questions for individuals / 效果、边界、留给个人的问题 | 单一场馆、简化模型、无训练 |

**Rules that are easy to lose marks on / 容易丢分的硬规矩**

- Figures and tables **count toward the 8 pages** / 图表也算进 8 页
- Code excerpts **≤ 10 lines**; full code stays in the repo / 代码摘录**不超过 10 行**
- APA 7 for every citation, and **every in-text citation needs an entry** (and vice versa) / APA 第 7 版，正文引用与参考文献**双向对应**
- Chat screenshots go in the repo, **quote only 1–2 lines** in the report / 对话截图放仓库，报告里**只引一两行**

---

## 3. Three verified patents (copy-paste ready) / 三篇已核实专利（可直接用）

| # | Publication / 公开号 | Title / 标题 | Assignee / 申请人 | Year | Core idea / 核心思路 |
|---|---|---|---|---|---|
| P1 | US8559753B2 | Reflection removal system | Boeing | 2013 | frequency-domain filtering, diff to locate highlights / 频域滤波 + 差分定位高光 |
| P2 | US8577150B2 | System and method for removing specularity from an image | Tandent Vision Science | 2013 | intrinsic illumination/material split, inpaint the highlight / 光照/材质分离 + 修补高光 |
| P3 | US20190042871A1 (granted as US11335079B2) | Method and system of reflection suppression for image processing | Intel | 2019 | recognise reflected *objects*, mask them against a blacklist / 识别反射**对象**后按黑名单遮蔽 |

APA 7 reference list / 参考文献条目：

```
Cramblitt, R. M. (2013). Reflection removal system (U.S. Patent No. 8,559,753 B2).
    U.S. Patent and Trademark Office.
Garg, K. (2013). System and method for removing specularity from an image
    (U.S. Patent No. 8,577,150 B2). U.S. Patent and Trademark Office.
Pogorelik, O. (2022). Method and system of reflection suppression for image
    processing (U.S. Patent No. 11,335,079 B2). U.S. Patent and Trademark Office.
```

> ⚠️ Before submission, re-open each Google Patents page once and confirm the
> number string. Legal status does not matter for this report.
> ／ 提交前请各自再点开一次 Google Patents 核对号串。法律状态对本报告不重要。

**The gap we must argue (not just "we differ") / 要论证的差距（不能只说"我们不一样"）**

| | P1 Boeing | P2 Tandent | P3 Intel | **Ours / 我们** |
|---|---|---|---|---|
| Detection / 检测依据 | frequency response | illumination/material split | semantic object recognition | **low-frequency luminance high + saturation low** |
| Restoration / 修复方式 | frequency-domain replace | inpaint in illumination layer | mask out | **subtract excess luminance only** |
| Keeps texture? / 保留纹理 | partial | partial | ❌ no | ✅ **yes** |
| Target / 目标场景 | vehicle inspection | general specularity | privacy protection | **dense-texture artwork behind glass** |

**EN.** All three assume something that fails in our setting: P1 needs the
reflection to be separable in frequency (false for a broad soft light field); P2's
token segmentation is unstable on dense paint texture; P3 needs a recognisable
*object*, but a visitor's silhouette is not one. Our scene breaks all three
assumptions at once — that is why the technical problem is real.

**中文.** 三篇都依赖一个在我们场景下失效的前提：P1 要求反光在频域可分（大面积柔光
做不到）；P2 的 token 分割在密集画作纹理上不稳；P3 要求反光里有可识别的**对象**，
而观众的人影不是对象。我们的场景**同时打破这三个前提**——这就是技术问题成立的
理由。

---

## 4. Numbers you can quote / 可以直接引用的数字

**Synthetic benchmark — 15 paintings × 3 glare levels × seed 0, 600 px (191 s)
／ 合成基准：15 幅 × 3 档 × seed 0，600 px（191 秒）**

| Level | Method | PSNR ↑ | **PSNR@glare ↑** | SSIM ↑ | **ΔE76 ↓** |
|---|---|---|---|---|---|
| weak | No processing | **24.51** | 21.86 | **0.9457** | **5.92** |
| weak | illum. division | 19.35 | 17.88 | 0.9236 | 19.82 |
| weak | **Ours** | 22.41 | **22.27** | 0.9182 | 7.02 |
| weak | Oracle | 29.14 | 31.86 | 0.9641 | 3.20 |
| medium | No processing | 18.27 | 17.05 | **0.7781** | 11.74 |
| medium | illum. division | 18.45 | 17.58 | 0.7733 | 20.15 |
| medium | **Ours** | **19.86** | **19.30** | 0.7610 | **10.67** |
| medium | Oracle | 25.81 | 25.72 | 0.8381 | 4.76 |
| strong | No processing | 14.69 | 14.30 | **0.6399** | 17.36 |
| strong | illum. division | 16.25 | 15.90 | 0.6434 | 21.75 |
| strong | **Ours** | **16.47** | **16.20** | 0.6309 | **15.36** |
| strong | Oracle | 22.80 | 22.65 | 0.6579 | 7.30 |

**Per-image win counts (n = 15 per level) / 逐图胜负**

| Level | vs no processing | vs illum. division | beats **all five** baselines |
|---|---|---|---|
| weak | 0/15 | 13/15 | 0/15 |
| medium | 13/15 | 13/15 | **12/15** |
| strong | 15/15 | 9/15 | **7/15** |

**Honest findings to state / 必须老实写出来的发现**

**EN.** (1) **Inside the glare region we win everywhere**: `PSNR@glare` is the best
at all three levels, beating `illum_div` by +4.39 / +1.72 / +0.30 dB. (2) **Globally
we win at medium and strong** (19.86 / 16.47 dB vs 18.27 / 14.69 for doing nothing,
and +1.41 / +0.22 dB over `illum_div`), **but lose at weak** (22.41 vs 24.51),
because the mask over-covers a mostly-clean image (19.5% detected vs 12.2% true) and
touching the rest costs more than the correction gains. (3) **Colour is preserved**:
ΔE76 at medium/strong (10.67 / 15.36) is *better than doing nothing* (11.74 / 17.36),
while `illum_div` reaches 20.15 / 21.75 — its PSNR is bought by shifting the colour
of the whole painting.

**The claim to make:** the method is best exactly where the damage is (inside the
glare), it is globally best at medium and strong glare, and it is the only method
that improves sharpness while keeping colour fidelity.
／ **中文.**（1）**反光区域内部我们全面第一**：三档 `PSNR@glare` 都是最优，对
`illum_div` 分别领先 +4.39 / +1.72 / +0.30 dB。（2）**全局 PSNR 在 medium/strong 赢**
（19.86 / 16.47 dB，不处理是 18.27 / 14.69；对 `illum_div` 还高 +1.41 / +0.22），
**但 weak 档输**（22.41 vs 24.51）——因为基本干净的图上掩码过检（检出 19.5%，真实
12.2%），动到别处的代价大于收益。（3）**色彩保住了**：medium/strong 的 ΔE76
（10.67 / 15.36）**比"不处理"还好**（11.74 / 17.36），而 `illum_div` 是 20.15 /
21.75——它是靠改掉整幅画的颜色换来的 PSNR。

**该说的话：** 方法在"真正有伤的地方"（反光区内）最好，在 medium/strong 档全局也最好，
而且是唯一既提升清晰度又不毁色彩的方法。

> ⚠️ **参数选择 / How the parameters were chosen**：`pct_bright=74, expo=0.60`，
> 由**按画作分组**的 5 折交叉验证选定（`out/validate.txt`），留出集均值
> medium **19.84 ± 1.21**、strong **16.47 ± 1.02**。也就是说这些数字**不是在
> 被测试的画作上调出来的**。
> ／ Parameters chosen by painting-wise 5-fold CV, held-out means 19.84 ± 1.21
> (medium) and 16.47 ± 1.02 (strong) — not tuned on the tested paintings.

> ⚠️ **数字更正 / Correction**：早前版本的这张表写的是 15.53 / 16.01 / 21.84，
> 那是 **单张图（`--limit 1`，met_14170）** 的结果，不是 15 图平均。上表才是全量。
> ／ An earlier version quoted 15.53 / 16.01 / 21.84 — those came from a **single
> image**. The table above is the real 15-image average.

**Real photo set / 真实照片集**

| Item / 项目 | Value |
|---|---|
| Files received / 收到的文件 | 37 |
| Byte-identical / 字节唯一 | 33 |
| **Human-confirmed distinct shots / 人工确认的独立镜头** | **29** |
| Groups confirmed same shot / 确认为同一镜头 | 8 (incl. 2 re-compressed / 含 2 组重压缩) |
| Groups rejected by eye / 被人眼否掉的算法合并 | 3 (SPLIT) |

---

## 5. Timeline (today = 19 Nov) / 时间表（今天 = 11 月 19 日）

| Date | Task / 任务 | Owner |
|---|---|---|
| **11/19 Thu** | repository + flowchart + patents done ✅ / 仓库、流程图、专利已完成 ✅ | done |
| **11/20 Fri** | report draft: §1–§4 written / 报告初稿 §1–§4 | ①② |
| **11/21 Sat** | report draft: §5–§8 written; real-photo before/after figures / 初稿 §5–§8 + 真实图前后对比 | ③④ |
| **11/22 Sun** | **member contribution table with evidence**; fill in names / **成员贡献表（带证据）**；填名字 | **everyone / 全体** |
| **11/23 Mon** | compress to 8 pages, APA cross-check, figure numbering / 压到 8 页、APA 双向核对、图表编号 | ① |
| **11/24 Tue** | slides (12 min), assign who speaks which slide / slides（12 分钟），分谁讲哪页 | ②③ |
| **11/25 Wed** | full rehearsal, fix, **upload to Moodle** / 全组排练、修 bug、**上传 Moodle** | everyone |
| **11/26 Thu 08:30** | **present at MBG06** / **MBG06 展示** | everyone |

---

## 6. What each of you should do today / 各位今天要做的事

1. **Read `AGENTS.md`** (bilingual, 10 min). It has the four real agent errors you
   can quote in §7. ／ 读 `AGENTS.md`（中英对照，10 分钟），第 7 节要用的四个真实
   错误都在里面。
2. **Look at `out/fig_pipeline.png`** — that is our §4 figure. ／ 看一眼
   `out/fig_pipeline.png`，那就是第 4 节的图。
3. **Pick your section** from the table in §2 and tell the group. ／ 从第 2 节的表里
   挑一节，告诉组里。
4. **Fill your row in the contribution table** — with a *file name* or an
   *experiment*, not just words. The course asks for "with examples". ／ 在贡献表里
   填自己那行——写**文件名**或**实验**，不要只写"参与了"。课程要求"要有例子"。
5. **Run `python check/check_env.py`** once so you know the repo works on your
   machine too. ／ 跑一次自检，确认仓库在你机器上也能用。

---

## 7. Pitfalls that cost marks / 会丢分的坑

| Pitfall / 坑 | Why it hurts / 为什么致命 |
|---|---|
| Report grows past 8 pages / 报告超过 8 页 | hard limit, figures count / 硬上限，图表也算 |
| "We differ from the patents" with no reason / 只说"跟专利不一样" | the guide says a difference alone does not establish anything / 指南明说"差异本身不构成任何东西" |
| Hiding the weak-glare failure / 藏起弱反光档的失败 | §6 explicitly asks for failures and costs / 第 6 节明确要求写失败与代价 |
| Contribution table with no evidence / 贡献表没有证据 | "with examples" is a stated requirement / "要有例子"是明文要求 |
| Chat screenshots pasted whole / 整张对话截图贴进报告 | screenshots belong in the repo; quote 1–2 lines / 截图放仓库，报告只引一两行 |
| Citing a patent you did not open / 引用没打开过的专利 | numbers are easy to get wrong — re-check / 号串很容易记错，务必再核 |

---

## 8. Where everything lives / 东西都在哪

```
CDT501_glare/
├── README.md                  ← 仓库说明（中英对照）
├── AGENTS.md                  ← 代理使用说明 + 4 个真实错误
├── docs/GROUP_HANDOVER.md     ← 本文件
├── check/check_env.py         ← 一键自检（必须全过）
├── src/glarelib.py            ← 核心算法
├── src/run_experiment.py      ← 跑全套实验
├── data/clean/                ← 15 幅公有领域画作（CC0）
├── data/real/                 ← 37 张组员实拍（仅课程使用）
└── out/                       ← 结果、对比图、流程图
    ├── summary.md             ← 7 种方法 × 3 档反光的指标表
    ├── fig_pipeline.png       ← 第 4 节的流程图
    └── figures/*.png          ← before/after 对比图
```

Questions about any number → ask the owner of that section, or re-run the script
and look at `out/results.csv`.
／ 任何数字有疑问 → 问该节负责人，或直接重跑脚本看 `out/results.csv`。
