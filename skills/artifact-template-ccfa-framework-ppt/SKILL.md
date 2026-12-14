---
name: artifact-template-ccfa-framework-ppt
description: "ccfa_framework_ppt (V3 创意解放架构)。面向 CCF-A 顶会论文（CVPR / NeurIPS / ICML / ACL / RSS / CoRL 等），制作或精修 100% 原生可编辑的 PowerPoint 科研图（首页 Teaser、方法 Framework、正文细分机制/实验图）。只守高审美与学术严谨底线（Color Hunt 大地清新色、真实可视化优先、呼吸间距、原生可编辑），彻底解除死板模板与固定布局牢笼，充分释放基座模型的前端/SVG/视觉创意与自由构图能力。"
---

# ccfa_framework_ppt (V3)

核心理念：**「高审美护栏 + 零构图牢笼 + 原生可编辑交付」**。

不要用僵化的矩形盒子模板捆住手脚，也不要拿端到端 AI 生图糊弄逻辑。充分发挥你在**视觉设计、信息架构、前端 SVG/Canvas 矢量美学与 Python 编程**上的全部创造力，为每一篇论文量身定制**既具 CCF-A 顶会辨识度、又简约清新考究、且在 PowerPoint 中点两下就能改字调框**的原生科研图。

---

## 一、 只守 4 条高审美与科学底线（其余构图完全自由）

1. **配色考究清新（告别重色、撞色、亮艳色与廉价特效）**：
   - 优先使用 [Color Hunt Earth 大地色板](references/palettes.json)（[色卡预览](assets/palettes_preview.png)）：`earth_sage_sand`（默认）、`earth_slate_olive`、`earth_eucalyptus_mist`、`earth_fjord_oat`、`earth_linen_taupe`、`earth_sage_terracotta`；
   - 想探索更多自然色系（`sage`、`vintage`、`pastel`、`coffee`、`grey`、`warm`、`cold` 等），随时运行 `scripts/colorhunt_palette.py search --tag <tag> --top 6 --preview work/ch.png` 实时抓取并自动滤除重色/亮艳/撞色；
   - 浅纸感底色 + 沉稳深墨描边与柔和炭灰字；**严禁**大面积深重底块、荧光高饱和色、红绿/黄蓝生硬撞色、PPT 阴影/3D 棱台/粗黑边框；同篇论文跨图共享同一色板，所有迷你图表与插画同源着色。
2. **真实可视化绝对优先 + 高精度定制矢量（严禁空盒与简笔画）**：
   - **Tier 1（绝对首选）**：论文已有真实真机/仿真视频帧、特征热力图、注意力图、点云/深度/分割结果或实测数据时，**直接嵌入真实可视化**（可用 `scripts/svg_visuals.py` 的 `filmstrip` / `ghost-overlay` 快速拼帧带或合成运动残影）；
   - **Tier 2（抽象机制专属高精度矢量）**：需要表现流场、概率分布、3D 高斯点云、注意力矩阵、轨迹束、空间几何或领域专属隐喻（相机视锥、机械臂运动学、拓扑网络、芯片/GPU 流水线等）时，**鼓励直接用 Python（Matplotlib/SVG）或前端 SVG/HTML 编写本论文专属的出版级精细矢量图**，输出 600 DPI 透明 PNG 嵌入 PPTX（可参考 [svg_visuals.py](scripts/svg_visuals.py) 与 [原语预览](assets/svg_motifs_preview.png)，但绝不局限于内置原语，更严禁粗糙简笔画）；
   - **Tier 3（仅 Teaser 确缺实拍时）**：局部可调用拟真图像生成并抠图嵌入，须明确标为示意。
3. **呼吸间距与印刷可读性**：
   - 空间疏密有节奏、主次分明：既不挤成一团压字，也不留无意义的空壳大白带；
   - 按论文双栏通栏（约 `180mm`，画布如 `960×340–480 pt`）或单栏（约 `85mm`）直接定制 PPT 页面尺寸，**不在 16:9 空白页里随便画一块**；缩至真实论文栏宽后正文与公式清晰易读。
4. **科学保真与 100% 原生可编辑**：
   - 对齐论文六类对象（研究领域、科学问题、难点、解决理念、架构名、技术名n）与 Method 符号、残差/梯度/反馈路径、实测数据；缺失证据如实留空或询问作者，绝不编造；
   - 主架构模块、外框/分区、标题、标签、箭头尽量保持为 **PowerPoint 原生可编辑对象**（按语义命名形状），确保投稿前随时可在 PPT 中直接改字、微调位置与换色；复杂数学公式用 `scripts/latex_renderer.py` 输出 600 DPI 透明图元。

---

## 二、 构图完全自由 · 双轨实现路线（按需选用，绝不强套模板）

以下历史案例与构图分类仅为**灵感参考**，**绝不是必须套用的固定模具**——大胆根据论文核心创新设计最直观、最有记忆点的空间表达（开放式无框画布、非对称视觉重心、跨塔共享融合桥、环形闭环、悬浮条带、宏微观展开、优雅弧线/贝塞尔引导线、编辑杂志排版皆可自由发挥）：

