# 原生机制组件用法

`assets/components/mechanism-components.pptx` 是可编辑组件目录。六组示例分别说明冻结参数、潜在比较、持久记忆、层内状态、局部梯度和观测复验。它不是一张完整的方法图，不证明未知论文的机制或结果。

`assets/components/preview.png` 来自实际渲染。复用时优先检查本次方法是否确实包含相应语义，再替换符号与标签。不要照搬六格目录布局，也不要保留目录底部给制作者看的说明。

正式图将组件按实际依赖紧密组合，不继承目录的格间距离。视觉任务中的相机与空白帧只是类型示意，有相关素材时应在对应位置融入真实任务图像。具体做法见 [紧凑布局与真实可视化](compact-layout-and-visuals.md)。

## 按参数构造

使用当前 presentations 技能加载的 `@oai/artifact-tool` 创建 slide，再从 `scripts/figure_scale.mjs` 和 `scripts/framework_primitives.mjs` 导入所需函数。制作前明确主要参考和当前图的有效内容宽度，均以 pt 传入。不要用整张幻灯片宽度或 PNG 导出像素宽度替代。坐标与字体采用 CSS px，1 pt 等于 4/3 CSS px。

每次调用必须显式传入 `figureScale`、全图共用的 `fontSizes` 及本项目选定的 `colors`。尺度契约将所选模板页的原生线宽乘以有效图宽之比，再转换为 CSS px。同一 slide 不允许混用不同尺度契约、字号表或组件色板。`scale` 只改变本次组件的几何尺寸和圆角，不改变线宽或字号。文字请求仍吸附到全图一至四档字号，不能省略字号表让组件自行建立默认档位。其他途径添加的文本也必须使用同一表。

将已选配色保存为项目中的 `selected-palette.json`，使用下面列出的完整槽位，不混入说明或其他元数据。`blue` 与 `teal` 是为兼容原组件保留的槽位名，可以对应紫色、赭色或本图选定的其他色相。它们不要求模型永远使用蓝青。组件不会在缺少颜色时补回原模板，槽位缺失或不是六位十六进制颜色都会报错。

完整槽位为 `ink`、`neutralInk`、`muted`、`blue`、`blueLine`、`teal`、`tealLine`、`memory`、`gray`、`grayLine`、`accent`、`accentLine`、`accentInk` 和 `white`。名称对应文字、填充及边线的角色，填入当前项目实际选择。色值比较忽略十六进制字母的大小写。仅在明确复现历史配色时导入旧 `palette`，并显式传入 `colors: palette`，它不是新图的默认选择。

以下以第 2 页演示显式配置。参考宽度和角色线宽需按本次选定参考核实，不能将这些值应用到全部六页。主要及普通箭头以 `med` 起稿，辅助箭头以 `sm` 起稿，与尺度记录保持一致，仍须在相同有效图宽下渲染确认。`paperWidthMm` 指论文中的有效内容宽度，含外边距图片的排版宽度应先按 [尺度规范](canvas-and-stroke-scale.md) 换算。

```js
import { createFigureScale } from './figure_scale.mjs';
import { readFile } from 'node:fs/promises';
import { primitives } from './framework_primitives.mjs';
const colors = JSON.parse(await readFile('./selected-palette.json', 'utf8'));
const figureScale = createFigureScale({
  referenceContentWidthPt: 614.41,
  outputContentWidthPt: 900,
  referenceStrokePt: {
    primary: 2, normal: 1.5, auxiliary: 0.75,
    module: 1.5, boundary: 0.75, icon: 0.75,
  },
  arrowheads: {
    primary: { width: 'med', length: 'med' },
    normal: { width: 'med', length: 'med' },
    auxiliary: { width: 'sm', length: 'sm' },
  },
  paperWidthMm: 180,
});
const k = figureScale.scaleRatio;
const fontPt = [14 * k, 12 * k, Math.max(10 * k, 8.5 / figureScale.paperScaleRatio)];
const fontSizes = fontPt.map(pt => figureScale.ptToPx(pt));
const bodyPx = fontSizes[1];
const c = primitives(slide, {
  prefix: 'main', base: bodyPx, scale: bodyPx / 18,
  fontSizes, figureScale, colors,
});
const rowTop = 120;
const expert = c.model('expert', 'World expert', 80, rowTop, 200, 64,
  { isFrozen: true, subtitle: 'Dynamics prediction' });
const state = c.memory('state', 360, rowTop + 8, 126, 48,
  { label: 'Mₜ' });
c.arrow(expert.body, state.body, {
  color: c.colors.tealLine, role: 'primary',
});
const paperPrimaryPt = figureScale.paperStrokePt('primary');
```

字号示例先沿用参考的三档，再统一检查辅助字在论文中的实际大小。辅助档低于优选 8.5 pt 时，在建图前调整整个辅助档，不产生第四档或逐字缩放。上述连接仅示范接口，真正的边及方向必须来自用户方法。对象名由 prefix、局部 name 和递增编号构成。建立约定时读取实际名称，不猜编号，并在原生导出后核对名称是否保留。

