# trantor-ccfa-skill

一套面向 **CCF-A 顶会论文（CVPR / NeurIPS / ICML / ACL / RSS / CoRL / KDD 等）** 的完整 Agent Skill 工作流套件，以统一的**「六类核心对象 + 故事性主线」**串联研究选题、摘要、引言、贡献列表与 **100% 原生可编辑 PowerPoint 科研绘图**。

> 本仓库包含以下 5 个 CCF-A 核心技能（已按发布范围排除 `ccf-rebuttal`）。

---

## 技能总览（Skill Suite）

| 技能目录 | 核心职责 | 关键产出 |
| --- | --- | --- |
| [`skills/ccf-a-idea`](skills/ccf-a-idea/SKILL.md) | 研究选题打磨与问题链构建 | 统一六类对象（研究领域、科学问题、难点、解决理念、架构名、技术名n）、文献边界核验与验证路径 |
| [`skills/ccfa-paper-abstract`](skills/ccfa-paper-abstract/SKILL.md) | CCF-A 英文单段摘要起草与压缩 | 严格承接六类对象与架构/技术命名的单段英文摘要 |
| [`skills/ccfa-paper-introduction`](skills/ccfa-paper-introduction/SKILL.md) | CCF-A 三段式英文引言撰写与对齐 | 展开科学问题、难点、解决理念与技术主线的三段式引言 |
| [`skills/ccfa-paper-contribution`](skills/ccfa-paper-contribution/SKILL.md) | CCF-A 贡献列表提炼 | 3–4 条英文贡献列表（支持 Markdown / LaTeX `enumerate` 模板） |
| [`skills/artifact-template-ccfa-framework-ppt`](skills/artifact-template-ccfa-framework-ppt/SKILL.md) | **CCF-A 原生可编辑 PPTX 科研绘图（V3.2 深度去 AI 味与明度层级架构）** | 只守高审美与科学底线，彻底解除死板模板牢笼，释放基座模型自由构图与前端/SVG 创意，覆盖 Teaser、Framework 与正文细分图 |

---

## 核心亮点：`artifact-template-ccfa-framework-ppt`（V3.2 深度去 AI 味与明度层级架构）

核心理念：**「破除三大 AI 味本质病灶（结构均质化 / 无效小字平铺 / 灰度明度扁平）+ 零构图牢笼 + 100% 原生可编辑交付」**：

- **铁腕去 AI 味（封杀 SaaS/网页卡片套路）**：严禁大方框右上角贴数值小方框、标题下通栏 `<hr>` 横线、左小字右大数 KPI 卡片、特粗黑体与淡色防御性小字；文字统一纯黑/纯白 + 单级标准加粗，有框与无边框圆角矩形灵活搭配，严禁粗糙简笔画 SVG。

