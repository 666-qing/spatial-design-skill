"""Build and verify a detailed, editable garden from the unmodified layout scene, then render it."""
import bpy, json, os, sys, random, math, re, hashlib
from math import sin, cos, pi
from pathlib import Path
from mathutils import Vector as V
from mathutils.geometry import tessellate_polygon
from functools import lru_cache

dest=Path(sys.argv[sys.argv.index('--')+1]).resolve()
if not bpy.data.filepath or dest.suffix.lower()!='.blend' or dest.exists():
    raise ValueError("Open an original layout .blend and specify an unused .blend output.")
source=Path(bpy.data.filepath)
plan=json.loads(source.with_name('plan.json').read_text('utf-8-sig'))
yard=plan.get('courtyard',plan)
land=yard['landscape']
cams=land.get('cameras',[])
ids=[row['id'] for row in cams]
selected=os.environ.get('GARDEN_VIEWS','').strip()
views=selected.split(',') if selected else ids
if len(set(ids))!=len(ids) or not set(views)<=set(ids) or not all(re.fullmatch('[A-Za-z0-9_-]+',n) for n in ids):
    raise ValueError("Camera IDs must be unique ASCII slugs. Check GARDEN_VIEWS.")
if any(dest.with_name(n+'.png').exists() for n in views):
    raise ValueError("Choose unused camera filenames or a new destination folder.")
dest.parent.mkdir(exist_ok=True,parents=True)
sc=bpy.context.scene
src={o.get('layout_id'):o for o in sc.objects}
assert None not in src and len(src)==len(sc.objects)
surfs={s['id']:s for s in yard['surfaces']}
obs={s['id']:s for s in yard['objects']}
if set(surfs)!={k.split('/',1)[1] for k in src if k.startswith('Surfaces/')}:
    raise ValueError('The native model and plan have different surfaces.')
def mm(xyz):
    return V(xyz)/1000
def grade(x,y):
    p=yard['grade']
    x0,y0,z0=mm(p['origin'])
    a,b=p['rise_per_mm']
    return z0+(x-x0)*a+(y-y0)*b
def rgb(h):
    h=h.lstrip('#')
    return tuple((int(h[i:i+2],16)/255.)**2.2 for i in (0,2,4))+(1,)
def tint(h,c):
    return ''.join(f'{min(255,int(int(h[i:i+2],16)*c)):02x}' for i in (0,2,4))
def group(name):
    label='Garden · '+name
    if label not in bpy.data.collections:
        sc.collection.children.link(bpy.data.collections.new(label))
    return bpy.data.collections[label]

