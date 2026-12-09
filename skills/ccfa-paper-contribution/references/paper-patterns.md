# 论文结构参照

以下为原文贡献分工的归纳，不是逐句复制。参照用于区分整体贡献与技术增量，模板中的具体名称和作用仍须来自当前论文。

## E2E-MFD 的三项分工

来源为 [E2E-MFD 原文](<F:/Mirror/Zstore/storage/8WTCQ6K5/Zhang 等 - 2025 - E2E-MFD Towards End-to-End Synchronous Multimodal Fusion Detection.pdf>) 第 2 页的贡献段。正文首页标注 NeurIPS 2024。

| 原文贡献层级 | 对统一模板的作用 |
| --- | --- |
| E2E-MFD 的同步联合学习框架 | 整体架构条应提炼学习方式的变化 |
| GMTA 对任务影响的评估与共享优化 | 技术条应说明具体机制及其作用 |
| 图像融合与目标检测实验 | 末项用于说明验证范围和所支持的能力 |

原文引言还介绍 ORPPT 与 CFDP，但贡献列表没有要求将所有技术逐项列出。这支持按独立增量选择条目，而非把 Method 的组件目录复制为贡献。

## MoDeVLA 的分析驱动分工

来源为 [MoDeVLA 原文](<F:/Mirror/Zstore/storage/ZREEPKND/Xie 等 - 2026 - Towards Efficient Embodied Reasoning Mixture-of-Depth Compute Allocation for Vision-Language-Action.pdf>) 第 2 页的贡献列表，原文标注 KDD 2026。

| 原文贡献层级 | 对统一模板的作用 |
| --- | --- |
| Effective-Edge Flow 分析技术 | 分析工具可以构成独立技术贡献 |
| 深度不对称的分析发现 | 发现具有独立增量时可以单列，并为架构提供依据 |
| MoDeVLA 与 Mixture-of-Depth Conditioning | 架构条承接分析发现并说明实现方式 |
| 实际机器人任务验证 | 末项支撑实际应用能力 |

该案例说明架构不必永远排在第一条。原文贡献包含性能数字，当前模板默认采用定性实验条，因此只学习其贡献关系，不照搬原文的数字安排或排版。

## 使用边界

来源中的条目长度不必相等，也不能据此推断全部会议具有同一种格式。新论文若没有对应分析发现，不得为了凑四条而拆分同一技术。分词收尾按当前偏好补充具体作用，不给原文添加不存在的研究结论。
