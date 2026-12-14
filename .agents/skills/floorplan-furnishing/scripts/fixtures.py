"""Editable layout furniture. Local +Y is the back. The caller draws the footprint."""


def modules(kind):
    """Return disjoint boxes as fractions of W, D, H, ordered x0,y0,x1,y1,z0,z1."""
    if kind == "bench":
        return [(0,0,1,1,.86,1),(.08,.08,.16,.92,0,.86),(.84,.08,.92,.92,0,.86)]
    if kind == "bed":
        return [(0,0,1,.94,0,.33), (.02,.01,.98,.94,.33,.56),
                (.07,.70,.48,.90,.56,.68), (.52,.70,.93,.90,.56,.68),
                (0,.94,1,1,0,1)]
    if kind == "sofa":
        return [(0,.03,1,1,0,.29), (0,0,.075,.80,.29,.72), (.925,0,1,.80,.29,.72),
                (0,.94,1,1,.29,.94),
                *[(a,0,b,.75,.29,.53) for a,b in _SEATS],
                *[(a,.75,b,.94,.29,1) for a,b in _SEATS]]
    if kind == "chair":
        return [(0,0,1,.89,.46,.54), (0,.89,1,1,.46,1),
                *[(x,y,x+.08,y+.08,0,.46) for x in (.03,.89) for y in (.04,.90)]]
    if kind in ("desk", "table", "coffee"):
        z = .90 if kind == "coffee" else .94
        return [(x,y,x+.05,y+.08,0,z) for x in (.05,.90) for y in (.05,.87)] + [(0,0,1,1,z,1)]
    if kind == "wardrobe":
        return [(0,.13,1,1,0,1), (0,0,.515,.06,.02,.98), (.485,.07,1,.13,.02,.98),
                (0,0,1,.13,0,.02), (0,0,1,.13,.98,1)]
    if kind in ("shoe", "media", "nightstand", "counter", "hob"):
        top = .91 if kind == "hob" else .95
        cabinet = [(.055,.1,.945,.95,0,.10), (0,.06,1,1,.10,top), (0,0,1,1,top,.95 if kind == "hob" else 1)]
        if kind in ("shoe", "nightstand"):
            cabinet.extend([(0,0,1,.06,.10,.51), (0,0,1,.06,.525,top)])
        else:
            cabinet.extend([(0,0,.495,.06,.10,top), (.505,0,1,.06,.10,top)])
        if kind == "hob":
            cabinet += [(x-.11,y-.11,x+.11,y+.11,.95,1) for x,y in _HOBS]
        return cabinet
    if kind == "washer":
        return [(0,.06,1,1,0,.96), (0,0,1,1,.96,1), (.03,0,.97,.06,.81,.95),
                (.18,0,.82,.06,.21,.76)]
    if kind == "fridge":
        return [(0,.1,1,1,0,1), (0,0,1,.1,.02,.32), (0,0,1,.1,.328,1)]
    if kind in ("sink", "basin", "bathtub"):
        # Recessed well: floor and four rim pieces; the sink has a central divider.
        z = {"sink":.77, "basin":.80, "bathtub":.18}[kind]
        a,b,c,e = _WELLS[kind]
        parts = [(0,0,1,1,0,z-.05), (0,0,1,1,z-.05,z),
                 (0,0,a,1,z,1), (c,0,1,1,z,1), (a,0,c,b,z,1), (a,e,c,1,z,1)]
        if kind == "sink":
            parts.append((.482,b,.518,e,z,1))
        return parts
    if kind == "toilet":
        return [(.13,0,.87,.75,.41,.56), (0,.75,1,1,0,1), (.22,.12,.78,.75,0,.41)]
    if kind == "shower":
        return [(0,0,1,1,0,.025), (0,.99,1,1,.025,1), (.99,0,1,.99,.025,1)]
    return [(0,0,1,1,0,1)]


_SEATS = ((.08,.35), (.365,.635), (.65,.92))
_HOBS = ((.27,.28), (.73,.28), (.27,.72), (.73,.72))
_WELLS = {"sink":(.07,.10,.93,.81), "basin":(.13,.12,.87,.8), "bathtub":(.07,.10,.93,.90)}


def add_details(block, kind, w, d):
    """Draw only the visible internal lines of a local millimetre DXF block."""
    def line(a,b,c,e):
        block.add_line((a*w,b*d),(c*w,e*d))

    def circle(x,y,r):
        block.add_circle((x*w,y*d), min(w,d)*r)

    def rim(a,b,c,e,rounding=.035):
        # Preserve quarter arcs as bulges even after the block is rotated.
        r = min(rounding*min(w,d), (c-a)*w*.48, (e-b)*d*.48)
        l,t,h,u = a*w,b*d,c*w,e*d
        q = 2**.5-1
        block.add_lwpolyline([(l+r,t,0),(h-r,t,q),(h,t+r,0),(h,u-r,q),
                              (h-r,u,0),(l+r,u,q),(l,u-r,0),(l,t+r,q)],
                             format="xyb", close=True)

    if kind == "bed":
        line(0,.94,1,.94)
        line(.02,.67,.98,.67)
        for x in (.07,.52):
            rim(x,.70,x+.41,.90,.055)
    elif kind == "sofa":
        for a,b in _SEATS:
            rim(a,.025,b,.735,.055)
            rim(a,.755,b,.955,.05)
        for x in (.075,.925):
            line(x,0,x,.80)
    elif kind == "chair":
        line(0,.89,1,.89)
        rim(.065,.055,.935,.825,.12)
    elif kind == "desk":
        rim(.30,.73,.70,.84,.02)
        rim(.37,.42,.63,.57,.02)
    elif kind == "coffee":
        rim(.06,.09,.94,.91)
    elif kind == "media":
        rim(.08,.55,.92,.71)
        line(.39,.40,.61,.40)
        line(.50,.40,.50,.55)
    elif kind == "wardrobe":
        line(0,.16,1,.16)
        line(0,.05,.515,.05)
        line(.485,.105,1,.105)
        line(.5,.16,.5,1)
    elif kind in ("nightstand", "shoe", "counter"):
        line(0,.09,1,.09)
        if kind == "counter":
            line(.5,0,.5,.09)
    elif kind == "hob":
        rim(.05,.05,.95,.95,.05)
        for x,y in _HOBS:
            circle(x,y,.135 if (x<.5)==(y<.5) else .105)
    elif kind == "washer":
        line(0,.18,1,.18)
        circle(.80,.09,.045)
        circle(.50,.57,.265)
        circle(.50,.57,.215)
    elif kind == "fridge":
        line(0,.10,1,.10)
        line(.08,.18,.92,.92)
        line(.08,.92,.92,.18)
    elif kind in _WELLS:
        a,b,c,e = _WELLS[kind]
        if kind == "sink":
            for lo,hi in ((a,.482),(.518,c)):
                rim(lo,b,hi,e,.075)
                circle((lo+hi)/2,.545,.043)
        else:
            rim(a,b,c,e,.19 if kind=="bathtub" else .15)
            circle(.17 if kind=="bathtub" else .50,.5,.04)
        if kind != "bathtub":
            circle(.5,.90,.04)
    elif kind == "toilet":
        line(0,.75,1,.75)
        circle(.50,.87,.045)
        rim(.13,.035,.87,.72,.33)
        rim(.235,.12,.765,.625,.245)
    elif kind == "shower":
        circle(.5,.5,.06)
        for x,y in ((0,0),(0,1),(1,0),(1,1)):
            line(x,y,.5+(x-.5)*.16,.5+(y-.5)*.16)
