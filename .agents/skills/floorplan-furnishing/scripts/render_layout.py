"""Open a native, verified model.blend in background mode before this script.
Only the preview is sectioned. An optional new .blend receives uncut material assignments.
Usage: blender -b model.blend --threads 6 --python-exit-code 1 --python render_layout.py -- overview.png [styled.blend]
"""
import bpy, bmesh, sys, math, os, json
from pathlib import Path
from mathutils import Vector, Quaternion
from functools import lru_cache

dest = Path(sys.argv[sys.argv.index('--')+1]).resolve()
if dest.exists() or dest.suffix.lower()!=".png" or not bpy.data.filepath:
    raise ValueError("Provide a saved input model and an unused .png destination")
opts=sys.argv[sys.argv.index("--")+2:]
styled=Path(opts[0]).resolve() if opts else None
if styled and (styled.exists() or styled.suffix.lower()!=".blend"):
    raise ValueError("Choose a new .blend destination")
source_path=Path(bpy.data.filepath)
plan_path=source_path.with_name("plan.json")
plan=json.loads(plan_path.read_text("utf-8-sig")) if plan_path.exists() else {}
# Styles are local catalog entries, never file names supplied by the plan.
style_id=plan.get("style")
palette={}
if "style" in plan:
    catalog=Path(__file__).resolve().parents[1]/"assets"/"palettes.json"
    palettes=json.loads(catalog.read_text("utf-8"))
    if not isinstance(style_id,str) or style_id not in palettes:
        raise ValueError("未知风格。请选择 "+", ".join(palettes))
    palette=palettes[style_id]
    print("Palette",style_id)
keep=plan.get("style_keep",[])
choices={'wall','floor','step','paving','oak','walnut','pine','case','feet','counter',
         'sofa','seat','duvet','cushion','garden','water','lighting'}
if not isinstance(keep,list) or any(not isinstance(k,str) or k not in choices for k in keep):
    raise ValueError("style_keep 仅接受以下材质标记组成的列表。"+", ".join(sorted(choices)))
garden=plan.get("courtyard",plan)
kinds={row["id"].lower():row["kind"] for obj in (plan,garden)
       for field in ("items","surfaces","objects") for row in obj.get(field,[])}

sc = bpy.context.scene
if palette:
    sc["layout_style"]=style_id
    sc["layout_keep"]=",".join(keep)
source = list(sc.objects)
items = {o.get('layout_id'):o for o in source}
assert len(items)==len(source) and None not in items and items
print('Opened',Path(bpy.data.filepath).name,'with',len(source),'layout solids')
sc.render.engine='CYCLES'
sc.cycles.device='CPU'
sc.cycles.samples=int(os.environ.get('AXON_SAMPLES','16'))
sc.cycles.use_adaptive_sampling=True
sc.cycles.adaptive_threshold=.04
sc.cycles.use_denoising=True
sc.cycles.max_bounces=4
sc.cycles.diffuse_bounces=2
sc.cycles.glossy_bounces=1
sc.cycles.transparent_max_bounces=8
sc.cycles.sample_clamp_indirect=4
sc.cycles.seed=21
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=-.14
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
sc.render.image_settings.color_depth='8'
sc.render.filepath=str(dest)
sc.render.film_transparent=False
sc.render.use_stamp_filename=False
sc.render.use_stamp_date=False

def rgb(value):
    value=value.removeprefix('#')
    def channel(s):
        x = int(s,16)/255
        return x/12.92 if x<=0.04045 else ((x+.055)/1.055)**2.4
    return tuple(channel(value[i:i+2]) for i in (0,2,4))+(1.0,)

