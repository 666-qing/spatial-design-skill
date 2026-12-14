# Viewpoint-Specific Prompt Recipes

> 本页改编自 commercial-arch-render-washing。先读[洗图流程](../render-washing.md)。仅选用符合本机位、已知材质、保留物与季节的语句。原图构图和设计依据优先。示例中的物件、灯具、植物、颜色、镜头和天气都可省略。模型错误先回原文件处理。


Calibrate prompt structure, focal length, and length to the camera viewpoint.

---

## 1. Interior & Window-View Shots
*(Bedrooms, restaurants, tea rooms, reading nooks, lobbies, stairwells)*

- **Focal length**: `20mm` (large hall/lobby), `24mm` (standard room/bedroom), `35mm` (window tea table).
- **Mandatory blocks**:
  1. `HIGHEST PRIORITY CONSTRAINTS` (1:1 architecture & furniture inventory)
  2. `Necessary corrections` (structural defects + unified glass + anti-yellow/anti-orange)
  3. `LAYERED INTERIOR LIGHTING` (5-layer dimensional lighting—mandatory for *all* weathers)
  4. `Materials` (open-pore walnut/oak, hand-troweled lime plaster, honed slate/stone, woven linen/boucle, matte ceramic glaze, soft contact shadows)
  5. `THE COURTYARD / WINDOW VIEW AS THE HIGHLIGHT` (slightly brighter and cooler than the interior for natural warm-cool separation)
- **Best Prompt 3 picks**:
  - Tea rooms / reading nooks -> *Spring night rain*, *Winter dusk snowfall*, *Autumn full-moon night*, *Spring morning mist*
  - Dark bedrooms / window lounges -> *Overcast soft daylight* (most realistic) or *Layered 3500–4000K night*
  - Large glass-wall restaurants -> *Summer after-rain evening* or *Layered night*

---

## 2. Exterior Courtyards, Pavilions & Corridors
*(Courtyard plazas, moon gates, covered corridors, pavilion decks, ponds)*

- **Focal length**: `24mm at f/8` (day) or `24mm at f/4–f/5.6` (night/dusk).
- **Mandatory blocks**:
  1. `HIGHEST PRIORITY CONSTRAINTS` (1:1 massing, paths, pavilions, walls)
  2. `Necessary corrections` (Water & Water Edge block if pond present; Anti-Capsule Glass block if balustrades present; smooth CG hills -> real forested mountains; blown-out paving recovery)
  3. `COLOR AND LIGHT` (Exterior Polarizing-Filter block for daylight; Layered Lighting for covered eaves/pavilions)
  4. `MATERIAL TEXTURE` (honed stone paving, hand-troweled white plaster, weathered timber, dark clay roof tiles, mossy rock)
- **Best Prompt 3 picks**:
  - Covered timber corridors -> *Winter night snowfall* or *Spring misty rain*
  - Large reflective ponds / pavilions -> *Summer sunset afterglow* or *Winter sunny morning after snow*
  - Hydrangea small courtyards -> *Summer plum rain* or *Early autumn blue-hour night*
  - Moon gate / white-wall entrances -> *Spring misty rain*

---

## 3. Close-Up Landscape Details
*(Rock-and-pine corners, small stone waterfalls, dry-landscape details)*

- **Focal length**: `50mm lens at f/5.6` (day) or `f/4` (snow/dusk) with a `natural slight depth of field`.
- **Focus**: Tactile micro-texture—wet dark tide lines, submerged stones visible through shallow water, concentric ripples, 3D pine needle clusters, weathered limestone pores, black-grey slate chips.
- **Best Prompt 3 picks**: *Winter light snowfall* (ink-painting contrast with pine & white wall) or *Spring misty rain*.

---

## 4. Aerial Drone Perspective (Oblique Bird's-Eye)
*(Full resort overview from an elevated angle)*

- **Camera cue**: `as if shot by a high-end drone with a full-frame camera`, `no model or miniature look`, `subtle atmospheric haze lightening the far hills for natural depth`.
- **Key upgrades**:
  - Resolve existing roof textures at the visible scale. Preserve the designed finish, outline and ridge.
  - Curved white shells -> light grey-white standing-seam metal with fine regular seams.
  - Smooth CG hills -> continuous dense forest canopy with natural height/color variation.
  - Preserve exact pond edges and use a believable depth gradient and sky reflections.
- **Best Prompt 3 picks**: *Winter sunny morning after snow* or *Early autumn golden hour*.

---

## 5. Strict Top-Down Orthographic Plan (CRITICAL: Keep Short!)

> **Lesson learned**: Long, micro-detailed prompts fail on strict top-down plans and look fake/collage-like because micro-textures (eave thickness, underwater pebbles, curb joints) are invisible from directly overhead.

**Rules for Top-Down Plans**:
1. Keep the prompt to **8–10 concise sentences**.
2. Lock `strictly orthographic top-down view directly overhead, no perspective tilt, no rotation, no cropping` and `keep the exact site layout 1:1, add or remove nothing`.
3. Only upgrade **macro-visible surfaces** already present, such as roof ridges, paving tone, lawn texture, pond reflections and tree crowns.
4. Lock **one unified shadow direction** matching the raw render (e.g., `late-morning sun from the upper right, all shadows falling consistently toward the lower left`).
5. Add `real high-altitude drone photograph, no model or miniature look, natural contrast, no HDR`.

### Concise Top-Down Skeleton (Sunny Day)
```text
Render the supplied site view as a clear architectural aerial photograph on a sunny day. Keep the strictly orthographic overhead projection without perspective, tilt, rotation or cropping. Preserve the full frame, site boundary and every visible footprint exactly. Add or remove nothing. Resolve only existing roof finishes, retaining the original ridge lines and colors. Preserve all path widths, paving boundaries and water edges. Refine visible plant groups within their exact crown outlines. Use the original light direction with consistent shadows across the whole site. Keep a neutral white balance, controlled highlights and natural contrast without a miniature effect.
```
