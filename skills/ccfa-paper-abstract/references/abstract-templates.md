# 摘要模板

六个内容块分别承担领域价值、科学问题与难点、解决理念、架构、技术展开、实验结果的功能。第一句正面引入，第二句才用 `However,` 转入领域或任务层面的核心障碍。

## 会议篇幅

按英文可见正文的含空格字符数计量，连续空白归一为一个空格。排除标题、LaTeX 命令与引用标记。下表沿用原 skill 的个人篇幅配置，不是官方会议限制。用户指定长度及适用投稿限制优先。

| 会议 | 字符数 |
| --- | --- |
| KDD、MM | 1200 至 1550 |
| CVPR、ICCV | 1550 至 1650 |
| ICLR、NeurIPS | 1050 至 1200 |
| ICML、ACL | 1400 至 1600 |
| AAAI | 1150 至 1350 |

不要从会议名称推断必须使用哪些技术词汇或叙述模式。中文摘要不直接套用这些英文字符范围。会议未知时使用用户长度；两者都未知时先按结构起草。

## 标准版

单个自然段，技术句数按实际内容配置。设技术展开需要 T 句，解决理念与架构各一句时，完整摘要为 T 加 5 句。这个关系用于检查分配，不规定 T 的统一取值。先选总预算，各块实际分配合计为 100%，不能分别取区间上限后相加。

| 内容块 | 功能 | 篇幅范围 | 默认句数 | 句式参考 |
| --- | --- | --- | --- | --- |
| 【内容1】 | 领域的重要性或潜力 | 10% 至 15% | 1 | `[RESEARCH_AREA] is crucial for [APPLICATION].` |
| 【内容2】 | 核心障碍及必要的直观解释 | 起始 10% 至 15%，讲清即可，不补细节凑比例 | 1 | `However, [OBSERVABLE_PHENOMENON] makes it difficult to [DOMAIN_GOAL].` |
| 【内容3】 | 解决理念 | 10% 至 15% | 1 | `To address this challenge, we [CORE_INTERVENTION] to [PURPOSE].` |
| 【内容4】 | 架构名及整体作用 | 10% 至 15% | 1 | `We propose [ARCHITECTURE], a [CATEGORY] that [CORE_FUNCTION].` |
| 【内容5】 | 技术名n如何以核心机制落实理念 | 起始 25% 至 35%，随主线调整 | 按必要陈述分配 T 句 | `[TECHNIQUE] [CORE_MECHANISM], allowing [DIRECT_EFFECT_ON_THE_CHALLENGE].` |
| 【内容6】 | 实验结果与能力收尾 | 15% 至 20% | 1 | `Experiments on [DATA] show [RESULT], highlighting [SUPPORTED_CAPABILITY].` |

可行起始比例为 10%、15%、12%、13%、32% 与 18%。【内容3】讲总体思路，【内容4】绑定架构身份，避免重复介绍。【内容5】选出足以说明核心改变的机制，解释它们怎样回应同一问题，不要求全部模块或内部步骤出现。先按主文件的信息取舍规则筛选，再填写关系句式。

这些比例是分配起点。合并理念与架构后释放的篇幅可转给必要技术关系，仍须为结果预留空间。结果未提供时通常先留出约 15% 至 20% 的预算，不用占位说明补满字符数，也不扩写技术细节消耗这部分空间。

首句还可用 `[RESEARCH_AREA] plays an important role in [APPLICATION].` 或 `[RESEARCH_SUBJECT] has shown strong potential for [APPLICATION].` 根据主语调整单复数。首句不提前转入问题，第二句不退回纯背景。

【内容2】也可填写 `However, [DOMAIN_GOAL_AS_GERUND] remains challenging because [TASK_LEVEL_CAUSE].` 目标用动名词短语，原因用完整从句。两种句式择一，不叠加成多条困难。填写的是读者未见方法也能理解的目标和障碍，不是本文内部模块需要执行的操作。科学问题与难点可以压缩成一条直观因果关系，无需覆盖对象输入中的每项机制解释。各版本均遵循主文件的开头规则。

结果句的收尾与结果属于同一句。收尾说明具体能力，不独立写成以逗号开头的残句，也不机械限定为 5 至 12 个词。

## 紧凑版

将【内容3】与【内容4】合并，其他内容功能不变。技术展开为 T 句时，完整摘要为 T 加 4 句。若合并句本身过长，应拆开使用标准版，而非强行保持紧凑版。

`To address this challenge, we propose [ARCHITECTURE], a [CATEGORY] that [SOLUTION_IDEA].`

合并后重新分配篇幅，避免句子过长。不在下一句再次介绍同一架构。是否紧凑取决于内容与预算，不由会议名称强制决定。

