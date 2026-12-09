# 已核实的机制案例

核验日期为 2026 年 10 月 19 日。以下原始图页已经实际渲染查看，并结合图注与方法核对。它们是有来源的起点，不是所有论文必须遵守的统一图形标准。当前方法的版本与接口仍须单独确认。论文截图只供研究，最终用可编辑图元按用户模板重新组织。

## MoT 的模态参数与联合运算

来源为 [Mixture of Transformers 原论文](https://arxiv.org/html/2411.04996v2)，v2 PDF 第 8 页 Figure 3，页眉标明 TMLR 2025。它不是 CCF A 会议论文。此处 MoT 指该论文的 Mixture of Transformers，其他同名缩写不适用。

原图用模态颜色对应 token 与参数分区，中间横条表示联合 attention。模态专用部分包括投影参数、归一化和 FFN。可以借用这种分区与联合算子的组织，避免将 token 间每一条关系都画成跨区箭头。

禁止凭名称加入 learned top-k router，也不能把多个模态画成完全隔离的模型。全序列 attention 不等于所有位置都无掩码双向可见，具体访问规则跟随目标方法。图中自回归与扩散属于不同设置，不能把两者机械串联为统一流水线。

## VLMo 用于比较参数共享边界

来源为 [VLMo 正式论文](https://proceedings.neurips.cc/paper_files/paper/2022/file/d46662aa53e78a62afd980a29e0c37ed-Paper-Conference.pdf)，NeurIPS 2022，PDF 第 3 页 Figure 1。此项是相关架构对照，不是 MoT 的同义例子。

图中共享的 self-attention 与不同 FFN 专家分开显示，局部残差和重复次数保留 Transformer 身份。应借鉴明确参数归属的方式，不能把 VLMo 的共享 attention 参数直接搬到 MoT，也不能因都出现专家一词就补入相同 gating。

## DiT 的采样过程与网络骨架

来源为 [DiT 原论文 v2](https://arxiv.org/abs/2212.09748v2)，PDF 第 3 页 Figure 3；会议身份由 [作者页面](https://www.wpeebles.com/DiT) 确认为 ICCV 2023。

原图把整体骨架与一个局部 block 展开放在一起。含噪 latent 经过 patchify、重复 DiT block，再经过归一化及输出变换。时间步与类别条件进入对应分支。图中并排比较 adaLN-Zero、cross-attention 及 in-context 条件方式，不能将它们误画成串联的必经步骤。

用于当前方法时选择实际采用的 block，保留相应的条件接口与残差关系。Diffusion 不等于 U-Net，也不等于必须采用 DiT。若图要解释迭代采样，应在骨架外明确状态更新，不能把网络深度当成扩散时间。原图的噪声和方差输出也不能不加核对就移植到采用其他预测目标的工作。

## DDPM 的前向过程与生成方向

来源为 [Denoising Diffusion Probabilistic Models](https://proceedings.neurips.cc/paper/2020/file/4c5bcfec8584af0d967f1ab10179ca4b-Paper.pdf)，NeurIPS 2020，PDF 第 2 页 Figure 2。实际视觉核验使用同文的 [作者 arXiv 版本](https://arxiv.org/abs/2006.11239)。

原图沿一条状态链从 x_T 推进到 x_0，以局部逆向边区分固定加噪过程与学习的生成过程。这里表达的是概率过程，不能把状态结点误当成不同网络层。噪声与图像缩略图帮助识别状态，但不能代替转移关系。

在当前图中保留生成方向及时间索引，若需要展示训练加噪则另设短正交通道。原图的局部弧线不沿用为数据流样式。条件输入和预测参数化由当前方法补充核对，不因为画 DDPM 就强制添加原文没有的条件分支，也不把多步过程变成无依据的一次映射。

## 跨论文借鉴的边界

这些例子支持按机制分离参数角色、区分骨架与生成过程，并用局部展开解释关键更新。它们不支持统一采用某种颜色或某个固定轮廓。将此处的多篇对照写成学术界统一标准会夸大证据。

画法选择由当前方法材料约束。原论文用了斜箭头或回环时，在 CCFA 版本中改排为短横竖连接，保留真实计算关系。不能将原图的复杂笔触作为违反当前连线规范的理由。
