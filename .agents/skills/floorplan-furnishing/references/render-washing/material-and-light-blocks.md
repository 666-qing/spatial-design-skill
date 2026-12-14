# Reusable Material, Light & Weather Prompt Blocks

> 本页改编自 commercial-arch-render-washing。先读[洗图流程](../render-washing.md)。仅选用符合本机位、已知材质、保留物与季节的语句。原图构图和设计依据优先。示例中的物件、灯具、植物、颜色、镜头和天气都可省略。模型错误先回原文件处理。


Select only the clauses supported by the current image. Use the source lens and focus where known. Otherwise preserve perspective without guessing a focal length.

---

## 1. Opening & Commercial Photography Constraint Frame

### Sunny Day (Strict 1:1 Commercial Photography Baseline)
```text
AI render-washing: turn this raw real-time [interior / exterior / aerial-view] render into a commercial-grade photorealistic architectural photograph of [space description] (high-end architectural photography look). HIGHEST PRIORITY CONSTRAINTS: strictly keep the original camera angle, perspective, composition and all architecture [and furniture] 1:1, with no cropping, no distortion and no added or removed elements: [concise inventory of key elements]. Strictly preserve the basic properties of every material and only upgrade it to photographic realism. Necessary corrections: (1) ...
```

### Seasonal Variant (Lock Shape/Position, Unlock Vegetation Color)
```text
AI render-washing: turn this raw real-time [interior / exterior] render into a commercial-grade photorealistic architectural photograph of [space description] (high-end architectural photography look). Keep the exact camera angle, composition, perspective and the shapes and positions of everything: [concise inventory]. Do not add new objects. Only shapes and positions are locked, the colors of the vegetation are not locked. Corrections: ...
```

### Closing Photography Anchor
- **Standard Interior / Courtyard**: `Ultra-realistic commercial architectural photography, full-frame professional DSLR, 24mm lens at f/8, RAW quality, top-tier sharpness, true photographic texture, no AI smudging, no cartoon feel, no CG look, a real documentary photograph.`
- **Close-up / Tea Table / Landscape Corner**: `Shot on a full-frame DSLR with a 35mm–50mm lens at f/5.6, natural slight depth of field, extreme fine detail, a real commercial architectural photograph, no CG look, no AI smudging.`
- **Night / Blue Hour**: `Shot on a full-frame DSLR with a 24mm lens on a tripod, long-exposure look, extreme fine detail, a real commercial architectural night photograph, no CG look, no AI smudging.`

---

## 2. Unified Glass & Balustrade Block

### Standard Flat Glass (Windows, Curtain Walls, Glass Doors)
```text
GLASS, unified throughout: a single clean layer of clear, low-iron tempered flat glass, perfectly planar, with high transparency and a very subtle, soft, physically correct reflection, a barely visible light green edge tint, no double images, no ghosting, no warping, no wavy distortion, no mirror-chrome look, no grey opaque reflective band, no milky areas, so the view through it stays crystal clear.
```

### Glass Balustrades (Anti-Capsule / Anti-Bubble Upgrade)
Use whenever curved walkways or balconies show rounded/bulging/chrome-like glass railings:
```text
GLASS, unified throughout: every glass balustrade panel is a flat rectangular panel of clear, low-iron tempered glass with perfectly straight edges and sharp corners, fixed with slim metal clips or posts, perfectly planar, never capsule-shaped, never bubble-shaped, never rounded, never bulging. The glass is highly transparent with a very subtle, soft, physically correct reflection of the sky, a barely visible light green edge tint, no mirror-chrome look, no warping, no wavy distortion, no milky areas. Every panel looks identical in transparency and reflection, and on the curved walkway the panels follow the curve as straight flat segments.
```

### Follow-up Rescue Prompt (if capsule glass still appears in same chat)
```text
The balustrade glass on the curved upper walkway is still capsule-shaped. Redo it: every panel is a flat, tall, rectangular sheet of clear tempered glass with sharp 90-degree corners and perfectly straight edges, like a standard architectural glass railing, with no rounded or bulging shapes and no chrome reflections. Keep everything else exactly as it is.
```

