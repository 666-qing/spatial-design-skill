"""Run in a fresh Blender background process with -- PLAN_SOLIDS OUTPUT.blend."""
import bpy
import json
import sys
from pathlib import Path
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

source, dest = map(Path,sys.argv[sys.argv.index("--")+1:])
dest = dest.resolve()
if dest.exists() or dest.suffix.lower() != ".blend":
    raise ValueError("Choose a new .blend path")
data = json.loads(source.read_text("utf8"))
if data["units"]!="mm" or not data["solids"]:
    raise ValueError("Expected nonempty mm solids")
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.render.filepath = "//renders/"
# The default Shading workspace stores the machine's Documents path.
for screen in bpy.data.screens:
    for area in screen.areas:
        for space in area.spaces:
            if space.type == "FILE_BROWSER" and space.params:
                # The .blend file also persists unused bytes of this fixed-length buffer.
                space.params.directory = b"/" * len(space.params.directory)
                space.params.directory = b"//"
groups = {}
for s in data["solids"]:
    label = s["id"]
    path = label.rsplit("/",1)[0]
    if path not in groups:
        groups[path] = bpy.data.collections.new(path)
        scene.collection.children.link(groups[path])
    ring = [(x/1000,y/1000) for x,y in s["polygon"]]
    z,h = s["z"]/1000,s["height"]/1000
    n = len(ring)
    zs = [v/1000 for v in s.get("base_z_mm",[s["z"]]*n)]
    vertices = [(x,y,zs[i]+dz) for dz in (0,h) for i,(x,y) in enumerate(ring)]
    tris = tessellate_polygon([[Vector((x,y,0)) for x,y in ring]])
    faces = [tuple(reversed(t)) for t in tris]+[tuple(i+n for i in t) for t in tris]
    faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    mesh = bpy.data.meshes.new(label)
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    if mesh.validate():
        raise ValueError("Invalid mesh: "+label)
    obj = bpy.data.objects.new(label,mesh)
    obj["layout_id"] = label
    groups[path].objects.link(obj)
bpy.ops.wm.save_as_mainfile(filepath=str(dest))
bpy.ops.wm.open_mainfile(filepath=str(dest))
objects = list(bpy.context.scene.objects)
by_id = {o.get("layout_id"):o for o in objects}
if (len(objects) != len(data["solids"]) or len(by_id) != len(objects)
        or set(by_id) != {s["id"] for s in data["solids"]}):
    raise ValueError("Native BLEND readback failed")
for s in data["solids"]:
    obj = by_id[s["id"]]
    vertices = [obj.matrix_world @ v.co for v in obj.data.vertices]
    zs = s.get("base_z_mm",[s["z"]]*len(s["polygon"]))
    if len(vertices) != 2*len(zs) or not obj.data.polygons:
        raise ValueError("Empty or incomplete model: "+s["id"])
    for index,v in enumerate(vertices):
        i = index % len(zs)
        expected = [*s["polygon"][i],zs[i]+(s["height"] if index >= len(zs) else 0)]
        if max(abs(v[k]*1000-expected[k]) for k in range(3)) > 0.02:
            raise ValueError("BLEND vertex mismatch (mm): "+s["id"])
print("BLEND verified",len(objects),"IDs and vertex coordinates")
