"""Render an optional screen climber anchored to a known planting ID, in garden_blender."""
from math import sin, cos, pi, ceil
from random import Random
from mathutils import Vector as V


def add_vine(screen, objects, grade, Batch, shader, tint):
    spec=screen["vine"]
    root=objects[spec["root"]]
    a,b=[V((*screen[k],0.))/1000 for k in ("a","b")]
    span=(b-a).length
    t0,t1=spec["t"]
    side=spec["side"]
    low,high=spec["low_mm"]/1000,spec["high_mm"]/1000
    if not (0<=t0<t1<=1 and side in (-1,1) and 0<=low<high<=screen["height_mm"]/1000 and span>0):
        raise ValueError("Check vine interval, direction and height on "+screen["id"])
    along=(b-a).normalized()
    up=V((0,0,1))
    inward=up.cross(along)*side
    lo,hi=t0*span,t1*span
    rnd=Random(screen["id"]+"/"+spec["root"])
    u=rnd.uniform
    g=Batch()
    bark=shader("Vine stem","695333","9d8d58",18)
    hue=spec.get("leaf","537237").lstrip("#")
    leaves=[shader("Leaf vine "+hue,tint(hue,k)) for k in (.68,.84,1.,1.15,1.36)]
    flower=shader("Vine flower",spec["bloom"]) if spec.get("bloom") else None
    x,y=V(root['at'])/1000
    base=V((x,y,grade(x,y)+root.get("base_offset_mm",0)/1000))
    start=min(hi,max(lo,(base-a).dot(along)))
    def point(d,z,depth):
        loc=a+along*min(hi,max(lo,d))+inward*depth
        return loc+up*(grade(*loc.xy)+z)
    def blade(p,vec,w,mat):
        edge=vec.cross(inward).normalized()*w
        mid=p+vec*.39
        tip=p+vec
        g.add([p,mid-edge,mid+inward*w*.42,mid+edge,tip,mid+vec*.34-edge*.61,
              mid+vec*.34+edge*.61],[(0,1,2),(0,2,3),(1,5,4,2),(2,4,6,3)],mat)
    def spray(p,sign,droop=False):
        for i in range(rnd.randint(3,6)):
            theta=u(-1.5,1.22)-(.44 if droop else 0)
            length=u(.043,.091)
            v=along*sign*cos(theta)*length+up*sin(theta)*length+inward*u(.005,.018)
            blade(p,v,length*u(.19,.36),rnd.choice(leaves))
        if flower and rnd.random()<.16:
            for j in range(4):
                center=p+along*u(-.023,.023)+inward*.024-up*j*.016
                for k in range(5):
                    theta=k*2*pi/5+j
                    blade(center,(along*cos(theta)+up*sin(theta)+inward*.33)*.017,.008,flower)
    # Rising stems share a root but diverge at different heights.
    neck=point(start,min(low*.78,.32),.061)
    g.tube([base,base.lerp(neck,.52)+along*.021,neck],[.012,.008,.007],bark)
    for index,end in enumerate((hi,lo,lo+(hi-lo)*u(.33,.67))):
        reach=abs(end-start)
        if reach<.09 and index<2:continue
        crest=high-(high-low)*(.04 if index==0 else u(.1,.35))
        phase=u(0,pi)
        n=max(15,ceil((reach+crest)/.054))
        positions=[]
        for i in range(n+1):
            t=i/n
            d=start+(end-start)*t**1.33+.065*sin(15*t+phase)*sin(pi*t)
            z=neck.z-grade(*neck.xy)
            z+=(crest-z)*(1-(1-t)**2.35)
            z+=.104*sin(t*12+phase)*sin(pi*t)-.18*t**6
            positions.append(point(d,min(high-.04,z),.065+.014*sin(22*t+phase)*t))
        g.tube(positions,[.006-.004*i/n for i in range(n+1)],bark,5)
        for i,p in enumerate(positions[3:],3):
            t=i/n
            if p.z-grade(*p.xy)<low:continue
            sign=1 if i%2 else -1
            if rnd.random()<.44+.35*sin(16*t+phase):
                spray(p,sign)
            if i%5 or t<.28 or rnd.random()<.24:continue
            drop=min(u(.15,.49),p.z-grade(*p.xy)-low)
            drift=u(.055,.26)*sign
            if drop<.095:continue
            points=[p]
            for j in range(1,10):
                f=j/9
                d=(p-a).dot(along)+drift*f+.032*sin(8*f)
                tip=point(d,p.z-grade(*p.xy)-drop*f**1.6,.072+.009*sin(f*12))
                points.append(tip)
                if j%2 or rnd.random()<.5:spray(tip,1 if j%2 else -1,True)
            g.tube(points,[.0035-.0003*j for j in range(10)],bark,4)
    ob=g.make("Vine "+screen["id"],"Planting")
    ob["root_id"]=spec["root"]
    ob["screen_id"]=screen["id"]
    return ob