class Shade:
    def __init__(self,name,color,rough=.68,bevel=.008):
        m = self.m = bpy.data.materials.new(name)
        m.use_nodes=True
        if palette:
            m.diffuse_color=rgb(color)
        self.nodes=m.node_tree.nodes
        self.link=m.node_tree.links.new
        self.shader=self.nodes.get('Principled BSDF')
        self.shader.inputs['Base Color'].default_value=rgb(color)
        self.shader.inputs['Roughness'].default_value=rough
        self.pos=self.nodes.new('ShaderNodeTexCoord')
        if bevel>0:
            n=self.nodes.new('ShaderNodeBevel')
            n.inputs['Radius'].default_value=bevel
            n.samples=2
            self.link(n.outputs['Normal'],self.shader.inputs['Normal'])
    def put(self,x,slot):
        if isinstance(x,bpy.types.NodeSocket): self.link(x,slot)
        elif isinstance(x,str):slot.default_value=rgb(x)
        else:slot.default_value=x
    def mix(self,fac,a,b):
        n=self.nodes.new('ShaderNodeMixRGB')
        for x,s in zip((fac,a,b),n.inputs): self.put(x,s)
        return n.outputs[0]
    def math(self,op,a,b=0):
        n=self.nodes.new('ShaderNodeMath')
        n.operation=op
        self.put(a,n.inputs[0]);self.put(b,n.inputs[1])
        return n.outputs[0]
    def tex(self,scale=(1,1,1),generated=False):
        n=self.nodes.new('ShaderNodeVectorMath')
        n.operation='MULTIPLY'
        self.link(self.pos.outputs['Generated' if generated else 'Object'],n.inputs[0])
        n.inputs[1].default_value=scale
        return n.outputs[0]
    def noise(self,scale,a,b,contrast=1.0,detail=4.0):
        n=self.nodes.new('ShaderNodeTexNoise')
        self.link(self.tex(scale),n.inputs['Vector'])
        n.inputs['Scale'].default_value=1
        n.inputs['Detail'].default_value=detail
        n.inputs['Roughness'].default_value=.63
        fac=n.outputs['Fac']
        if contrast!=1:
            fac=self.math('ADD',self.math('MULTIPLY',fac,contrast),.5-.5*contrast)
        return self.mix(fac,a,b)
    def relief(self,scale,strength,distance):
        # Bump mapping changes shading only. Keep the procedural bevel beneath it.
        noise=self.nodes.new('ShaderNodeTexNoise')
        self.link(self.tex(scale),noise.inputs['Vector'])
        noise.inputs['Scale'].default_value=1
        noise.inputs['Detail'].default_value=3
        bump=self.nodes.new("ShaderNodeBump")
        self.link(noise.outputs['Fac'],bump.inputs['Height'])
        bump.inputs['Distance'].default_value=distance
        bump.inputs['Strength'].default_value=strength
        normal=self.shader.inputs['Normal']
        if normal.links:
            self.link(normal.links[0].from_socket,bump.inputs['Normal'])
        self.link(bump.outputs['Normal'],normal)
    def tiles(self,a,b,gap,dx,dy,width,offset=.5):
        n=self.nodes.new("ShaderNodeTexBrick")
        n.offset=offset
        n.offset_frequency=2
        self.link(self.pos.outputs['Object'],n.inputs['Vector'])
        for k,x in [('Color1',a),('Color2',b),('Mortar',gap),('Scale',1.0),
                ('Mortar Size',width),('Mortar Smooth',.05),('Brick Width',dx),('Row Height',dy)]:
            self.put(x,n.inputs[k])
        return n.outputs['Color']
    def finish(self,c):
        self.put(c,self.shader.inputs['Base Color'])
        return self.m
    def rect(self,center,size,r=.035,coords='Generated'):
        sep=self.nodes.new('ShaderNodeSeparateXYZ')
        self.link(self.pos.outputs[coords],sep.inputs[0])
        aa=[]
        for k,half in enumerate(size):
            d=self.math('ABSOLUTE',self.math('SUBTRACT',sep.outputs[k],center[k]))
            d=self.math('MAXIMUM',0,self.math('SUBTRACT',d,half-r))
            aa.append(self.math('MULTIPLY',d,d))
        return self.math('LESS_THAN',self.math('ADD',*aa),r*r)
    def oval(self,center,size):
        sep=self.nodes.new('ShaderNodeSeparateXYZ')
        self.link(self.pos.outputs['Generated'],sep.inputs[0])
        aa=[]
        for k,half in enumerate(size):
            d=self.math('DIVIDE',self.math('SUBTRACT',sep.outputs[k],center[k]),half)
            aa.append(self.math('MULTIPLY',d,d))
        return self.math('LESS_THAN',self.math('ADD',*aa),1.0)

