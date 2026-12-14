"""Measured garden plan, in the same millimetre coordinates as the site DXF."""
import hashlib
from html import escape
import math
from pathlib import Path
import random
import re
from shapely.geometry import Polygon, LineString


def pts(points):
    return ' '.join(f'{x:.1f},{y:.1f}' for x,y in points)


def poly(points,color,line="none",width=0):
    return f'<polygon points="{pts(points)}" fill="{color}" stroke="{line}" stroke-width="{width}"/>'


def path(points,color,width,other=''):
    return f'<polyline points="{pts(points)}" fill="none" stroke="{color}" stroke-width="{width}" {other}/>'


def dot(x,y,r,color):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{color}"/>'


def rect(x,y,w,h,color,line='none',sw=0,r=0):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{color}" stroke="{line}" stroke-width="{sw}" rx="{r}"/>'


def hexcolor(c,default):
    return '#'+c if isinstance(c,str) and re.fullmatch('[A-Fa-f0-9]{6}',c) else default


def mix(c,t):
    rgb=[int(c[i:i+2],16) for i in [1,3,5]]
    return '#'+''.join('%02x'%round(k+(255-k)*t if t>=0 else k*(1+t)) for k in rgb)


def radial(x,y,r,a):
    return x+r*math.cos(a),y+r*math.sin(a)


def edge(rand,x,y,r,n,rough=.16):
    return [radial(x,y,r*rand.uniform(1-rough,1),math.tau*i/n) for i in range(n)]


def vegetation(o):
    rand=random.Random(str(o['id']))
    x,y=o['at']
    r=o['radius_mm']
    f=o.get('form','canopy' if o['kind']=='tree' else 'bush')
    c=hexcolor(o.get('color'),rand.choice(['#739064','#688556','#829a62','#608065']))
    bloom=hexcolor(o.get('bloom'),None)
    a=[f'<g transform="translate({x} {y}) scale({r/1000:.6f})">']
    add=a.append
    if f=='canopy':
        add('<g opacity=".89">')
        add(poly(edge(rand,0,0,1000,95,.14),mix(c,.20),mix(c,-.32),8))
        for j in range(10):
            theta=j*math.tau/10+rand.uniform(-.12,.12)
            p=radial(0,0,rand.uniform(200,500),theta)
            add(path([(0,0),p,radial(*p,320,theta+.25)],'#665840',14))
            add(path([p,radial(*p,290,theta-.36)],'#665840',7))
        for k in range(2):
            add('<g opacity=".80">')
            for j in range(39):
                px,py=radial(0,0,math.sqrt(rand.random())*800,rand.random()*math.tau)
                tint=rand.uniform(-.20,.24)+(.13*(py-px)/1000)
                shade=mix(c,tint)
                radius=rand.uniform(96,225)
                add(poly(edge(rand,px,py,radius,25,.39),shade,mix(shade,-.12),3))
                for _ in range(7):
                    xx,yy=radial(px,py,rand.random()*radius*.83,rand.random()*math.tau)
                    add(dot(xx,yy,rand.uniform(8,29),mix(shade,rand.uniform(-.19,.35))))
            add('</g>')
        add(dot(0,0,max(15,1000*o.get('trunk_radius_mm',0)/r),'#62482d'))
        add('</g>')
    elif f in ('grass','spire'):
        add(poly(edge(rand,0,0,765,55,.43),mix(c,-.15)))
        for i in range(49):
            alpha=i*2.4
            rr=rand.uniform(450,990)
            ax,ay=radial(0,0,rr,alpha)
            bx,by=radial(0,0,rr*.65,alpha+.34)
            dx,dy=radial(0,0,rr*.58,alpha+.095)
            add(f'<path d="M0,0Q{bx:.0f},{by:.0f} {ax:.0f},{ay:.0f}Q{dx:.0f},{dy:.0f} 0,0" fill="{mix(c,rand.uniform(-.30,.42))}"/>')
        add(dot(0,0,105,mix(c,-.24)))
    else:
        add(poly(edge(rand,0,0,991,49,.19),mix(c,-.25),mix(c,-.45),19))
        for i in range(42 if f=='ground' else 32):
            dx,dy=radial(0,0,rand.random()**.5*746,rand.random()*math.tau)
            tint=(dy-dx)*.00019+rand.uniform(-.15,.25)
            add(dot(dx,dy,rand.uniform(124,245),mix(c,tint)))
            add(dot(dx+48,dy+53,rand.uniform(26,56),mix(c,tint+.20)))
    if bloom and f=='spire':
        for i in range(6):
            theta=i*math.pi/3+rand.uniform(-.30,.30)
            dist=rand.uniform(620,950)
            add(path([(0,0),radial(0,0,dist,theta)],mix(c,-.11),24))
            for j in range(6):
                add(dot(*radial(0,0,dist-j*52,theta+.048*(-1)**j),31+j*4,mix(bloom,rand.uniform(-.12,.14))))
    elif bloom:
        for i in range(14 if f=='canopy' else 7):
            bx,by=radial(0,0,rand.uniform(233,774),rand.random()*math.tau)
            s=22 if f=='canopy' else 65
            for j in range(4):
                add(dot(*radial(bx,by,.75*s,j*1.57),s*.64,bloom))
            add(dot(bx,by,s*.45,'#f7db94'))
    add('</g>')
    return ''.join(a)