### Fluted / Reeded Glass Screen (Indoor Partitions)
```text
Fluted glass screen: a realistic reeded glass panel with crisp fine vertical ribs, a subtle dark tint, soft stretched and distorted reflections of the surroundings in the ribs, partly translucent, with a slim brushed metal frame, never a flat black panel and never frosted white glass.
```

---

## 3. Water & Water Edge Block

Use for all courtyard ponds, pools, and streams:
```text
WATER AND WATER EDGE: keep the exact water footprint, water level, bank geometry, straight edges, curves, decks and existing supports. Use a subtle depth gradient with soft reflections of the visible surroundings and fine ripples appropriate to the weather. Recover detail at the waterline, retain natural contact shadows and soften raster artifacts. No thick artificial outline or milky flat cyan. Do not reshape the shore, add rocks or invent structures.
```

---

## 4. Layered Interior Lighting Block (All Weathers)

Use for **every interior space** (sunny, overcast, rain, snow, or night) to guarantee dimensional commercial photography depth and avoid flat grey lighting or yellow casts:
```text
LAYERED INTERIOR LIGHTING, rich and dimensional, never flat: a clearly directional key light from the windows with a smooth falloff from bright near the glass to a soft deeper tone at the back of the room; soft bounce fill from the walls and ceiling that lifts the shadows without flattening them; accent light pools from the lamps, pendants and concealed lights in a neutral warm white (around 3500 to 4000K, never yellow), forming warm pockets of light; a clear gradient of light and shadow across the floor, the table and the walls that gives depth between the foreground, the midground and the background; gentle soft shadows with a defined direction under furniture, plus soft contact shadows; the window view slightly brighter and cooler than the interior for natural warm-cool separation. Medium-high contrast with a gentle S-curve, rich tonal depth, detail kept in the shadows, no crushed blacks, no overexposure, no flat even grey lighting, no HDR look. This holds true in any season and weather: in overcast, rain or snow the window light is a soft but still clearly directional gradient, and the lamps and accent lights carry the layering.
```

### Interior Color Correction (Anti-Yellow / Anti-Orange)
```text
Color correction: neutral white balance around 5200K, remove any overall yellow or beige cast; plaster walls become a clean soft neutral off-white with fine hand-troweled texture; timber tones stay natural walnut or light oak with open grain and a soft satin sheen, never orange or yellow.
```

---

## 5. Exterior Polarizing-Filter Color & Light Block

Use for crisp, vivid-yet-natural outdoor daylight (solves both "too pale/washed out" and "too yellow"):
```text
COLOR AND LIGHT: a clean, vivid, commercial landscape-photography look, as if shot with a circular polarizing filter. A deep, clear cerulean-blue sky with a natural top-to-horizon gradient and a few wispy high clouds, never pale, never grey. Directional late-morning sunlight with clear highlights and well-defined soft-edged shadows, medium-high contrast with a gentle S-curve, rich tonal depth. Sunlit white walls stay clean neutral white with a slight warm highlight, and their shadow sides carry a cool blue-grey tint for natural warm-cool separation, never a yellow cast. Foliage color is rich, clean and clearly layered with strong separation between foreground, midground and background, saturated but natural and true-to-life, no HDR look, no neon. Dark, clear water with crisp mirror reflections, the water slightly deeper in tone than the sky. Crisp transparent air with strong depth.
```

---

## 6. Seasonal & Paired Weather Blocks

Always pair weather with a season. Never force 100% of plants to change color in autumn.

### Autumn (Natural Mix)
```text
Scene: AUTUMN, a clear day, a natural mix across all depth layers: some trees in soft gold and amber, others still green or yellow-green, a few crimson accents only where existing deciduous species allow, dark evergreens staying green, grasses and ferns turning straw-gold and bronze, a few fallen red and golden leaves scattered on the paving and floating on the water, the hills in a natural patchwork of green, gold, orange, a few touches of red and dark evergreens. Not every plant changes—a natural, believable mix.
```