@lru_cache(None)
def mat(k):
    solid={
        'water':('7eb2b8',.32,.003),'rock':('958e83',.92,.01),'section':('3f4543',.83,.002),'wall':('ede8de',.81,.003),
        'slab':('b1a99d',.80,.002),'window':('85b1be',.25,.002),
        'sill':('dcd8cd',.69,.004),'trunk':('776248',.8,.01),
        'shadow':('e8e7e2',1.,0.),'case':('b7a898',.74,.012),
        'feet':('51483c',.5,.006),'metal':('bbbebb',.4,.006),
        'cold':('e6e1d4',.46,.011),'ceramic':('f5f5ef',.4,.019),
        'button':('393a39',.25,.007),'paper':('e4ddc9',.8,.009),
        'glass':('89aeb5',.42,.002)}
    active=bool(palette) and k not in keep
    if active:
        wall,floor,oak,sofa,paving=palette['swatches']
        solid.update(wall=(wall,.81,.003),case=(palette['case'],.68,.012),
                     feet=(palette['feet'],.48,.006))
        if k=='water':
            s=Shade(k,palette[k][0],.20,0)
            s.relief((5,14,2),.26,.019)
            return s.finish(s.noise((1.5,3,1),*palette[k],1.9))
    if k in solid:return Shade(k,*solid[k]).m
    s=Shade(k,'ded8cc',.66,.012)
    if active:
        principal={'paving':paving,'floor':floor,'oak':oak,'sofa':sofa}
        if k in principal or k in palette:
            s.m.diffuse_color=rgb(principal[k] if k in principal else palette[k][0])
        if k in ('paving','step','garden'):
            s.relief((32,32,2),.22,.004)
        if k in ('pine','oak','walnut','floor'):
            s.shader.inputs['Roughness'].default_value=palette['roughness']
        if k in ('sofa','seat','duvet','cushion'):
            s.relief((120,120,80),.2,.0008)
        if k=='paving':
            a,b,c,gap=palette[k]
            first=s.noise((12,12,2),paving,a,1.6)
            other=s.noise((12,12,2),b,c,1.6)
            return s.finish(s.tiles(first,other,gap,*palette['paving_module']))
        if k=='step':
            return s.finish(s.tiles(*palette[k],*palette['step_module']))
        if k=='oak':
            return s.finish(s.noise((2,21,4),oak,palette['oak_light'],2.3))
        scales={'garden':((15,15,15),2.1),'walnut':((2,30,6),2),
                'pine':((3,20,2),1.8),'counter':((27,30,22),1.4)}
        if k in scales:
            scale,contrast=scales[k]
            return s.finish(s.noise(scale,*palette[k],contrast))
    if k=='paving':
        a=s.noise((12,12,2),'bb7960','cc9a77',1.5)
        b=s.noise((12,12,2),'dca984','d09877',1.5)
        return s.finish(s.tiles(a,b,'946d56',.29,.175,.004))
    if k=='floor':
        if active:
            a,b,c,gap=palette['floor']
            stone=palette['floor_module'][3]==0
            grain=(16,16,3) if stone else (1.75,32,3)
            base=s.noise(grain,floor,a,1.1)
            alt=s.noise(grain,b,c,1.4)
            planks=s.tiles(base,alt,gap,*palette['floor_module'])
        else:
            a=s.noise((1.75,32,3),'d7b992','e6cda6',1.1)
            b=s.noise((1.65,44,3),'d3af8d','d5b992',1.4)
            planks=s.tiles(a,b,'967653',1.6,.169,.00195)
        # For rectangular wet rooms only, use the actual room outline.
        tiled={i["room"] for i in plan.get("items",[]) if i["kind"] in
               ("bathtub","washer","shower","toilet","hob")}
        ceramic=s.tiles('cacbc6','d7d6cf','969c99',.232,.232,.003,0.)
        for room in plan.get("rooms",[]):
            if room["id"] not in tiled: continue
            pts=room["polygon"]
            x,y=zip(*pts)
            if len(set(x))!=2 or len(set(y))!=2: continue
            center=((max(x)+min(x))/2000,(max(y)+min(y))/2000)
            half=((max(x)-min(x))/2000,(max(y)-min(y))/2000)
            mask=s.rect(center,half,.001,"Object")
            planks=s.mix(mask,planks,ceramic)
        return s.finish(planks)
    if k=='tile':
        return s.finish(s.tiles('d8d6ce','dbd9cd','a5a69c',.238,.238,.003,0))
    if k=='step':
        return s.finish(s.tiles('b36b4c','c57a5b','835c47',.3,.145,.0035))
    if k.startswith('leaf'):
        c={'leaf0':('30543a','89a54c'),'leaf1':('194b39','569050'),
           'leaf2':('567039','b1b55f'),'leaf3':('31563d','84a87b')}[k]
        mid=s.noise((7,7,9),*c,3.0)
        high=s.noise((42,42,44),c[0],'b2bc73',3.4)
        return s.finish(s.mix(.35,mid,high))
    if k=='garden':return s.finish(s.noise((15,15,15),'594e35','808b50',2.1))
    if k=='walnut':return s.finish(s.noise((2,30,6),'7d4c32','a36641',2.0))
    if k=='oak':return s.finish(s.noise((2,21,4),'b37d4b','d4a36b',2.3))
    if k=='pine':return s.finish(s.noise((3,20,2),'9b754f','bf9262',1.8))
    if k=='counter':return s.finish(s.noise((27,30,22),'d3cfbe','ebeadf',1.4))
    if k in ('sofa','seat','duvet','cushion'):
        a,b={'sofa':('5f8079','8eaba0'),'seat':('a55938','cc8356'),
             'duvet':('e1d9c8','f6f4ec'),'cushion':('c1cbbd','e3e5d8')}[k]
        if active and k in ('sofa','seat','cushion'):
            a,b=(sofa,palette['sofa_light']) if k=='sofa' else palette[k]
        color=s.noise((72,74,72),a,b,1.65)
        if k=='duvet':
            band=s.rect((.817,.5),(.113,.56),.01)
            stripe=s.rect((.89,.5),(.009,.56),.001)
            band_colors=palette['runner'] if active else ('8c543a','c48c65')
            fabric=s.noise((55,55,55),*band_colors,2.0)
            color=s.mix(stripe,s.mix(band,color,fabric),palette['trim'] if active else 'dcc49c')
        return s.finish(color)
    if k=='plate':
        c=s.mix(s.oval((.50,.50),(.47,.47)),'242723','918a7a')
        return s.finish(s.mix(s.oval((.50,.50),(.39,.39)),c,'373735'))
    if k=='toilet':
        c=s.mix(s.oval((.5,.5),(.45,.44)),'ebebe8','cbd1d1')
        return s.finish(s.mix(s.oval((.5,.5),(.34,.32)),c,'fafaf7'))
    if k=='bath-well':
        return s.finish(s.mix(s.oval((.17,.50),(.019,.041)),'dae1db','686e65'))
    if k=='basin-well':
        return s.finish(s.mix(s.oval((.50,.5),(.062,.036)),'dae1db','686e65'))
    if k=='sink-well':
        c=s.mix(s.oval((.52,.27),(.063,.04)),'a5a7a3','515655')
        return s.finish(s.mix(s.oval((.52,.73),(.063,.04)),c,'515655'))
    raise ValueError(k)