`referenceStrokePt` 必须显式给出 `primary`、`normal`、`auxiliary`、`module`、`boundary` 和 `icon` 六个角色，可另外声明有依据的角色。`arrowheads` 必须给出前三个角色的宽长等级，每项采用 `sm`、`med` 或 `lg`。需要局部头部差异时通过 `arrow` 的 `heads` 显式覆盖。所有宽度必须是有限正数，不接受带单位的字符串、零值或隐式像素值。

旧版裸 `weight` 参数已拒绝使用。确需偏离共享线宽时，只能显式提供正数 `weightPx`，它已经是当前图的 CSS px，不再乘局部 `scale`。应在制作记录中解释偏离原因。无边框对象使用 `stroke: 'none'`，不要用零线宽覆盖隐藏边框。

| 函数 | 用途与约束 |
| --- | --- |
| model | 原生模块与标签，可选冻结锁标记，返回 body 与 label |
| tokens | 规则的实心表示序列，返回 token 对象数组，不自动代表时间或成功 |
| memory | 轻微错位的存储层栈，返回 body 与 label，默认表示跨步存储 |
| operator | 原生圆形算子，符号须与实际计算一致 |
| observation | 相机线图表示观测类型，不是真实实验截图 |
| frozen | 原生锁形图元表示参数固定，不表示安全或权限 |
| arrow | 挂接源和目标对象的原生箭头，可设置 role、heads、端口和虚实线 |
| line | 水平或竖直关联线，末项传入对象形式的 color、role 或 weightPx，斜向或有方向的流使用 arrow |
| lineStyle | 依据共享尺度契约生成原生连线样式，显式分段回路也使用此入口 |
| text | 可编辑正体文本，默认 Times New Roman，不自动缩小长标签 |

先通过模块相邻和局部回路减少路径跨度，再为必要路径安排通道。不能给每条跨区长线加一个独立通道就认为已经清晰。禁止自动 elbow 和曲线数据流，使用共享坐标生成共轴端口或显式正交折点，具体接口见 [连线规范](alignment-and-routing.md)。当前实现用 tail 绘制目标端箭头，不按英文词面反转它，导出后仍应核验真实方向与路径。

组件目录的梯度回路通过 `route` 入口生成三段原生连接线和透明转折锚点。三段共用 `primary` 角色和 `lineStyle` 入口，仅末段添加同角色箭头，不允许前两段另写固定线宽。生成目录时使用 `addComponentExamples(slide, { figureScale, fontSizes, colors })` 显式传入全图契约。原因是自动底边到底边的 elbow 曾在 PowerPoint 中改变路线，使目标箭头偏离变量。使用本机 PowerPoint 时复查实际导出，不能仅凭工具内预览。端部锚点从真实图元端口计算，中间锚点从预留通道计算。调整布局后重新派生端点并检查局部对齐，不能只确认线仍挂接透明锚点。组件回路的走法不是整张方法图铺设长回路的依据。

文字较长时先缩短或分行，并相应增大文本框。不要把全部标签硬塞进默认组件。冻结标记可随模型块调整几何尺寸，文字保持全图共享字号，实际图幅变化后重新检查物理尺寸。

组件中的零文本内缩仅用于去掉默认偏移，不保证呼吸间距。model 等组件的几何偏移是起点，不是对不同字长与字号都适用的安全留白。按 [文字与图形的呼吸间距](text-spacing-and-breathing.md) 核对可见字形，预留标签和锁标记之间的距离，再调整容器或成员位置。调用者负责多行行距及段前段后的统一，不能只靠垂直居中。

## 图标检索与过程表达

需要相机、机器人、锁或存储等图标时，推荐到 [iconfont](https://www.iconfont.cn/) 按本图语义检索。可尝试相机与 camera、机器人与 robot、锁与 lock 等对应词。优先来自同一图标集的线性矢量素材，保留识别特征并统一填充、线宽与视觉尺寸。选择后查看该素材的使用说明，在制作记录中保存来源页和作者信息。

图标承担对象或状态识别，不能用一个 diffusion 或 model 图标代替实际过程。生成机制依据 [模型主体与机制叙事](model-mechanism-and-story.md) 展开为可编辑状态与计算关系。真实观测仍使用有来源的任务图片。找不到适合的图标时可用简洁原生线图，不为装饰混用多套风格。

## 组合与验证

组件库保留原生形状及对象连接，不把它们扁平化成图片。完成布局后可以按逻辑组合可移动模块，组合时检查挂接端点仍然正确。导出依照当前 presentations 的正式流程执行。

在候选图上运行结构检查和布局约束，再打开实际渲染。特别查看梯度是否回到正确变量，观测图元是否被误读为结果照片，以及小锁在论文宽度下能否分辨。只有模型确实固定才保留锁形标记，只有已经发生的复验才使用对勾。
