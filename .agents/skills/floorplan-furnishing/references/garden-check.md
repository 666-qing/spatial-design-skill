# 庭院景观复核与改版

按[庭院设计](courtyard.md)组织场景。住宅带院将以下数据放在 `courtyard` 内，独立庭院或景观放在场地主表。沿用[出图和版本管理](start.md)的坐标、模型和上一版目录。除面积用平方米外，距离及世界坐标用毫米。场景原有的场界、游线、门扇、保护区和退椅检查继续执行。

## 怎样写入庭院

在场地对象中加入 `landscape` 即启用。以下片段只说明字段，点位与高度按本案重新定。焦点 ID 可以引用场地物件或屏障，瞄向留白时省略 focus。

```json
{
  "landscape": {
    "screens": [
      {"id":"screen-1","a":[1200,4900],"b":[3300,4900],"height_mm":1550,"thickness_mm":60,"material":"timber"}
    ],
    "views": [
      {"id":"seated","label":"坐下看木屏","eye":[1800,1800,1150],"target":[2450,4900,850],"focus":"screen-1"}
    ]
  }
}
```

- **背景与视点。** a、b 是屏障中心线端点，默认厚 40。eye、target 均为世界三维坐标。坐姿眼点要用所在地坪高程加实际眼高。室内与下沉庭院的地面基准可能不同。每轮保留相同机位，逐一对比门内、转身处、落座后看到的前景、主景与遮挡。
- **铺装与种植面。** 每块地表在 surfaces 中独立闭合。用 material 标记材料，module_mm、joint_origin、stagger 记录分缝模数、起排点和错缝。装饰砾石使用 kind 为 gravel 的面，禁止把松散砾石列入本工具可通行硬铺。复核收边、门口落脚区、零碎切砖、雨天积水与地漏可达性。
- **植物。** 在 objects 的 tree、shrub 上记录 species（种名或候选品种）、form（canopy、bush、grass、ground、spire）、mature_diameter_mm（预计成株直径）。radius_mm 表示本版图示半径。乔木另填 trunk_radius_mm、clear_stem_mm（枝下高）。记录苗木规格及预测依据，不能用画面上的大小替代成株资料。未知的现状植株仍标 retained，记录待核实树种、根区及长势。

## 先看读数，再回设计现场判断

| 报告字段 | 核对方法 |
|---|---|
| hard_m2、soft_m2、gravel_m2、water_m2、unassigned_m2 | 依次为铺装与平台、种植与草坪、装饰砾石、水面、未分区面积。均按水平投影。逐一解释空缺。materials_m2 按材料合计，不能把水平投影直接作为采购量或透水率 |
| planting、retained_count | 按物种和形态计数及列举 ID。未声明成株直径的保留植株只计入保留物件，仍需现场复查。成组符号按录入点计，不能替代苗木清单 |
| maturity | routes 为成株投影可能进入的通行带，outside_site 提醒院界外伸，overlaps 列出相交的同批成株投影。route_margin_mm、edge_margin_mm 分别量到最近通行带边缘及院界，负数代表预计侵入深度。下层地被与高冠乔木可有垂直复层。优先处理低枝扫人、近墙挤压、同层拥挤和养护困难 |
| views、warnings | blockers 是按当前图示尺寸穿过视线的物件与屏障。乔木分树干和冠层，未填枝下高时按树高的 55% 估算。焦点本体不遮挡自身。坐具按包围体、树冠按圆柱估计，未读室内墙窗、叶隙与季相。回到原生模型定点看图，说明遮挡是否为有意的障景 |
| changes | 指定上一版后查看新增、删除、修改的 ID 和面积差。changed_groups 包含换材、排砖、换种及家具，spatial_groups 只反映地表、游线、种植、造景、围合的空间变化。仅改名、换机位或挪桌椅不计为景观变化 |

## 多轮调整怎么做

1. 归档确认项，例如保留树、主通道、室内看向院子的开口与测量基准。上一版的 objects、surfaces、routes、screens 可用 retained 或 locked 锁定。未经确认的推测保持可调整。
2. 每轮针对具体问题提出改法，记录「从哪个位置看或走 → 发生了什么 → 调整了哪一处 → 得到了什么、牺牲了什么」。有固定机位时附同机位复看结果。保留用户已确认的判断，避免下一轮从最初状态重新布置。
3. 改花境先重查游线、退椅、成株幅度和养护站位。调屏障再查视线、围合、边界与通行。改铺装重查分区、起排、排水与高差。新株心或树干必须落在种植或草坪面，屏障含厚度不得侵入通行带。保留项误删、移位、取消锁定时先回到上一版核实。
4. 对比场地面积、空间变化、关键视点和使用动作，再决定保留或撤回调整。差异统计不会判断审美优劣，也未覆盖土壤、日照、物种适生性、屏障基础、结构及排水能力。未实测项列入待核清单。

## 出图、说明与交接

参照随包 assets/courtyard.json 的最小结构。庭院整体设计时默认开启 landscape。仅查看原图可省略。选材质的 surface 写 material，条砖或板材写 module_mm、joint_origin 和 stagger，沿局部 X 轴为长边，奇数行错开 stagger 倍砖长。SL-JOINT 为分缝，SL-GRAVEL 为非通行砾石，SL-SCREEN 为围合。CAD 用闭合轮廓和独立分缝，切割用量和施工收口须另深化。

landscape 中按需要补充以下信息。中文描述来自本案实际检查。不要编造调整过程或植物出处。

- strategy 用一句话解释使用与造景关系。anchors 每项含 n、at、label、note，编号对应总平图。点位给平面毫米坐标。
- plant_notes 每项给 key（物种名开头）、name、role 和可核对的 url。写清品种、成株内外边界、单位和替换条件。care 列出场地限制与维护动作。
- iterations 每项是三个字符串组成的数组，写本轮标题、原问题与调整、复查读数和取舍。cameras 可加 label、note。用标签说明视角，避免宣称专业验收。
- 输出中的 garden-check.json 保存分区、种植、成株、视线及版本差异。garden.svg 来自同版设计坐标，review.html 与 preview.svg 用于 CAD 回读核对。garden.html 提供总平、通行带、清单与推敲过程。原始输入、上轮确认稿与对照图片单独保留。

```text
python scripts/design.py work/方案.json work/v2 --previous work/v1 --sheet --model-data
python scripts/garden_review.py work/v2 --previous work/v1
```

第一条已生成页面。完成[实模渲染](garden-render.md)后用第二条更新页面和总平，刷新时继续带上同一 --previous。首次设计两条均省略 --previous。文件名为机位 ID 加 .png。若有同位置、同焦距、同构图的初稿，可把图像副本命名为 before-机位ID.png 放到本版目录，检查机位吻合再做对照。刷新会重写生成的页面和图形。手改的说明请先并回方案数据。