@lru_cache(None)
def shader(name,a,b='',scale=3.,rough=.7,bump=.002,tiles=None):
    m=bpy.data.materials.new(name)
    m.diffuse_color=rgb(a)
    m.use_nodes=True
    nd=m.node_tree.nodes
    wire=m.node_tree.links.new
    def node(k,**opts):
        n=nd.new('ShaderNode'+k)
        for key,v in opts.items():
            x=n.inputs[key.replace('_',' ')]
            if isinstance(v,bpy.types.NodeSocket):wire(v,x)
            else:x.default_value=v
        return n
    bs=nd.get('Principled BSDF')
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Base Color'].default_value=rgb(a)
    if name.startswith('Leaf'):
        bs.inputs['Subsurface Weight'].default_value=0.
        bs.inputs['Sheen Weight'].default_value=.12
        tr=node('BsdfTranslucent',Color=rgb(a))
        mix=node('MixShader')
        mix.inputs[0].default_value=.22
        wire(bs.outputs[0],mix.inputs[1]);wire(tr.outputs[0],mix.inputs[2])
        wire(mix.outputs[0],nd.get('Material Output').inputs[0])
    if not b:return m
    pos=nd.new('ShaderNodeTexCoord').outputs['Object']
    def vec(x,op,const):
        n=nd.new('ShaderNodeVectorMath')
        n.operation=op
        wire(x,n.inputs[0]);n.inputs[1].default_value=const
        return n.outputs[0]
    grain=vec(pos,'MULTIPLY',(1,16,13)) if name.startswith('Wood') else pos
    coarse=node('TexNoise',Vector=grain,Scale=scale,Detail=4.,Roughness=.65)
    fine=node('TexNoise',Vector=grain,Scale=94.,Detail=2.)
    def mix(f,c1,c2):
        n=nd.new('ShaderNodeMixRGB')
        for i,v in enumerate([f,c1,c2]):
            if isinstance(v,bpy.types.NodeSocket):wire(v,n.inputs[i])
            else:n.inputs[i].default_value=v
        return n.outputs[0]
    color=mix(coarse.outputs['Fac'],rgb(a),rgb(b))
    normal=node('Bump',Height=fine.outputs['Fac'],Strength=.49,Distance=bump).outputs[0]
    if tiles:
        w,d,x,y,offset,gap=tiles
        brick=node("TexBrick",Vector=vec(pos,'SUBTRACT',(x,y,0.)),Color1=color,
          Color2=mix(coarse.outputs[0],rgb(tint(a,.84)),rgb(tint(b,.94))),
          Mortar=rgb('71695d'),Scale=1.,Mortar_Size=gap,Mortar_Smooth=.012,
          Brick_Width=w,Row_Height=d)
        brick.offset=offset
        brick.offset_frequency=2
        normal=node('Bump',Height=brick.outputs['Fac'],Strength=.72,Distance=.004,Normal=normal).outputs[0]
        normal.node.invert=True
        color=brick.outputs['Color']
    wire(normal,bs.inputs['Normal'])
    wire(color,bs.inputs['Base Color'])
    return m

timber=shader("Wood · teak","74432a","d9a05d",2.1)
darkwood=shader("Wood · charred ash","503425","a47e59",2.8)
brass=shader("Bronzed metal","564333",rough=.34)
iron=shader("Powder coat","36332c",rough=.48)
plaster=shader("Limewash","c9c2b1","fff5df",6)
stone=shader("Sandstone","bbb2a1","f0ddbe",5)
bark=shader("Bark","44322a","a59277",25)
linen=shader("Linen","aaa98a","eeebcf",74)
slate=shader("Slate","343635","8e8980",9,bump=.007)
tau=2*pi
up=V((0,0,1))
def radial(theta):return V((cos(theta),sin(theta),0))

