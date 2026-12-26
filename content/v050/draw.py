"""Deterministic SVG projections of the checked maps. No computed geometry."""
from html import escape
from math import cos, sin, pi, hypot
from textwrap import wrap

from .model import SUB, require

INK, TEAL, ARROW, PAPER = "#203c43", "#116d60", "#b04a30", "#fffefa"
WIDTH = {"CH3":46,"CH2":46,"CH":35,"OH2":46,"NH3":46,"NH2":46,"OH":36,"SH":34,
         "Ph":30,"Br":27,"Cl":24,"H":18,"N":18,"C":18,"O":19,"S":17,"F":16,"B":17}


def add(a,b):
    return (a[0]+b[0],a[1]+b[1])


def sub(a,b):
    return (a[0]-b[0],a[1]-b[1])


def mul(a,s):
    return (a[0]*s,a[1]*s)


def unit(v):
    return mul(v,1/(hypot(*v) or 1))


def normal(v):
    return -v[1],v[0]


def segment(a,b,fraction):
    return add(a,mul(sub(b,a),fraction))


def point(x):
    return f"{x[0]:.1f},{x[1]:.1f}"


def dot(pos, radius, color):
    return f'<circle cx="{pos[0]:.1f}" cy="{pos[1]:.1f}" r="{radius}" fill="{color}"/>'


def line(a,b,width,color):
    return f'<path d="M{point(a)} L{point(b)}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round"/>'


def edge(origin, target, radius, gap=0):
    v=unit(sub(target,origin))
    f=min((radius[0]+gap)/max(abs(v[0]),.0001), (radius[1]+gap)/max(abs(v[1]),.0001))
    return add(origin,mul(v,f))


def dist(p,q):
    return hypot(p[0]-q[0],p[1]-q[1])


def clear(p,center,size):
    dx,dy=abs(p[0]-center[0])-size[0], abs(p[1]-center[1])-size[1]
    return hypot(max(dx,0),max(dy,0)) if max(dx,dy)>0 else max(dx,dy)


def stroke_color(label):
    return {"O":"#a14136","N":"#315e91","B":"#6d507d","F":"#116d60","S":"#91600f"}.get(label[0],INK) if label not in ("Cl","Br") else "#116d60"