- 灵感参考库（按需翻阅，自由混搭或打破）：[Teaser 灵感集](references/teaser-archetypes.md) · [Framework 灵感集](references/framework-archetypes.md) · [正文细分图灵感集](references/subfigure-archetypes.md) · [38张顶会逆向笔记](references/gallery-reverse-engineering.md) · [避坑红线](references/anti-patterns.md)

### 路线 A · 自由定制创作流（默认推荐 · 创意上限最高）
最适合发挥基座模型的前端布局与矢量美术能力：
1. **构思独特视觉叙事**：用 1 句话定清读者 5 秒内要懂的核心洞察，为本文核心创新设计最具辨识度的空间隐喻（如双流交汇、局部放大透视、开放式主干+Token 轨道、对比双轨+视觉焦点等）。
2. **自由编写定制 `python-pptx` 生成脚本**：用清晰的参数化变量管理对齐基准、留白呼吸与锚点，自由组合原生形状、曲线/正交箭头、无框排版、半透明遮罩/梯形桥、精致角标；需要复杂局部视觉/插画/热力图/图表时，直接用 **Python 矢量绘图、定制 SVG 或前端 HTML/SVG 渲染**为高精透明 PNG 无缝拼入原生 PPTX。
3. **随需复用工具积木**：直接调用 `scripts/latex_renderer.py`（公式）、`scripts/chart_renderer.py`（同色系迷你图）、`scripts/colorhunt_palette.py`（Color Hunt 搜色/适配）、`scripts/svg_visuals.py`（真实帧带/残影/高精科研矢量）与 `assets/academic_icons/`（按需点缀，克制使用）。

### 路线 B · 声明式快速搭建流（适合规整多栏阶段图 / 快速白模）
若当前图本身是清晰的多栏阶段流或作者希望先快速审阅结构白模，可选用 `scripts/layout_solver.py` → `scripts/build_pptx.py`（支持 `--wireframe` 白模模式），但**一旦发现 `hbox`/`vbox` 限制了构图创意，立即切回路线 A 自由定制**！

---

## 三、 敏捷工作流与视觉自检闭环

1. **信息核对（轻量化）**：通读论文 Abstract / Method / 实验表，确认核心主张、关键符号、真实图片路径与数据；若核心拓扑或实测数据有缺口先简短向作者确认，不强制走繁琐的多轮选图官僚流程（仅在作者要求先看白模或比较配色时暂停确认）。
2. **创作与编译**：按路线 A（或路线 B）生成 100% 原生可编辑 `.pptx`。
3. **真渲染 + 肉眼审美精修（核心闭环，最多 3 轮）**：
   每次生成 `.pptx` 后，调用 `scripts/visual_qa.py` 通过本机 PowerPoint COM（或 LibreOffice）导出 2400px 高清 `slide-1.png` 与 `paper-preview-180mm.png`：
   ```powershell
   python scripts/visual_qa.py --pptx work/figure.pptx --out-dir work/qa_r1
   ```
   - **脚本只拦真硬伤**：文本溢出截断、亮艳荧光/重暗泥色违例、明显重叠穿字；不再用死板的框型/徽标/留白硬规则否决优秀创意构图。
   - **亲自看图做高级审美判断**：直接读取 `slide-1.png` 和 `paper-preview-180mm.png`，像顶会艺术总监一样审视——视觉焦点够不够突出？有没有多余方框可以去掉让画面更通透？连接关系顺不顺眼？呼吸间距舒不舒服？缩到论文栏宽清不清晰？发现瑕疵立即定向微调，直至惊艳。

---

## 四、 交付与工具速查

- **默认交付**：原生可编辑 `.pptx` + 高清 `slide-1.png` / 紧裁 `content-1.png` + `paper-preview-180mm.png`（需要排版时附矢量 PDF）；图注（Caption）精炼补充因果关系与实验范围，不复读图内标签。

| 能力 | 工具 / 资产 |
| --- | --- |
| Color Hunt 搜色与大地色板 | `scripts/colorhunt_palette.py` · [palettes.json](references/palettes.json) · [色卡预览](assets/palettes_preview.png) |
| 600 DPI 透明 LaTeX 公式 | `scripts/latex_renderer.py`（STIX + 本地 `pdflatex` 自动切换） |
| 同色系迷你图表（柱/线/雷达/甘特） | `scripts/chart_renderer.py` |
| 真实帧带/残影合成 & 科研矢量参考 | `scripts/svg_visuals.py` · [预览](assets/svg_motifs_preview.png) |
| 可选声明式快速布局与编译 | `scripts/layout_solver.py` · `scripts/build_pptx.py`（非强制） |
| PowerPoint 渲染与缺陷质检 | `scripts/visual_qa.py` · `scripts/render_reference.ps1` |
| 细线状态微图标（按需克制使用） | [assets/academic_icons/](assets/academic_icons/preview.png) |
| 视觉与避坑参考 | [视觉美学指南](references/visual-system.md) · [避坑红线](references/anti-patterns.md) · [选色指南](references/color-selection.md) |
