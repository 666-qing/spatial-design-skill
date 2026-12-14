# 空间设计一体化skill——从CAD—建模—出图全流程

上传自己的户型图，或直接描述场地和需求。让 Codex 帮你布置空间、比较方案、检查动线，生成可编辑的 DXF 与三维模型，再从同版模型渲染、精修并核对效果图。已有渲染图也可以直接做 AI 洗图。支持室内、庭院与景观设计。

[下载完整 ZIP](https://github.com/666-qing/spatial-design-skill/archive/refs/heads/main.zip) · [安装与试用](#在-codex-中开始) · [查看 Skill](.agents/skills/floorplan-furnishing/SKILL.md)

## 先看一个真实项目

**见山酒店 · 从主院到窗前**　选取首层和二层平面、一段可编辑的餐厅南窗模型，以及项目作者亲自洗图的五个视点。两张对照板的上半幅为整店 SketchUp 视图，下半幅为作者效果图。

| 主院秋景 | 餐厅全景 |
|---|---|
| [![主院石桥与树洲](.agents/skills/floorplan-furnishing/examples/jianshan-hotel/study/court.jpg)](.agents/skills/floorplan-furnishing/examples/jianshan-hotel/views/court.jpg) | [![餐厅里的临窗座位](.agents/skills/floorplan-furnishing/examples/jianshan-hotel/study/dining.jpg)](.agents/skills/floorplan-furnishing/examples/jianshan-hotel/views/dining.jpg) |

另有[书院茶庭](.agents/skills/floorplan-furnishing/examples/jianshan-hotel/views/tea.jpg)、[临窗双席](.agents/skills/floorplan-furnishing/examples/jianshan-hotel/views/window.jpg)和[雨中鸟瞰](.agents/skills/floorplan-furnishing/examples/jianshan-hotel/views/bird.jpg)。

[设计过程与五张作者原片](.agents/skills/floorplan-furnishing/examples/jianshan-hotel/guide.md) · [两层平面 DXF](.agents/skills/floorplan-furnishing/examples/jianshan-hotel/plans/n39.dxf) · [窗席局部 SKP](.agents/skills/floorplan-furnishing/examples/jianshan-hotel/model/window.skp) · [局部剖开鸟瞰](.agents/skills/floorplan-furnishing/examples/jianshan-hotel/study/cutaway.png)

本地解压后，双击 [案例页](.agents/skills/floorplan-furnishing/examples/jianshan-hotel/index.html) 浏览。也可以直接说「用 $floorplan-furnishing 打开见山酒店案例，给我看从餐厅窗案望出去的那张图」。看案例无需安装依赖。整店模型和其余效果图未打包。

## 在 Codex 中开始

**只想先试一试**　克隆本仓库，或下载并完整解压。用 Codex 打开包含本 README 的目录。技能放在 [项目技能目录](.agents/skills/floorplan-furnishing/)，在当前项目里输入 `$` 查找 `floorplan-furnishing`。如果没有显示，检查是否保留了隐藏目录 `.agents`，然后重启 Codex。

**想在自己的项目里用**　把下面一行直接发给 Codex，安装后用 `$floorplan-furnishing` 调用。

```text
$skill-installer 请从 https://github.com/666-qing/spatial-design-skill/tree/main/.agents/skills/floorplan-furnishing 安装 floorplan-furnishing
```

如果安装后列表还没更新，重启 Codex。安装完成后可以直接发送下面这段话。

```text
$floorplan-furnishing 先检查运行环境。请在项目虚拟环境中准备缺少的平面依赖。
用随包的庭院示例生成一套 DXF，打开 garden.html，让我看看入院路线和座位。先不用做三维。
```

## 换成你的设计

附上一张图纸，尽量给出一段可信的实际尺寸。描述谁在这里活动、什么必须留下、最想改善什么。复杂或模糊的图片需要 Agent 核对比例和开口。没有足够的尺寸时先做相对布局。

- **室内**　“两个人住，保留厨卫。做一版居家办公、一版会客，比较桌面、净距和收纳。给我框架图和布置图。”
- **庭院**　“室内不动。保留门口两级台阶和老树。分别从餐桌、门口和长凳看过去，给我前后对照和彩平。”
- **景观**　“用这张场地图连接两个入口，留一条连续实铺主路和一处林下坐席。标明维护路线及需要复测的高差。”

## 从平面到效果图

想走完整流程，可以上传户型图后说下面这段话。

> $floorplan-furnishing 保留原来的门窗和院里的树。先给我框架图与家具布置 CAD，建 Blender 模型，从客厅窗边和庭院门口各渲染一张。两张都做夏日雨后精修，附原图和 AI 图对照，别改窗框和铺装边界。

已有图时可直接说“洗这张 D5 渲染图，只给一套自然秋色英文提示词”，或“用这张原图试洗一张，保留几何和机位”。未指定场景时，默认会按机位写晴日、自然秋色和推荐氛围三套提示词。仅需提示词可直接在对话中完成。

Agent 先读图排查，模型错误回原文件修改。需要成图时由支持参考图编辑的宿主处理。随包脚本只在本地整理图片与提示词，不会上传文件或调用付费接口。打开 wash/index.html 可离线切换机位、复制英文提示词、对照已生成的 AI 图。AI 图用于空间表现，尺寸与位置仍查 CAD 和原生模型。

[洗图流程](.agents/skills/floorplan-furnishing/references/render-washing.md) · [批量处理与离线对照页](.agents/skills/floorplan-furnishing/references/wash-delivery.md)

## 运行条件

| 需求 | 本机准备 |
|---|---|
| 方案建议与读图 | 能加载技能的 Agent，图片输入还需视觉能力 |
| DXF、彩平及离线核对页 | 可执行本地脚本，Python 3.10+、ezdxf、Shapely |
| 洗图提示词与 AI 成图 | 可读图的 Agent。生成图片另需参考图编辑能力 |
| 离线洗图对照页 | Python 3.10+、Pillow，已列入 requirements.txt |
| PDF 取图 | Pillow 和另装的 pypdfium2 |
| Blender 原生模型与渲染 | 可运行的 Blender，已在 4.5.3 测试 |
| SketchUp 原生模型 | Windows 本地 SketchUp API，或在 SketchUp 中运行随包 Ruby 脚本 |

若已克隆仓库，可在仓库根目录用项目虚拟环境运行以下命令。Windows 上若命令名为 py，请相应替换。只安装了技能的用户可让 Agent 以技能文件夹为工作目录运行相应命令，将结果输出到当前项目的新目录。

```sh
python -m pip install -r .agents/skills/floorplan-furnishing/requirements.txt
python .agents/skills/floorplan-furnishing/scripts/design.py --doctor
python .agents/skills/floorplan-furnishing/scripts/design.py --example courtyard work/garden --sheet --model-data
```

第三步会生成 `work/garden/garden.html`、`review.html`、DXF 和模型数据。重复运行请换新目录。需要 PDF 时再运行 `python -m pip install pypdfium2 Pillow`。原生建模按[建模指南](.agents/skills/floorplan-furnishing/references/model.md)执行。DWG 需要先用兼容工具转换并核对单位。

本项目用于方案推敲。成株覆盖、室外标高、排水、结构和施工尺寸需结合现场资料核实。

[快速上手](.agents/skills/floorplan-furnishing/references/start.md) · [庭院设计](.agents/skills/floorplan-furnishing/references/courtyard.md) · [技能入口](.agents/skills/floorplan-furnishing/SKILL.md) · [Codex 官方技能说明](https://developers.openai.com/codex/skills/)