def picture(event,product=False,show_maps=False,bends=()):
    atoms=event["atoms"]
    data=event["end" if product else "start"]
    xy={i:v for i,v in enumerate(data["xy"],1)}
    charges,radicals=data["charges"],data["radicals"]
    radii={i:(WIDTH[atoms[i-1]]/2+(7 if i in charges else 0),14) for i in xy}
    bonds={(a,b):n for a,b,n in data["bonds"]}
    previous={(a,b):n for a,b,n in event["start"]["bonds"]}
    bond_centers={}
    strokes=[]
    # Keep the path order independent of the order of the bond declarations.
    groups=[]
    if not product:
        # A dashed guide identifies the midpoint of a new bond in an empty gap.
        for a,b,n in event["end"]["bonds"]:
            if (a,b) in bonds:
                continue
            u,v = edge(xy[a],xy[b],radii[a],5),edge(xy[b],xy[a],radii[b],5)
            groups.append(f'<path class="flow-guide" data-guide="{a}-{b}" d="M{point(u)} L{point(v)}" stroke="#75a79d" stroke-width="2" stroke-dasharray="5 6" fill="none"/>')
    for pair,n in bonds.items():
        a,b=pair
        p,q=edge(xy[a],xy[b],radii[a],4),edge(xy[b],xy[a],radii[b],4)
        require(dist(p,q)>8, f"Bond {pair} too short in {event['left']}")
        vector=normal(unit(sub(q,p)))
        bond_centers[pair]=segment(p,q,.5)
        changed=product and n>previous.get(pair,0)
        lines=[]
        for k in range(n):
            offset=mul(vector,(k-(n-1)/2)*7)
            u,v=add(p,offset),add(q,offset)
            color=TEAL if changed and k>=previous.get(pair,0) else INK
            lines.append(line(u,v,4 if color==TEAL else 2.9,color))
            strokes.extend(segment(u,v,i/7) for i in range(8))
        groups.append(f'<g data-bond="{a}-{b}">'+''.join(lines)+'</g>')
    # Text centered on the mapped site. Only transferring H is a separate site.
    for i,center in xy.items():
        label=atoms[i-1]
        neighbors=[b if i==a else a for a,b in bonds if i in (a,b)]
        left=len(neighbors)==1 and xy[neighbors[0]][0]>center[0]+25
        if not neighbors:
            left=(label=="OH2" or (label in ("NH3","NH2","OH","SH") and center[0]<260))
        oriented={"CH3":"H3C","CH2":"H2C","CH":"HC","OH":"HO","OH2":"H2O","NH3":"H3N","NH2":"H2N","SH":"HS"}.get(label,label) if left else label
        text=oriented.translate(SUB)+{0:"",1:"⁺",-1:"⁻"}[charges.get(i,0)]
        groups.append(f'<text data-atom="{i}" x="{center[0]}" y="{center[1]+8}" fill="{stroke_color(label)}">{text}</text>')

    def anchor(site):
        if len(site)==1:
            return xy[site[0]]
        return bond_centers.get(site,segment(xy[site[0]],xy[site[1]],.5))

    def cut(site,control,head):
        base=anchor(site)
        if len(site)==1:
            return edge(base,control,radii[site[0]],5 if head else 6)
        gap=4+(bonds[site]-1)*3.5 if site in bonds else 0
        return add(base,mul(unit(sub(control,base)),gap))

    occupied=[]
    dots=[]
    def route(pair,target,n,bend):
        a,b=anchor(pair),anchor(target)
        mid=add(segment(a,b,.5),mul(normal(unit(sub(b,a))),bend))
        u,v=cut(pair,mid,False),cut(target,mid,True)
        if n == 1 and not event.get("exchange"):
            # Separate fishhooks along a bond, on the side of the atom they share.
            common, = set(pair).intersection(target)
            if len(target)==2:
                v=add(v,mul(unit(sub(xy[common],b)),8))
            if len(pair)==2:
                u=add(u,mul(unit(sub(xy[common],a)),5))
        curve=[segment(segment(u,mid,t),segment(mid,v,t),t) for t in (i/20 for i in range(21))]
        cost=abs(abs(bend)-70)*.15
        for j,p in enumerate(curve):
            margin=min(p[0],p[1],520-p[0],290-p[1])
            cost+=max(0,10-margin)**2*5
            near=min(clear(p,xy[k],radii[k]) for k in xy)
            cost+=max(0,6-near)**2*3
            if strokes and 2<j<18:
                cost+=max(0,7-min(dist(p,q) for q in strokes))**2*.75
            if occupied:
                cost+=max(0,9-min(dist(p,q) for q in occupied))**2*(.1 if n==1 and (j<4 or j>16) else 1.5)
        # Avoid reversed tangents on very short routes.
        for end in (u,v):
            cost+=max(0,22-dist(end,mid))**2
        return cost,curve,mid

    used_radicals=set()
    if not product:
        # Arrows point to an atom that accepts a new pair or to a bond midpoint.
        # A fishhook pair always shares the forming bond's midpoint.
        for j,(source,dest,n) in enumerate(event["arrows"]):
            target=dest
            if n==2 and len(source)==1 and len(dest)==2 and dest not in bonds:
                partner=next(i for i in dest if i!=source[0])
                # An arrow to H in a CHn label could falsely suggest proton transfer.
                # Aim at the dashed new bond instead for condensed carbon groups.
                if not atoms[partner-1].startswith("CH"):
                    target=(partner,)
            override=bends[j] if j<len(bends) else 0
            choices=[override] if override else [-65,65,-95,95,-42,42,-125,125,-158,158]
            _,curve,control=min((route(source,target,n,t) for t in choices),key=lambda r:r[0])
            occupied.extend(curve)
            x,y=curve[0],curve[-1]
            direction=unit(sub(control,y))
            across=normal(direction)
            left=add(y,add(mul(direction,13),mul(across,6)))
            right=add(y,add(mul(direction,13),mul(across,-6)))
            path=f'M{point(x)} Q{point(control)} {point(y)}'
            if n==2:
                head=f'<path d="M{point(left)} L{point(y)} L{point(right)}" stroke="{ARROW}" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round" fill="none"/>'
            else:
                # One barb on the outside of the arc.
                tip=left if sum(a*b for a,b in zip(sub(x,y),across))<0 else right
                head=line(tip,y,3.6,ARROW)
            groups.append(f'<g data-flow-index="{j}" data-electrons="{n}">'
                          f'<path d="{path}" fill="none" stroke="{PAPER}" stroke-width="7"/>'
                          f'<path class="flow-curve" d="{path}" fill="none" stroke="{ARROW}" stroke-width="3.4" stroke-linecap="round"/>'
                          +head+'</g>')
            if len(source)==1:
                i=source[0]
                if n==1 and not event.get("exchange"):
                    used_radicals.add(i)
                    dots.append(dot(x,4,INK))
                    occupied.append(x)
                else:
                    side=normal(unit(sub(control,x)))
                    for sign in (-1,1):
                        q=add(x,mul(side,sign*3.8))
                        dots.append(dot(q,3.05,INK))
                        occupied.append(q)
    def place(i,r):
        center=xy[i]
        def candidate(k):
            a=k*pi/12
            v=cos(a),sin(a)
            q=edge(center,add(center,v),radii[i],r+3)
            border=min(q[0],q[1],520-q[0],290-q[1])
            clearance=min([border,*[dist(q,p) for p in strokes+occupied],
                           *[clear(q,xy[j],radii[j]) for j in xy if j!=i]])
            return min(19,clearance)+2*v[0]-2*v[1],q
        return max((candidate(k) for k in range(24)),key=lambda t:t[0])[1]

    for i in sorted(set(radicals)-used_radicals):
        pos=place(i,4)
        dots.append(dot(pos,4,INK))
        occupied.append(pos)
    groups.extend(dots)
    badges=[]
    for i in xy:
        q=place(i,11)
        occupied.append(q)
        badges.append(f'<g data-badge="{i}">'+dot(q,10,"#e2ece5")+f'<text x="{q[0]:.1f}" y="{q[1]+5:.1f}" fill="#214f49" font-size="14">{i}</text></g>')
    groups.append('<g class="flow-maps"'+('' if show_maps else ' style="display:none"')+'>'+''.join(badges)+'</g>')
    return '<g text-anchor="middle" font-family="Arial, sans-serif" font-size="24" font-weight="600">'+''.join(groups)+'</g>'


