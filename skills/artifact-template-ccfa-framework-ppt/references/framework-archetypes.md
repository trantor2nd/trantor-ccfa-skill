# Framework 架构图构图灵感集（非强制模板）

> **使用说明**：以下 6 类结构仅用于启发空间组织灵感，**绝非必须照搬的固定模具**。请优先从本文方法最核心的机制出发，自由采用开放式无框画布、非对称重心、悬浮融合桥、环形闭环或独创视觉隐喻。

基于 `CCFA图库/framework` 中 12 张精选 CCF-A 方法架构图逆向提炼。**Framework 的核心使命**：让审稿人在 10 秒内走通数据从输入到输出的完整计算路径，并精准核对 Section 3 公式、创新模块与参数状态（❄️/🔥）。

---

## 选型速查表

| 编号 | 配方名称 | 推荐长宽比 | 参考原图 | 最适用论文类型 |
| --- | --- | --- | --- | --- |
| **F1** | 三栏阶段卡片流（淡彩顶栏） | `2.3 – 2.6` | `FRAMEWORK-01`, `09`, `accepted-reif` | 多阶段训练/推理、Pretrain → Finetune → Deploy、RL Rollout → Update |
| **F2** | 横向统一骨干 + Token 轨道条 | `2.0 – 2.6` | `FRAMEWORK-02` ($\pi_{0.7}$), `10`, `11` | 端到端 VLA / World Model / 自回归视频-动作交错架构 |
| **F3** | 宏观主干 + 微透明楔形局部放大 | `2.2 – 2.6` | `FRAMEWORK-06` (WAM/TTT), `08` | 整体骨干标准，核心创新集中在某一个 Layer/Block 内部机制 |
| **F4** | 多流编码 → 中央融合/码本 → 输出 | `2.2 – 3.3` | `FRAMEWORK-04`, `12` | 多模态/历史+当前双流对齐、跨模态 Cross-Attention、双码本量化 |
| **F5** | 上层规划对齐 + 下层联合注意力长带 | `1.9 – 2.2` | `FRAMEWORK-07` | 分层规划（High-Level VLM + Low-Level Policy）+ KV Cache / Joint-Attn |
| **F6** | 几何落地 + 闭环执行 + 公式规范卡 | `2.8 – 3.3` | `FRAMEWORK-03`, `05` | 3D 空间表征、坐标动作空间、带严格数学离散化/约束解码的方法 |

---

## F1 · 三栏阶段卡片流（Three-Column Stage Cards）
- **画布建议**：`960 × 400 pt`（AR ≈ 2.40）
- **结构骨架**：左、中、右三个不等宽圆角外框（典型宽度权重 `24% : 46% : 30%` 或 `32% : 34% : 34%`），每个外框顶部带一道**浅矿物质色标题条**（高度约 `26–30 pt`，右上角可嵌单色细线图标如 ⚙️/🔄/🔥），下方容器为纯白或极淡底。
- **连接语法**：栏与栏之间仅用 1–2 根清晰的水平主箭头连接，避免跨栏乱飞线。
- **清新创新点**：中间核心栏可拆上下两区（上区宏观专家路径，下区核心创新算子展开），配清晰公式短卡。
- **推荐色板**：`glacier_sage` / `seafoam_sand`。

## F2 · 横向统一骨干 + Token 轨道条（Unified Backbone + Token Rail）
- **画布建议**：`960 × 440 pt`（AR ≈ 2.18）
- **结构骨架**：画布中央横贯一条宽阔的浅矿物质主干容器（如 VLM / AR Transformer / Video-Action Backbone），上下边缘紧贴整齐的 **Token Rail（微药丸序列）**；底部排列真实观测小帧 + 文本指令卡片向上注入；右侧或顶部输出动作序列/预测视频帧。
- **清新创新点**：
  - 用不同矿物质色微药丸区分图像/文本/状态/动作/噪声 Token，省去大量冗长文字说明；
  - 可用虚线框包住“交替重复的 Video + Action 块”或“可选推理分支（Optional at Inference）”。
- **推荐色板**：`glacier_sage` / `pistachio_powder` / `nordic_mineral`。

## F3 · 宏观主干 + 微透明楔形局部放大（Macro Pipeline + Wedge Zoom-In）
- **画布建议**：`960 × 410 pt`（AR ≈ 2.34）
- **结构骨架**：左侧 32% 展示完整模型层叠结构（如 `×L` DiT Blocks + 双专家输入输出）；从中间某一个高亮块拉出一道**12%–16% 透明度的浅灰/浅蓝梯形放大桥**，在中部 38% 展开该层内部精确算子（Attention、Fast Weight、Add & Norm、Loss）；右侧 30% 展示推理/测试时自适应或部署闭环。
- **清新创新点**：清晰区分“宏观架构不改”与“微观层内核心创新”，审稿人一眼锁定贡献点；在冻结/微调模块角标 ❄️ / 🔥。
- **推荐色板**：`periwinkle_apricot` / `seafoam_sand`。

## F4 · 多流编码 → 中央融合 → 解码输出（Multi-Stream Fusion Hub）
- **画布建议**：`960 × 410 pt`（AR ≈ 2.34）或 `960 × 310 pt`（双码本对称型）
- **结构骨架**：左侧上下分列 2–3 条输入流（如历史帧、当前帧、语言指令；或 Semantic / Pixel 双流），经过各自轻量编码器生成对应颜色的 Token/Feature 列；中部通过中央 Cross-Attention / Shared Codebook / Information Fusion 汇合；右侧送入扩散/自回归/任务解码器产出结果。
- **清新创新点**：在角落放置一个极简无框图例（线型区分 Current Flow / History Flow / Supervision，微方块区分 Token 类型），逻辑严谨度满分。
- **推荐色板**：`seafoam_sand` / `blush_lilac`。

## F5 · 上层规划对齐 + 下层联合注意力长带（Two-Tier Hierarchical Strip）
- **画布建议**：`960 × 480 pt`（AR ≈ 2.00）
- **结构骨架**：上下两层布局（上层占 42%，下层占 58%）。上层左右分置 High-Level Planning 与 Plan-Observation Alignment；下层以一条贯穿宽度的 Joint-Attention / Mixture-of-Transformers 水平带为主角，依次对齐展示 `Q K V` 槽位、Cached KV 与逐步推进的状态/进度条。
- **清新创新点**：进度/状态可用微型横向条或百分比胶囊表达，避免纯文字罗列。
- **推荐色板**：`nordic_mineral` / `glacier_sage`。

## F6 · 几何落地 + 闭环执行 + 公式规范卡（Grounded Spec + Formulation）
- **画布建议**：`960 × 340 pt`（AR ≈ 2.82）
- **结构骨架**：左区用真实画面 + 简洁坐标轴/3D 网格说明空间或接口定义；中区展示核心编码/闭环推理流程；右区用淡底微卡片规范呈现核心目标函数、分布采样或解码约束（全部用 `latex_renderer.py` 高清渲染）。
- **清新创新点**：把易被审稿人质疑“不够严谨”的接口定义直接视觉化 + 数学化。
- **推荐色板**：`periwinkle_apricot` / `glacier_sage`。