def style(label):
    l=label.lower()
    tag=l.split('/')
    if '/frame/' in '/'+l:
        if 'floor' in l:return 'floor'
        if 'step' in l:return 'step'
        if 'glass' in l:return 'glass'
        if 'sill' in l:return 'sill'
        if 'door' in l:return 'pine'
        return 'wall'
    if '/furniture/' in '/'+l:
        item=kinds.get('/'.join(tag[1:-1]),tag[-2].split('-')[0])
        n=int(tag[-1])
        if item=='bed' and 1<=n<=5:return ['walnut','duvet','cushion','cushion','pine'][n-1]
        if item in ('table','desk','coffee'):return 'feet' if n<5 else 'oak'
        if item in ('sink','basin','bathtub'):
            if n==2:return {'sink':'sink-well','basin':'basin-well','bathtub':'bath-well'}[item]
            if n==1 and item!='bathtub':return 'case'
            return 'metal' if item=='sink' else 'ceramic'
        if item=='chair':return 'seat' if n==1 else 'walnut'
        if item=='toilet':return 'toilet' if n==1 else 'ceramic'
        if item=='washer':return 'button' if n==4 else 'cold'
        if item=='hob':return 'plate' if n>=6 else 'button' if n==3 else 'case'
        if item=='counter':return 'counter' if n==3 else 'case'
        if item=='wardrobe':return 'case' if n==1 else 'pine'
        return {'sofa':'sofa','fridge':'cold','media':'walnut','shoe':'pine','nightstand':'pine'}.get(item,'oak')
    if l.startswith("surfaces/"):
        return {"lawn":"leaf2","planting":"garden","water":"water","deck":"pine"}.get(kinds.get(l.split("/",1)[1]),"paving")
    if l.startswith("objects/"):
        kind=kinds.get(tag[1])
        if kind=="rock":return "rock"
        if kind=="light":return "metal"
        if kind in ("table","chair","bench"):l=kind
    if 'trunk' in l:return 'trunk'
    if 'table' in l:return 'oak' if tag[-1]=='5' else 'feet'
    if 'bench' in l:return 'pine'
    if 'chair' in l:return 'seat' if tag[-1]=='1' else 'walnut'
    if 'door' in l:return 'pine'
    return 'leaf'+str(sum(map(ord,l))%4)