def furniture(o,outdoor):
    x,y=o['at']
    w,d=o['size_mm'] if outdoor else o['size'][:2]
    kind=o['kind']
    a=[f'<g transform="translate({float(x)} {float(y)}) rotate({float(o.get("angle",0))})">']
    if outdoor:
        a.append(f'<g transform="translate({-w/2} {-d/2})">')
        a.append(rect(35,-45,w,d,'#584a3338',r=30))
    fg,ln=('#d8b486','#765739') if outdoor else ('#f6f4ee','#c6c3b8')
    a.append(rect(0,0,w,d,fg,ln,12,30))
    if kind in ['bench','table','chair','sofa','bed']:
        if outdoor:
            for i in range(1,round(d/86)):
                h=i*d/round(d/86)
                a.append(path([(8,h),(w-8,h)],ln,7))
        if kind in ['chair','sofa','bed']:
            a.append(rect(w*.06,d*.06,.88*w,d*.77,'#faf4df' if outdoor else '#faf9f5',ln,9,36))
            a.append(rect(0,d*.88,w,.12*d,fg,ln,9,23))
    if outdoor:
        a.append('</g>')
    a.append('</g>')
    return ''.join(a)


def patterns(surface,pid):
    """Use setting-out dimensions, with a bounded texture tile for large sites."""
    rand=random.Random(pid)
    material=surface.get('material',surface['kind'])
    palette={'brick':'#cf9e81','stone':'#ddd8ca','soil':'#887d5d','timber':'#cba47e','deck':'#caa880',
             'planting':'#979968','lawn':'#bdc993','water':'#87b8bd','gravel':'#cbc4b4'}
    c=palette.get(material,'#dad7c9')
    w,h=surface.get('module_mm',[230,110] if material=='brick' else [600,400])
    if w<=0 or h<=0:
        raise ValueError('铺装模数须大于零。')
    ox,oy=map(float,surface.get('joint_origin',[0,0]))
    step=surface.get('stagger',0)
    if material in ('soil','planting','lawn','water','gravel'):
        tw,th=760,760
        tile=[rect(0,0,tw,th,c)]
        for i in range(134):
            x,y=rand.random()*tw,rand.random()*th
            col=mix(c,rand.uniform(-.16,.26))
            if material=='water':
                tile.append(path([(x,y),(x+40,y)],col,4))
            else:
                tile.append(dot(x,y,rand.uniform(5,23 if material=='gravel' else 15),col))
    else:
        tw,th=w*5,h*6
        tile=[rect(0,0,tw,th,mix(c,-.23))]
        for j in range(6):
            for i in range(-1,5):
                x=w*(i+(step*j)%1)
                y=h*j
                gap=min(w*.08,h*.08,6)
                tile.append(rect(x+gap/2,y+gap/2,w-gap,h-gap,mix(c,rand.uniform(-.06,.10)),r=3))
                if material=='stone':
                    for _ in range(8):
                        tile.append(dot(x+rand.random()*w,y+rand.random()*h,rand.uniform(3,7),mix(c,-.12)))
    return (f'<pattern id="{pid}" x="{ox}" y="{oy}" width="{tw}" height="{th}" patternUnits="userSpaceOnUse" viewBox="0 0 {tw} {th}">'
            +''.join(tile)+'</pattern>')