- **双轨自由构图（拒绝死板模板牢笼）**：默认推荐**自由定制创作流**——直接发挥基座模型在视觉设计、开放式无框画布、贝塞尔曲线、非对称焦点与前端 SVG/Python 矢量上的全部创造力，编写参数化 `python-pptx` 生成原生可编辑科研图；同时保留可选的声明式布局求解器（`layout_solver.py` + `build_pptx.py`）用于规整多栏图或快速白模。
- **Color Hunt 大地色学术色板 + 实时搜色**：内置 6 套精选自 [Color Hunt · Earth](https://colorhunt.co/palettes/earth) 的低饱和高质感色板，并附 `scripts/colorhunt_palette.py` 支持按任意标签（`earth` / `sage` / `vintage` / `pastel` 等）实时搜色、自动剔除重色/亮艳/撞色并一键适配为学术色板。
- **真实可视化绝对优先 + 出版级科研矢量**：绝对优先嵌入真实观测帧/热力图/点云/轨迹（附 `filmstrip` / `ghost-overlay` 真实帧合成工具）；抽象数学/物理机制鼓励用 Python/SVG 绘制高密度出版级矢量（参见 `scripts/svg_visuals.py`），严禁简笔画涂鸦。
- **无布局耦合的真渲染质检**：`scripts/visual_qa.py` 支持任意自由编写的 `.pptx`，自动通过本机 PowerPoint COM（或 LibreOffice）导出 2400px 高清图、`grayscale-audit.png` 黑白灰度层次检验图与 180mm 印刷缩图（配合 4 阶明度大地色板，杜绝转黑白后一片死灰），只拦真硬伤（文字溢出/极小字/亮艳重暗色违例），把高级构图美感与创意精修交由模型亲眼看图完成。

### 内置 Color Hunt 大地色板预览

![Color Hunt Earth Academic Palettes](skills/artifact-template-ccfa-framework-ppt/assets/palettes_preview.png)

### 高精度科研矢量与统一细线学术图标

| 出版级科研计算矢量原语（`scripts/svg_visuals.py`） | 统一细线状态徽标（`assets/academic_icons/`） |
| :---: | :---: |
| ![Scientific SVG Motifs](skills/artifact-template-ccfa-framework-ppt/assets/svg_motifs_preview.png) | ![Academic Icons](skills/artifact-template-ccfa-framework-ppt/assets/academic_icons/preview.png) |

---

## 快速安装与使用

### 1. 安装到 Agent Skills 目录

**Windows PowerShell：**
```powershell
git clone https://github.com/trantor2nd/trantor-ccfa-skill.git
Copy-Item -Recurse -Force trantor-ccfa-skill\skills\* "$HOME\.gemini\config\skills\"
```

**macOS / Linux：**
```bash
git clone https://github.com/trantor2nd/trantor-ccfa-skill.git
mkdir -p ~/.gemini/config/skills
cp -r trantor-ccfa-skill/skills/* ~/.gemini/config/skills/
```

### 2. PPT 科研绘图脚本依赖

文字写作类 4 个技能开箱即用，无需额外依赖；`artifact-template-ccfa-framework-ppt` 的 Python 工具积木需要：

```bash
pip install python-pptx matplotlib pillow numpy
```

可选渲染环境（用于自动导出高清图与复杂多行 LaTeX 公式）：
- **Windows**：已安装 Microsoft PowerPoint（通过 `scripts/render_reference.ps1` 原生 COM 渲染，字体与箭头 100% 保真）
- **Linux / macOS**：LibreOffice (`soffice`) + `pdftoppm`
- **复杂公式（可选）**：TeX Live (`pdflatex` + `pdftoppm`)；未安装时自动无缝回退至 `matplotlib` STIX 600 DPI 渲染

### 3. 绘图工具链常用命令

```bash
# 1) 实时从 Color Hunt 搜色并自动滤除重色/撞色
python skills/artifact-template-ccfa-framework-ppt/scripts/colorhunt_palette.py search --tag earth --top 6 --preview work/candidates.png

# 2) 渲染任意原生 PPTX 高清图 + 180mm 印刷缩图 + 缺陷自检（无布局耦合）
python skills/artifact-template-ccfa-framework-ppt/scripts/visual_qa.py --pptx work/figure.pptx --out-dir work/qa_out

# 3) （可选）若采用声明式快速搭建路线
python skills/artifact-template-ccfa-framework-ppt/scripts/layout_solver.py --spec work/figure_spec.json --out work/layout_solved.json
python skills/artifact-template-ccfa-framework-ppt/scripts/build_pptx.py --layout work/layout_solved.json --out work/figure.pptx
```

---

## 推荐协作串联顺序

```text
ccf-a-idea (锁定六类对象与故事主线)
   ├──▶ ccfa-paper-abstract (英文单段摘要)
   ├──▶ ccfa-paper-introduction (三段式引言)
   ├──▶ ccfa-paper-contribution (贡献列表)
   └──▶ artifact-template-ccfa-framework-ppt (Teaser / Framework / 正文细分图)
```
