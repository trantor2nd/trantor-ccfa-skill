# 按项目选择清新矿物质色板（V2）

本指南约束新项目的配色策略，目标是在保留 CCF-A 学术严谨感的同时，严格满足**「有质感的简约清新、零重色、零撞色、零亮艳」**的审美边界。

---

## 1. 六套内置 Color Hunt Earth 大地色板（可直接点名启用）

灵感与原始四色核心全部精选自 [Color Hunt · Earth](https://colorhunt.co/palettes/earth)（3,000–12,000+ 赞热门自然大地色），经学术印刷可读性适配后保留有机温润底色与高质感深描边。查看可视化色卡：[色板总览预览](../assets/palettes_preview.png) · 机器可读定义：[palettes.json](palettes.json)。

| 色板 ID | 名称与风格 | Color Hunt 原始四色 | 适用场景 |
| --- | --- | --- | --- |
| `earth_sage_sand`（默认旗舰） | 桉树绿与暖砂岩 | `#5D866C · #C2A68C · #E6D8C3 · #F5F5F0` | 通用 VLA、世界模型、多阶段主流程（北欧清雅画廊感） |
| `earth_slate_olive` | 峡湾岩蓝与橄榄芽 | `#313647 · #435663 · #A3B087 · #FFF8D4` | 高权威编辑风、RL/算法主图、沉稳对比架构 |
| `earth_eucalyptus_mist` | 雾感尤加利与象牙苔 | `#819A91 · #A7C1A8 · #D1D8BE · #EEEFE0` | 超清新同色系植物调，零色彩冲突，适合高密度多模块图 |
| `earth_fjord_oat` | 雾蓝峡湾与燕麦木 | `#9BB4C0 · #E1D0B3 · #A18D6D · #703B3B` | 需要冷雾蓝骨架但拒绝冰冷电子蓝的冷暖平衡架构 |
| `earth_linen_taupe` | 瓷白亚麻与羊绒褐 | `#F9F8F6 · #EFE9E3 · #D9CFC7 · #C9B59C` | Color Hunt #1 爆款（12k 赞），极简静奢编辑风 Teaser |
| `earth_sage_terracotta` | 鼠尾草、柔陶与奶油亚麻 | `#A8BBA3 · #F7F4EA · #EBD9D1 · #B87C4C` | 温润鲜活的植物陶土调，适合多模态/具身 Teaser 与细分图 |

---

## 2. Color Hunt 实时搜色与一键学术适配（内置工具）

当作者希望探索内置 6 套之外的新配色，或指定特定氛围关键词（如 `earth`、`sage`、`vintage`、`pastel`、`nature`、`coffee`、`grey`、`warm`、`cold`、`winter`、`teal`、`beige`）时，直接调用 `scripts/colorhunt_palette.py` 实时检索 [Color Hunt](https://colorhunt.co/palettes/earth)：

1. **实时搜索 + 自动过滤重色/撞色/亮艳色 + 生成可视化候选卡**：
   ```powershell
   python scripts/colorhunt_palette.py search --tag earth --sort popular --top 6 --preview work/colorhunt_candidates.png --json work/colorhunt_candidates.json
   ```
   - 脚本自动过滤高饱和荧光色（`S > 0.68`）、沉重暗泥色（≥2 个低明度重色）与高饱和互补撞色，仅保留清新考究的高赞候选，并同步展示「Color Hunt 原四色条 + 学术化五角色预览卡（A–F）」供作者挑选。
   - 若网络受限无法直连接口，可改由浏览器访问 `https://colorhunt.co/palettes/<tag>` 人工选定 4 个 HEX 后走第 2 步适配。
2. **将任意 4 个 Color Hunt HEX 一键转化为 CCF-A 角色色板**：
   ```powershell
   # 保存为当前项目独立色板（在 figure_spec.json 中用 "palette_file": "work/project_palette.json" 引用）
   python scripts/colorhunt_palette.py adapt --colors "#5D866C,#C2A68C,#E6D8C3,#F5F5F0" --id my_earth --out work/project_palette.json

   # 或加 --register 永久注册进 references/palettes.json 供后续项目复用
   python scripts/colorhunt_palette.py adapt --colors "#5D866C,#C2A68C,#E6D8C3,#F5F5F0" --id my_earth --register
   ```

---

## 3. 选色铁律与硬性护栏

1. **先映射语义角色，再填色**：
   - `primary`：主模型 / 核心创新通路
   - `secondary`：次体 / 协同专家 / 记忆与状态
   - `accent`：局部关键变化 / 训练目标 / 涨点徽章（严格克制面积）
   - `neutral`：基线对比 / 常规算子（Norm、MLP、Encoder）/ 辅助背景
   - `highlight`：仅在需要第 3 个轻微区分或对比痛点时使用（柔和灰陶/淡樱，禁用刺眼大红）
2. **饱和度与明度铁律**：
   - 大面积模块填充必须低饱和高明度（`HSV S ≤ 0.22, V ≥ 0.88`）；
   - 边框采用同色系加深描边（`1.0–1.5 pt`），文字采用深炭灰 `#26303B` 或同色系深墨；
   - 整图鲜艳像素（`S > 0.55`，不含真机照片）必须 **≤ 1.5%**，非白彩色区平均饱和度 **≤ 0.26**（由 `visual_qa.py` Gate 4 自动校验）。
3. **跨图一致性与图表同源**：
   - 同篇论文的 Teaser、Framework、Sub-Figure 共享同一色板与模块颜色身份；
   - 所有迷你柱图、雷达图、折线图必须调用 `chart_renderer.py` 读取同一色板的 `chart_series`，严禁混入默认亮色图表。
4. **局部修图与配色对比**：
   - 已有明确选定色板时直接沿用；
   - 方向未定时，在同一白模/代表性构图上快速渲染 A / B 两套差异色板（如 `glacier_sage` vs. `periwinkle_apricot`）供作者二选一，不靠空口描述选色。
