# 几何约定扩展

基础命令与字段见 [验收与工具](quality-and-tools.md)。约定读取实际 PPTX 对象，不能用制作前的计划坐标代替。对象名称必须唯一。未命名对象可用报告中的 @id 名称做单次诊断，正式制作应给对象稳定名称。

## 区域与端口

regions 从实际成员对象的外框计算联合边界，适合 token 行和图片组。区域按声明顺序解析，可引用先前的区域，不能重名。

ports 比较锚点中心与真实对象边界上的指定位置。side 可为 left、right、top 或 bottom。fraction 默认为 0.5，表示边缘中点；左右边沿自上而下，顶底边沿自左而右。非中点端口可以声明实际比例。椭圆或非矩形形状的非中点边界需另外核实，外框计算不能代替轮廓检查。

```json
{
  "regions": [
    {"name": "state-strip", "objects": ["state-0", "state-1", "state-2"]}
  ],
  "alignments": [
    {"name": "State and operator center", "field": "cy", "objects": ["state-strip", "operator"], "tolerance_pt": 1},
    {"name": "Observation caption center", "field": "cx", "objects": ["observation", "observation-caption"], "tolerance_pt": 1}
  ],
  "ports": [
    {"name": "Read from state", "anchor": "read-start", "object": "state-strip", "side": "right"},
    {"name": "Read into operator", "anchor": "read-end", "object": "operator", "side": "left"}
  ],
  "coverage": {
    "required_objects": ["state-strip", "operator", "observation", "observation-caption", "read-start", "read-end"],
    "exceptions": []
  }
}
```

coverage 用于检查预先列出的关键对象是否至少参与了一项几何检查。区域展开到成员。配色检查不计为几何覆盖。例外使用 object 与具体 reason，不能用笼统理由忽略整组。通过 coverage 只代表对象参与了检查，不能证明这个对象的所有必要关系都已检查。

## 成对间距与同类一致性

clearances 检查两个实际对象框沿指定方向的净距。axis 取 x 时，before 位于左侧，after 位于右侧；取 y 时，before 位于上方，after 位于下方。间距由 after 的起边减去 before 的末边得到，重叠时为负值。对象也可引用前面声明的 region。

每项至少提供 minimum_pt 或 maximum_pt。只给上限时，下限默认为零。上下限采用当前源画布的 pt 单位，必须为非负有限数，且上限不能小于下限。下限用于筛查挤压，上限用于筛查标签游离。先依据标签角色确定范围，不能从问题图反推一组必然通过的阈值。

默认 require_projection_overlap 为 true。水平间距检查要求两框的竖向投影有正长度交集，垂直间距检查要求横向投影有正长度交集。仅在边缘接触不算投影重合。不满足时，报告标记 not_applicable 并使本次契约未通过，不把斜向相邻关系误判为文字碰撞，也不把未测对象计入已检查覆盖。

确有需要检查斜向对象的轴向留白时，可以显式设置 require_projection_overlap 为 false，同时必须填写 relation_reason，说明这一距离对应什么布局关系。该说明随测量结果保存。此时得到的仍然只是所选轴上的框距，不是两对象之间的最短距离。

```json
{
  "clearances": [
    {
      "name": "First frame caption gap",
      "axis": "y",
      "before": "frame-1",
      "after": "frame-1-caption",
      "minimum_pt": 3,
      "maximum_pt": 6
    },
    {
      "name": "Second frame caption gap",
      "axis": "y",
      "before": "frame-2",
      "after": "frame-2-caption",
      "minimum_pt": 3,
      "maximum_pt": 6
    },
    {
      "name": "Icon and its label",
      "axis": "x",
      "before": "state-icon",
      "after": "state-label",
      "minimum_pt": 3,
      "maximum_pt": 5
    }
  ],
  "clearance_groups": [
    {
      "name": "Frame caption spacing",
      "rules": ["First frame caption gap", "Second frame caption gap"],
      "tolerance_pt": 1
    }
  ],
  "coverage": {
    "required_objects": ["frame-1", "frame-1-caption", "frame-2", "frame-2-caption", "state-icon", "state-label"]
  }
}
```

clearance_groups 引用至少两条名称不同、轴向相同的 clearances，检查这些成对框距的最大差值。tolerance_pt 默认为 1 pt，必须为非负有限数。组员应属于同一标签角色，不要把图注与阶段分隔混为一组。某项不适用时，整组不能声称已通过。成对规则名称必须唯一，引用不存在的名称会失败。

以上数字仅演示语法，不是从原模板实测得到的普遍标准。框距可重复而可见字形净距仍不一致，尤其在文本框高度、垂直对齐或上下标不同的时候。脚本没有解析可见墨迹，不能据此声称已经测得字形间距。线条宽度、箭头尖端与非矩形图元的实际轮廓也未由本项覆盖。必须另看原生渲染，复核字形到所属图元的距离，以及到无关图元和连接线的避让。

旧字段 vertical_clearances 保留原来的仅垂直最小框距行为，不新增投影要求，已有约定继续兼容。新制作优先使用 clearances，避免把两种字段的适用范围混淆。新的成对检查正常执行时计入 coverage，范围错误与不适用关系不能靠其他对齐项目掩盖。

## 折点和路径预算

routes 读取按顺序列出的透明锚点，要求每个锚点宽高不超过 1 pt，并验证相邻锚点之间确有一条原生直线连接。它也比较连接线外框与锚点路线，避免只验证一串没有对应线条的点。自动 elbow 和曲线无法用这一功能验收，应另行检查实际渲染。

```json
{
  "routes": [
    {
      "name": "Local optimization feedback",
      "anchors": ["feedback-start", "feedback-turn-1", "feedback-turn-2", "feedback-end"],
      "max_bends": 2,
      "max_length_pt": 180,
      "max_detour_ratio": 2.5
    }
  ]
}
```

各路径至少声明一项预算。max_bends 计算方向变化，共线分段不增加折点，反向折返会增加。max_length_pt 用锚点中心间的长度求和。max_detour_ratio 是路径长度与端点曼哈顿距离的比值，用于提示绕行。首尾重合的闭合路径不使用该比值预算。

示例中的 180 pt 和 2.5 仅演示语法，不是模板标准。起稿时根据当前画布与合理路线设置预算，不能测完问题路线后再放宽阈值让它通过。端口关系仍要单独用 ports 验证。

本脚本不自动统计全图连线交叉，也不判断箭头方向及科学含义。单条路径各自通过预算，仍可能共同形成凌乱的线网。还应按 [局部对齐与短路径布局](alignment-and-routing.md) 使用原生路线检查器核对导出后的线段，检查覆盖范围及无法解析的对象，再查看实际渲染。自动 elbow 与曲线数据流属于应改正的构造，不因旧检查器未覆盖而获准交付。

## 诊断样例

`reif-wam-compact-contract.json` 同时包含应通过的主模块顶边及照片行，和应失败的局部端口、标签、间距及长线要求。其正常诊断结果为未通过，不要为了让反例变绿而放宽约束。

保留的 `reif-wam-review-contract.json` 针对更早的试做稿，两者对象名称不同。只借用检查方式，不能将诊断图中的模型名、坐标或关系当成新论文的必备内容。
