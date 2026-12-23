---
name: artifact-template-ccfa-framework-ppt
description: "ccfa_framework_ppt (V3.2 深度去 AI 味与审美解放架构)。面向 CCF-A 顶会论文（CVPR / NeurIPS / ICML / ACL / RSS / CoRL 等），制作或精修 100% 原生可编辑的 PowerPoint 科研图（首页 Teaser、方法 Framework、正文细分图）。直击 AI 绘图的三大本质病灶（结构均质化、无效小字平铺、明度扁平化/灰度死灰）及 SaaS 模板套路，通过 Color Hunt 大地色 4 阶明度体系、黑白灰度自检、信息密度非对称压缩与真实可视化优先，充分激发基座模型的视觉创意与前端/矢量绘图能力。"
---

# ccfa_framework_ppt (V3.2)

核心理念：**「破除三大 AI 味本质病灶 + 零构图牢笼 + 100% 原生可编辑」**。

---

## 一、 根治 AI 绘图的三大本质病灶（比“改配色”更底层！）

复盘顶会“一眼 AI 图”与真正高级论文图的本质差距，在于**视觉重点是否坍缩**——务必在构图第一秒守住以下三条底层原理（详见 [视觉美学指南](references/visual-system.md)）：

1. **打破“结构均质化”——用形状与画法区分主角与配角**：
   - AI 最爱全图铺满风格一模一样的浅色圆角容器框，导致信息完全平均、重点坍缩，读者只能机械从左到右扫描。
   - **解法**：按语义角色**主动制造形态差异**——常规已知模块（Vision Encoder、LLM 等）用极简轻盈圆角白底或无边框浅面；**核心创新算法/机制**用更利落的直角深描边或更高权重色块（`hero`）；特征/表征用紧凑 Token 实体条或矩阵；真实场景直接上实拍图。做到“有框与无框灵活搭配、圆角与直角按角色分工”，0.5 秒锁死创新位置！
2. **区分“信息量”与“信息有效量”——拒绝把代码细节平铺成小字**：
   - 喂入代码或 Method 后，AI 极易在每个方框里塞满 2–3 行斜杠分隔的淡色实现小字（如 `Track / regress / retry`），只会制造高密度杂乱，不增加有效信息。
   - **解法（细节非对称分配）**：即便输入/输出常规 Pipeline 占了 ~50% 画面，也要**用领域公认的精炼名词高度压缩**（不写多余实现副标题）；把丰富的微观细节、机制展开与公式**集中倾注在核心创新区（~30% 视觉焦点）**，拉开清晰的信息密度差！
3. **打破“明度扁平化”——建立 4 阶灰度层级，必过黑白灰度检验**：
   - AI 极爱挑 4–5 种**高明度、低饱和的马卡龙浅色**（浅蓝/浅绿/浅橙/浅紫），看似协调，但**一旦转为黑白灰度图就变成一片没有区分的死灰**，视觉权重完全一样！
   - **解法（HSV 三要素分工）**：
     - **色相（Hue）**区分模块/Token 类型（优先邻近色或分裂互补大地色，拒绝五颜六色马卡龙）；
     - **饱和度（Saturation）与明度（Value）**拉开**4 阶视觉权重**：① 常规模块极浅白/灰（`neutral`）→ ② 次级分组柔和大地洗底（`stone` / `primary`）→ ③ **核心创新模块明显压低一档明度并微提饱和度（`hero` + 清晰深描边）** → ④ **小面积 Token / 关键状态锚点用偏低明度实色（`deep_anchor` + 纯白字）压稳重心**。
   - **必过黑白灰度测试**：`visual_qa.py` 每次自动输出 `grayscale-audit.png`，去掉色彩后若“一片死灰”抓不到重点，必须立即拉开核心模块的明度与形态对比！

---

## 二、 绝对封杀的 6 类 SaaS / AI 模板画法（一票否决）

以下 6 类实测高频翻车的“AI 网页看板套路”一律严禁出现（详见 [避坑红线](references/anti-patterns.md)）：

