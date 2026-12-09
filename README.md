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
| [`skills/artifact-template-ccfa-framework-ppt`](skills/artifact-template-ccfa-framework-ppt/SKILL.md) | **CCF-A 原生可编辑 PPTX 科研绘图（V2）** | 覆盖 **Teaser（T1–T5）**、**Framework（F1–F6）** 与 **正文细分图（S1–S5）** 的全链路工程编译与五门禁自检 |

---

## 核心亮点：`artifact-template-ccfa-framework-ppt`（V2 清新大地色架构）

放弃端到端 AI 生图抽卡，采用**「六维信息锁定 → 16 套顶会逆向配方卡 → 确定性布局求解 → 原生可编辑 PPTX 编译 → PowerPoint 渲染五门禁闭环」**：

- **100% 原生可编辑**：圆角模块、建筑感外框、Token 轨道条、权值矩阵、微透明梯形放大桥与正交小号箭头全部生成为原生 PowerPoint 矢量对象，投稿前在 PPT 里点两下即可改字调框。
- **Color Hunt 大地色学术色板 + 实时搜色**：内置 6 套精选自 [Color Hunt · Earth](https://colorhunt.co/palettes/earth) 的低饱和高质感色板，并附 `scripts/colorhunt_palette.py` 支持按任意标签（`earth` / `sage` / `vintage` / `pastel` 等）实时搜色、自动剔除重色/亮艳/撞色并一键适配为学术色板。
- **真实可视化优先 + 出版级科研矢量**：绝对优先嵌入真实观测帧/热力图/轨迹（附 `filmstrip` / `ghost-overlay` 真实帧合成工具）；对抽象数学/物理机制提供 `scripts/svg_visuals.py` 程序化矢量引擎（连续流场、3D 高斯点云、12×12 注意力热力图、蒙特卡洛轨迹束等，同步输出 `.svg` 与 600 DPI `.png`）。
- **呼吸间距双界门禁与 5 项 Visual QA**：`scripts/visual_qa.py` 自动检测字号预算（≤4 档）、零重叠穿模、容器尾空洞/过紧（呼吸间距 8–14pt 黄金区间）、鲜艳度饱和度红线及元素保真度。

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

文字写作类 4 个技能开箱即用，无需额外依赖；`artifact-template-ccfa-framework-ppt` 的 Python 工程流水线需要：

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

# 2) 确定性布局求解（含呼吸间距与空壳预检）
python skills/artifact-template-ccfa-framework-ppt/scripts/layout_solver.py --spec work/figure_spec.json --out work/layout_solved.json

# 3) 编译为 100% 原生可编辑 PPTX（加 --wireframe 可先出黑细边白模）
python skills/artifact-template-ccfa-framework-ppt/scripts/build_pptx.py --layout work/layout_solved.json --out work/figure.pptx

# 4) 渲染高清 PNG + 180mm 印刷缩图 + 5 项硬性门禁质检
python skills/artifact-template-ccfa-framework-ppt/scripts/visual_qa.py --pptx work/figure.pptx --layout work/layout_solved.json --out-dir work/qa_out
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