def section(obj,z=1.1):
    # Shell is the only sectioned geometry. Furniture and site remain intact.
    mesh=obj.data
    heights=[(obj.matrix_world @ v.co).z for v in mesh.vertices]
    if max(heights)<=z:return
    if min(heights)>=z:obj.hide_render=True;return
    if not all(abs(obj.matrix_world[i][j]-float(i==j))<1e-7 for i in range(4) for j in range(4)):
        raise ValueError("Section expects the untransformed native layout mesh")
    bm=bmesh.new()
    bm.from_mesh(mesh)
    result=bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                                plane_co=(0,0,z),plane_no=(0,0,1),clear_outer=True,dist=1e-6)
    boundary=[e for e in result['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
    caps=bmesh.ops.holes_fill(bm,edges=boundary,sides=0)['faces']
    for f in caps:f.material_index=1
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(mesh);bm.free();mesh.update()

def fingerprint():
    return {o.get('layout_id'):(tuple(o.matrix_world[:][i][:] for i in range(4)),
             tuple(tuple(v.co) for v in o.data.vertices),len(o.data.polygons)) for o in bpy.context.scene.objects}

if styled:
    original=fingerprint()
    for label,o in items.items():
        o.data.materials.clear()
        o.data.materials.append(mat(style(label)))
    sc.render.filepath="//renders/"
    bpy.ops.wm.save_as_mainfile(filepath=str(styled))
    bpy.ops.wm.open_mainfile(filepath=str(styled))
    if fingerprint()!=original or any(not o.data.materials for o in bpy.context.scene.objects):
        raise ValueError("Full-height styled model readback failed")
    if palette and bpy.context.scene.get("layout_style")!=style_id:
        raise ValueError("Material palette tag was not retained")
    print("Validated materials and unchanged geometry for",len(original),"objects")
    sc=bpy.context.scene
    items={o.get("layout_id"):o for o in sc.objects}
    mat.cache_clear()
    sc.render.filepath=str(dest)
coords=[]
for label,o in items.items():
    key=style(label)
    o.data.materials.clear()
    o.data.materials.append(mat(key))
    if '/frame/' in '/'+label.lower() or '/doors/' in '/'+label.lower():
        o.data.materials.append(mat('section' if key=='wall' else key))
        section(o)
    if o.hide_render:continue
    if key in ('floor','paving','step','garden','toilet'):
        alt={'floor':'slab','paving':'slab','step':'step','garden':'garden',
             'toilet':'ceramic'}[key]
        o.data.materials.append(mat(alt))
        for face in o.data.polygons:
            if face.normal.z<.85:face.material_index=len(o.data.materials)-1
    coords.extend(o.matrix_world @ v.co for v in o.data.vertices)
assert coords
# An infinite, neutral display surface beneath the physical section model.
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,min(v.z for v in coords)-.007))
bpy.context.object.data.materials.append(mat('shadow'))
sc.world=bpy.data.worlds.new('Soft winter sky')
sc.world.use_nodes=True
sky=sc.world.node_tree.nodes['Background']
lighting=palette if 'lighting' not in keep else {}
sky.inputs['Color'].default_value=rgb(lighting.get('sky','e1eeff'))
sky.inputs['Strength'].default_value=1.05
sun=bpy.data.lights.new('Morning','SUN')
sun.energy=3.25
sun.color=rgb(lighting.get('sun','fff0d8'))[:3]
sun.angle=math.radians(9)
sun_obj=bpy.data.objects.new('Morning',sun)
sc.collection.objects.link(sun_obj)
sun_obj.rotation_euler=Vector((.86,-.45,-1.4)).to_track_quat('-Z','Y').to_euler()

# Derive framing from the clipped native vertices and nothing else.
camera=bpy.data.cameras.new('Cutaway')
camera.type='ORTHO'
cam=bpy.data.objects.new('Cutaway',camera)
sc.collection.objects.link(cam);sc.camera=cam
direction=Vector((.112,.365,.94)).normalized()
q=(-direction).to_track_quat('-Z','Y')
q=q @ Quaternion((0,0,1),math.pi)
cam.rotation_euler=q.to_euler()
local=[q.inverted() @ v for v in coords]
lo=[min(v[i] for v in local) for i in range(3)]
hi=[max(v[i] for v in local) for i in range(3)]
center=Vector([(a+b)/2 for a,b in zip(hi,lo)])
cam.location=q @ center + direction*max(28,(hi[2]-lo[2])*2)
camera.clip_end=max(1000,(hi[2]-lo[2])*6)
width,height=hi[0]-lo[0],hi[1]-lo[1]
long_side=int(os.environ.get('AXON_SIZE','1800'))
aspect=min(1.5,max(1.12,width/height))
sc.render.resolution_x=long_side
sc.render.resolution_y=round(long_side/aspect)
camera.ortho_scale=max(width,height*aspect)*1.126
bpy.context.view_layer.update()
bpy.ops.render.render(write_still=True)
print('Section written',dest,'Native source left untouched.')
