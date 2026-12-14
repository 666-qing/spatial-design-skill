# Style Presets: Modern Minimalist Commercial & Traditional Chinese Architecture

> 本页改编自 commercial-arch-render-washing。先读[洗图流程](../render-washing.md)。仅选用符合本机位、已知材质、保留物与季节的语句。原图构图和设计依据优先。示例中的物件、灯具、植物、颜色、镜头和天气都可省略。模型错误先回原文件处理。


Load this file when the uploaded render belongs to **Modern Minimalist Commercial Spaces (现代极简商业空间)** or **Traditional Chinese Architecture (中式古建)** instead of contemporary boutique mountain resorts.

---

## 1. Modern Minimalist Commercial Spaces (现代极简商业空间)

*Applies to: flagship retail stores, galleries, minimalist cafes/bakeries, showrooms, art museums, minimalist hotel lobbies, commercial atriums.*

### Structural & CG Defects to Watch For
- **Microcement / terrazzo / bare concrete** looking like flat grey noise or plastic without subtle trowel marks, aggregate variation, or joints.
- **Brushed stainless steel / anodized aluminum / blackened metal** turning into noisy mirror-chrome or flat dull grey.
- **Display lighting / linear LEDs / track spotlights** blowing out into harsh white bars with no realistic falloff, wall grazing, or product shadow.
- **Large glass storefronts / vitrines** showing double reflections, heavy green tint, or zero interior depth.
- **Over-clean sterile floors** with no subtle specular reflection of overhead architectural lighting or natural micro-imperfections.

### Reusable Commercial Minimalist Material & Lighting Block
```text
COMMERCIAL MINIMALIST MATERIALS & LIGHTING: architectural-gallery photography look, crisp, restrained, high-craft materiality. Microcement and fair-faced concrete with fine subtle trowel marks, faint formwork seams, and soft tonal variation—never flat plastic grey; honed travertine or limestone with real open pores and fine joints; brushed stainless steel and anodized aluminum with directional fine satin sheen and soft specular rolloff, never noisy chrome; clear low-iron storefront and display glass with subtle physically correct reflections. LAYERED COMMERCIAL LIGHTING, dimensional and museum-grade: concealed linear wall-washers and cove lights grazing vertical surfaces with smooth tonal gradients (3500–4000K neutral-warm white, never yellow); directional track spotlights creating focused soft-edged pools on hero displays, counters, and seating without blowing out highlights; balanced natural daylight from skylights or glass facades introducing cool-neutral contrast against warm interior accents. Clean vertical lines, true-to-life neutral color balance (5000–5200K day), generous negative space, crisp shadows with readable darks, no HDR, no neon, no clutter added.
```

### Recommended Default 3-Prompt Set (Modern Minimalist Commercial)
1. **Prompt 1 — 晴天自然光（商业级摄影质感）**: Crisp architectural daylight raking across concrete/stone/metal volumes, geometric sun patches with soft edges, neutral 5200K balance, subtle interior accent lights on.
2. **Prompt 2 — 阴天柔光（美术馆级极简质感）**: Ultra-clean diffuse overcast daylight (5500K), zero harsh sun patches, pure material contrast (stone vs. steel vs. oak vs. plaster), interior track/linear lights carrying the dimensional layering.
3. **Prompt 3 — 推荐氛围场景（按空间自选）**:
   - *Street-facing flagship / cafe / storefront* -> **蓝调傍晚（Blue-Hour Dusk）**: Warm-neutral 3500–4000K interior glowing like a lantern through crystal-clear storefront glass against a deep cool blue street dusk, subtle reflections on damp/clean stone paving.
   - *Indoor gallery / showroom / atrium* -> **夜晚闭馆级灯光（Evening Gallery Lighting）**: Pure architectural lighting showcase—precise light cones, grazing wall-washers, deep calm shadows, soft specular sheen on stone/concrete floors.

### Style-Specific Adjustment Toggles
- 金属反光太刺眼：`Brushed stainless steel and anodized metal have a soft directional satin sheen, never mirror-chrome.`
- 空间显得太冷清空洞：`Add subtle natural material warmth in the oak, travertine, and 3800K accent pools while keeping walls strictly neutral.`
- 线性灯带过曝成白条：`Linear LED strips and cove lights show a smooth, soft falloff gradient with no blown-out hot white lines.`

---

## 2. Traditional Chinese Architecture (中式古建)

*Applies to: ancient temples, traditional timber halls, Siheyuan courtyards, Jiangnan classical gardens, Ming/Qing wooden pavilions, pagodas, stone bridges, historic streetscapes.*