def write_map(plan,destination):
    """Write an offline SVG with switchable routes and numbered anchors."""
    yard=plan.get('courtyard',plan)
    settings=yard.get('landscape',{})
    boundary=Polygon(yard['boundary'])
    x0,y0,x1,y1=boundary.bounds
    size=max(x1-x0,y1-y0)
    u=size/1000
    x0-=u*46
    x1+=u*46
    y0-=u*75
    y1+=u*43
    family=hashlib.sha256(str(yard).encode('utf8')).hexdigest()[:10]
    prefix='land-'+family
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0:.3f} {y0:.3f} {x1-x0:.3f} {y1-y0:.3f}" role="img" aria-label="庭院景观总平面" stroke-linecap="round" stroke-linejoin="round">',
         f'<title>{escape(str(yard.get("title","庭院景观总平面")))}</title>',
         f'<g transform="translate(0 {y1+y0}) scale(1 -1)">',
         rect(x0,y0,x1-x0,y1-y0,'#faf8f1')]
    add=out.append
    if 'courtyard' in plan:
        for room in plan.get('rooms',[]):
            add(poly(room['polygon'],'#eeede5'))
        for o in plan.get('items',[]):
            add(furniture(o,False))
        for shell in plan.get('shell',[]):
            if not shell.get('plan',True) or shell["id"].startswith(('lintel','floor-','step-')):
                continue
            fill='#989d91' if shell.get('role')=='wall' else '#dfebe3'
            add(poly(shell['polygon'],fill,'#abb0a3',9))
    add(poly(yard['boundary'],'#efe8d6','#344b40',3*u))
    for k,s in enumerate(yard['surfaces']):
        name=prefix+'-tile-'+str(k)
        add('<defs>'+patterns(s,name)+'</defs>')
        add(poly(s['polygon'],'url(#'+name+')','#787668',u*.94))
    for sc in settings.get('screens',[]):
        ab=[sc['a'],sc['b']]
        tone='#f3f0e7' if sc.get('material')=='plaster' else '#976c49'
        add(path(ab,'#524a3f',94,'stroke-linecap="butt"'))
        add(path(ab,tone,73,'stroke-linecap="butt"'))
        if sc.get('material')=='timber':
            add(path(ab,'#d4ab7d',55,'stroke-linecap="butt" stroke-dasharray="86 12"'))
    for shell in plan.get('shell',[]):
        if shell['id'].startswith('step-'):
            add(poly(shell['polygon'],'#d5b293','#845f43',11))
    for d in plan.get('doors',[])+yard.get('gates',[]):
        hinge=d['hinge']
        arc=[radial(*hinge,d['width'],math.radians(d['angle']+d['sweep']*i/25)) for i in range(26)]
        add(path(arc,'#828782',9,'stroke-dasharray="38 19"'))
        add(path([hinge,arc[-1]],'#858672',23))
    plants=[]
    for o in yard['objects']:
        x,y=o['at']
        kind=o['kind']
        if kind in ('tree','shrub'):
            plants.append(o)
        elif kind=='rock':
            rand=random.Random(str(o['id']))
            r=o['radius_mm']
            ext=edge(rand,x,y,r,9,.23)
            add(poly([(a+.12*r,b-.18*r) for a,b in ext],'#43372765'))
            add(poly(ext,'#817968','#5c584c',9))
            top=edge(rand,x-.05*r,y+.16*r,r*.64,9,.32)
            for j,col in enumerate(['#9d9381','#b4a892','#b9af9c','#a99f8c','#9d998e','#817967','#716e65','#645d4e','#777369']):
                add(poly([top[j-1],ext[j-1],ext[j],top[j]],col))
            add(poly(top,'#d1c6aa'))
        elif kind=='light':
            add(dot(x,y,o['radius_mm'],'#504735'))
            add(dot(x,y,o['radius_mm']*.65,'#fae5ac'))
        else:
            add(furniture(o,True))
    for o in sorted(plants,key=lambda p:p['height_mm']):
        x,y=o['at']
        r=o['radius_mm']
        h=min(r*.55,o['height_mm']*.27)
        for j in range(7):
            add(dot(x+h*.75,y-h,r*(.74+j*.07),'#233a2510'))
        add(vegetation(o))
    add('<g id="corridors" style="display:none" opacity=".23">')
    for route in yard['routes']:
        shape=LineString(route['points']).buffer(route['clear_width_mm']/2,cap_style='flat',join_style='mitre')
        rings=''.join('M'+pts(ring.coords)+'Z' for ring in [shape.exterior,*shape.interiors])
        add(f'<path d="{rings}" fill="#bc5c22" fill-rule="evenodd"/>')
    add('</g><g id="routes">')
    for route in yard['routes']:
        points=route['points']
        add(path(points,'#fff8e4',5*u))
        add(path(points,'#9e4a29',2.8*u,f'stroke-dasharray="{9*u} {7*u}"'))
    for x,y in list(yard['entries'].values())+list(yard.get('stops',{}).values()):
        add(dot(x,y,8*u,'#fff9ea'))
        add(dot(x,y,5*u,'#a84821'))
    add('</g><g id="anchors">')
    anchors=[]
    for a in settings.get('anchors',[]):
        x,y=map(float,a['at'])
        n=escape(str(a['n']))
        radius=u*max(17,5.8*len(n)+5)
        px,py=x,y
        for j in range(144):
            if (x0+radius<=px<=x1-radius and y0+radius<=py<=y1-radius and
                    all(math.hypot(px-qx,py-qy)>radius+rr+4*u for qx,qy,rr in anchors)):
                break
            px,py=radial(x,y,(j//16+1)*radius,j*math.pi/8)
        anchors.append((px,py,radius))
        add(f'<g><title>{escape(str(a.get("label","")))}</title>')
        if px!=x or py!=y:
            add(path([(x,y),(px,py)],'#324439',2*u))
        add(dot(px,py,radius+2.1*u,'#fffbee'))
        add(dot(px,py,radius,'#173e35'))
        add(f'<text transform="translate({px} {py}) scale(1 -1)" y="{6.0*u}" font-family="Arial,sans-serif" font-weight="bold" font-size="{17*u}" text-anchor="middle" fill="#fff9e7">{n}</text></g>')
    add('</g>')
    target=(x1-x0)*.23
    length=max(c*10.**n for n in range(-5,12) for c in [1,2,5] if c*10.**n<=target)
    left=x1-length-u*26
    base=y0+21*u
    add(rect(left-10*u,base-10*u,length+20*u,54*u,'#faf8f1',r=4*u))
    add(rect(left,base,length,7*u,'#f7f5ee','#354d41',u))
    add(rect(left,base,length*.5,7*u,'#354d41'))
    for x,align,s in [(left,'start','0'),(left+length,'end',f'{length/1000:g} m')]:
        add(f'<text transform="translate({x} {base+15*u}) scale(1 -1)" text-anchor="{align}" font-size="{14*u}" font-family="Arial,sans-serif" fill="#354d41">{s}</text>')
    add('</g></svg>')
    Path(destination).write_text(''.join(out),encoding='utf8')