def event_svg(event,title,flow,bends=()):
    """Wide print view. The inline reader uses these same drawings at full width."""
    pre=picture(event,show_maps=True,bends=bends)
    post=picture(event,product=True,show_maps=True)
    equation=event["left"]+" → "+event["right"]
    lines=wrap(flow,116)
    height=405+24*len(lines)
    body=f'<rect width="1160" height="{height}" fill="{PAPER}"/><g font-family="Arial,sans-serif" fill="{INK}">'
    body+=f'<text x="26" y="36" font-size="23" font-weight="600">{escape(title)}</text>'
    body+=f'<text x="26" y="69" font-size="18">{escape(equation)}</text>'
    body+='<g transform="translate(20,76)">'+pre+'</g><g transform="translate(620,76)">'+post+'</g>'
    body+=f'<text x="556" y="225" font-size="48" fill="{TEAL}">→</text>'
    body+=''.join(f'<text x="26" y="{377+i*24}" font-size="18">{escape(t)}</text>' for i,t in enumerate(lines))
    body+=f'<text x="26" y="{height-12}" font-size="14" fill="{TEAL}">Atom IDs stay fixed across events. Dashes mark forming bonds. Only donating lone pairs are shown.</text></g>'
    return body,height


def sheet(title,description,rows):
    y=0
    parts=[]
    for body,height in rows:
        parts.append(f'<g transform="translate(0,{y})">{body}</g>')
        y+=height
    return (f'<svg xmlns="http://www.w3.org/2000/svg" role="img" viewBox="0 0 1160 {y}">'
            f'<title>{escape(title)}</title><desc>{escape(description)}</desc>'+''.join(parts)+'</svg>\n')
