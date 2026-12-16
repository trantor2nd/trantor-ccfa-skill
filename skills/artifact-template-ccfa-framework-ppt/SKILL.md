---
name: artifact-template-ccfa-framework-ppt
description: "ccfa_framework_ppt (V3.1 审美与创意解放架构)。面向 CCF-A 顶会论文（CVPR / NeurIPS / ICML / ACL / RSS / CoRL 等），制作或精修 100% 原生可编辑的 PowerPoint 科研图（首页 Teaser、方法 Framework、正文细分图）。彻底杜绝 SaaS/AI 味模板套路，只守高审美与学术严谨底线（Color Hunt 大地清新色、纯黑/纯白干净字体、无边框圆角轻盈层次、真实可视化优先、原生可编辑），充分激发基座模型的视觉创意与前端/矢量绘图能力。"
---

# ccfa_framework_ppt (V3.1)

核心理念：**「彻底去 AI 味 + 高审美护栏 + 零构图牢笼 + 100% 原生可编辑」**。

不要画成“AI 前端仪表盘 / SaaS 网页卡片拼盘”，也不要用僵化的描边套娃方框捆住手脚。充分发挥你在**视觉艺术指导、空间叙事、前端/矢量图形美学与真实数据可视化**上的全部创造力，做出**一眼像顶会 Oral 论文作者亲手雕琢、简约清新高级、且在 PowerPoint 中点两下就能改字调框**的科研图。

---

## 一、 去 AI 味铁律（以下 6 类廉价 AI 画法一律严禁！）

这些是实测中最容易让科研图“一眼 AI、显得廉价死板”的典型病灶，**一票否决，绝对不准画**（详见 [避坑红线](references/anti-patterns.md)）：

1. **禁止大方框右上角贴小方框/胶囊标数值**：严禁在卡片/面板右上角放一个带底色的小方框标 `0.0%`、`10.0%`、`72.0%` 这类数值徽标。
2. **禁止标题/文字正下方画通栏横线（`<hr>` 分隔线）**：不要在 `(a) Title` 正下方拉一根细灰横线——靠干净的留白和字重建立层级，不要用网页卡片分隔线。
3. **禁止 SaaS 仪表盘 KPI 统计卡片**：严禁画“小方框左侧两行小字 + 右侧超大加粗数字”（如 `LIBERO-PRO +2.1 vs. π0.5 | 55.3%`）这种 BI 看板卡片，更不要把柱图里已经有的数字再重复做一排 KPI 卡！
4. **禁止超粗黑体（Black/ExtraBold）、禁止彩色花字、禁止淡色小字**：
   - 字重**只用标准 Regular 与 PowerPoint 标准单级 Bold**，严禁 `Arial Black` / `ExtraBold` / `Heavy`（800–900 字重）这种臃肿特粗字；
   - 文字颜色**极度克制**：浅底统一用**纯黑 `#000000`（或极深近黑 `#111111`）**，深色底块用**纯白 `#FFFFFF`**；严禁满屏蓝字、绿字、褐字乱配色；
   - **严禁淡灰/淡蓝小字（如 `#6E859B`、`#8A99A8`）做堆叠式“防御性解释副标题”**！值得写的字就用清晰的纯黑写好，凑数的防御性小字直接删掉！
5. **拒绝机械“描边方框套娃”，有框与无框灵活搭配**：不要把外框、行框、模块框、文字框、图注框从头到尾全套上边框线（满眼方框显得死板沉重），也**不是一刀切完全不要框**——该用细框界定清晰结构时自然用框，适合轻盈分组的区块灵活采用**无边框柔和浅色圆角矩形**或开放纯白留白，有虚有实、层次通透！
6. **禁止简陋、死板、低信息量的“简笔画 SVG”**：严禁拿“一根虚线弧 + 一个圆圈标 Target”或“一个扁平三角形 + 一根虚线 + 两个圆点”这种偷懒简笔画充当原理图！

---

## 二、 如何真正激发高级审美与创意（核心创作心法）

1. **真实可视化绝对优先，把机制直接叠在真实画面上！**
   - **Tier 1（最高级）**：论文有真实机器人/仿真渲染帧、深度图、注意力热力图、点云或实测轨迹时，**直接用真实视觉画面**！更进一步，**直接把 3D 视锥、光路、候选轨迹、成功/失败抓取姿态叠加标注在真实渲染图上**，信息量与惊艳度瞬间碾压空白框里的简笔画！（可用 `scripts/svg_visuals.py` 的 `filmstrip` / `ghost-overlay` 做帧带或透明运动残影）。
   - **Tier 2（抽象机制高密度出版级插画）**：确实没有实拍的数学/几何机制（如双目视差几何、流匹配向量场、3D 高斯椭球点云、高密度热力矩阵、空间结构拆解），用 **Python / 定制 SVG** 画出具备**真实空间透视、精致细节、丰富信息密度与层次感**的科研插画（绝不是 3 条线 2 个圆的简笔画！）。
   - **Tier 3（仅 Teaser 缺实拍时）**：局部可生成高质感 3D/概念插图并抠图嵌入，须明确标为示意。
