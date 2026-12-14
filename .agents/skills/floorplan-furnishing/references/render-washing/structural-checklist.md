# Pre-Prompt Structural Defect Inspection Checklist

> 本页改编自 commercial-arch-render-washing。先读[洗图流程](../render-washing.md)。仅选用符合本机位、已知材质、保留物与季节的语句。原图构图和设计依据优先。示例中的物件、灯具、植物、颜色、镜头和天气都可省略。模型错误先回原文件处理。


Before writing any render-washing prompt, scan the uploaded render against these categories and present a concise table (`位置 | 问题 | 处理`) to the user.

## 1. Glass & Reflections
- **Capsule / bubble balustrades**: Curved upper-walkway glass rendered as rounded, bulging, chrome-like capsules instead of flat glass. -> *Fix*: Use the Anti-Capsule Glass Balustrade block.
- **Double / ghost reflections**: Offset duplicate images of trees or buildings overlaid on a window pane. -> *Fix*: Specify `a single clean layer of clear low-iron tempered flat glass, no double images, no ghosting`.
- **Grey/green haze or opaque bands**: Glass looks foggy or has an opaque grey reflective stripe across the lower half. -> *Fix*: Specify `crystal clear from top to bottom, high transparency, no opaque grey reflective band`.
- **Fluted glass turning solid black**: Reeded partitions lose their vertical ribs. -> *Fix*: Specify `crisp fine vertical ribs, partly translucent, soft stretched reflections, never a flat black panel`.

## 2. Water & Shoreline
- **Water boundaries** — Distinguish a designed straight edge from a meshing artifact. Keep the exact shoreline and corners. Correct excessive dark outlines and implausible reflections. Refer broken boundaries back to the model.
- **Thick dark outline**: A heavy black/grey border separating water from lawn or paving. -> *Fix*: Explicitly remove the dark outline and replace with weathered stone coping/revetment.
- **Opaque milky-cyan flat plane**: No water depth, no bottom visibility, weak reflections. -> *Fix*: Require translucent shallow edges showing river pebbles/sand, deepening toward the center, with crisp mirror reflections.
- **Floating timber decks** — Check the model for supports or a cantilever. Restore contact shadows on existing edges only. Never invent posts or hide missing geometry.

## 3. Terrain, Lawn & Vegetation
- **Smooth low-poly green CG hills**: Mound-like pale green hills with polygon facets and sparse scattered sprite trees. -> *Fix*: Replace with `a real continuous forested mountain with dense layered trees and natural variation, keeping its exact silhouette`.
- **Blurry flat mint-green lawns / oval patches**: Featureless green plane or pasted-on oval grass patches. -> *Fix*: Replace with finely textured real lawn with natural color variation and soft edges.
- **Cutout / floating plants & sparse speckled leaves**: Individual sprigs floating without roots or white noise dots on foliage. -> *Fix*: Require natural clumps rooted in real soil with contact shadows; `clean, smooth, noise-free foliage, no speckle`.
- **Flat disc-like pine needles**: Pine foliage rendered as flat circular pads. -> *Fix*: Upgrade to three-dimensional layered needle clusters with real bark.
- **Floating red particle artifacts**: Stray floating flecks or red leaf particles stuck in mid-air or on eaves. -> *Fix*: Explicitly remove floating particles.

## 4. Architecture, Roofs & Paving
- **Featureless grey roofs** — Confirm the actual roof finish. Keep the existing outline, ridge and eaves. Restore visible seams or tile texture only where specified.
- **Blown-out white paving / skylights / tables**: Overexposed pure-white zones with lost texture (e.g., round coffee tables glowing like white discs). -> *Fix*: Recover real stone/lacquer material, crisp narrow slab joints, and soft tonal gradation.
- **Paving looking like steps**: Perspective-stretched narrow stone bands under corridors. -> *Fix*: Specify `flat, continuous walkway at one level with consistent slab joints, never looking like steps`.
- **Floating panels, planters or ledges** — Check their actual attachment in the model. Only adjust contact shadows on verified surfaces.
- **Truncated handrails / missing joints**: Handrails ending abruptly in mid-air or beams lacking connection details. -> *Fix*: Keep exact endings (do not invent fake railings) or add subtle metal connection details; flag to the user to fix in the 3D model if structural.
- **Stray black wedges / slots / cropping artifacts**: Black frame corners at image edges or stray grey blocks next to chair legs. -> *Fix*: Remove stray blocks/slots in prompt; advise user to crop frame edges before uploading.

## 5. Interior Furniture, Lighting & Color Cast
- **Overall yellow/beige cast or salmon-pink timber**: Warm CG white balance turning white walls yellow and wood decks pink/orange. -> *Fix*: Enforce neutral white balance (5200–5500K) and natural oak/walnut/teak tones.
- **Star-shaped lens flares**: Harsh CG sun bursts on columns or roof edges. -> *Fix*: Explicitly remove (`no lens flare, no star-shaped glare`).
- **Blank identical books**: Bookshelves filled with uniform blank blocks. -> *Fix*: Give varied heights, thicknesses, muted colors, subtle spine text, and a few leaning books.
- **Black tea / flat tableware / ungrounded chairs**: Tea rendered solid black, cushions flat, chairs intersecting tabletops. -> *Fix*: Specify clear amber-green tea, matte ceramic glaze highlights, woven fabric folds, and clear soft contact shadows.