class Batch:
    def __init__(self):
        self.v=[];self.f=[];self.ids=[];self.mats={}
    def add(self,verts,faces,material):
        base=len(self.v)
        ix=self.mats.setdefault(material,len(self.mats))
        self.v.extend(verts)
        for face in faces:
            self.f.append(tuple(base+i for i in face));self.ids.append(ix)
    def tube(self,points,radii,material,k=6):
        vs=[];fs=[]
        axis=V((1,0,0))
        for i,p in enumerate(points):
            tangent=(points[min(i+1,len(points)-1)]-points[max(0,i-1)]).normalized()
            if abs(axis.dot(tangent))>.95: axis=tangent.orthogonal()
            side=tangent.cross(axis).normalized()
            axis=side.cross(tangent).normalized()
            for j in range(k):
                a=tau*j/k
                vs.append(p+radii[i]*(axis*cos(a)+side*sin(a)))
                if i:
                    l=(i-1)*k+j;r=(i-1)*k+(j+1)%k
                    fs.append((l,r,r+k,l+k))
        fs.extend((tuple(reversed(range(k))),tuple(range(len(vs)-k,len(vs)))))
        self.add(vs,fs,material)
    def box(self,p,w,d,h,axis,m):
        side=up.cross(axis)
        v=[p+axis*x*w/2+side*y*d/2+up*z*h/2 for z in [-1,1] for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        self.add(v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    def make(self,name,layer,bevel=0):
        if not self.f:return
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.v,[],self.f)
        for mat in self.mats:mesh.materials.append(mat)
        mesh.polygons.foreach_set('material_index',self.ids)
        mesh.update()
        ob=bpy.data.objects.new(name,mesh)
        ob['garden_id']=name
        group(layer).objects.link(ob)
        if bevel:
            b=ob.modifiers.new('Edge finish','BEVEL')
            b.width=bevel;b.segments=3
        return ob

def vegetation(o):
    key=o['id'];r=o['radius_mm']/1000;h=o['height_mm']/1000
    rng=random.Random(key);u=rng.uniform
    form=o.get('form','canopy' if o['kind']=='tree' else 'bush')
    a=o.get('color',rng.choice(['748546','49684c','536a38','739662'])).lstrip('#')
    greens=[shader("Leaf "+a,tint(a,val)) for val in [.66,.87,1,1.17,1.37]]
    bloom=o.get('bloom')
    flower=shader('Petal',bloom) if bloom else None
    x,y=mm(o['at']);p=V((x,y,grade(x,y)+o.get("base_offset_mm",0)/1000))
    g=Batch()
    def leaf(base,delta,width,mat):
        normal=delta.cross(up).normalized()*width
        mid=base+delta*.48+up*width*.39
        peak=base+delta*.79+up*width*.24
        g.add([base,mid-normal,mid+up*width*.37,mid+normal,base+delta,
             peak-normal*.64,peak+normal*.64,peak+up*width*.23],[(0,1,2),(0,2,3),(1,5,7,2),(2,7,6,3),(5,4,7),(7,4,6)],mat)
    def petal(at,d):
        for i in range(5):
            leaf(at,(radial(i*tau/5)+up*u(.1,1))*d,d*.48,flower)
    if o.get("habit")=="palm":
        crown=p+up*h*.79
        trunk=o.get("trunk_radius_mm",40)/1000
        g.tube([p,p+up*h*.4,crown],[trunk,trunk*.71,trunk*.82],bark,12)
        for i in range(23):
            axis=radial(i*2.4);side=up.cross(axis)
            rise=u(.07,.27)*h
            frond=[crown+axis*r*j/12+up*(rise*sin(j*.17)-h*.19*(j/12)**3) for j in range(13)]
            g.tube(frond,[.009-.0006*j for j in range(13)],greens[1],4)
            for j,at in enumerate(frond[1:]):
                for s in (-1,1):
                    length=min(.17,r*.55)*sin((j+1)*pi/13)
                    leaf(at,(axis*.77+side*s*.54-up*.68)*length,.013,rng.choice(greens))
    elif form=="ground":
        for i in range(36):
            axis=radial(2.4*i)
            base=p+axis*r*(i/36)**.55*.83
            top=base+up*h*u(.27,.65)
            g.tube([base,top],[.002,.0015],greens[1],3)
            for j in range(6):
                d=radial(j*tau/6+i)
                w=min(.044,r*.27)*u(.65,1.23)
                pt=top+up*h*u(-.15,.09)
                end=pt+d*w+up*w*u(-.1,.82)
                side=up.cross(d)*w*.55
                mid=pt.lerp(end,.52)
                g.add([pt,mid-side,mid+up*w*.13,mid+side,end-side*.62,end+side*.62,end+d*w*.22],
                     [(0,1,2),(0,2,3),(2,1,4,6),(2,6,5,3)],rng.choice(greens))
            if flower and rng.random()<.24:
                tip=top+up*h*.35
                g.tube([top,tip],[.001,.0008],greens[3],3)
                petal(tip,min(r*.11,.014))
    elif form in ('grass','spire'):
        for i in range(238):
            a=radial(i*2.4);side=up.cross(a)
            length=u(.01,1)**.55
            z=h*u(.72,1)*(.98-.15*length)*(.82 if form=='spire' else 1)
            w=min(.014,r*.069)*u(.39,1.1)
            root=p+a*r*u(.06,.42)
            vs=[]
            curve=u(-.28,.28)*r
            reach=min(r*.92,(root-p).length+r*length*.85)
            for j in range(7):
                t=j/6
                mid=root.lerp(p+a*reach,t**1.72)+up*(z*(1.87*t-.87*t*t)-length**2*h*t**3*.54)+side*curve*sin(t*pi)
                vs.extend((mid-side*w*(1.02-t**1.8),mid+side*w*(1.02-t**1.8)))
            g.add(vs,[(k,k+1,k+3,k+2) for k in range(0,12,2)],rng.choice(greens))
        if flower:
            for i in range(11):
                tip=p+radial(i*2.4)*r*u(.2,.85)+up*h*u(.64,1)
                g.tube([p,tip],[.002,.001],greens[1],4)
                for j in range(9):
                    petal(tip-(tip-p)*j*.018+radial(j*2.4)*.008,.009)
    else:
        tree=form=='canopy'
        thick=min(r*.2,o.get('trunk_radius_mm',24)/1000)
        stem=o.get('clear_stem_mm',.55*h*1000)/1000 if tree else 0.
        for i in range(5 if tree else 17):
            d=radial(i*2.4+u(-.35,.35))
            start=p+d*thick*.48
            crook=start+d*r*u(.07,.33)+up*(stem*u(.33,.88) if tree else h*.11)
            fork=p+d*r*u(.12,.57)+up*(stem+(h-stem)*u(.02,.38) if tree else h*u(.08,.64))
            g.tube([start,start.lerp(crook,.41)-d*thick*.61,crook,crook.lerp(fork,.68)+radial(i)*thick*.48,fork],[thick*.68,thick*.54,thick*.41,thick*.34,thick*.25],bark,8)
            for j in range(9 if tree else 5):
                an=d+radial(j*2.4)*u(.4,1.5)
                branch=fork+an*r*.15+up*((h-stem)*u(.055,.30) if tree else h*u(.03,.19))
                g.tube([fork,(fork+branch)*.5+d*r*.074,branch],[thick*.2,thick*.11,.003],bark)
                for k in range(12 if tree else 4):
                    dv=radial(k*2.4+u(-.4,.4))
                    tip=branch+dv*r*u(.08,.39)+up*((h-stem)*u(-.08,.43) if tree else h*u(-.04,.23))
                    off=tip-p
                    if off.xy.length>r*.91:
                        tip.xy=p.xy+off.xy.normalized()*r*.91
                    tip.z=min(tip.z,p.z+h*u(.89,.98))
                    g.tube([branch,tip],[.004,.001],bark,4)
                    for l in range(23 if tree else 10):
                        v=radial(l*2.4+k)
                        pt=branch.lerp(tip,u(.20,1))
                        length=min(.119,r*.30)*u(.42,1)
                        leaf(pt,(v+dv*.43+up*u(-.9,.83)).normalized()*length,length*u(.17,.34),rng.choice(greens))
                    if flower and rng.random()<.23:petal(tip,.031)
    for point in g.v:
        delta=point-p
        if delta.xy.length>r:
            point.xy=p.xy+delta.xy.normalized()*r
        point.z=min(point.z,p.z+h)
    g.make(key,'Planting')

def boulder(o):
    rand=random.Random(o['id']);u=rand.uniform
    x,y=mm(o['at']);p=V((x,y,grade(x,y)+o.get("base_offset_mm",0)/1000))
    r=o['radius_mm']/1000;h=o['height_mm']/1000
    g=Batch();vs=[];fs=[]
    angle=u(-.9,.9);axis=radial(angle);side=up.cross(axis)
    k=12
    stretch=u(.62,.91)
    direction=1 if rand.random()<.5 else -1
    ridges=[u(.78,1.06) for _ in range(k)]
    shoulder=u(.41,.71)
    layers=[(-.25,.88),(.12,.98),(.34,.96),(.38,.88),(.66,.83),(.71,.76),(.95,shoulder)]
    for j,(z,scale) in enumerate(layers):
        for n in range(k):
            a=n*tau/k+u(-.077,.077)
            x=cos(a)*ridges[n]*scale
            y=sin(a)*ridges[n]*scale*stretch
            lean=direction*(z-.24)*.37
            v=axis*(x+lean)+side*y
            if v.length>1:v.normalize()
            ht=z+x*direction*(.24*z+.1)-y*.19+u(-.042,.036)
            vs.append(p+v*r+up*h*ht)
            if j:
                a=(j-1)*k+n;b=(j-1)*k+(n+1)%k
                fs.extend([(a,b,b+k),(a,b+k,a+k)])
    zs=max(v.z-p.z for v in vs)
    for v in vs:v.z=p.z+(v.z-p.z)*h/zs
    top=len(vs)-k
    fs.extend((top,top+i,top+i+1) for i in range(1,k-1))
    fs.append(tuple(reversed(range(k))))
    g.add(vs,fs,shader('Weathered stone','544a40','bbaf93',15,bump=.012))
    for j in (3,5):
        seam=shader('Mineral stratum','5f5949','827565',17)
        idx=g.mats.setdefault(seam,len(g.mats))
        for n in range((j-1)*2*k,j*2*k):g.ids[n]=idx
    g.make(o['id'],'Stone',min(.016,r*.041))

def screen(s):
    a,b=mm(s['a']),mm(s['b'])
    length=(b-a).length;axis=V((*((b-a).normalized()),0))
    h=s["height_mm"]/1000
    depth=s.get("thickness_mm",40)/1000
    g=Batch()
    def beam(t,z,w,d,height,m):
        x,y=a.lerp(b,t)
        g.box(V((x,y,grade(x,y)+z)),w,d,height,axis,m)
    if s['material']=='timber':
        boards=[shader('Weathered cedar',a,b,3.4) for a,b in [
            ("513e32","a08362"),("604530","b18b64"),("45372b","927657"),
            ("59412e","9a795c"),("705843","b69473")]]
        n=max(1,math.ceil(length/.067))
        for i in range(n):
            beam((i+.5)/n,h*.5,length/n*.90,depth*.8,h,boards[(i*i*17+i*31+i//5*7)%len(boards)])
        for z in [.18,h-.20]:beam(.5,z,length,depth*.93,.058,darkwood)
        beam(.5,h-.019,length,depth,.038,darkwood)
    else:
        beam(.5,h*.5,length,depth*.88,h,plaster)
        beam(.5,h-.019,length,depth,.038,stone)
        beam(.5,.066,length,depth*.96,.13,slate)
    g.make(s['id'],'Screens',.005)

def hard(s):
    typ=s.get("material",s["kind"])
    if typ in ("planting","soil"):return shader("Bark mulch","2f2418","856545",17,bump=.009)
    if typ=="gravel":
        m=shader("Shingle","756d61","e9d9be",48,bump=.012)
        nd=m.node_tree.nodes;wire=m.node_tree.links.new
        v=nd.new("ShaderNodeTexVoronoi")
        v.inputs["Scale"].default_value=49.
        wire(nd.new("ShaderNodeTexCoord").outputs["Object"],v.inputs["Vector"])
        bump=nd.new("ShaderNodeBump")
        bump.invert=True
        bump.inputs["Distance"].default_value=.018
        wire(v.outputs["Distance"],bump.inputs["Height"])
        wire(bump.outputs[0],nd.get("Principled BSDF").inputs["Normal"])
        return m
    if typ=='water':return shader('Pool','375853','779286',7,.19)
    if typ=="lawn":return shader("Grass","426026","8a9d55",16,bump=.004)
    a,b,w,d={
        "brick":("b3795f","e5ad80",.213,.106),
        "timber":("945836","cc9764",1.4,.126),
        "deck":("945836","cc9764",1.4,.126),
    }.get(typ,("adab9e","eee2c8",.6,.4))
    if 'module_mm' in s:w,d=mm(s['module_mm'])
    x,y=mm(s.get('joint_origin',[0,0]))
    return shader(typ,a,b,8,tiles=(w,d,x,y,s.get('stagger',0),.003))

def style(label,obj):
    path=label.split('/')
    if path[0]=='Surfaces':return hard(surfs[path[1]])
    if path[0] in ('Trees','Screens'):return
    if path[0]=='Objects':
        o=obs[path[1]]
        if o['kind'] in ('tree','shrub','rock'):return
        if o['kind']=='light':return brass
        ix=int(path[-1])
        if o['kind']=='chair':return linen if ix==1 else timber if ix==2 else iron
        if o['kind']=='table':return timber if ix==5 else iron
        return timber if ix==1 else slate
    if 'Frame/' in label:
        if 'step' in label:return stone
        if 'glass' in label:
            pane=shader('Clear glazing','a5b9bf',rough=.075)
            graph=pane.node_tree
            if not graph.nodes.get("Clear transmission"):
                trans=graph.nodes.new("ShaderNodeBsdfTransparent")
                trans.name="Clear transmission"
                trans.inputs[0].default_value=(.978,.994,.992,1)
                mix=graph.nodes.new("ShaderNodeMixShader")
                mix.inputs[0].default_value=.97
                glass=graph.nodes.get("Principled BSDF")
                graph.links.new(glass.outputs[0],mix.inputs[1])
                graph.links.new(trans.outputs[0],mix.inputs[2])
                graph.links.new(mix.outputs[0],graph.nodes.get("Material Output").inputs[0])
            return pane
        if 'floor' in label or 'door' in label:return timber
        return plaster
    return linen if 'bed' in label or 'sofa' in label else darkwood

for label,obj in src.items():
    m=style(label,obj)
    if not m:
        obj.hide_render=True;obj.hide_viewport=True
    else:
        obj.data.materials.clear();obj.data.materials.append(m)
        if 'Frame/floor-' in label:
            obj.data.materials.append(slate)
            for f in obj.data.polygons:
                if abs(f.normal.z)<.5:f.material_index=1
        if label.startswith('Objects/'):
            b=obj.modifiers.new('Joinery edge','BEVEL');b.width=.009;b.segments=3
for o in obs.values():
    if o['kind'] in ['tree','shrub']:vegetation(o)
    if o['kind']=='rock':boulder(o)
for s in land.get('screens',[]):screen(s)
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from garden_vine import add_vine
for s in land.get('screens',[]):
    if s.get('vine'): add_vine(s,obs,grade,Batch,shader,tint)

def joinery(label,obj):
    vertices=[obj.matrix_world@v.co for v in obj.data.vertices]
    base=vertices[:len(vertices)//2]
    axis=max([(b-a) for a,b in zip(base,base[1:]+base[:1])],key=lambda d:d.length)
    width=axis.length;axis.normalize()
    side=up.cross(axis)
    depth=max(v.dot(side) for v in vertices)-min(v.dot(side) for v in vertices)
    center=sum(vertices,V((0,0,0)))/len(vertices)
    h=max(v.z for v in vertices)-min(v.z for v in vertices)
    g=Batch()
    if 'window-glass-' in label or any(label=='Frame/door-'+k for k in plan.get('connection',{}).get('door_ids',[])):
        door='door-' in label
        if door:obj.hide_render=True;obj.hide_viewport=True
        d=depth+.007
        for sign in (-1,1):
            g.box(center+axis*sign*(width/2-.024),.048,d,h,axis,iron)
            g.box(center+up*sign*(h/2-.025),width-.096,d,.05,axis,iron)
        if door:
            glass=shader('Door glazing','abc9cd',rough=.14)
            glass.node_tree.nodes.get('Principled BSDF').inputs['Transmission Weight'].default_value=.89
            g.box(center,width-.096,.01,h-.1,axis,glass)
            for delta in [-.49,.49]:
                g.box(center+up*delta,width-.096,d-.008,.029,axis,iron)
            g.box(center+axis*(width*.5-.07)+side*.044, .086,.025,.029,axis,brass)
        else:
            g.box(center+up*(h/2+.023),width+.08,depth+.32,.046,axis,iron)
            for side_i in [-1,1]:
                g.box(center+axis*side_i*(width*.5-.01),.025,depth+.28,h,axis,iron)
            g.box(center-up*(h/2+.014),width+.04,depth+.31,.03,axis,stone)
        g.make('Trim '+label,'Joinery',.003)
    if 'Frame/floor-' in label:
        z=min(grade(*v.xy) for v in base)-.035
        if z>=base[0].z:return
        for a,b in zip(base,base[1:]+base[:1]):
            g.add([a,b,V((*b.xy,z)),V((*a.xy,z))],[(0,1,2,3)],slate)
        g.make('Plinth '+label,'Joinery')
    if label.startswith('Objects/') and label.endswith(('/1','/5')):
        kind=obs[label.split('/')[1]]['kind']
        if kind=='table' and label.endswith('/5') or kind=='bench' and label.endswith('/1'):
            obj.hide_render=True;obj.hide_viewport=True
            n=max(3,round(depth/.091))
            for i in range(n):
                g.box(center+side*depth*((i+.5)/n-.5),width,depth/n-.006,h,axis,timber)
            g.make('Slats '+label,'Fittings',.004)
for label,obj in src.items():
    if label.startswith('Frame/') or label.startswith('Objects/'):joinery(label,obj)


sc.world=bpy.data.worlds.new('Soft sky')
sc.world.use_nodes=True
sky=sc.world.node_tree.nodes.get('Background')
sky.inputs[0].default_value=rgb('e1eeff');sky.inputs[1].default_value=1.29
nd=sc.world.node_tree.nodes
wire=sc.world.node_tree.links.new
facing=nd.new('ShaderNodeLightPath')
horizon=nd.new('ShaderNodeTexGradient')
horizon.gradient_type='LINEAR'
z=nd.new('ShaderNodeSeparateXYZ')
wire(nd.new('ShaderNodeTexCoord').outputs['Generated'],z.inputs[0])
ramp=nd.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].color=rgb('d6e7f0')
ramp.color_ramp.elements[1].color=rgb('5d8ead')
wire(z.outputs[2],ramp.inputs[0])
mix=nd.new('ShaderNodeMixRGB')
mix.inputs[1].default_value=rgb('e1eeff')
wire(facing.outputs['Is Camera Ray'],mix.inputs[0])
wire(ramp.outputs[0],mix.inputs[2]);wire(mix.outputs[0],sky.inputs[0])
sun=bpy.data.lights.new('Afternoon','SUN')
sun.energy=4.7;sun.color=rgb('ffe2b6')[:3];sun.angle=.049
ob=bpy.data.objects.new('Afternoon',sun)
group('Lighting').objects.link(ob)
ob.rotation_euler=V((-.97,.57,-1.18)).to_track_quat('-Z','Y').to_euler()
for row in cams:
    camera=bpy.data.cameras.new(row['id'])
    camera.lens=row.get('lens',32);camera.clip_start=.03;camera.clip_end=500.
    ob=bpy.data.objects.new('View-'+row['id'],camera)
    group('Views').objects.link(ob)
    ob.location=mm(row['eye'])
    ob.rotation_euler=(mm(row['target'])-ob.location).to_track_quat('-Z','Y').to_euler()
    if not sc.camera or row["id"]=="seat":sc.camera=ob

sc.render.engine='CYCLES'
sc.cycles.device='CPU';sc.cycles.samples=int(os.environ.get('GARDEN_SAMPLES','8'))
sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.09
sc.cycles.use_denoising=True;sc.cycles.max_bounces=3;sc.cycles.diffuse_bounces=2
sc.cycles.glossy_bounces=1;sc.cycles.sample_clamp_indirect=2
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=-.06
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
sc.render.resolution_x=int(os.environ.get('GARDEN_SIZE','1500'))
sc.render.resolution_y=round(sc.render.resolution_x*.69)
sc.render.filepath='//renders/'
bpy.context.view_layer.update()

def state():
    return {o.name:(o.get("layout_id"),o.get('garden_id'),o.hide_render,o.hide_viewport,
         tuple(tuple(v) for v in o.matrix_world),len(o.data.vertices),len(o.data.polygons),
         tuple(m.name for m in o.data.materials))
        for o in bpy.context.scene.objects if o.type=='MESH'}
original=state()
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(dest))
if state()!=original:raise RuntimeError('Garden native readback failed.')
print('Validated',len(original),'meshes after native readback.',flush=True)
sc=bpy.context.scene
for name in views:
    sc.camera=bpy.data.objects['View-'+name]
    sc.render.resolution_y=round(sc.render.resolution_x*(.91 if name=='overview' else .69))
    sc.render.filepath=str(dest.with_name(name+'.png'))
    bpy.ops.render.render(write_still=True)