### Structural & CG Defects to Watch For
- **Dougong (斗拱), rafters (椽子), and carved lattice windows (花格窗/棂花)** melting, warping, or losing geometric rhythm—must lock strictly 1:1.
- **Blue-grey clay roof tiles (小青瓦 / 筒瓦)** rendered as flat grey planes without overlapping concave/convex tile courses, drip tiles (滴水瓦当), or upturned eaves (飞檐).
- **Lacquered red/dark-brown timber columns & beams** looking like glossy plastic or neon red instead of aged mineral-pigment timber with subtle patina and wood grain.
- **Whitewashed walls (粉墙)** looking flat pure white instead of weathered lime plaster with subtle dampness/patina near the stone plinth (台基) and eave drip lines.
- **Stone steps, plinths, and balustrades (青石台阶/须弥座)** lacking chisel marks, worn smooth treads, lichen, and moss in joints.
- **Artificial "theme-park" look**: Oversaturated red lanterns, neon golden roofs, or fake theatrical fog.

### Reusable Traditional Chinese Architecture Material & Lighting Block
```text
TRADITIONAL CHINESE ARCHITECTURE MATERIALS & PATINA: authentic historic architectural photography, never a theme-park or newly painted CG look. Strictly preserve 1:1 all traditional joinery, upturned eaves (feiyan), dougong bracket sets, rafters, carved wooden lattice screens, roof ridges, and stone plinth proportions without distortion or melting. Roofs: real overlapping blue-grey clay tiles (xiaoqingwa / cylindrical tiles) with visible tile courses, eave drip tiles, crisp ridge caps, subtle weathering, and a touch of moss in shaded valleys. Timber: aged dark chestnut or muted cinnabar-red lacquered wood with visible wood grain, subtle satin-matte patina, and authentic mortise-and-tenon shadow lines—never glossy plastic, never neon red. Walls & Stone: hand-troweled lime-plaster white walls with natural subtle aging, faint rain-drip marks under eaves, and weathered dark grey bluestone/granite plinths and steps with worn smooth edges, chisel texture, and moss in crevices. Clear aged-paper or clear flat glass in lattice windows as appropriate to the render.
```

### Recommended Default 3-Prompt Set (Traditional Chinese Architecture)
1. **Prompt 1 — 晴天上午（商业级摄影质感）**: Clear directional late-morning sunlight with deep crisp eave shadows carving out the dougong/rafters, polarizing-filter cerulean sky, clean neutral-white walls with cool blue-grey shadow sides, authentic weathered materials.
2. **Prompt 2 — 秋天（自然混色，古建最经典）**: Natural mix of golden ginkgo, crimson maple, and deep green pines/cypresses framing the dark grey tiled eaves and white walls; fallen ginkgo/maple leaves on worn bluestone paving; low warm-neutral afternoon sun without yellowing the whole frame.
3. **Prompt 3 — 推荐氛围场景（按古建类型自选）**:
   - *Jiangnan gardens / white-wall courtyards / stone bridges* -> **春天烟雨（Spring Misty Rain）**: Ink-painting aesthetic—wet glistening bluestone, dark rain-soaked clay tiles dripping fine water strands from upturned eaves, pale mist veiling distant eaves, fresh tender bamboo and moss.
   - *Northern courtyards / timber halls / temples* -> **冬天雪后晴天（Winter Sunny Snow）** or **初雪清晨（Light Morning Snowfall）**: Crisp white snow tracing every clay tile ridge and upturned eave against deep dark timber, muted red columns, and clear winter blue sky.
   - *Historic alleys / night-tour pavilions* -> **蓝调夜景（Restrained Blue-Hour Night）**: Subtle warm-white architectural uplighting on eaves and timber brackets, soft paper-lantern glow (never neon orange), deep indigo sky, wet stone reflections.

### Style-Specific Adjustment Toggles
- 斗拱/窗格变形：`Strictly preserve the exact geometry of the dougong brackets, rafters, and carved wooden window lattices with razor-sharp straight lines.`
- 木柱红得像塑料/景区：`Aged, muted traditional mineral-red or dark walnut timber with a matte-satin patina and visible wood grain, never bright neon red or glossy plastic.`
- 屋瓦太新太假：`Weathered traditional dark grey clay tiles with subtle tonal variation, overlapping courses, and a hint of moss in shaded areas.`
- 过度戏剧化像古装剧特效：`Real documentary architectural photography, restrained natural lighting, no theatrical fog, no glowing neon lanterns.`
