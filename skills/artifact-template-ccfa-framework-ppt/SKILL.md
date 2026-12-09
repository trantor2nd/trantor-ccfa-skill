---
name: artifact-template-ccfa-framework-ppt
description: "ccfa_framework_ppt (V2 清新质感架构)。面向 CCF-A 顶会论文（CVPR / NeurIPS / ICML / ACL / RSS / CoRL 等），制作、重构或局部修改 100% 原生可编辑的 PowerPoint 科研图，覆盖首页 Teaser、方法 Framework 与正文细分图（微机制/公式流/延迟甘特/任务网格）。采用「结构化布局求解 + 原生 PPTX 编译 + LaTeX 高清公式 + 同色系迷你图表 + 5项视觉质检门禁」混合矢量闭环，强制落实简约清新、低饱和矿物质质感、零重色零撞色零亮艳的美学护栏。普通汇报幻灯片与宣传图不使用。"
---

# ccfa_framework_ppt (V2)

核心原则只有一句话：**放弃端到端 AI 生图抽卡，转向「六维信息锁定 → 配方卡匹配 → 确定性布局求解 → 原生可编辑 PPTX 编译 → 渲染自检五门禁闭环」**。确保文字与 LaTeX 公式零错乱、箭头拓扑与 Method 章节严丝合缝，且投稿前夕在 PowerPoint 里点两下即可改字、拖框、换色。

---

## 美学北极星（硬性红线，不可妥协）

基于 38 张精选 CCF-A 论文原图逆向剖析（[逆向报告](references/gallery-reverse-engineering.md)）与作者专属审美约束，所有出图必须严格遵守（详见[视觉规范](references/visual-system.md)与[避坑黑名单](references/anti-patterns.md)）：

