# 从实模复核庭院空间

先做[室外平面](courtyard.md)，与室内连通的庭院按[门口衔接](connected.md)复核。依据每套方案的 solids.json 生成并重开[布局模型](model.md)。本工具读取未经二次处理的 model.blend 及其同目录、同版 plan.json，生成可编辑的庭院模型。它与室内剖视预览分别运行。

要表现图时，用复查后的本版原始机位图做[AI 洗图](render-washing.md)。按[离线交付步骤](wash-delivery.md)生成 wash/index.html 后重建庭院页，即可从实模机位进入成图对照。

## 给园景配置实模视点

住宅连院时在 courtyard.landscape 填 cameras，独立场地用 landscape.cameras。每个视点给不重复的英文或数字 ID，可含下划线或短横线。eye 与 target 都是世界坐标，单位毫米，Z 值含地坪标高。lens 是相机焦距毫米。以下只演示字段，请按实际门口、座位、视线目标和场地范围重新取点。

```json
{
  "cameras": [
    {"id":"overview","eye":[4200,-2100,14200],"target":[4200,3300,0],"lens":36},
    {"id":"door","eye":[3100,850,1520],"target":[4600,4100,950],"lens":28},
    {"id":"seat","eye":[1800,4500,1140],"target":[5250,3850,1100],"lens":32}
  ]
}
```

- 在原模型里走一次门内、门前、转角和落座后的视线。对比同一处景物在不同位置的主次变化，特别看开门后近处是否只剩门板，坐下是否只看见围墙，植物是否挡住原本想保留的窗景。
- 同个位置对比方案时锁定相机和光线。先按真实活动点看，再试轻微移位，保留原位发现的问题。贴近墙、坐在树冠里、删除遮挡物或极端广角会误导空间判断。
- 近垂直俯视时让眼点的 Y 略小于目标的 Y，画面上方即可对应平面图正 Y。优先看清整体场地，另用人眼图判断体验。overview 为略宽的近方画幅，其他视点为横幅。

## 用同一份方案控制材质

- surfaces 的 material 支持 brick、stone、timber、gravel 和 soil。规则铺装可给 module_mm 两个方向的铺块尺寸、joint_origin 起铺点以及 stagger 隔排错缝比例。分缝沿原始世界 X、Y 轴，渲染中以程序材质呈现。切边、拼花、实际板缝和伸缩缝应在详图核对。
- 树木和灌木按 objects 的位置、冠幅半径与高度生成独立可编辑网格。form 可取 canopy 多干树、bush 灌丛、grass 细叶丛、ground 低矮地被和 spire 竖向花穗。棕榈类乔木可加 habit 值 palm，其他乔木用 clear_stem_mm 表达目标枝下高。可指定 color 叶色和 bloom 花色，均为六位十六进制色值。花色只表达选定季相，图中形态为程序化示意，不宜用于辨认物种、裁定成熟冠幅或验证植物存活条件。
- 围合用 landscape.screens，在 a、b 两点间按 height_mm 和 thickness_mm 做木围篱 timber 或浅色墙 plaster。记录哪些是保留、设计建议或背景假设。未见原图依据时不要为了画面好看而自行封闭真实出入口。
- 输入的 CAD 与原生布局模型继续作为几何基准。精细版保留原对象 layout_id，隐藏被替换的植物、岩石、围合等占位物，在 Garden 分组中建立对应细节。色彩、门窗构造、边缘收口和光照是方案表达。光向不等于项目真实日照。

## 执行和交付

```text
blender --background --factory-startup --threads 8 --python-exit-code 1 work/v1/model.blend --python scripts/garden_blender.py -- work/v1/garden.blend
```

使用未占用的输出路径。脚本保存并重开完整 garden.blend，核对网格名称、来源 ID、变换、顶点数、面数、材质和可见性，再从重开的文件按每个机位 ID 输出 PNG。可用环境变量 GARDEN_VIEWS=door,seat 只渲染指定视点，GARDEN_SIZE 控制图片宽度，GARDEN_SAMPLES 控制 Cycles 采样上限。预览和出图分开目录运行，避免覆盖。

逐张打开结果，对照平面、视线检查记录与原始意图。标明视点所在位置、看到了什么、哪些问题仍需实测。发现景墙遮挡、旁支拥挤或植物成墙时，回到方案数据调整，再生成平面和实模。只有最终 PNG、园景模型与同版平面一致才交付。

## 局部藤本

在一条 screen 内可给 vine，用 root 指向同版种植区内的实际植株。t 在 a 到 b 连线上取一段 0 至 1 的比例。side 为 1 时沿行进方向左侧，-1 为右侧。low_mm、high_mm 为牵引高度范围，须在构架高度内。叶色 leaf 和可选花色 bloom 用六位十六进制字符串。

```json
{"vine":{"root":"climber-1","t":[0.08,0.59],"side":-1,"low_mm":300,"high_mm":1500,"leaf":"50734B"}}
```

植株的图示范围在根部，藤本展幅另按实际生长和牵引段核对。程序检查根部引用、方向、牵引高度和与游线的平面冲突，无法预测向邻地蔓延或支架承载。核实支架、植物习性和修剪空间。渲染后返回[景观交接](garden-check.md#出图、说明与交接)刷新页面。
