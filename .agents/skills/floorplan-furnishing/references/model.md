# 同一方案导出 SketchUp 和 Blender

先按[运行入口](start.md)生成带 --model-data 的版本。下文以 work/v1 为例，示例命令生成的目录请相应替换。若只要一种模型，运行对应段。检查模型中的门洞、板洞、原有设备、保留树和台阶是否完整进入源数据。CAD 上已有的图元需要 Agent 转成明确的构件记录。

## SketchUp

查看真实的[餐厅窗席局部模型](../examples/jianshan-hotel/model/window.skp)与[机位说明](../examples/jianshan-hotel/guide.md)，可以对照窗案、屏风和室外石岸。这份模型从原整店数据提取。下方脚本用于当前项目的布局建模。

Windows 使用本机 SketchUp C API，Python 与 DLL 的位数须匹配。用安装目录中的真实路径替换示例值：

```text
python scripts/build_skp.py work/v1/solids.json work/v1/model.skp --dll "C:/path/to/SketchUpAPI.dll"
```

写入器将毫米换为内部英寸并创建具名组，保存后用原生接口重开，逐组核对名称、面及毫米包络。也可在新的空白 SketchUp 模型中通过 Ruby 控制台执行以下两行，换成绝对路径：

```ruby
load "/path/to/floorplan-furnishing/scripts/build_skp.rb"
FloorplanFurnishing.build("/path/to/work/v1/solids.json", "/path/to/work/v1/model.skp")
```

Ruby 路线保存后另行重开核对。导入既有 CAD 时复核单位、原点、层和外部引用。[SketchUp 官方 CAD 导入指南](https://help.sketchup.com/en/sketchup/importing-and-exporting-cad-files)

## Blender

在独立后台进程使用 Blender 自带的 Python。脚本创建新场景，应通过下面的后台命令运行。

```text
blender --background --factory-startup --python-exit-code 1 --python scripts/build_blend.py -- work/v1/solids.json work/v1/model.blend
```

毫米尺寸和位置转换为米，按构件路径分集合。脚本重开后逐件核对 ID、顶点数量与世界坐标。另在视图中复查镜像面序与法线。对比同一组门洞、已知跨度和标高。用户需要效果图时，将家具细部、实例、材质、灯光和机位落入模型，打包或重定位外部贴图，从重新打开的场景实际渲染。

## 从重开的 Blender 文件看布局

框架 ID 建议用 wall-、window-glass-、window-sill-、floor-、step- 等前缀。实际楼板和台阶要在 shell 中建好。按[材质风格](design-style.md)选择保留项，再按[剖视预览](rendering.md)生成着色模型和图片。

有庭院时从原始 model.blend 另做[植物、铺装和实模视点](garden-render.md)，用相同机位复查前后两版。SKP 和 model.blend 用于核对基本体量及关系，细化叶簇、石形、攀援和材质在 garden.blend 中。

## 交付边界

两条路线可将简单无孔轮廓按顶点底标高和厚度生成方案体量。以庭院为例，坡面铺装随设计高程，水面保持独立水平标高。三维未包含的保留项在清单中注明。楼板内孔、弧形构件、复杂地形、多层、精细家具和植物需用相应原生几何深化。未经原生重开验证的中间文件，按实际格式交接。
