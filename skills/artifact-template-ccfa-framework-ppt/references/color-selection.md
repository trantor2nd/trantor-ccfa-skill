# 按项目选择大地色板与 4 阶明度体系（V3.2）

本指南配合 [palettes.json](palettes.json) 与 [色板印刷样卡](../assets/palettes_preview.png) 使用，目标是让论文图既保持**简约清新、零重色零撞色零亮艳**，又能通过**4 阶明度阶梯**彻底杜绝“转成黑白灰度后一片死灰”的 AI 味。

---

## 1. 六套内置 Color Hunt Earth 大地色板

全部精选自 [Color Hunt · Earth](https://colorhunt.co/palettes/earth)（3,000–12,000+ 赞），所有浅底角色均锁定**纯黑文字（`#000000`/`#111111`）**，深底锚点锁定**纯白文字（`#FFFFFF`）**：

| 色板 ID | 名称与色相环关系 | Color Hunt 原始四色 | 适用场景 |
| --- | --- | --- | --- |
| `earth_sage_sand`（默认） | 桉树绿与暖砂岩（分裂互补大地色） | `#5D866C · #C2A68C · #E6D8C3 · #F5F5F0` | 通用 VLA、世界模型、多阶段主流程 |
| `earth_slate_olive` | 峡湾岩蓝与橄榄芽（冷暖邻近大地色） | `#313647 · #435663 · #A3B087 · #FFF8D4` | 高稳重度学术编辑风、RL/算法主图 |
| `earth_eucalyptus_mist` | 雾感尤加利与象牙苔（邻近植物色） | `#819A91 · #A7C1A8 · #D1D8BE · #EEEFE0` | 零色彩摩擦、适合高密度多模块图 |
| `earth_fjord_oat` | 雾蓝峡湾与燕麦木（冷暖分裂互补） | `#9BB4C0 · #E1D0B3 · #A18D6D · #703B3B` | 需冷雾蓝主干又拒绝冰冷电子蓝的架构 |
| `earth_linen_taupe` | 瓷白亚麻与羊绒褐（单色暖调+单冷点缀） | `#F9F8F6 · #EFE9E3 · #D9CFC7 · #C9B59C` | 极简静奢编辑杂志风 Teaser |
| `earth_sage_terracotta` | 鼠尾草、柔陶与奶油亚麻（分裂互补陶土） | `#A8BBA3 · #F7F4EA · #EBD9D1 · #B87C4C` | 温润鲜活的多模态与具身任务图 |

---

## 2. Color Hunt 实时搜色与一键学术适配

想探索内置 6 套之外的色系（如 `earth`、`sage`、`vintage`、`pastel`、`nature`、`coffee`、`grey`、`warm`、`cold`、`teal`、`beige`）时，直接运行：

```powershell
# 实时抓取并自动滤除荧光色、双暗泥色与生硬撞色，生成带 4 阶明度的对比样卡
python scripts/colorhunt_palette.py search --tag sage --sort popular --top 6 --preview work/colorhunt_candidates.png

# 将任意 4 个 Color Hunt HEX 一键适配为 4 阶明度学术色板
python scripts/colorhunt_palette.py adapt --colors "#5D866C,#C2A68C,#E6D8C3,#F5F5F0" --id my_earth --out work/project_palette.json
```

---

## 3. 色彩三要素分工与 4 阶明度法则（破除等明度马卡龙死灰）

- **色相（Hue）**区分模块/Token 类型，优先邻近色或分裂互补色；**绝不平铺 5 种等明度马卡龙浅色**。
- **饱和度（Saturation）与明度（Value）**拉开清晰的 4 阶视觉权重（在 `grayscale-audit.png` 黑白灰度下依然主次分明）：
  1. **`neutral`（白 / 极浅灰）**：常规已知模块（Vision Encoder、LLM 等），退居背景；
  2. **`stone` / `primary`（柔和浅洗底）**：次级分组区域或无边框轻盈底托；
  3. **`hero`（中浅明度 + 清晰深边）**：**本文核心创新算法/机制主角**，明度明显压低一档、饱和度略高一档，一眼锁死视觉焦点；
  4. **`deep_anchor`（偏低明度大地实色 + 纯白字）**：仅用于小面积实体 Token 块、紧凑核心算子或柱图主系列，压稳整图重心而不显沉重。
- **文字极简原则**：浅底用纯黑 `#000000`/`#111111`，深底用纯白 `#FFFFFF`；严禁彩色花字与淡灰小字。
- **跨图一致与图表同源**：同篇论文的 Teaser、Framework、Sub-Figure 与所有迷你图表共享同一色板；方向未定时可在同构图上快速比较两套色板（如 `earth_sage_sand` vs. `earth_slate_olive`）供作者选择。