1. **禁止大方框右上角贴小方框/胶囊标数值**（如卡片右上角贴 `0.0%`、`10.0%`、`72.0%`）。
2. **禁止网页式选项卡（UI Tab）与标题正下方通栏横线（`<hr>` 分隔线）**——不用任何“标签页/选项卡”或水平分割线装点区块标题，直接靠留白、字号与标准加粗建立层级。
3. **禁止 SaaS 仪表盘 KPI 统计卡片**（小方框左侧两行小字 + 右侧超大加粗数字，且常与柱图重复）。
4. **禁止特粗黑体（Black/ExtraBold）、禁止彩色花字、禁止淡色防御性小字**：
   - 字重**只用常规 Regular 与 PowerPoint 标准单级 Bold**，严禁 `Arial Black` / `ExtraBold` / `Heavy`；
   - 文字颜色统一：**浅底用纯黑 `#000000`/`#111111`，深底用纯白 `#FFFFFF`**；删除一切凑数的淡灰/淡蓝小字副标题！
5. **拒绝机械“描边方框套娃”，有框与无框灵活搭配**：关键结构按需留利落细边或深边，轻量分组灵活采用**无边框柔和浅色圆角矩形**与开放纯白留白。
6. **禁止简陋、死板、低信息量的“简笔画 SVG”**（如一根虚线弧+圆圈、扁平三角+虚线+两点）。

---

## 三、 高审美与创意激发准则（配色、真实可视化、自由构图）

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

## 四、 双轨实现路线与敏捷自检（含黑白灰度审图）

- 构图灵感参考（**非强制模板，鼓励打破与独创**）：[Teaser 灵感集](references/teaser-archetypes.md) · [Framework 灵感集](references/framework-archetypes.md) · [正文细分图灵感集](references/subfigure-archetypes.md) · [38张顶会逆向笔记](references/gallery-reverse-engineering.md)

### 路线 A · 自由定制创作流（默认首选 · 创意上限最高）
1. 先锁定论文核心主张、真实可视化素材路径与数据表（缺项简短确认，不走繁琐官僚流程）。
2. 直接编写干净、参数化的 **`python-pptx` 脚本**，自由组合**无边框柔和圆角矩形**、开放留白、原生细线/曲线箭头、清晰纯黑排版，并结合定制 Python/SVG 高精插画、真实帧叠加图、`latex_renderer.py` 公式与 `chart_renderer.py` 迷你图表，生成 100% 原生可编辑 `.pptx`。

### 路线 B · 声明式快速搭建流（仅适合规整多栏图 / 快速白模）
需要快速搭规整多栏骨架或白模时，可选用 `scripts/layout_solver.py` → `scripts/build_pptx.py`（支持 `borderless: true` 无边框圆角与 `--wireframe`）；**一旦发现框格限制创意，立即切回路线 A**。

### 真渲染 + 肉眼“去 AI 味”与黑白灰度精修（最多 3 轮）
每次生成 `.pptx` 后，调用 `scripts/visual_qa.py` 通过 PowerPoint COM（或 LibreOffice）同步导出 2400px `slide-1.png`、`grayscale-audit.png`（黑白灰度层次检验图）与 `paper-preview-180mm.png`：
```powershell
python scripts/visual_qa.py --pptx work/figure.pptx --out-dir work/qa_r1
```
**亲自打开彩色图 + `grayscale-audit.png` + 180mm 缩图做艺术总监级复核**：
- **灰度检验**：在 `grayscale-audit.png` 里去掉颜色后，核心创新模块和 Token 锚点是否依然一眼跳出？有没有“一片死灰”？
- **信息与形态检验**：常规模块是否足够简洁（无斜杠代码小字堆砌）、核心创新是否在形态/面积/细节上明显区分于常规框？
- **去 AI 味清单**：有没有触碰网页式选项卡、右上角数值小框、标题下横线、KPI 卡片、特粗黑体、花字/淡色小字、机械套框或简陋简笔画？发现任何瑕疵立即定向返修！

---

## 五、 工具与资产速查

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
