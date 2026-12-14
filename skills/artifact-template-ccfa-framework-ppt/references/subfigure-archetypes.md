# 正文细分图构图灵感集（非强制模板）

> **使用说明**：以下 5 类仅为常见顶会正文插图的启发范式，**欢迎结合具体实验与机制自由创造更惊艳的可视化表达**。

基于 `CCFA图库/figure` 中 15 张精选 CCF-A 正文插图逆向提炼。覆盖除 Fig. 1 Teaser 和 Fig. 2 Framework 之外的所有高频顶会配图：微机制解剖、概率/公式推导图、多专家塔图、系统延迟甘特图与任务/基准展示网格。

---

## 选型速查表

| 编号 | 配方名称 | 推荐长宽比 | 参考原图 | 适用位置 |
| --- | --- | --- | --- | --- |
| **S1** | 矩阵 / Token 筛选微机制图 | `1.05 – 2.1` | `FIGURE-01`, `03`, `08` | Section 3 解释 Attention Mask、Top-K 路由、Dynamics Bank、条件注入 |
| **S2** | 数学状态转移 + 括号公式卡 | `1.55 – 3.3` | `FIGURE-10`, `11` | Section 3 解释扩散/流匹配/RL Critic 与 ODE-SDE 公式关系 |
| **S3** | 多专家垂直对称塔 + 共享桥 | `1.1 – 1.3` | `FIGURE-14` | Section 3 解释双/三模态 Joint Attention 与共享层设计（单栏极佳） |
| **S4** | 系统时序甘特 / 效率加速剖析 | `2.8 – 3.6` | `FIGURE-07`, `15` | Section 4 系统优化消融、流水线并行延迟拆解、算力效率对比 |
| **S5** | 基准与真机任务结构化网格 | `1.8 – 2.9` | `FIGURE-04`, `09`, `13` | Section 4/Appendix 展示多阶段执行帧序列、基准覆盖与任务矩阵 |

---

## S1 · 矩阵 / Token 筛选微机制图（Matrix & Token Selection）
- **画布建议**：`560 × 320 pt`（单栏/半栏）或 `720 × 360 pt`
- **视觉编码**：用规则排列的圆角微方块矩阵（4×5 或 5×5）表达 KV Cache、Attention Mask 或 Dynamics Bank；选中项用主矿物质色填充，未选中/屏蔽项用极浅灰 `#E5E9EE`；用顺滑的弧线或正交汇总线指向下游 Top-K / Cross-Attn 算子。
- **推荐色板**：`seafoam_sand` / `glacier_sage`。

## S2 · 数学状态转移 + 括号公式卡（Probabilistic Flow & Equation Card）
- **画布建议**：`680 × 420 pt`（AR ≈ 1.62）或并排对比 `960 × 300 pt`
- **视觉编码**：上方绘制清晰的状态转移链（圆角节点 $\mathbf{A}^0 \to \mathbf{A}^\tau \to \mathbf{A}^{\tau+\delta}$ + 加法圆节点 $\oplus$）；下方放一张浅矿物质描边的白底/淡底**公式说明卡**，用 `latex_renderer.py` 渲染大括号方程组（`\begin{cases}...\end{cases}`），并用小圆点色标与上方模块对应。
- **推荐色板**：`glacier_sage` / `pistachio_powder`。

## S3 · 多专家垂直对称塔 + 共享桥（Multi-Expert Vertical Stack）
- **画布建议**：`500 × 450 pt`（近方形，单栏或半栏极优雅）
- **视觉编码**：2–3 列等宽垂直堆叠模块（Encoder → Token Rail → Norm/AdaLN → QKV → **横跨全列的共享融合桥** → FFN → Decoder），三列分别用同色系低饱和三色（如 `blush_lilac` 的淡樱/奶油/丁香或 `glacier_sage` 的雾蓝/鼠尾草/亚麻）；**横跨全列的共享桥**是全图唯一允许使用极柔和横向粉彩渐变的元素，视觉既清新又有高级创新感。
- **推荐色板**：`blush_lilac` / `glacier_sage`。

## S4 · 系统时序甘特 / 效率加速剖析（Pipeline Latency Gantt）
- **画布建议**：`960 × 290 pt`（宽扁通栏，AR ≈ 3.3）
- **视觉编码**：左侧按消融阶段纵排水平执行条（每个子阶段块用极浅低饱和色块标清 `Enc / H / C / D1..D4`，省去的时间用虚线浅空框标示），右侧专列精准对齐 `1.00× / 1.26× / 1.45× / 1.82×` 加速比，配极细竖向时间刻度线。
- **推荐色板**：`nordic_mineral` / `pistachio_powder`（由 `chart_renderer.py` 直接生成）。

## S5 · 基准与真机任务结构化网格（Structured Benchmark & Rollout Grid）
- **画布建议**：`960 × 360 pt`（Rollout 帧带）或 `960 × 420 pt`（Sim vs. Real 基准总览）
- **视觉编码**：
  - **多阶段执行帧带**（参考 `FIGURE-04 / 09`）：左侧用 90° 旋转淡矿物质标签条标出大场景（如 `Cafe / Box / Laundry`），右侧紧排 5–6 张等宽等高帧，图下用极简动词短语标注子阶段。
  - **基准概览卡**（参考 `FIGURE-13`）：左 `Simulation` + 右 `Real-world`，右上角放淡底数值 KPI 徽章（`4 benchmarks` / `8 tasks`），每个子基准卡顶部仅画一根 `2pt` 矿物质细彩线，干净通透。
- **推荐色板**：`nordic_mineral` / `glacier_sage`。
