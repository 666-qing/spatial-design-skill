# 第一次使用

将解压后的整个 `floorplan-furnishing` 文件夹放进宿主的项目技能目录。以 Codex 为例，检查项目中能找到 `.agents/skills/floorplan-furnishing/SKILL.md`，再开新对话。用自己的图时直接附上文件。只想先看作品时说「用 $floorplan-furnishing 打开见山酒店案例，给我看餐厅窗席怎么借景」。也可直接在浏览器打开[随包案例](../examples/jianshan-hotel/index.html)，无需安装 CAD 或 SketchUp。要测试脚本时说「跑庭院示例，打开核对页让我看门口和餐位」。

| 用户可以这样说 | Agent 先解决的事 |
|---|---|
| 用 $floorplan-furnishing 从户型图做平面、CAD 和模型，再从客厅看院子，出一张夏日雨后效果图。 | 用[本版实模视点](garden-render.md)出原图，再做[AI 洗图](render-washing.md)，交付原图和成图对照。 |
| 洗这张渲染图，只要一套秋日英文提示词。 | 直接检查原图、锁定机位和树位，按要求只给一套。需要离线文件时用[洗图交付工具](wash-delivery.md)。 |
| 用 $floorplan-furnishing 看这张户型图。两个人住，保留厨卫，窗边要能办公。给我布置图和空框架。 | 核对图尺和保留条件，查看窗前是否有高柜遮挡，演示坐下、退椅与走过的空间。 |
| 我家小院约 12 × 8.5 米，有棵老树。两个人想在门外吃饭，还要方便浇花。 | 先放门口、树和养护站位，再排坐席与餐桌。门开后应能沿一条连续路线走到餐位。 |
| 西边和东边各有一个入口，中间想留一处能看花的座椅。请做口袋公园平面和 SU。 | 先连两入口，再从主路分支到休息点。检查铺装、保护区与高差，按同一坐标建模。 |

补充信息只围绕当前决策。比如一张无标尺照片，先标出可以确定的门、窗、墙与家具方向，再请用户量图上两个明确的墙角。技术准备和下面的命令由 Agent 完成。

## 想把院子继续做细

可以说「室内维持上版，厨房窗前要亮，从双扇门看出去不要一眼望穿。请把地面、植物、坐凳和走路的关系重新做一遍，把每次修改给我看」。按[庭院设计](courtyard.md)确认上一版，依[景观复核](garden-check.md)组织数据。试用庭院示例时打开 garden.html。自己有原图时不用示例几何。

## 想看不同摆法

可以直接说「保留厨卫和院里的树，给我一版长桌办公、一版宽床休息。说明沙发、桌面和床边通行各有什么变化。选好后给我标注图和模型」。Agent 先从[构件目录](asset-library.md)选规格，再做[多方案比选](layout-optimization.md)。需要可打印图时加 [--sheet](cad-standards.md)，需要三维时按[原生建模](model.md)处理。只做一种布置时直接出图。

## 运行入口

以下命令以技能文件夹为工作目录。把示例中的 `work/` 换成用户工作区的绝对路径；同一项目每轮用新目录。Python 3.10+，用 `--doctor` 查看当前解释器和依赖。离线洗图对照页另需 Pillow，单独安装可用 `python -m pip install Pillow`。若缺平面依赖，在项目虚拟环境执行 `python -m pip install "ezdxf>=1.4,<2" "shapely>=2,<3"`。

```text
python scripts/design.py --doctor
python scripts/design.py --example interior work/home
python scripts/design.py --example courtyard work/garden
python scripts/design.py --example landscape work/park
```

每条示例都能独立运行。打开结果中的 `review.html` 看图、切换图层和查看核验数据。用实际项目时，先按[输入处理](input.md)识别原件，再按[输入字段](tools.md)由 Agent 编写这一版的方案数据。室内样例使用 assets/studio.json、cedar-studio.dxf 及原始图像 cedar-studio.png。室外样例分别使用 courtyard.json 和 pocket-park.json。只借用结构，重建用户自己的坐标和约束。

```text
python scripts/design.py --inspect work/原图.dxf
python scripts/design.py work/方案.json work/v1 --base-dxf work/原图.dxf --model-data
```

文字新建、图片描图时省略 `--base-dxf`。只需平面可省略 `--model-data`。室内需要单独框架加 `--frame`。有经标定的 PNG 时加 `--underlay`，并按[标定方法](input.md#原图叠合)填写 registration。室内示例已同时启用两项。下面三行按任务选一行使用。

```text
python scripts/design.py work/文字新建.json work/新居 --frame
python scripts/design.py work/描图.json work/公寓 --underlay work/户型.png --frame --model-data
python scripts/design.py work/场地.json work/口袋公园 --base-dxf work/测绘.dxf --model-data
```

交付前关闭布置层看原始边界，打开净空层检查使用位置。再点清单中的物件定位，抽查图块尺寸、退椅距离或通行带。

| 需求 | 输出 |
|---|---|
| 快速看图、检查 | review.html 可离线打开，preview.svg 是回读线稿，layout-check.json 提供数字依据 |
| 单独查看原框架 | 室内 frame.dxf 为本轮加家具前的图。如果源图自带旧家具或标注，先在副本分离到纯框架，再用副本出图。source.dxf 保留实际采用的输入 |
| 继续在 CAD 修改 | 室内 furnished.dxf；室外 site-layout.dxf。室内关闭 FP-FURN 可隐藏新增家具。源图原有家具需另按图层核对 |
| 局部改动或交给另一位 Agent | 保留整个输出目录，至少包括 plan.json、revision.json、对应 DXF 和有底图时的原始文件 |
| 继续建模 | solids.json 供[两种模型导出器](model.md)使用，只有生成并重开后的 .skp 或 .blend 才是对应原生模型 |

## 只改一处

从上轮 plan.json 复制一份 changed.json。沿用稳定 ID，只改指定对象与必要的关联项。若用户说“把窗边书桌移 50 mm”，先确认方向，再检查椅子、床侧、门和走道。若是“把座位移到花境边”，原树留在原位，更新接驳点并重新核对可走带宽度。

```text
python scripts/design.py work/changed.json work/v2 --previous work/v1 --model-data
```

检查 revision.json 的 changes 与要求是否一致。若用户已直接改过上一版 CAD，先将手改部分与源表合并。整个目录换机后可继续修改，脚本自动找回原底图与叠图，沿用框架和建模数据的输出选择。若换底图或改过图像，重新标定后另起新版本。模型生成与图纸共用修订版本。

## 室内连庭院

用室内主表、courtyard 子表和 connection 门口数据生成一套 CAD 和一套建模源。按[住宅带庭院](connected.md)核对门扇、院界、通路和台阶。交付 site-layout.dxf。另有仅含室内的 furnished.dxf，注意区分。