2. **配色考究清新（Color Hunt 大地色系 + 零重色撞色亮艳）**：
   - 优先从 [Color Hunt Earth 大地色板](references/palettes.json)（[色卡预览](assets/palettes_preview.png)）选一：`earth_sage_sand`（默认）、`earth_slate_olive`、`earth_eucalyptus_mist`、`earth_fjord_oat`、`earth_linen_taupe`、`earth_sage_terracotta`；
   - 想探索更多自然色系（`sage`、`vintage`、`pastel`、`coffee`、`grey`、`warm`、`cold` 等），运行 `scripts/colorhunt_palette.py search --tag <tag> --top 6 --preview work/ch.png` 实时抓取并滤除重色/亮艳/撞色；
   - 柔和浅纸感色面（可无边框！）+ 克制主辅色呼应；**严禁**大面积深藏青/深红重色块、亮艳荧光色、撞色与 PPT 投影/3D 特效；迷你图表严格同源着色且**不画臃肿气泡胶囊**，数字简洁干净。
3. **构图完全开放，像艺术总监一样排布视觉重心**：
   - 打破“左三行卡片 + 右柱图 + 底排小图”的机械套路！根据论文核心卖点自由构图：开放无框白底 + 无边框浅色圆角色块岛屿 + 跨越式视觉焦点 + 优雅贝塞尔曲线/环形流 + 真实场景视觉主舞台；
   - 严守**呼吸间距**（不挤成一团，也不挂空壳大白带），按论文通栏（`180mm`，如 `960×340–480 pt`）或单栏（`85mm`）精确设定 PPT 页面尺寸。
4. **科学保真与 100% 原生可编辑**：
   - 对齐论文六类对象与 Method 符号、核心路径与实测数据，不编造不漏线；
   - 模块、无边框色块、标题、标注与箭头均为 PowerPoint 原生可编辑对象；复杂数学公式用 `scripts/latex_renderer.py` 输出 600 DPI 透明图元（纯黑墨色）。

---

## 三、 双轨实现路线与敏捷自检

- 构图灵感参考（**非强制模板，鼓励打破与独创**）：[Teaser 灵感集](references/teaser-archetypes.md) · [Framework 灵感集](references/framework-archetypes.md) · [正文细分图灵感集](references/subfigure-archetypes.md) · [38张顶会逆向笔记](references/gallery-reverse-engineering.md)

### 路线 A · 自由定制创作流（默认首选 · 创意上限最高）
1. 先锁定论文核心主张、真实可视化素材路径与数据表（缺项简短确认，不走繁琐官僚流程）。
2. 直接编写干净、参数化的 **`python-pptx` 脚本**，自由组合**无边框柔和圆角矩形**、开放留白、原生细线/曲线箭头、清晰纯黑排版，并结合定制 Python/SVG 高精插画、真实帧叠加图、`latex_renderer.py` 公式与 `chart_renderer.py` 迷你图表，生成 100% 原生可编辑 `.pptx`。

### 路线 B · 声明式快速搭建流（仅适合规整多栏图 / 快速白模）
需要快速搭规整多栏骨架或白模时，可选用 `scripts/layout_solver.py` → `scripts/build_pptx.py`（支持 `borderless: true` 无边框圆角与 `--wireframe`）；**一旦发现框格限制创意，立即切回路线 A**。

### 真渲染 + 肉眼“去 AI 味”审美精修（最多 3 轮）
每次生成 `.pptx` 后，调用 `scripts/visual_qa.py` 通过 PowerPoint COM（或 LibreOffice）导出 2400px `slide-1.png` 与 `paper-preview-180mm.png`：
```powershell
python scripts/visual_qa.py --pptx work/figure.pptx --out-dir work/qa_r1
```
**亲自打开两张渲染图做艺术总监级复核**：
- 有没有触发任何一条“去 AI 味铁律”（右上角数值小框、标题下横线、左小字右大数 KPI 卡、特粗黑体、花字/淡色小字、满屏描边套框、简陋简笔画 SVG）？
- 真实可视化是不是足够惊艳、信息密度是否扎实、画面通不通透？
- 缩到 180mm 印刷预览下字迹与细节是否锐利清晰？发现任何一丝 AI 模板感立即返修！

---

## 四、 工具与资产速查

| 能力 | 工具 / 资产 |
| --- | --- |
| Color Hunt 实时搜色与大地色板 | `scripts/colorhunt_palette.py` · [palettes.json](references/palettes.json) · [色卡预览](assets/palettes_preview.png) |
| 600 DPI 透明 LaTeX 公式 | `scripts/latex_renderer.py`（纯黑墨色，STIX + `pdflatex` 自动切换） |
| 清新同色系迷你图表 | `scripts/chart_renderer.py`（纯黑标注，无气泡胶囊） |
| 真实帧带/残影合成 & 高精科研矢量 | `scripts/svg_visuals.py` · [预览](assets/svg_motifs_preview.png) |
| 可选声明式快速布局与编译 | `scripts/layout_solver.py` · `scripts/build_pptx.py`（支持 `borderless: true`） |
| PowerPoint 渲染与去 AI 味质检 | `scripts/visual_qa.py` · `scripts/render_reference.ps1` |
| 细线状态微图标（按需极克制使用） | [assets/academic_icons/](assets/academic_icons/preview.png) |
| 美学与避坑文档 | [视觉美学指南](references/visual-system.md) · [去 AI 味避坑红线](references/anti-patterns.md) · [选色指南](references/color-selection.md) |