## 分析驱动版

分析技术及其所得认识可以先于架构出现，主要实现技术仍由架构引出。下面给出功能顺序，实际句数按分析与实现关系确定。

| 顺序 | 内容 | 句式参考 |
| --- | --- | --- |
| 1 | 领域的重要性或潜力 | 与标准版首句相同 |
| 2 | 核心障碍及必要的直观解释 | 与标准版第二句相同 |
| 3 | 解决理念 | `To address this challenge, we [CORE_INTERVENTION].` |
| 4 | 命名分析技术并说明分析对象 | `We introduce [ANALYSIS_TECHNIQUE] to [MEASURE_OR_ANALYZE].` |
| 5 | 分析所得的关键认识 | `This analysis reveals [FINDING].` |
| 6 | 架构及落实发现的核心改变 | `Building on this finding, we propose [ARCHITECTURE], which [CORE_CHANGE].` |
| 7 | 实验结果与能力收尾 | `Experiments on [DATA] show [RESULT], demonstrating [CAPABILITY].` |

第 6 步可以拆开介绍架构与实现技术。分析技术与实现技术都属于技术对象，其篇幅按当前主线重新分配，不用固定总句数约束必要拆句。只有材料包含对应分析及发现时才选此版，普通方案不为套模板增加分析过程。

## 可变技术块

先选择理解创新所必需的机制，不把对象属性逐项填入。下面的片段用于说明作用与关系，既不是技术清单，也不是需要逐步执行的流程模板。内部组件、条件和产出只有支撑核心改变时才展开。回指内容必须已经出现。

需要先说明一项技术如何回应难点，再引出学习或互补机制时，可填写下面的概念层片段。

```text
Specifically, [技术名1] [核心改变谓语], allowing [对前述难点的直接作用]. To [解决理念.接续目标], we introduce [技术名2], which [支撑该目标的核心机制谓语].
```

接续目标来自同一主线，可以是学习、适应或另一必要作用，不强制来自上一模块的输出。核心机制应有辨识度，不用 improves performance 一类空泛结论填充。

| 句子功能 | 可填写句式 |
| --- | --- |
| 由目标引出技术 | `To [IMMEDIATE_GOAL], [TECHNIQUE] [OPERATION_AND_OUTPUT].` |
| 接住前一步产出 | `These [PREVIOUS_OUTPUTS] are [NEXT_OPERATION] through [TECHNIQUE].` |
| 展开内部处理 | `Within [PARENT_TECHNIQUE], [INNER_TECHNIQUE] processes these [INPUTS] to [DIRECT_EFFECT].` |
| 互补职责 | `For [COMPLEMENTARY_REQUIREMENT], [TECHNIQUE] [OPERATION].` |
| 执行中返回信息 | `During [PREVIOUSLY_DESCRIBED_PROCESS], [TECHNIQUE] feeds [INFORMATION] back to [RECIPIENT] for [PURPOSE].` |
| 反馈引出更新 | `When [CONDITION], [RESPONSIBLE_COMPONENT] [UPDATE_OR_TRANSITION].` |

存在产出依赖时，可用下面的两句片段起草。技术名1的产出必须确实是技术名2的处理对象。单数回指用 This 并调整谓语，不为使用 These 虚构多个输出。

```text
To [解决理念.首个落实目标], [技术名1] [技术名1.操作及产出谓语]. To [技术名1.产出的后续处理要求], [技术名2] uses these [技术名1.产出复数名词] to [技术名2.核心操作].
```

这两个目的短语可按实际表达省去一个，避免连续套句式。摘要只用必要的关系短语承接，完整的原因解释留给引言。反馈的条件和响应主体按材料填写，信息提供者不一定负责判断或更新。

同一句可以简述一个紧密关联的所属关系，但不能把操作、不同接收方及多个触发条件全部打包。保留关键关系时若需要四句或更多，可以增加句子并压缩次要细节。两三句已经讲清时也不扩写凑数。填写后按主文件的单句负担要求复查，避免拆成空泛或重复的短句。

## 连接词选择

| 表达 | 对应关系 |
| --- | --- |
| `To address this challenge` | 回应前文难点 |
| `Motivated by this observation` | 承接已介绍的观察 |
| `Specifically` | 展开具体机制 |
| `Building on this` | 使用前一步的结果或认识 |
| `To optimize this process` | 进入训练或优化 |
| `In parallel` | 表达并行关系 |
| `Experiments on` | 报告实验结果 |

不要求每句都带连接词。共同服务于同一理念也可以形成故事联系，不把所有技术改写成串行依赖。