### Spring Misty Rain (春天烟雨 — Best for corridors, moon gates, window seats)
```text
Scene: SPRING misty rain. A soft grey-blue sky with low drifting clouds and thin mist around the hills, soft diffuse overcast light with very soft shadows, stone paving wet and glistening with soft clear reflections, small puddles in the joints, fine rain ripples, raindrops dripping in thin lines from the eaves, trees in fresh tender yellow-green new leaves with raindrops, a few pale petals on the wet paving, deep lush moss and fresh ferns. Neutral to slightly cool white balance, white walls clean neutral white with soft cool grey shading, medium contrast with a gentle S-curve, no flat grey, no washed-out look.
```

### Autumn Misty Rain (秋天烟雨 — Best for pavilions, courtyards)
```text
Scene: AUTUMN misty rain. A soft grey sky with low clouds drifting over the hills and thin cool mist, fine drizzle beyond the eaves, wet glistening stone and timber with soft reflections, fallen golden and russet leaves stuck on the wet paving and floating on the water, trees in soft gold and amber mixed with still-green foliage, hills in muted green, gold and orange with mist between layers. Neutral to slightly cool white balance, medium contrast with a gentle S-curve, no flat grey.
```

### Summer Plum Rain (夏天梅雨 — Best for hydrangea & fern courtyards)
```text
Scene: early SUMMER plum rain, a gentle steady drizzle. Soft grey-white sky with low clouds and thin mist among the hills, paving wet and glistening with soft reflections, fine rain ripples on the pond, hydrangeas in full bloom heavy with rain in soft blue-violet and white, ferns and hostas deep and lush, saturated green moss, wet dark timber with a soft sheen.
```

### Summer After-Rain Sunset (夏天雨后傍晚 — Best for tea tables / ponds)
```text
Scene: SUMMER, just after an afternoon rain, early evening. Dark grey-blue clouds breaking apart with a warm golden-peach glow from the low sun on the horizon, freshly wet paving glistening with reflections, deep lush wet summer greens, thin mist rising from the hill valleys, clear pond reflections. Strong warm-cool contrast, no neon, no lens flare.
```

### Winter Night Snowfall (冬天夜雪 — Best for covered timber eaves / tea rooms)
```text
Scene: a snowy NIGHT with gentle snow falling right now. Fine, small, sparse snowflakes drifting down at natural sizes, sharp near light sources and softly blurred in the distance, no large glowing bokeh blobs, no dense blizzard. Deep blue-black night sky with cool low snow clouds. Concealed warm-white lights (3500–4000K) under the timber eaves/ceiling casting a rhythmic warm glow, covered floor mostly dry with a light dusting of snow blown along the outer edge, bare winter tree branches carrying thin lines of snow, roofs carrying clean snow with tile ridges still readable, evergreens carrying heavy snow. Strong warm-cool contrast, no overexposure, no crushed blacks.
```

### Winter Sunny Morning After Snow (冬天雪后晴天 — Best for courtyards / ponds / aerials)
```text
Scene: WINTER, a clear sunny morning after a fresh snowfall. Deep clear winter blue sky, bright low winter sunlight with long crisp blue shadows on the snow. Clean soft snow layer on lawns, roofs (tile ridges still readable) and boulder tops (dark wet rock and moss visible on sides), open dark blue-green water with a thin skim of ice along shaded edges and faint soft steam rising, bare branches with thin lines of snow, dark evergreens carrying snow. Clean neutral-white snow with soft blue shadows, never yellow, never blown out.
```

### Blue-Hour / Full-Moon Night (蓝调夜景 — Best for plazas, tea rooms, facades)
```text
Scene: [SPRING / SUMMER / AUTUMN] blue-hour night just after dusk. Deep blue sky fading to a faint warm glow near the horizon (optional: natural-sized full moon partly veiled by thin clouds). Layered neutral-warm white lighting (3500–4000K, never yellow): glowing interior windows, concealed cove/eave strips, soft uplights on key trees and rocks, low path lights, crisp mirror reflections on the water and soft reflections on stone paving. Strong warm-cool separation, balanced exposure, shadows readable, no overexposure, no crushed blacks.
```
