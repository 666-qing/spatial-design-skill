# 一套住宅带庭院

普通用户可以直接附上户型图，说「两人住，厨卫保留，给我一个能办公的卧室，院里也能吃饭。要看完整 CAD 和模型」。让用户只补会改变设计的一两项信息。Agent 负责以下操作。

## 先把门内和门外画在一起

1. 对照平面与实景。识别室内通向院子的实际开口、开门方向、固定玻璃、台阶、侧院、绿化带及不明地界。明确哪些尺寸来自标注，哪些由读图估计。庭院总宽、铺地净宽和可使用宽度可能不同。
2. 在一个局部毫米坐标系里描图。两区对齐依据是门两端和另一处可识别的墙角。沿折角描出院界，避开厨房凸出部分。保留有依据的原铺地和可养护的绿带。
3. 把座椅拉开、门完全打开。由室内餐桌旁走到院门，再走到室外坐席和养护点。优先挪家具。若只有一扇门日常开启，另按该状态复量，不能把双扇全开宽当日常净宽。
4. 核对门槛、第一步落脚、平台和院面。照片可以证明有台阶，踏步高度仍需量取。无标高资料时说明试排假设。不要把坡面计算结果当成跨台阶连续无障碍的结论。

## 方案数据

以[室内字段表](tools.md)为主表，scenario 仍为 interior。加入完整的 `courtyard` 子对象，结构与独立的 [courtyard.json](../assets/courtyard.json) 相同，重新填写实际场地。两区 ID 互不重名。registration 和 DXF 控制点设在主表。仅有这樘通院门时，庭院 gates 为空，opening_review.count 为 0，basis 写明由室内核对。其他独立院门仍需录入。

额外的 `connection` 字段如下，数值和 ID 按实际方案选取。

```json
{
  "connection": {
    "entry": "terrace",
    "door_ids": ["patio-left", "patio-right"],
    "inside_mm": 3200,
    "clear_width_mm": 1100,
    "indoor_z_mm": 0,
    "step_ids": ["step-upper", "step-lower"]
  }
}
```

- entry 是院界上的节点名。共享门只在主表 doors 中录入，每扇填 hinge、width、angle、sweep、leaf_mm、height_mm 和底标高 z。angle 从铰点指向关闭端。两扇门关闭时在中间相接。按开门状态生成三维门板。
- 第一段 routes 从该节点垂直穿过门线，走完踏步再转弯或分支。inside_mm 应伸进室内房间。入口要同时容纳室内要求宽度和第一段院路宽度。工具测试指定带宽，并不求最大净宽。
- step_ids 是由内到外的 shell 构件 ID。每级给出真实范围、z 与 height，踏面高程为二者之和。使用 role=fixed、obstacle=false，保留 plan=true。室内与室外同标高时可给空数组。第一段三维路径会记录各级标高变化，通行带核对仍在平面上执行。
- 自动衔接限一个直通的单扇或双扇平开口。多门、推拉门、斜向门道、坡道和复杂踏步应按实测用 CAD 或建模宿主补建，单独核对其开口与高差，避免硬套平开门。

## 交付和复核

```text
python scripts/design.py work/住宅与庭院.json work/v1 --underlay work/转正图.png --frame --model-data
```

按需删除原图叠合选项。有现状毫米 DXF 时，`--base-dxf` 指向未插入本轮家具的底图。两区共用一次生成。单独把 furnished.dxf 当室外参照只能得到平面参照，其图块不会自动变成室内三维。

- **优先交付 site-layout.dxf**。这是含两区的成图。frame.dxf 是布置前的室内及院界。furnished.dxf 是仅室内的中间图。
- 打开 review.html，切换原图、布置和净空图层。点「跨门通道」看连接，点「庭院」看外部对象。对照原图放大检查，尤其注意门铰点、转角、厨房和新旧边界。
- 在 layout-check.json 中核对 connection、wall_topology、courtyard 与 model_counts。生成[原生模型](model.md)后重开，核对总数及两区各一件家具、共享门和台阶。保留 plan.json 和 revision.json 供续改。
