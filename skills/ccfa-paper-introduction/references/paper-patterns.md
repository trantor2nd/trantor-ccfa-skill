# 论文结构参照

这些参照说明六类对象如何容纳真实论文的叙述关系。以下为对原文的归纳，不是原文逐句模板，也不表示来源完全遵守当前写作偏好。篇幅表是个人配置，不以这些案例证明会议官方要求。

## E2E-MFD

来源为 [E2E-MFD 原文](<F:/Mirror/Zstore/storage/8WTCQ6K5/Zhang 等 - 2025 - E2E-MFD Towards End-to-End Synchronous Multimodal Fusion Detection.pdf>) 第 1 至 2 页的引言。文件名包含 2025，正文首页标注 NeurIPS 2024，以原文标注识别会议。

| 对象或关系 | 可学习的组织方式 |
| --- | --- |
| 解决理念 | 以同步联合优化组织图像融合与目标检测 |
| 架构名 | E2E-MFD 承载总体方案 |
| 技术名n | ORPPT 与 CFDP 处理不同粒度的信息，GMTA 处理共享部分的优化 |
| 故事性 | 表征设计和优化技术共同落实联合学习，不要求所有技术形成单一串行链 |

写入本模板时，第一段先明确所研究的客观现象，第二段解释难点与联合学习思路，第三段展开实际架构。原文包含的已有方法比较可以按需要提供文献依据，不必作为固定的第二段结构。

## MoDeVLA

来源为 [MoDeVLA 原文](<F:/Mirror/Zstore/storage/ZREEPKND/Xie 等 - 2026 - Towards Efficient Embodied Reasoning Mixture-of-Depth Compute Allocation for Vision-Language-Action.pdf>) 第 2 页的引言，原文标注 KDD 2026。

| 对象或关系 | 可学习的组织方式 |
| --- | --- |
| 解决理念 | 在减少计算时保留对动作控制有用的信息 |
| 分析技术 | Effective-Edge Flow 分析不同深度的交互贡献 |
| 分析与架构 | 深度不对称的分析认识为计算分配提供依据 |
| 架构与实现技术 | MoDeVLA 通过 Mixture-of-Depth Conditioning 实现计算分配 |

该案例支持分析技术先于架构出现。不能把分析工具写成部署时每步运行的组件。原文在引言末尾加入实验概述，本模板默认收在技术陈述处，只有用户要求时才采用实验概述选项。

## 参考的边界

参考论文提供组织关系，不提供新论文可直接复用的机制、命名或结果。原文的词数、段数和标点可以不同于当前配置。引用原文观点时核对具体段落；当前材料没有对应分析时不要套用分析驱动版。