- **65-25-10 考究克制配色（拒绝轻浮糖果感）**：**65%** 纯白与建筑中性石色（`neutral`/`stone`）压阵，**25%** 单一沉稳矿物质主色（纸感极浅底 `S≤0.18, V≥0.90` + **高对比深墨描边 `V≤0.62`**），**10%** 至多一处静谧辅色；鲜艳像素（`S>0.55`）≤ 1.2%，彩色平均饱和度 ≤ 0.24。
- **零重色、零撞色、零亮艳、零廉价特效**：严禁大红大蓝大黄、三栏彩色糖果框、发虚浅描边、PPT 阴影、3D 棱台与粗黑边框。
- **建筑规矩感与零空壳空白**：同层并列阶段框必须统一使用 `architectural`（直角利落顶栏）或统一 `top_rule`（严禁混搭，`MIXED_STAGE_CHROME` 红灯）；每个容器紧贴内容高度，杜绝空壳大框（`HOLLOW_BOX_VOID` 红灯）；整图徽标 ≤ 3 枚，仅贴 ❄️/🔥/🔒 核心状态（`BADGE_CLUTTER` 拦截）；纯白留白控制在 **48%–70%** 饱满有节奏。
- **内置六套 Color Hunt Earth 大地色板 + 实时搜色工具**：精选自 [Color Hunt · Earth](https://colorhunt.co/palettes/earth) 高赞自然配色（告别冰冷合成电子蓝），优先从 [palettes.json](references/palettes.json)（[预览图](assets/palettes_preview.png)）选一：`earth_sage_sand`（旗舰默认）、`earth_slate_olive`、`earth_eucalyptus_mist`、`earth_fjord_oat`、`earth_linen_taupe`、`earth_sage_terracotta`；需要探索新色系时，直接运行 `scripts/colorhunt_palette.py search --tag <tag>` 实时检索 Color Hunt 并自动滤除重色/亮艳/撞色，一键适配为学术色板。同篇论文所有配图与迷你图表共享同一色板。
- **真实可视化绝对优先 + 高精度科研矢量（严禁简笔画涂鸦）**：
  - **Tier 1 · 真实可视化（绝对首选）**：凡论文已有真实真机/仿真视频帧、特征热力图、注意力图、点云/深度/分割结果、真实轨迹叠加或实测数据表，**必须直接嵌入真实可视化素材**（可用 `svg_visuals.py` 的 `filmstrip` / `ghost_overlay` 辅助做等高裁剪、时间轴配准或残影合成），严禁用简笔画替代真实画面！
  - **Tier 2 · 高精度科研计算矢量（仅用于无实拍的抽象数学/物理机制）**：当需要解释概率流、向量场、高维注意力、3D 高斯分布、频谱滤波等抽象机制时，用 Python 基于**真实数学计算与高密度场/流线/等高线/点云渲染**生成出版级 `.svg` + 600 DPI 透明 `.png`（参见 `scripts/svg_visuals.py` 与 [高精度科研矢量预览](assets/svg_motifs_preview.png)），追求 *Nature* / CVPR Oral 级细腻度（细 hairline 线宽、连续等高线/流线、真实密度场、置信带），**严禁画粗糙的 5 像素网格或幼儿园简笔画**。
  - **Tier 3 · 局部拟真概念资产（仅 Teaser 确缺实拍时）**：可按需局部生成高质感概念插图并抠图嵌入，且必须明确标为示意，绝不冒充实测结果。
  - 所有文字标签、模块外框、连接箭头仍保持 **100% PowerPoint 原生可编辑**。

---

## 三轨分流入口（先选图种，再读对应配方卡）

| 图种 | 核心使命 | 必读配方卡与参考 | 推荐画布比例 |
| --- | --- | --- | --- |
| **Track A · Teaser（Fig. 1）** | 5 秒看懂痛点、架构差异与量化/真机亮点 | [Teaser 五大配方 T1–T5](references/teaser-archetypes.md) · [实证指引](references/teaser-from-evidence.md) · [ReIF 终稿](assets/accepted-reif/teaser.png) | `1.75 – 2.35`（如 `960×480`） |
| **Track B · Framework（Fig. 2）** | 逐模块核对 Section 3 公式、状态流与核心创新 | [Framework 六大配方 F1–F6](references/framework-archetypes.md) · [方法指引](references/framework-from-method.md) · [ReIF 终稿](assets/accepted-reif/framework.png) | `2.20 – 3.00`（如 `960×400`） |
| **Track C · Sub-Figure（正文细分图）** | 剖析微机制、概率公式、多专家塔、延迟甘特或任务网格 | [正文细分五大配方 S1–S5](references/subfigure-archetypes.md) | 单栏 `1.1–1.8` / 宽带 `2.8–4.0` |
| **局部修图 / 原位替换** | 精准改动指定面板，保留已认可布局与同篇配色 | [历次取舍](references/approved-reif-examples.md) + 对应图种配方卡 | 沿用原 PPTX 页面尺寸 |

---

## 四阶段强门禁流水线（严禁跳过检查点一步出图）

完整作者协作细则（含故事卡与审美偏好闭环）见 [作者协作协议](references/seven-tool-workflow.md) 与 [设计记录模板](references/design-session-template.md)。

### 阶段 1 · 论文解构与信息锁定（Checkpoint 1 — 必须确认）
1. 读入论文 Abstract / Method LaTeX / 实验表 / 已有六维对象表，用一行写清本图核心主张，并对齐六类对象：**研究领域 → 科学问题 → 难点 → 解决理念 → 架构名 → 技术名n**（拼写与摘要/引言严格一致）。
2. 抽取结构化内容清单（准备写入 `figure_spec.json`）：
   - **Teaser**：1 个核心痛点、1 个架构差异对照、已核实的数据表数组与真机/仿真图路径（无实测数据时如实留白，绝不编造）。
   - **Framework / Sub-Figure**：严格符号表（如 `x_t, z, \mathcal{L}_{\text{align}}`）、模块层级树（Stage → Module → Sub-Op）、参数状态徽标（`frozen` ❄️ / `trainable` 🔥 / `lock` 🔒 / `gear` ⚙️）、边列表（前向流 / 残差跳跃 / 梯度反馈）。
3. **人工检查点 1**：向作者呈现文字版「主张 + 模块树 + 连接拓扑 + 配方卡推荐（如 `F3` + `glacier_sage`）」，确认符号与连接无遗漏后再进入画布求解（作者明确授权直接出初稿时可合并到白模确认）。

### 阶段 2 · 配方匹配、色板选定与确定性布局求解（Checkpoint 2）
1. **禁止大模型盲写绝对像素坐标**。编写声明式 `figure_spec.json`（使用递归 `hbox` / `vbox` / `stage` / `box` / `token_rail` / `formula` / `chart` / `image` / `op_circle` + `wedges` + `edges`），直接设定与目标论文栏宽等比的页面尺寸（禁止塞在默认 16:9 空白页里）。
2. 运行确定性布局求解器，消除重叠与对齐漂移：
   ```powershell
   python scripts/layout_solver.py --spec work/figure_spec.json --out work/layout_solved.json
   ```
   若输出 `solver_warnings`（如 `TEXT_HEIGHT_TIGHT`、`TITLE_WRAP_EXCESS`、`LEAF_OVERLAP`），先调权重/短语/高度直至 0 告警。
3. 新图结构复杂或作者要求先审骨架时，先用 `--wireframe` 导出**无填充黑细边可编辑白模 PPTX** 并渲染预览，通过 **人工检查点 2** 确认主体分量与阅读顺序（配色未定时按 [选色指南](references/color-selection.md) 在同构图上比较两套矿物质色板）。

### 阶段 3 · 原生 PPTX 编译（公式 + 图表 + 图标混合矢量）
运行编译器将 `layout_solved.json` 编译为 100% 原生可编辑 `.pptx`：
```powershell
python scripts/build_pptx.py --layout work/layout_solved.json --out work/figure.pptx
```
- **原生矢量骨架**：所有圆角框、虚线舞台、顶线标题、Token 轨道、层叠卡片（`×L`）、半透明梯形放大桥与正交小号箭头均为 PowerPoint 原生对象，按节点 ID 命名，打开 PPT 任意可编辑。
- **高清 LaTeX 公式**：自动调用 `scripts/latex_renderer.py`（常规公式走 matplotlib STIX 600 DPI；含 `\begin{cases}` / `\mathbb` / 多行公式自动走本地 `pdflatex + pdftoppm` 600 DPI 透明渲染）。
- **同色系迷你图表**：自动调用 `scripts/chart_renderer.py` 渲染柱图（支持淡彩涨点胶囊）/ 折线图 / 雷达图 / 延迟甘特图，颜色 100% 锁定当前 `palettes.json`。
- **真实可视化优先 + 高精度科研矢量**：真实观测帧/热力图/轨迹截图直接以 `type: "image"`（配合等高裁剪与微角标）优先嵌入；仅对抽象数学/物理机制调用 `scripts/svg_visuals.py`（或定制 Python 科学绘图脚本）渲染高密度出版级矢量 `.svg` + 600 DPI `.png`（`manifold_flow` / `gaussian_3d_field` / `attention_heatmap` / `denoising_field` / `trajectory_bundle` / `spectral_surface` / `feature_cube` / `mdp_graph`），颜色 100% 锁定当前大地色板。
- **统一细线图标**：自动贴附 `assets/academic_icons/`（`frozen`, `trainable`, `lock`, `unlock`, `gear`, `brain`, `camera`, `text`, `robot`, `video`, `check`, `cross`, `lightning`, `database`, `loop`, `star`）。

### 阶段 4 · 渲染—五门禁自检—定向返修闭环（Visual QA Gate，上限 3 轮）
每次编译后**必须**运行统一渲染与 5 项硬性门禁脚本，并用视觉能力亲自查看导出的全尺寸图与 180mm 印刷预览图：
```powershell
python scripts/visual_qa.py --pptx work/figure.pptx --layout work/layout_solved.json --out-dir work/qa_r1
```

| 门禁 | 自动检测 + 肉眼复核内容 | 红灯触发后的定向返修动作 |
| --- | --- | --- |
| **Gate 1 · 字号与零溢出** | 全图可见字号 ≤ 4 档（T1–T4）；无文本框被迫折成 3+ 行或顶边 | 精简为 2–4 词术语、调大节点 `weight`/`height_pt`，绝不开启自动缩字 |
| **Gate 2 · 零重叠零穿模** | 叶节点零碰撞；连接线不穿过非端点方框、不压字或公式 | 调整节点邻接顺序或指定 `bend: "u_top" / "u_bottom" / "elbow_hv"` |
| **Gate 3 · 呼吸间距与规矩** | 容器尾留白黄金区 **8–14pt**（`<6pt` 过紧红灯、`>18pt` 大白带 `STAGE_TRAILING_VOID` 红灯）；无空壳巨框（`HOLLOW_BOX_VOID`）；同层外框统一；徽标 ≤ 3 枚 | 按求解器建议收紧画布高度、微调 `gap`/`weight` 使三栏底边齐平于对称呼吸基线 |
| **Gate 4 · 考究色板门禁** | 鲜艳像素 (`S>0.55`) **≤ 1.2%**；彩色平均饱和度 **≤ 0.24**；65-25-10 中性锚定 | 用 `neutral`/`stone` 压阵外框与缓冲层，移除轻浮糖果多色或过饱和色 |
| **Gate 5 · 逻辑与缩图保真** | 所有节点/边/公式/徽标 100% 存在；在 `paper-preview-180mm.png` 缩图下遮住标题能完整走通数据流 | 补全漏画残差/Loss/状态标，强化主路径对比度 |

> **返修上限**：任意门禁红灯或肉眼发现构图瑕疵 → 仅定向修改 `figure_spec.json` 受影响参数并重跑求解→编译→QA，**最多自动迭代 3 轮**；若仍存在内容密度与栏宽的根本冲突，向作者说明取舍方案并征求确认。

---

## 交付清单与文案规则

- **默认交付物**：原生可编辑 `.pptx` + 高清 `slide-1.png` / 紧裁 `content-1.png` + `paper-preview-180mm.png` + `qa_report.json`（标明实际通过的门禁项）；需要 LaTeX 排版时附矢量 PDF 与复现数据源。
- **文案与图注（Caption）硬规则**：
  - 图内标签只用正体短语，禁用长破折号 `—`、中英文冒号及英文 `'s`；缩写尽量展开或与正文符号一致。
  - 图注补足图面之外最值得理解的因果关系（哪项输入改变哪项输出 / 指标比较范围），绝不复读图上已有的模块名；独立公式引导句末可用冒号，严格遵守逗号续小写、句号空行启新段的 LaTeX 排版规范。

---

## 脚本与扩展资料速查

| 需求 | 工具 / 文档 |
| --- | --- |
| 布局求解与编译主链 | `scripts/layout_solver.py` · `scripts/build_pptx.py` · `scripts/latex_renderer.py` · `scripts/chart_renderer.py` |
| Python 程序化 SVG 复杂视觉 | `scripts/svg_visuals.py`（10 类内置原语 + 定制 Python SVG 模板）· [原语预览](assets/svg_motifs_preview.png) |
| Color Hunt 实时搜色与适配 | `scripts/colorhunt_palette.py`（`search --tag <tag>` / `adapt --colors ...`）· [选色指南](references/color-selection.md) |
| 五门禁渲染与验收 | `scripts/visual_qa.py` · `scripts/render_reference.ps1`（Windows PowerPoint COM 原生渲染） |
| 历史精细数值/路由专项核验 | `scripts/check_plot_values.py` · `scripts/check_design_contract.py` · `scripts/check_route_geometry.py` · `scripts/check_stroke_scale.py` |
| 机制原文溯源与尺度换算 | [机制原文研究](references/mechanism-literature-research.md) · [来源核查](references/source-evidence.md) · [画布与线条尺度](references/canvas-and-stroke-scale.md) |
