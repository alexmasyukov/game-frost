"""Run in Blender. Build an editable library in a fresh scene and export glTF."""
from math import cos, sin, pi, atan2, hypot, radians
from pathlib import Path
from random import Random

import bpy
from mathutils import Vector, Matrix

root = Path(__file__).resolve().parents[1]
rng = Random(37)
tau = pi * 2
scene = bpy.data.scenes.new("North Reach")
window = bpy.context.window
window.scene = scene

palette = {
    "void":"070a0f", "shale":"323c47", "glaze":"456474", "frostglass":"618491",
    "patina":"386663", "brick":"672b22",
    "ash":"65717a", "soot":"3e4548",
    "coal": "12141a", "iron": "27292b", "steel": "494a49", "rim": "777975",
    "brass": "876c54", "copper": "774a38", "rust": "553731", "oxblood": "782d21",
    "wood": "49382d", "pine": "795d44", "oak": "302724", "cloth": "938372", "canvas":"675e55", "seam":"453d36",
    "hemp": "856547", "ice": "7392a9", "snow": "a6becb", "white": "bab6a5",
    "glass": "324040", "fire": "df481c", "lamp": "d66b42", "heat": "f4390e", "kiln": "c43210",
}

materials = {}

for key, hex_color in palette.items():
    mat = bpy.data.materials.new(key)
    rgb = tuple((int(hex_color[i:i+2], 16) / 255)**2.2 for i in (0, 2, 4)) + (1,)
    mat.diffuse_color = rgb
    node = mat.node_tree.nodes.get("Principled BSDF")
    node.inputs['Base Color'].default_value = rgb
    metal = key in ('iron', 'steel', 'brass', 'rim', 'copper', 'rust')
    node.inputs['Metallic'].default_value = .56 if metal else .02
    node.inputs['Roughness'].default_value = .42 if metal else .83

    if key in ('lamp', 'fire', 'heat', 'kiln'):
        node.inputs['Emission Color'].default_value = rgb
        node.inputs['Emission Strength'].default_value = 1.1

    materials[key] = mat

vertices, faces, slots = [], [], []
models = []
chimneys = []


def solid(points, polygons, mat):
    start = len(vertices)
    assert all(0 <= i < len(points) for face in polygons for i in face), mat
    vertices.extend(points)

    for face in polygons:
        faces.append(tuple(start + i for i in face))
        slots.append(mat)


def finish(name):
    mesh = bpy.data.meshes.new(name)
    mesh["part"] = name
    # Assign soot to individual snow facets surrounding a flue.
    for i,face in enumerate(faces):
        if slots[i] not in ('snow','ice'):
            continue
        for x,y,z,r in chimneys:
            v = vertices[face[0]]
            if v[2]<z-.64 or abs(v[0]-x)>4*r or abs(v[1]-y)>4*r:
                continue
            mid = sum((Vector(vertices[k]) for k in face),Vector())/len(face)
            d = hypot(mid.x-x, mid.y-y)/r
            if d<1.56:
                slots[i]='soot'
            elif d<2.01:
                slots[i]='ash'
            elif d<2.65:
                slots[i]='ice'

    chimneys.clear()
    mesh.from_pydata(vertices, [], faces)
    keys = list(dict.fromkeys(slots))

    for key in keys:
        mesh.materials.append(materials[key])

    mesh.polygons.foreach_set('material_index', [keys.index(k) for k in slots])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    idx = len(models)
    obj.location = ((idx % 4 - 1.5) * 12, (1.5 - idx // 4) * 13, 0)
    models.append(obj)
    vertices.clear()
    faces.clear()
    slots.clear()


def box(pos, size, mat, angle=0, tilt=0):
    x, y, z = (d / 2 for d in size)
    rotation = Matrix.Rotation(angle, 3, 'Z') @ Matrix.Rotation(tilt, 3, 'Y')

    solid([Vector(pos) + rotation @ Vector((i, j, k)) for k in (-z, z)
           for i, j in ((-x, -y), (x, -y), (x, y), (-x, y))],
          [(3,2,1,0), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7)], mat)


def radial(a, r, z, ox=0, oy=0):
    return (ox + r*cos(a), oy + r*sin(a), z)


def angles(n):
    return (tau*i/n for i in range(n))


def pipe(start, end, radius, mat='iron', n=8, top=None):
    if radius<.1:
        n = min(n,5)
    elif radius<.25:
        n = min(n,8)

    p, q = Vector(start), Vector(end)
    axis = (q-p).normalized()
    up = Vector((0,0,1) if abs(axis.z) < .98 else (0,1,0))
    u = up.cross(axis).normalized()
    v = axis.cross(u)

    # Icicles and twigs need only one vertex at the tip.
    if top is not None and top<=.014:
        solid([p+(u*cos(a)+v*sin(a))*radius for a in angles(n)]+[q],
              [tuple(reversed(range(n)))]+[(i,(i+1)%n,n) for i in range(n)],mat)
        return

    solid([center + (u*cos(a) + v*sin(a))*r
           for center, r in ((p, radius), (q, radius if top is None else top)) for a in angles(n)],
          [tuple(reversed(range(n))), tuple(range(n, 2*n))] +
          [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)], mat)


def drum(z, h, r, m, top=None, x=0, y=0, n=32):
    pipe((x,y,z), (x,y,z+h), r, m, n, top)


def ring(z, r, size, m, x=0, y=0, n=32):
    # A shared tube profile removes all the internal caps of a segment chain.
    sides = 5
    points = [radial(a,r+size*cos(b),z+size*sin(b),x,y) for a in angles(n) for b in angles(sides)]
    quads=[]
    for i in range(n):
        for j in range(sides):
            k=i*sides+j
            l=i*sides+(j+1)%sides
            quads.append((k,(k+sides)%len(points),(l+sides)%len(points),l))
    solid(points,quads,m)


def rail(z, r, x=0, y=0, n=24):
    for a in angles(n):
        pipe(radial(a,r,z,x,y), radial(a,r,z+.62,x,y), .038, 'iron', 5)

    for level in (.3, .62):
        ring(z+level,r,.035,'brass' if level > .5 else 'steel',x,y,n)


def stack(x, y, z, height, r):
    chimneys.append((x,y,z,r))
    drum(z,height,r,'iron',r*.8,x,y,12)

    for t in (.18, .58, .85, .97):
        drum(z+height*t,.1,r*(1.13-.22*t),'copper',None,x,y,12)

    drum(z+.79*height,height*.21,r*.88,'coal',r*.91,x,y,12)
    drum(z+height,.13,r*1.14,'iron',None,x,y,12)
    drum(z+height+.13,.025,r*.86,'coal',None,x,y,12)
    drum(z,.15,r*1.38,'coal',r*1.18,x,y,12)


def cap(x,y,z,rx,ry,h,mat='snow',n=12):
    """Irregular domed cap with a bevelled lip and a closed underside."""
    rng = Random(f'{x}:{y}:{z}')
    h *= .39
    edge = [rng.uniform(.91,1.07) for _ in range(n)]
    pts, quads = [], []

    profile = ((.82,-.18),(1,.11),(.82,.74),(.42,.94))
    for k,(radius,dz) in enumerate(profile):
        for i,a in enumerate(angles(n)):
            r = radius*edge[i]
            pts.append((x+rx*r*cos(a),y+ry*r*sin(a),z+h*(dz+rng.uniform(-.05,.05))))
            if k:
                p = (k-1)*n+i
                q = (k-1)*n+(i+1)%n
                quads.append((p,q,q+n,p+n))

    solid(pts,[*quads,tuple(reversed(range(n))),tuple(range(len(pts)-n,len(pts)))],mat)


def frost_ring(x,y,z,r,n=19):
    for i in range(n):
        a = rng.random()*tau
        p = radial(a,r,z,x,y)
        pipe(p,radial(a,r,z-rng.uniform(.15,.59),x,y),rng.uniform(.034,.073),'ice',5,.003)


def banks(rx,ry):
    for s in (-1,1):
        for i in range(6):
            y = ry*(i/2.5-1)
            cap(s*rx,y,.04,rng.uniform(.17,.45),ry*.34,rng.uniform(.3,.78),n=9)
        for t in (-1,1):
            cap(s*rx*.74,t*ry,.02,rx*.36,.35,rng.uniform(.28,.59),n=9)


def gauge(x,y,z,r):
    # Raised brass bezel, porcelain dial, engraved ticks and a pressure needle.
    for d,w,m in [(0,1.16,'iron'),(.04,1.06,'brass'),(.066,.86,'white')]:
        pipe((x,y+.07,z),(x,y-d-.05,z),r*w,m,20)

    for i in range(11):
        a = pi*(1.25-i*.15)
        start = (x+r*.61*cos(a),y-.124,z+r*.61*sin(a))
        end = (x+r*.8*cos(a),y-.124,z+r*.8*sin(a))
        pipe(start,end,.014,'iron' if i<9 else 'oxblood',4)

    pipe((x,y-.139,z),(x+.46*r,y-.139,z+.52*r),r*.049,'oxblood',5)
    pipe((x,y-.139,z),(x,y-.164,z),r*.12,'iron',8)


def tube(points,r,m='copper'):
    # Chamfered bends, continuous walls and flanges along a swept tube.
    pts = list(map(Vector,points))
    path = [pts[0]]
    for a,b,c in zip(pts,pts[1:],pts[2:]):
        reach = min((b-a).length*.42,(c-b).length*.42,2.52*r)
        p = b+(a-b).normalized()*reach
        q = b+(c-b).normalized()*reach
        bends=3 if r<.12 else 4
        for i in range(bends+1):
            t=i/bends
            path.append((1-t)**2*p+2*(1-t)*t*b+t*t*q)

    path.append(pts[-1])
    verts,quads=[],[]
    sides=6 if r<.12 else 8
    axis = (path[1]-path[0]).normalized().orthogonal().normalized()
    for i,p in enumerate(path):
        tangent = (path[min(i+1,len(path)-1)]-path[max(i-1,0)]).normalized()
        side = tangent.cross(axis).normalized()
        axis = side.cross(tangent)
        for j,a in enumerate(angles(sides)):
            verts.append(p+r*(cos(a)*axis+sin(a)*side))
            if i:
                k=(i-1)*sides+j
                l=(i-1)*sides+(j+1)%sides
                quads.append((k,l,l+sides,k+sides))

    solid(verts,quads,m)
    for a,b in zip(pts,pts[1:]):
        if (b-a).length>r*5:
            center=(a+b)*.5
            edge=(b-a).normalized()*r*.39
            pipe(center-edge,center+edge,r*1.27,'brass',12)


def porthole(x,y,z,r,sign=-1):
    for d,w,m in [(.14,1.22,'iron'),(.24,1.09,'brass'),(.26,.87,'coal'),(.28,.75,'lamp')]:
        pipe((x,y,z),(x,y+sign*d,z),r*w,m,16)
    for a in angles(10):
        px=x+r*.98*cos(a)
        pz=z+r*.98*sin(a)
        pipe((px,y+sign*.24,pz),(px,y+sign*.265,pz),r*.061,'steel',6)

    box((x,y+sign*.302,z),(.057,.048,r*1.62),'iron')
    box((x,y+sign*.302,z),(r*1.62,.048,.057),'iron')
    cap(x,y+sign*.155,z+1.08*r,r*.76,.18,.143)


def arch(x,y,z,rx,rz,d):
    """A ribbed barrel vault with a thin drift along its spine."""
    def pt(a,v,offset=0):
        return (x+(rx+offset)*cos(a),y+v,z+(rz+offset)*sin(a))

    steps=24
    def rib(v,offset,r,m):
        # Share each section across consecutive spans. Only the two ends need caps.
        pts=[pt(pi*i/steps,v+r*sin(a),offset+r*cos(a))
             for i in range(steps+1) for a in angles(5)]
        quads=[(k+j,k+(j+1)%5,k+(j+1)%5+5,k+j+5)
               for k in range(0,5*steps,5) for j in range(5)]
        solid(pts,[tuple(reversed(range(5))),*quads,tuple(range(len(pts)-5,len(pts)))],m)

    for v in (-d/2,d/2):
        rib(v,0,.09,'brass')

    for i in range(steps):
        a,b=pi*i/steps,pi*(i+1)/steps
        for side in (-d/2,d/2):
            solid([pt(a,side),pt(b,side),(x,y+side,z)],
                  [(0,1,2) if side<0 else (0,2,1)],'rust')

        solid([pt(a,-d/2),pt(a,d/2),pt(b,d/2),pt(b,-d/2)],[(0,1,2,3)],'iron')
        if i%2==0:
            pipe(pt(a,-d/2),pt(a,d/2),.046,'steel')

    verts,faces=[],[]
    rows = max(8,round(d*13))
    cols = 12
    for j in range(rows+1):
        v=(j/rows-.5)*(d+.12)
        for i in range(cols+1):
            t=i/cols
            spread = .38+.129*cos(2.6*v)+.055*sin(v*5.3+t*3)
            angle=pi/2+spread*(t*2-1)+.15*sin(2*v)
            end_taper=min(1,j*.7,(rows-j)*.7)
            offset=.018+end_taper*sin(t*pi)**.49*(.086+.012*sin(v*7+t*3))
            verts.append(pt(angle,v,offset))
            if i*j:
                k=j*(cols+1)+i
                faces.append((k-cols-2,k-1,k,k-cols-1))

    solid(verts,faces,'ice')
    for j in range(1,6):
        rib(d*(j/6-.5),.064,.043,'steel')

    for sign in (-1,1):
        for j in range(12):
            v=rng.uniform(-d/2,d/2)
            p=(x+sign*rx,y+v,z+.07)
            pipe(p,(p[0],p[1],z-rng.uniform(.14,.6)),rng.uniform(.029,.071),'ice',5,.003)


def forge_stack(x,y,z,h,r):
    drum(z,h*.55,r*1.42,'brick',r*1.04,x,y,16)
    for i in range(9):
        drum(z+i*h*.06,.036,r*(1.48-.044*i),'rust',None,x,y,16)
    chimneys.append((x,y,z,r*1.26))
    stack(x,y,z+h*.5,h*.5,r*1.08)


def cladding(w,d,h):
    for sign in (-1,1):
        for j in range(4):
            x=(j/4-.375)*w
            for z in (1.05,2.13):
                box((x,sign*(d/2+.032),z),(w/4-.082,.055,1.045),'rust' if j%2 else 'steel')
                for t in (-1,1):
                    for k in (-1,1):
                        px=x+t*(w/8-.145)
                        pz=z+k*.426
                        pipe((px,sign*(d/2+.06),pz),(px,sign*(d/2+.104),pz),.038,'rim',6)

        for i in range(4):
            y=(i/4-.375)*d
            box((sign*(w/2+.042),y,.47),(.041,d/4-.052,.48),'ice')
            for j in range(6):
                x=sign*(w/2+.077)
                v=y+(j/6-.43)*d/4
                solid([(x,v-.13,.64),(x,v+.13,.64),(x,v,rng.uniform(.75,1.1))],
                      [(0,1,2) if sign==1 else (2,1,0)],'ice')

        cap(0,sign*d/2,h+.005,w*.52,.235,.13)
    banks(w/2,d/2)


def lathe(x,y,z,profile,mat,n=16,front=False):
    """Turn a closed section around Z or the outward-facing axis (-Y)."""
    points = []
    for r,h in profile:
        for a in angles(n):
            points.append((x+r*cos(a),y-h,z+r*sin(a)) if front else radial(a,r,z+h,x,y))
    faces=[]
    for i in range(len(profile)):
        j=(i+1)%len(profile)
        for k in range(n):
            l=(k+1)%n
            faces.append((i*n+k,i*n+l,j*n+l,j*n+k))
    solid(points,faces,mat)


def wheel(x,y,z,r,teeth=None):
    # Small shut-offs have a smooth red hand rim. Drives have a tapered web and teeth.
    if teeth is None:
        teeth=0 if r<.5 else 20
    lip=.9 if teeth else 1
    section=[(.78,-.075),(lip,-.075),(lip+.015,.042),(lip-.023,.095),(.78,.095)]
    lathe(x,y,z,[(a*r,b*r) for a,b in section],'brass' if teeth else 'oxblood',
          max(12,teeth),True)
    for a in angles(teeth):
        box((x+.956*r*cos(a),y,z+.956*r*sin(a)),(.169*r,.19*r,2.65*r/teeth),'steel',0,-a)
    for a in angles(6 if teeth else 4):
        box((x+.47*r*cos(a),y,z+.47*r*sin(a)),(.69*r,.112*r,.135*r),
            'copper' if teeth else 'brass',0,-a)

    pipe((x,y+max(.24,.15*r),z),(x,y-.15*r,z),.226*r,'iron',10)
    pipe((x,y-.149*r,z),(x,y-.205*r,z),.159*r,'brass',6)
    if teeth:
        lathe(x,y,z,[(.74*r,0),(.8*r,0),(.8*r,.11*r),(.74*r,.11*r)],'copper',teeth,True)
        for a in angles(6):
            px,pz=x+.681*r*cos(a),z+.681*r*sin(a)
            pipe((px,y-.05*r,pz),(px,y-.091*r,pz),.048*r,'rim',5)
    elif r>.24:
        pipe((x+.92*r,y,z),(x+.92*r,y-.19,z),r*.092,'wood',6)


def fan(r,front=False):
    # Eight pitched, swept vanes, each with a bright folded trailing edge.
    for a in angles(8):
        def point(u,v,w):
            x=r*u*cos(a+v)
            t=r*u*sin(a+v)
            return (x,-w*r,t) if front else (x,t,w*r)
        points=[point(*p) for p in [(.14,0,-.04),(.87,.26,-.066),(.93,.39,-.035),
                                     (.9,.85,.087),(.48,.74,.08),(.15,.46,.034)]]
        offset=Vector((0,.036*r,0) if front else (0,0,-.036*r))
        points+=[Vector(p)+offset for p in points]
        solid(points,[(0,1,2,3,4,5),(11,10,9,8,7,6),(0,6,7,1),
                      (1,7,8,2),(2,8,9,3),(5,11,6,0)],'copper')
        solid([points[i] for i in (3,9,10,4,11,5)],[(0,1,2,3),(3,2,4,5)],'brass')

    if front:
        pipe((0,.18,0),(0,-.14,0),r*.21,'steel',12)
        pipe((0,-.14,0),(0,-.23,0),r*.163,'brass',8,r*.104)
    else:
        drum(-.18,.32,r*.21,'steel',n=12)
        drum(.14,.09,r*.163,'brass',r*.104,n=8)


def fan_housing(x,y,z,r,front=False):
    def point(a,radius,h):
        if front:
            return (x+radius*r*cos(a),y-h*r,z+radius*r*sin(a))
        return radial(a,radius*r,z+h*r,x,y)
    def band(section,mat):
        lathe(x,y,z,[(u*r,v*r) for u,v in section],mat,20,front)

    pipe(point(0,0,-.59),point(0,0,-.11),r*1.07,'coal',20)
    band([(1,-.42),(1.12,-.31),(1.08,.16),(.96,.16),(.96,-.4)],'patina')
    band([(1.13,.088),(1.13,.163),(1.08,.202),(.98,.202),(.98,.088)],'brass')
    band([(.224,.232),(.265,.232),(.265,.285),(.224,.285)],'brass')
    band([(.62,.187),(.65,.187),(.65,.23),(.62,.23)],'steel')
    for a in angles(10):
        pipe(point(a,1.051,.19),point(a,1.051,.24),.039*r,'iron',5)
    for a in angles(5):
        pipe(point(a,.21,.27),point(a,1.02,.194),.025*r,'iron',5)


def relief(x,y,z,h,r):
    # Safety valve with an exposed stem and bell-shaped exhaust.
    drum(z,h*.61,r,'copper',r*.78,x,y,10)
    drum(z+h*.59,h*.39,r*.36,'rim',None,x,y,8)
    for t in (.08,.54,.83):
        drum(z+h*t,.073,r*1.23,'brass',None,x,y,10)
    for a in angles(3):
        pipe(radial(a,r*.96,z+h*.55,x,y),radial(a,r*.96,z+h*.87,x,y),.029,'iron',5)
    lathe(x,y,z+h,[(.6*r,-.16),(1.54*r,.05),(1.55*r,.118),(1.21*r,.118),(.45*r,-.1)],'patina',12)
    drum(z+h-.064,.024,r*.8,'coal',None,x,y,10)


def receiver(x,y,z,r,h,mat):
    # Welded pressure bottle with spun shoulders and clamping straps.
    drum(z,h,r,mat,None,x,y,12)
    drum(z+h,.52*r,r,mat,r*.78,x,y,12)
    drum(z+h+.52*r,.31*r,r*.78,'brass',.29*r,x,y,12)
    drum(z+h+.83*r,.21*r,.34*r,'iron',None,x,y,8)
    for t in (.08,.78,.98):
        drum(z+h*t,.082,1.066*r,'steel',None,x,y,12)


def mechanism(name,components):
    parent=bpy.data.objects.new(name,None)
    scene.collection.objects.link(parent)
    for key,location in components:
        child=next(obj for obj in models if obj.data and obj.data.get('part')==key)
        models.remove(child)
        child.parent=parent
        child.location=location
    models.append(parent)


def furnace_light():
    # Isolate the generator from the lamps and stoves sharing the base palette.
    for name,base,level in [('boiler','fire',1.3),('core','heat',2.7),('kiln','kiln',2.1)]:
        if name!=base:
            materials[name]=materials[base].copy()
            materials[name].name=name
        node=materials[name].node_tree.nodes.get('Principled BSDF')
        emission=node.inputs['Emission Strength']
        for frame in range(1,194,3):
            t=tau*(frame-1)/192
            emission.default_value=level*(1+.29*sin(3*t)+.18*sin(7*t)+.12*sin(15*t)+.08*sin(26*t))
            emission.keyframe_insert(data_path='default_value',frame=frame)


def furnace_flue():
    # Hollow shell, rolled rim and sooty bevel. Keep a clear bore through every band.
    lathe(0,0,0,[(.84,9.31),(1.1,9.31),(.94,11.87),(.84,11.87)],'iron',32)
    lathe(0,0,0,[(.85,11.82),(1,11.82),(1.33,12.5),(.96,12.5)],'copper',32)
    lathe(0,0,0,[(.96,12.48),(1.37,12.48),(1.37,12.73),(.99,12.73)],'iron',32)
    lathe(0,0,0,[(1.09,12.72),(1.34,12.72),(1.34,12.81),(1.09,12.81)],'brass',32)
    lathe(0,0,0,[(.95,12.64),(1.14,12.76),(1.14,12.828),(1,12.828),(.93,12.76)],'soot',32)
    for z in (9.42,10.92,11.68):
        r=1.15-(z-9)*.06
        lathe(0,0,z,[(r-.09,0),(r,0),(r,.1),(r-.09,.1)],'brass',32)

    # Refractory liner tapers into the furnace. The grate sits deep below the lip.
    lathe(0,0,0,[(.68,9.32),(.87,9.32),(.87,11.8),(1,12.7),(.93,12.7),(.76,11.83)],'kiln',32)
    for z,r in [(10.38,.69),(11.53,.73),(12.36,.84)]:
        ring(z,r,.035,'coal')
    for a in angles(16):
        pipe(radial(a,.74,11.81),radial(a,.92,12.73),.042,'soot',5)
    for i in range(-3,4):
        half=(.69**2-(i*.18)**2)**.5
        pipe((i*.18,-half,9.51),(i*.18,half,9.51),.048,'iron',5)
    lathe(0,0,9.34,[(.16,0),(.69,0),(.69,.1),(.51,.065)],'core',24)


def furnace():
    furnace_light()
    # Foundation, firebox, pressure vessel and chimney throat.
    for row in [
        (-.2,.5,3.75,'steel',3.6), (.3,.15,3.63,'snow'), (.44,.4,3.4,'iron',3.1),
        (.8,1.8,2.7,'rust',2.4), (.94,1.17,2.73,'boiler',2.53), (2.07,.45,2.58,'iron'),
        (2.42,.18,2.83,'brass'), (2.6,.3,2.85,'steel',2.14), (2.9,1.35,2.1,'iron',1.63),
        (4.24,.2,2.02,'brass'), (4.42,3.42,1.59,'core'), (4.62,2.97,1.61,'boiler'),
        (7.68,.35,1.78,'brass',2.1), (8,.37,2.15,'iron'), (8.36,.1,2.13,'ice'),
        (8.42,.9,1.68,'rust',1.12)
    ]:
        drum(*row)

    furnace_flue()

    for a in angles(24):
        box(radial(a,1.62,6.09),(.19,.13,3.39),'iron',a)
        pipe(radial(a,2.17,2.84),radial(a,1.72,4.28),.09,'steel')
        pipe(radial(a,2.79,.81),radial(a,2.56,2.3),.105,'coal')
        pipe(radial(a,1.1,9.35),radial(a,.99,11.86),.055,'steel',6)
        box(radial(a,2.64,2.27),(.13,.14,.14),'brass',a)

    for z in (1.21,1.48,1.75,4.68,5.9,6.18,7.42):
        r = 2.89-z*.165 if z<2 else 1.73
        drum(z,.1,r,'iron')

    for a in angles(8):
        box(radial(a,2.93,1.14),(.63,.59,1.63),'iron',a,.25)
        pipe(radial(a,3.22,.68),radial(a,2.97,2),.18,'copper')
        pipe(radial(a,2.44,2.7),radial(a,1.97,4),.175,'copper')
        pipe(radial(a,1.97,4),radial(a,1.94,7.86),.145,'copper')

        for z in (4.55,6.04,7.54):
            x,y,_ = radial(a,1.95,z)
            drum(z,.15,.206,'brass',None,x,y,10)

        box(radial(a,3.25,.55),(.58,.98,.19),'snow',a)
        pipe(radial(a,1.76,8.35),radial(a,1.23,9.41),.083,'brass')

    rail(2.62,2.8)
    rail(8.37,2.04)

    for s in (-1,1):
        stack(s*1.66,0,8.46,2.32,.24)
        pipe((s*.24,-2.23,2.79),(s*.24,-2.23,8.43),.038,'iron')

    for i in range(17):
        pipe((-.24,-2.23,2.88+i*.34),(.24,-2.23,2.88+i*.34),.033,'brass')

    # Ice caught on cold pipe flanges and the truss around the flue.
    for a in angles(8):
        cap(*radial(a,1.95,6.17),.21,.21,.105,n=7)

    # Radial pressure gauges, inspection flanges, top stays and steam bypasses.
    for a in angles(12):
        for z,r in ((.82,3.06),(2.58,2.81),(4.37,1.98),(8.22,2.11),(12.61,1.37)):
            for delta in (-.14,0,.14):
                pipe(radial(a+delta,r-.05,z),radial(a+delta,r+.058,z),.056,'rim',6)
        pipe(radial(a,2.1,8.46),radial(a,1.05,10.76),.028,'iron',6)
        pipe(radial(a,2.15,3.01),radial(a,1.7,4.12),.105,'iron',8)
        for z in (5.81,6.26):
            box(radial(a,1.76,z),(.08,.26,.13),'brass',a)

    for a in angles(4):
        for delta in (-.11,.11):
            b=a+delta
            pipe(radial(b,3.53,.56),radial(b,3.4,2.85),.16,'rust')
            pipe(radial(b,3.4,2.85),radial(b,2.24,3.36),.16,'copper')
            pipe(radial(b,2.24,3.36),radial(b,2.1,4.36),.16,'copper')
            for z in (.82,1.65,2.39,2.77):
                x,y,_=radial(b,3.57-.06*z,z)
                drum(z,.115,.208,'steel',None,x,y,12)

    wheel(0,-3.57,1.65,.59)
    gauge(0,-3.29,2.83,.34)
    gauge(0,-1.67,9.06,.41)
    for a in angles(8):
        x,y,z=radial(a,2.59,2.75)
        cap(x,y,z,.35,.46,.17)
        x,y,z=radial(a,3.46,.21)
        cap(x,y,z,.78,.68,.32)
    frost_ring(0,0,2.67,2.83)
    frost_ring(0,0,8.44,2.12,12)
    ring(8.44,1.96,.134,'snow')
    ring(2.68,2.77,.123,'snow')
    for s in (-1,1):
        tube([(s*1.08,-.48,9.69),(s*1.47,-.48,9.69),(s*1.47,-.48,11.49),(s*.86,-.48,11.49)],.124,'patina')
        tube([(s*1.74,-1.06,4.49),(s*2.25,-1.06,4.49),(s*2.25,-1.06,7.59),(s*1.29,-1.06,7.59)],.155)
    # Four tall safety valves break the outline of the generator head.
    for a in angles(4):
        a+=pi/4
        x,y,_=radial(a,1.57,0)
        pipe(radial(a,1.01,9.67),radial(a,1.57,9.67),.196,'copper')
        pipe(radial(a,1.01,11.32),radial(a,1.57,11.32),.074,'steel')
        relief(x,y,9.52,2.32,.21)
    lathe(0,0,12.38,[(1.29,-.25),(1.57,.06),(1.59,.19),(1.4,.19),(1.24,.03)],'rust',24)
    for a in angles(24):
        box(radial(a,1.51,12.61),(.18,.146,.33),'brass',a,-.26)
    finish('Furnace')



def window_unit(x, y, z, a, width=.85, height=.87):
    def piece(d, w, h, m, offset=0):
        box((x+d*sin(a),y-d*cos(a),z+offset),(w,.065,h),m,a)

    width *= .76
    height *= .81
    piece(.035,width+.16,height+.13,'oak')
    piece(.079,width,height,'glass' if rng.random()<.69 else 'lamp')
    for i in range(-1,2):
        box((x+.12*sin(a)+width*i*.25*cos(a),y-.12*cos(a)+width*i*.25*sin(a),z),(.036,.07,height),'iron',a)

    for t in (-.16,.16):
        piece(.118,width,.04,'iron',t*height)
    piece(.14,width+.23,.095,'ice',-height/2-.035)


def tent_deflection(wind,index,x,v):
    # Pin the ridge, hem, end frames and chimney collar. Only move sideways.
    t=abs(x)/2
    if not .18<t<1 or abs(v)>=2.15:
        return
    collar=min(1,max(0,(hypot(x-.99,v-1.23)-.24)/.75))
    weight=sin(pi*(t-.18)/.82)**1.5*(1-(v/2.15)**2)
    weight*=collar*collar*(3-2*collar)
    lateral=Vector((weight,0,0))
    wind['PressLeft'][index]=lateral*(.78 if x<0 else .43)
    wind['PressRight'][index]=lateral*(-.78 if x>0 else -.43)
    # Mixing these two shapes shifts a single broad crest along the panel.
    angle=tau*(.26*v+.53*t)
    wind['WaveCos'][index]=lateral*(.22*cos(angle))
    wind['WaveSin'][index]=lateral*(.22*sin(angle))


def tent_skin(sign,wind):
    # Seams follow the same pressure field as the panels on either side.
    anchors=(-2.36,-1.3,0,1.3,2.36)
    columns=(0,.042,.18,.33,.5,.67,.82,.958,1)
    rows=(0,.18,.26,.36,.47,.58,.68,.77,.86,.94,1)
    stride=len(rows)
    for left,right in zip(anchors,anchors[1:]):
        pts=[]
        for u in columns:
            v=left+(right-left)*u
            for t in rows:
                slack=sin(pi*u)*sin(pi*t)
                fold=slack*(.016*cos(13*u+3*t)-.028)
                x=sign*(2*t+fold)
                tent_deflection(wind,len(vertices)+len(pts),x,v)
                pts.append((x,v,3.555-3.185*t))

        quads=[]
        for k in range(len(columns)-1):
            for j in range(stride-1):
                i=k*stride+j
                face=(i,i+1,i+stride+1,i+stride)
                quads.append(face if sign>0 else face[::-1])
        start=len(slots)
        solid(pts,quads,'canvas')
        for j in range(stride-1):
            slots[start+j]=slots[-1-j]='seam'


def gable(x, w, d, z, rise, mat, wind=None):
    if wind is not None:
        for s in (-1,1):
            # A folded underlap closes the overhang when viewed from below.
            for side in (-1,1):
                solid([(0,s*d/2,3.555),(0,s*2.36,3.555),(2*side,s*2.36,z),(2*side,s*d/2,z)],
                      [(0,1,2,3) if s*side>0 else (3,2,1,0)],'seam')
            solid([(-2,s*d/2,z),(2,s*d/2,z),(0,s*d/2,3.555)],
                  [(0,1,2) if s<0 else (0,2,1)],mat)
    else:
        solid([(x+u,v,h) for v in (-d/2,d/2)
               for u,h in ((-w/2,z),(w/2,z),(0,z+rise))],
              [(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)],mat)
    a = atan2(rise,w/2)
    length = hypot(w/2,rise)+.39

    for s in (-1,1):
        def slab(y, shift, h, size, m):
            box((x+s*(w/4+shift*cos(a)),y,z+rise/2-shift*sin(a)+h),size,m,0,s*a)

        if wind is not None:
            tent_skin(s,wind)
        else:
            slab(0,0,.03,(length,d+.55,.15),'iron')
            slab(0,0,.12,(length-.13,d+.44,.08),'steel')
            rows = int(d/.19)
            for i in range(rows):
                y = (d+.42)*(i/rows-.5)
                slab(y,0,.171,(length-.05,.038,.041),'iron')

        # Windblown drifts thinning out along the seam and eaves.
        verts, polys = [], []
        rows = round(d*15)
        cols = 10
        for i in range(rows+1):
            v = (d+.44)*(i/rows-.5)
            drift = (.48 if s<0 else .285)+.113*sin(2.4*v)+.044*cos(v*5.22)+.017*sin(v*9)

            for j in range(cols+1):
                t = j/cols
                # Measure height along the roof normal even on the steep tents.
                run = .024+t*drift*(length-.39)
                taper = min(1,i*.62,(rows-i)*.62)
                thickness = .171+taper*(1-t*t)**.57*(.104+.011*sin(v*2.3)+.009*cos(v*6+t*4))
                px=x+s*run*cos(a)
                pz=z+rise-run*sin(a)+thickness/cos(a)
                if wind is not None:
                    # Follow the cloth at the same height, preserving the snow thickness.
                    cloth_x=s*2*max(0,3.555-pz)/3.185
                    tent_deflection(wind,len(vertices)+len(verts),cloth_x,v)
                verts.append((px,v,pz))
                if i*j:
                    k = i*(cols+1)+j
                    face = (k-cols-2,k-cols-1,k,k-1)
                    polys.append(face if s>0 else face[::-1])

        solid(verts,polys,'snow')
        for i in range(7):
            v=(i/6-.5)*d
            cap(x+s*(w/2+.09),v,z+.087,.13,d*.085,.13,n=8)

        if wind is not None:
            for y in (-2.36,2.36):
                pipe((x,y,3.555),(x+s*2,y,.37),.055,'hemp',6)
            pipe((x+s*2,-2.36,.37),(x+s*2,2.36,.37),.064,'oak',6)
        else:
            for i in range(5):
                y = (d+.45)*(i/4-.5)
                slab(y,0,.24,(length,.075,.055),'steel')

        for i in range(21):
            y = rng.uniform(-d/2,d/2)
            pipe((x+s*(w/2+.14),y,z),(x+s*(w/2+.14),y,z-rng.uniform(.16,.51)),.051,'ice',5,.004)

    pipe((x,-d/2-.22,z+rise+.218/cos(a)),(x,d/2+.22,z+rise+.218/cos(a)),.092,'ice',10)


def service_wall(w,d,h):
    # Expansion joints, braced trusses and riveted boiler casings.
    for s in (-1,1):
        for i in range(5):
            y = (i/4-.5)*d
            for z in (.62,1,2.17,h-.27):
                box((s*(w/2+.099),y,z),(.035,.085,.078),'rim')

            if i<4:
                pipe((s*(w/2+.1),y,h-.84),(s*(w/2+.35),y,h+.04),.047,'iron',5)
                pipe((s*(w/2+.12),y,h-.77),(s*(w/2+.12),y+.47,h-.12),.053,'steel',5)
                for j in range(6):
                    box((s*(w/2+.06),y+(j+.5)*d/24,.77),(.073,d/26,.57),rng.choice(['pine','wood','steel']))

        for z in (.74,.99):
            pipe((s*(w/2+.24),-d/2,z),(s*(w/2+.24),d/2,z),.084,'copper')
            for y in (-.49,-.24,.01,.24,.49):
                pipe((s*(w/2+.24),d*y,z),(s*(w/2+.24),d*y+.083,z),.117,'brass')

        for i in range(3):
            x = s*(1.19+i*.4)
            pipe((x,-d/2-.17,h-.07),(x*.64,-d/2-.17,h+.51),.062,'steel',5)

        for i in range(16):
            x = s*w/2*(i/16)
            box((x,-d/2-.12,h-.13),(.064,.054,.062),'rim')

    x,y = w/2+.29,-d*.22
    drum(.22,2.19,.44,'rust',None,x,y,16)
    drum(2.4,.33,.44,'copper',.23,x,y,16)
    for z in (.33,.59,1.67,2.31):
        drum(z,.078,.475,'steel',None,x,y,16)

    for i in range(2):
        p = (x+i*.18,y,2.65)
        q = (x+i*.18,y,h+.6+i*.3)
        tube([p,q,(w*.24,y,q[2])],.115,'patina' if i else 'copper')

    wheel(x,y-.52,1.31,.31)
    gauge(x,y-.457,2.04,.234)
    tube([(-w*.37,-d*.45,1.89),(-w*.56,-d*.45,1.89),(-w*.56,-d*.45,h+.85),
          (-w*.27,-d*.45,h+.85),(-w*.27,-d*.45,h-.24)],.129,'patina')

    for s in (-1,1):
        for i in range(2):
            x = s*(w*.5-.14-i*.23)
            tube([(x,-d/2-.27,.24),(x,-d/2-.27,h+.23+i*.42),(x,.5,h+.23+i*.42)],.095)


def hospital_cross(center, width, height, arm, depth, roof=False):
    # One continuous outline. Both faces stand proud of the backing plate.
    x,y,z = center
    a,w,h = arm/2,width/2,height/2
    outline = [
        (-a,-h),(a,-h),(a,-a),(w,-a),(w,a),(a,a),
        (a,h),(-a,h),(-a,a),(-w,a),(-w,-a),(-a,-a)
    ]

    n = len(outline)
    points = [
        (x+t,y+u,z+v) if roof else (x+u,y-t,z+v)
        for t in (-depth/2,depth/2) for u,v in outline
    ]

    faces = [tuple(reversed(range(n))),tuple(range(n,2*n))]
    for i in range(n):
        j = (i+1)%n
        faces.append((i,j,j+n,i+n))

    solid(points,faces,'oxblood')


def lodge_heating():
    # Side-mounted calorifier. Copper saddle straps follow the barrel, not the roof.
    x,z=-1.58,4.19
    def barrel(y1,y2,r,m,r2=None):
        pipe((x,y1,z),(x,y2,z),r,m,14,r2)
    barrel(-1.93,1.83,.46,'copper')
    barrel(-2.18,-1.93,.29,'brass',.46)
    barrel(1.83,2.04,.46,'patina',.24)
    barrel(-2.23,-2.18,.17,'coal')
    for y in (-1.87,-1.32,.04,1.32,1.67):
        barrel(y,y+.108,.5,'steel')
    for y in (-1.28,1.36):
        box((x,y,3.73),(1.28,.19,.22),'iron',0,-.41)
        tube([(x+.31,y,z),(x+.83,y,z+.41),(x+1.14,y,z+.41),(x+1.14,y,z-.21)],.088)
    for dz in (-.14,.14):
        pipe((x-.45,-1.82,z+dz),(x-.45,1.69,z+dz),.046,'brass')
    tube([(x,-2.17,z),(x,-2.77,z),(x,-2.77,3.16)],.118,'patina')
    # Hooded draught vent and a rain cap on the stove chimney.
    drum(4.95,.21,.407,'patina',.108,1.2,1.365,10)
    for a in angles(3):
        pipe(radial(a,.217,4.55,1.2,1.365),radial(a,.217,4.98,1.2,1.365),.03,'rim')
    for i in range(3):
        y=-2.22+i*.49
        drum(3.64,.57,.193,'iron',None,1.66,y,8)
        drum(4.18,.13,.271,'brass',.18,1.66,y,8)


def hospital_plant():
    # Steriliser battery with a shared pressure header and glazed level tubes.
    for i in range(3):
        x,y=-1.81,-1.19+i*1.19
        receiver(x,y,4.85,.473,1.22,'patina' if i!=1 else 'copper')
        for t in (-1,1):
            pipe((x+t*.35,y,4.46),(x+t*.35,y,5.46),.066,'iron')
        pipe((x,y,6.5),(x,y,6.99),.085,'copper')
        pipe((x-.48,y,5),(x-.48,y,5.82),.058,'frostglass')
    tube([(-1.81,-1.67,5.95),(-1.81,-1.67,7),(-1.81,1.82,7),(-1.81,1.82,5.11)],.117)
    gauge(-1.81,-1.69,5.68,.293)
    for s in (-1,1):
        tube([(s*.57,-.54,6.79),(s*1.29,-.54,6.79),(s*1.29,-.54,5.27)],.094,'brass')
    for i in range(3):
        relief(1.96,-1.88+.55*i,4.89,1.65-.28*i,.156)


def foundry_plant():
    # Exhaust header between the twin ridges. Expansion loops lead to each flue.
    pipe((0,-2.27,5.18),(0,2.38,5.18),.577,'rust',16)
    for y in (-2.29,-1.97,-.65,.71,2.04,2.31):
        pipe((0,y,5.18),(0,y+.121,5.18),.629,'brass',16)
    gauge(0,-2.41,5.18,.4)
    for s in (-1,1):
        tube([(0,1.12,5.18),(0,1.12,6.24),(s*1.23,1.12,6.24),(s*1.23,2.14,6.24)],.251)
        tube([(s*1.19,-1.52,4.94),(s*1.19,-1.52,5.89),(s*2.93,-1.52,5.89),
              (s*2.93,-1.52,3.78)],.197,'patina')
        for y in (-.74,.04,.82):
            relief(s*2.72,y,4.27,1.7-y*.43,.213)
        z=9.18 if s>0 else 7.44
        lathe(s*1.23,2.1952,z,[(.44,-.14),(.68,-.14),(.68,.02),(.44,.02)],'steel',16)
        rail(z,.61,s*1.23,2.1952,8)
    # Outboard gearbox rests on a riveted plate. The shafts meet the moving hubs.
    for x,z,r in ((-1.86,2.74,1.06),(-2.78,1.38,.636)):
        pipe((x,-3.41,z),(x,-3.68,z),r*.81,'coal',16)
        pipe((x,-3.645,z),(x,-3.98,z),r*.19,'rim',10)
    for x in (-2.82,-.93):
        box((x,-3.64,2.04),(.16,.18,3.08),'iron')
        for z in (.65,3.39):
            pipe((x,-3.72,z),(x,-3.81,z),.081,'brass',6)


def building(name, w, d, h, roof):
    clinic = name=='Hospital'
    works = name=='Foundry'
    box((0,0,.18),(w+.45,d+.46,.56),'steel')
    box((0,0,h/2),(w,d,h),'brick' if works else 'wood')
    cladding(w,d,h)

    for s in (-1,1):
        for i in range(1,int(h/.26)):
            box((s*w/2,0,.26*i),(.03,d,.028),'oak')
            box((0,s*d/2,.26*i),(w,.03,.028),'oak')

        for i in range(5):
            box((s*w/2,d*(i/4-.5),h/2),(.18,.17,h+.1),'iron')
            box((w*(i/4-.5),s*d/2,h/2),(.14,.15,h+.1),'iron')

        for i in range(4):
            window_unit(s*w/2,d*((i+.5)/4-.5),1.64,s*pi/2,d/4-.41,1.33 if works else .87)

        for y in (-d/2,d/2):
            if not (works and s<0 and y<0):
                window_unit(s*w*.357,y,1.55,0 if y<0 else pi,w*.195)

        if clinic:
            for i in range(4):
                window_unit(s*w/2,d*((i+.5)/4-.5),3.42,s*pi/2)
                window_unit(w*((i+.5)/4-.5),s*d/2,3.42,pi if s>0 else 0)

    for z in (.52,h-.1,2.51):
        box((0,0,z),(w+.18,d+.18,.14),'iron')

    if works:
        for s in (-1,1):
            gable(s*w/4,w/2,d,h,roof,'steel')
            forge_stack(s*1.23,d*.32,h+roof-.48,5.92 if s>0 else 4.18,.43)
            pipe((s*w*.56,-2,.22),(s*w*.56,-2,h+.41),.16,'copper')
            pipe((s*w*.56,-2,h+.41),(s*w*.38,-2,h+.41),.16,'copper')
            porthole(s*w/4,-d/2,h+.43,.419)
            for j in range(12):
                box((s*w/2,d*(j/12-.45),h-.32),(.086,.032,.46),'rust')

    else:
        if clinic:
            gable(0,w,d,h,roof,'oak')
            drum(h+.51,1.64,.93,'rust',n=12)
            drum(h+1.94,.63,.89,'lamp',n=12)
            for a in angles(12):
                pipe(radial(a,.91,h+1.9),radial(a,.91,h+2.67),.073,'iron',6)
            drum(h+2.54,.16,1.11,'patina',n=12)
            drum(h+2.69,.87,1.16,'steel',.16,n=12)
            frost_ring(0,0,h+2.73,1.063,9)
        else:
            arch(0,0,h,w/2+.16,roof,d+.43)
            porthole(0,d/2+.22,h+.5,.44,1)

        stack(w*.25,d*.21,h+roof*.44,1.81,.24)
        drum(h+roof*.83,.28,.49,'coal',.29,w*.25,d*.21,12)

    y = -d/2
    box((0,y-.09,1.2),(1.42,.16,2.31),'oak')
    box((0,y-.2,1.22),(1.14,.09,2.08),'pine')
    window_unit(0,y-.24,1.63,0,.75,.48)

    for s in (-1,1):
        drum(.04,2.41,.097,'iron',None,s*.88,y-.85,10)
        box((s*.71,y-.17,2.03),(.14,.22,.31),'lamp')

    for i in range(3):
        box((0,y-.6-i*.31,.37-i*.14),(2.14,.72,.17),'pine' if i<2 else 'ice')

    arch(0,y-.63,2.39,1.06,.31,1.23)
    gauge(1.06,y-.33,1.71,.19)
    wheel(1.06,y-.31,1.08,.26)

    if clinic:
        for s in (-1,1):
            box((0,s*(d/2+.14),4.38),(1.56,.21,1.54),'white')
            hospital_cross((0,s*(d/2+.27),4.38),1.18,1.18,.37,.08)

        box((0,0,h+roof+2.15),(.16,1.54,.83),'white')
        hospital_cross((0,0,h+roof+2.67),1.36,2.01,.39,.24,roof=True)

    elif not works:
        porthole(0,y-.23,h+.65,.49)

    service_wall(w,d,h)
    if works:
        foundry_plant()
        finish('Smelter')
        wheel(0,0,0,1.06,20)
        finish('BullGear')
        wheel(0,0,0,.636,12)
        finish('Pinion')
        mechanism(name,[('Smelter',(0,0,0)),('BullGear',(-1.86,-3.99,2.74)),('Pinion',(-2.78,-3.99,1.38))])
    else:
        if clinic:
            hospital_plant()
        else:
            lodge_heating()
        finish(name)


furnace()
building('Lodge',4.8,6.5,2.84,1.53)
building('Hospital',5.55,6.21,4.42,1.68)
building('Foundry',6.56,6.86,3.8,1.42)


def tent():
    box((0,0,.15),(3.91,4.66,.45),'oak')
    wind={name:{} for name in ('PressLeft','PressRight','Flap','WaveCos','WaveSin')}
    gable(0,3.62,4.3,.37,2.87,'cloth',wind)

    for s in (-1,1):
        for y in (-2.43,-1.3,0,1.3,2.43):
            pipe((s*2.08,y,.12),(0,y,3.65),.036,'hemp')
            pipe((s*2.18,y,0),(s*2.03,y,.66),.074,'pine')

        box((0,s*2.19,1.28),(1.34,.09,1.84),'hemp')
        box((0,s*2.24,1.18),(.82,.05,1.62),'glass')
        box((0,s*2.275,1.18),(.19,.029,1.57),'lamp')
        box((0,s*2.29,1.18),(.07,.05,1.62),'oak')
        box((0,s*2.26,2.32),(1.66,.19,.15),'wood')

        # Two overlapping door curtains. The free edges lift clear of the frame.
        for side in (-1,1):
            pts,quads=[],[]
            for j in range(11):
                t=j/10
                for k in range(5):
                    u=k/4
                    px=side*(.67-u*(.61-.081*sin(t*pi)))
                    py=s*(2.315+.055*sin(u*pi)+.06*u*t)
                    pz=2.23-1.82*t+.085*u*t
                    weight=(t**1.5)*u
                    index=len(vertices)+len(pts)
                    wind['PressLeft'][index]=Vector((.23,s*.135,.07))*weight
                    wind['PressRight'][index]=Vector((-.23,s*.135,.07))*weight
                    wind['Flap'][index]=Vector((side*.19,s*.36,.215))*weight
                    pts.append((px,py,pz))
                    if j*k:
                        i=j*5+k
                        face=(i-6,i-5,i,i-1)
                        quads.append(face if s*side<0 else face[::-1])
            solid(pts,quads,'canvas')

    stack(.99,1.23,1.42,2.42,.145)
    banks(1.83,2.19)
    # Compact iron stove, flue elbow, perforated draught grille.
    drum(.08,.71,.29,'rust',.25,1.32,-2.33,9)
    for h in (.18,.74):
        drum(h,.08,.31,'steel',None,1.32,-2.33,9)
    pipe((1.32,-2.51,.48),(1.32,-2.633,.48),.16,'iron',8)
    for j in range(3):
        box((1.32+(j-1)*.067,-2.642,.48),(.033,.024,.19),'fire')
    tube([(1.32,-2.33,.77),(1.32,-2.33,1.56),(.86,-2.33,1.56),(.86,-1.87,1.56)],.09)
    finish('Tent')
    obj=models[-1]
    obj.shape_key_add(name='Basis')
    # A gust presses the windward side inward and carries the far side with it.
    scene.frame_end=192
    for name,offsets in wind.items():
        key=obj.shape_key_add(name=name,from_mix=False)
        for index,offset in offsets.items():
            key.data[index].co+=offset
        key.value=0
        if name=='PressLeft':
            continue
        if name=='PressRight':
            beats=[(0,0),(9,1),(16,.95),(37,0)]
        elif name=='Flap':
            beats=[(0,0),(7,.28),(10,.86),(15,.18),(21,.75),(27,.14),(32,.38),(40,0)]
        else:
            key.slider_min=-1
            component=cos if name=='WaveCos' else sin
            beats=[(4+i*2,sin(pi*i/18)**2*component(-tau*i/18)) for i in range(19)]

        for start,strength in [(1,1),(102,.76)]:
            for frame,value in beats:
                key.value=value*strength
                key.keyframe_insert(data_path='value',frame=start+frame)
        key.value=0
        key.keyframe_insert(data_path='value',frame=193)
    scene.frame_set(1)


tent()


def greenhouse():
    drum(-.2,.7,3.42,'iron')
    drum(.47,1.05,3.17,'glass')
    drum(1.39,.25,3.4,'steel')
    drum(1.61,.1,3.39,'snow')

    def pt(i,a):
        t=i*pi/14
        return radial(a,3.11*cos(t),1.61+2.83*sin(t))

    for i in range(6):
        ring(pt(i,0)[2],pt(i,0)[0],.086,'snow' if i>3 else 'brass',n=24)

        for a in angles(24):
            pipe(pt(i,a),pt(i+1,a),.066,'steel',6)
            b=a+tau/24
            m='lamp' if rng.random()<.075 else 'ice' if i>=4 and rng.random()<.28 else 'glass'
            solid([pt(i,a),pt(i,b),pt(i+1,b),pt(i+1,a)],[(0,1,2,3)],m)

    for a in angles(24):
        pipe(radial(a,3.2,.42),radial(a,3.2,1.61),.108,'iron')

    drum(4.34,.42,.76,'iron')
    drum(4.75,.4,.94,'steel',.12)
    ring(3.91,1.94,.069,'ice',n=24)
    frost_ring(0,0,3.96,1.92,13)
    box((0,-3.12,1.12),(1.56,1.24,2.3),'wood')
    window_unit(0,-3.76,1.18,0,.84,1.54)
    box((0,-3.17,2.32),(1.83,1.47,.22),'snow')
    cap(0,0,4.96,.86,.86,.44)
    frost_ring(0,0,1.67,3.39,24)
    for a in angles(12):
        x,y,z=radial(a,3.24,.09)
        cap(x,y,z,.77,.83,.45,n=8)

    arch(0,-3.27,2.41,.91,.21,1.39)
    tube([(1,-2.96,.42),(1,-2.96,2.04),(1,-1.81,2.04)],.108,'patina')
    gauge(1,-3.11,1.41,.23)
    # A heating manifold climbs the glass dome between the meridians.
    for a in angles(6):
        a+=pi/24
        tube([radial(a,r,z) for r,z in [(3.39,.45),(3.39,1.86),(3.03,3.01),
                                        (2.03,4.1),(.69,4.61)]],.096,'copper')
    ring(4.61,.93,.141,'brass',n=16)
    for i in range(3):
        drum(4.92+i*.19,.104,.681,'patina',.523,n=12)
    relief(0,0,5.21,.768,.216)
    finish('Garden')


greenhouse()


def show_models():
    for area in window.screen.areas:
        if area.type != 'VIEW_3D':
            continue
        space = area.spaces.active
        space.overlay.show_overlays = False
        space.shading.type = 'SOLID'
        space.shading.color_type = 'MATERIAL'
        space.shading.show_cavity = True
        space.shading.cavity_type = 'BOTH'
        space.shading.show_shadows = True
        from mathutils import Euler
        space.region_3d.view_rotation = Euler((radians(52), 0, radians(12))).to_quaternion()
        space.region_3d.view_location = (0, 4 if len(models)<9 else 0, 4)
        space.region_3d.view_distance = 74
        space.region_3d.view_perspective = 'ORTHO'



def suspension():
    # Gas envelope with stitched vertical gores, wire netting and a steam winch.
    profile = [(6.1,.71),(6.71,1.16),(7.42,1.71),(8.35,2.24),(9.4,2.52),
               (10.36,2.51),(11.25,2.18),(12,1.52),(12.41,.81),(12.53,.12)]
    count = 24

    for i, ((z,r),(h,t)) in enumerate(zip(profile,profile[1:])):
        for j,a in enumerate(angles(count)):
            b=a+tau/count
            mat = 'rust' if j%6<2 or i in (0,7) else 'hemp' if j%2 else 'cloth'
            solid([radial(a,r,z),radial(b,r,z),radial(b,t,h),radial(a,t,h)],[(0,1,2,3)],mat)
            pipe(radial(a,r+.012,z),radial(a,t+.012,h),.027,'oak',5)

        if i in (0,2,4,5,7):
            ring(z,r+.03,.046,'iron',n=count)

    for a in angles(12):
        pipe(radial(a,1.77,7.42),radial(a,.64,4.58),.027,'iron',5)
        pipe(radial(a,2.56,9.4),radial(a+pi/6,2.55,10.36),.017,'oak',4)

    drum(12.49,.21,.35,'brass')
    drum(4.04,.95,.79,'wood',.91,n=12)
    drum(4.94,.14,.94,'brass',n=12)
    drum(5.19,.8,.34,'fire',.12)
    drum(-.12,.54,2.54,'iron',n=16)
    drum(.42,.095,2.52,'snow',n=16)

    for a in angles(4):
        pipe(radial(a,2.22,.5),radial(a,2.55,9.41),.036,'coal')
        pipe(radial(a,2.22,.47),radial(a,2.22,1.83),.139,'wood')
        pipe(radial(a,1.32,.47),radial(a,2.22,1.43),.097,'steel')
        pipe(radial(a,2.22,1.86),radial(a,2.22,2.19),.132,'lamp')

    pipe((0,0,1.23),(0,0,4.05),.055)
    pipe((0,-.7,1.18),(0,.7,1.18),.53,'copper',16)
    wheel(0,-.7,1.18,.8)
    cap(0,0,12.57,.79,.85,.22)
    frost_ring(0,0,.45,2.49,7)
    finish('Aerostat')


def water():
    for a in angles(8):
        pipe(radial(a,1.79,0),radial(a,1.35,4.59),.156,'wood')
        pipe(radial(a,1.79,.33),radial(a+pi/4,1.35,4.27),.083,'steel')
        pipe(radial(a,1.79,.33),radial(a-pi/4,1.35,4.27),.069,'iron')
        pipe(radial(a,1.91,7.41),radial(a,.24,8.23),.062,'iron')

    drum(.13,4.2,.49,'copper')
    drum(4.13,.28,2.37,'steel')
    drum(4.38,.11,2.39,'ice')
    rail(4.49,2.32)
    drum(4.49,2.92,1.67,'rust',n=24)
    for a in angles(48):
        pipe(radial(a,1.68,4.56),radial(a,1.68,7.32),.044,'iron',5)

    for z in (4.49,4.91,6.36,7.18):
        drum(z,.108,1.75,'steel')
        for a in angles(24):
            box(radial(a,1.76,z+.06),(.066,.064,.064),'rim',a)

    drum(7.39,.79,1.98,'steel',.22)
    stack(0,0,8,1.07,.16)
    for s in (-1,1):
        pipe((s*.32,-1.98,0),(s*.32,-1.98,7.5),.05,'steel')
    for i in range(23):
        pipe((-.32,-1.98,i*.33),(.32,-1.98,i*.33),.035,'steel')

    drum(7.91,.35,.89,'ice',.19,n=24)
    ring(7.46,1.84,.071,'ice')
    frost_ring(0,0,7.48,1.87)
    frost_ring(0,0,4.47,2.32)
    banks(1.36,1.27)
    pipe((-.94,-1.27,5.66),(-.94,-1.74,5.66),.285,'steel',12)
    gauge(-.94,-1.76,5.66,.38)
    tube([(1,0,.18),(1.96,0,.18),(1.96,0,6.26),(1.43,0,6.26)],.173,'patina')
    # Level sight, safety hoops round the ladder and a swan-neck outlet.
    for z in (4.69,7.08):
        pipe((1.23,-1.11,z),(1.47,-1.53,z),.14,'brass')
    for z,h,r,m in [(4.71,2.35,.122,'frostglass'),(4.83,1.07,.14,'patina')]:
        drum(z,h,r,m,None,1.47,-1.53,10)
    for i in range(7):
        drum(4.77+i*.37,.051,.174,'steel',None,1.47,-1.53,10)
        z=1.21+i*.89
        for j in range(5):
            pipe(radial(pi+j*pi/5,.47,z,0,-1.94),radial(pi+(j+1)*pi/5,.47,z,0,-1.94),.039,'copper',5)
    for s in (-1,1):
        pipe((s*.47,-1.94,1.21),(s*.47,-1.94,6.55),.037,'steel')
    tube([(-.23,0,2.74),(-1.95,0,2.74),(-1.95,0,6.36),(-1.29,0,6.36)],.184)
    tube([(0,0,8.69),(.98,0,8.69),(1.32,0,8.31),(1.32,0,7.55)],.139,'brass')
    wheel(-1.95,-.22,3.21,.417)
    finish('Cistern')


def crane():
    drum(0,.39,2.14,'iron',n=16)
    drum(.38,.16,2.07,'snow',n=16)
    drum(.51,.86,1.52,'rust',n=16)
    drum(1.35,.15,1.69,'brass',n=16)
    box((-.77,0,2.29),(1.59,2.2,1.57),'wood')
    box((-.77,0,3.1),(1.68,2.31,.19),'snow')
    window_unit(-.69,-1.12,2.48,0,1.14,.78)

    for s in (-1,1):
        y = .41*s
        pipe((-.9,y,1.4),(-.5,y,6.39),.118,'steel')
        pipe((.73,y,1.46),(-.5,y,6.39),.103,'iron')
        pipe((-.42,y,6.38),(4.4,y,5.32),.035,'coal')
        pipe((-.48,y,6.39),(-1.51,y,3.06),.051,'coal')
        for i in range(9):
            x,z = .28+i*.46,1.88+i*.38
            pipe((x,y,z),(x+.46,y,z+.38),.094,'steel',6)
            pipe((x,y,z+.65),(x+.46,y,z+1.03),.095,'iron',6)
            pipe((x,y,z),(x+.46,y,z+1.03),.057,'brass',6)
            pipe((x,y,z+.65),(x+.46,y,z+.38),.052,'steel',6)
            pipe((x,-.41,z+.65),(x,.41,z+.65),.056,'rim',6)

    wheel(-.5,-.46,6.39,.53)
    wheel(4.4,-.42,5.65,.43)
    wheel(.68,-.88,1.56,.74)
    pipe((4.4,0,5.66),(4.4,0,2.75),.039)
    for s in (-1,1):
        pipe((4.4,0,2.75),(4.4+s*.59,0,1.86),.045,'iron')
    crate(4.4,0,1.04,1.15)
    arch(-.77,0,3.17,.91,.27,2.21)
    gauge(-.25,-1.18,1.9,.19)
    cap(4.4,0,2.01,.68,.64,.21)
    finish('Derrick')


def crate(x,y,z,w):
    box((x,y,z+w*.4),(w,w,w*.8),'wood')
    for s in (-1,1):
        for t in (-1,1):
            box((x+s*w*.45,y+t*w*.45,z+w*.4),(.14,.14,w*.86),'steel')
            box((x,y+t*w*.5,z+w*(.4+s*.35)),(w,.1,.11),'pine')
            box((x+t*w*.5,y,z+w*(.4+s*.35)),(.1,w,.11),'pine')
        box((x,y+s*w*.51,z+w*.4),(w*1.05,.11,.098),'pine',0,.61*s)
    box((x,y,z+w*.82),(.93*w,.97*w,.09),'ice')


def props():
    for x,y,z,w in [(-.64,0,0,1.38),(.59,.16,0,1.09),(-.51,.05,1.14,1.02)]:
        crate(x,y,z,w)
    for x,y in ((1.13,-.86),(.3,-1.08),(-1.52,.64)):
        drum(0,1.07,.39,'rust',None,x,y,12)
        for z in (.09,.29,.86,1.01):
            drum(z,.061,.41,'steel',None,x,y,12)
        drum(1.07,.06,.37,'ice',None,x,y,12)
    cap(-.51,.05,2.01,.65,.68,.22)
    cap(.59,.16,.89,.68,.69,.17)
    cap(1.08,-.68,.13,1.16,.72,.43)
    finish('Freight')

    for z,h,r,m,t in [(0,.31,.39,'iron',.3),(.3,.93,.204,'steel',.15),(1.2,2.93,.11,'iron',.08),
                      (4.1,.49,.16,'brass',.019)]:
        drum(z,h,r,m,t,n=10)
    for s in (-1,1):
        pipe((0,0,3.29),(s*.69,0,4.06),.047,'copper')
        pipe((0,0,4.06),(s*.85,0,4.06),.058,'iron')
        drum(3.39,.43,.141,'lamp',.19,s*.77,0,6)
        drum(3.82,.27,.29,'iron',.044,s*.77,0,6)
        drum(3.92,.22,.254,'snow',.055,s*.77,0,8)
        drum(3.31,.09,.19,'brass',None,s*.77,0,6)
        for a in angles(4):
            pipe(radial(a,.15,3.37,s*.77),radial(a,.194,3.81,s*.77),.018,'coal',4)
    cap(0,0,.09,.58,.53,.29)
    finish('Lamp')

    for s in (-1,1):
        pipe((s*.42,0,.13),(s*.42,0,3.31),.12,'copper')
        for z in (.17,.82,1.41,2.88,3.25):
            drum(z,.096,.17,'brass',None,s*.42,0,12)
    drum(-.15,.46,1.02,'steel',n=12)
    drum(.3,2.31,.61,'iron',n=12)
    drum(1.38,.86,.632,'fire',n=12)
    for a in angles(12):
        pipe(radial(a,.64,1.32),radial(a,.64,2.31),.054,'iron')
    for z in (.32,1.2,1.34,1.68,1.96,2.23,2.53):
        drum(z,.081,.684,'steel',n=12)
    drum(2.6,.34,.71,'rust',.42,n=12)
    stack(0,0,2.89,1.12,.28)
    wheel(0,-.69,.88,.41)
    ring(2.63,.61,.105,'snow',n=12)
    frost_ring(0,0,2.67,.687,8)
    gauge(0,-.54,2.61,.207)
    cap(-.64,-.46,.22,.76,.51,.31)
    finish('Heater')


suspension()
water()
crane()
props()


def dead_tree(name,height,lean,limbs):
    # Successive forks taper towards broken twigs. A few upward faces retain rime.
    nodes=[Vector((0,0,-.39))]
    for i in range(1,9):
        t=i/8
        q=Vector((lean*t+rng.uniform(-.13,.13),rng.uniform(-.16,.16),height*t))
        pipe(nodes[-1],q,.188-.017*i,'oak',7,.172-.017*i)
        nodes.append(q)

    def branch(base,angle,length,width,level):
        u=Vector((cos(angle),sin(angle),rng.uniform(.18,.93)))
        tip=base+length*u
        pipe(base,tip,width,'wood' if level else 'oak',5,width*.53)
        if level==2:
            pipe(base+Vector((0,0,width)),tip+Vector((0,0,width*.56)),width*.26,'ice',4,.012)
        if level>0:
            for side in (-1,1):
                branch(tip,angle+side*rng.uniform(.28,1.17),length*rng.uniform(.44,.76),width*.55,level-1)

    for i in range(limbs):
        k=2+i%6
        branch(nodes[k],i*2.4,rng.uniform(.55,1.18)*(1.23-.062*k),.084-.004*k,2 if i%4 else 1)

    for i in range(5):
        pipe(nodes[0].lerp(nodes[1],.78),radial(i*tau/5,.55,.015),.082,'oak',5,.023)
    finish(name)


dead_tree('Deadwood',5.64,.69,10)
dead_tree('Windthrow',3.18,2.68,7)
dead_tree('Snag',4.45,-.51,5)


def walker():
    # Each part has its origin at its joint. Repeated parts share their mesh.
    root_obj = bpy.data.objects.new('Walker', None)
    scene.collection.objects.link(root_obj)
    root_obj.location = (18,-19.5,0)
    parts = {}

    def part(key):
        finish(key)
        obj = models.pop()
        obj.parent = root_obj
        obj.location = (0,0,0)
        parts[key] = obj.data
        bpy.data.objects.remove(obj,do_unlink=True)

    def mount(key, name, p, q=None):
        obj = bpy.data.objects.new(name, parts[key])
        scene.collection.objects.link(obj)
        obj.parent = root_obj
        obj.location = p
        if q is not None:
            delta = Vector(q)-Vector(p)
            obj.rotation_mode = 'QUATERNION'
            obj.rotation_quaternion = delta.to_track_quat('Z','Y')
            obj.scale.z = delta.length

    # A riveted pressure hull with a frontal bullseye lens and a hot exhaust grille.
    for z,h,r,m,t in [
        (-.81,.31,.49,'iron',.96),(-.52,.16,.97,'brass',1.02),
        (-.36,.49,.97,'heat',1.04),(.12,.14,1.09,'iron',1.09),
        (.25,.58,1.04,'rust',.84),(.82,.13,.87,'patina',.85),
        (.93,.3,.84,'iron',.57),(1.23,.16,.65,'snow',.28)
    ]:
        drum(z,h,r,m,t,n=20)

    for a in angles(20):
        pipe(radial(a,1,-.41),radial(a,1.07,.14),.064,'steel',6)
        pipe(radial(a,1.04,.21),radial(a,.87,.83),.046,'copper',6)
        pipe(radial(a,1.02,.2),radial(a,1.127,.2),.051,'brass',6)

    for s in (-1,1):
        stack(.49*s,.48,.83,1.08 if s>0 else .84,.19)
        drum(-.48,1.18,.21,'patina',None,1.05*s,.17,10)
        for z in (-.45,.03,.59):
            drum(z,.078,.244,'brass',None,1.05*s,.17,10)
        pipe((s*1.05,.17,.68),(s*.52,.17,1.02),.12,'copper')
        pipe((s*.69,-.72,.48),(s*.81,-1.03,.48),.19,'steel',12)
        pipe((s*.81,-1.03,.48),(s*.84,-1.08,.48),.123,'lamp',12)

    for y,r,m in [(-.91,.5,'iron'),(-1.06,.43,'brass'),(-1.19,.34,'coal'),(-1.26,.29,'fire'),(-1.32,.18,'lamp')]:
        pipe((0,y+.16,.31),(0,y,.31),r,m,16)
    part('Hull')
    mount('Hull','Hull',(0,0,2.37))

    for name,r in [('Femur',.174),('Shin',.132),('Tendril',.104)]:
        drum(0,1,r,'steel',r*.64,n=8)
        drum(0,.34,r*1.34,'copper',r*1.19,n=10)
        for z in (.03,.33,.83):
            drum(z,.078,r*1.43,'brass' if z<.8 else 'patina',n=10)
        if name!='Tendril':
            for s in (-1,1):
                pipe((r*s,0,.19),(r*s,0,.91),r*.34,'rim',6)
            drum(-.055,.14,r*1.65,'iron',n=12)
            drum(-.044,.038,r*1.71,'brass',n=12)

        part(name)

    drum(0,.16,.29,'iron',.23,n=8)
    drum(.16,.17,.21,'copper',.13,n=8)
    for a in angles(3):
        pipe(radial(a,.14,.15),radial(a,.42,.045),.083,'steel',6,.027)
    part('Foot')

    for i in range(6):
        s = -1 if i<3 else 1
        f = i%3-1
        hip = (s*.8,f*.51,2.12)
        knee = (s*(2.03-.38*abs(f)),f*1.57,2.97)
        toe = (s*(2.74-.63*abs(f)),f*2.08,.02)
        mount('Femur',f'Femur{i}',hip,knee)
        mount('Shin',f'Shin{i}',knee,toe)
        mount('Foot',f'Foot{i}',toe)

    drum(0,.35,.12,'iron',.15,n=10)
    drum(.35,.13,.14,'lamp',.094,n=10)
    for a in angles(3):
        pipe(radial(a,.08,.17),radial(a,.22,.63),.061,'copper',6)
        pipe(radial(a,.22,.63),radial(a,.12,1),.052,'steel',6,.014)
    part('Claw')

    for i in range(4):
        s = -1 if i<2 else 1
        outer = i%2
        prev = (.55*s,-.71,2.13)
        for j in range(12):
            t = (j+1)/12
            q = (s*(.55+t*(.34+outer*.87)+.41*sin(t*tau)), -.71-2.63*t,
                 2.13-1.44*sin(t*2.14)+outer*.83*sin(t*pi))
            mount('Claw' if j==11 else 'Tendril', f'Arm{i}_{j}',prev,q)
            prev = q

    models.append(root_obj)


walker()

def canteen():
    # Octagonal refectory with a central stove, ventilated lantern and two soup kettles.
    drum(-.15,.55,3.44,'steel',n=12)
    drum(.39,2.48,3.16,'brick',n=12)
    for z in (.43,1.11,2.55,2.8):
        drum(z,.11,3.24,'iron',n=12)
    for a in angles(12):
        x,y,_=radial(a,3.17,.4)
        drum(.38,2.66,.104,'steel',None,x,y,8)
        mid=a+pi/12
        x,y,z=radial(mid,3.08,1.88)
        if abs(mid-1.5*pi)>.4:
            window_unit(x,y,z,mid+pi/2,1.47,1.12)
        else:
            box((x,y,1.38),(1.48,.12,2.12),'wood',mid+pi/2)
            window_unit(x,y-.13,1.85,mid+pi/2,1.07,.61)

        pipe(radial(a,3.59,2.98),radial(a,1.09,4.25),.069,'rim',6)
        cap(*radial(a,3.19,.11),.52,.55,.51,n=7)

    drum(2.84,.16,3.61,'copper',n=12)
    drum(2.99,1.26,3.58,'iron',1.06,n=12)
    drum(4.07,.21,1.46,'ice',1.09,n=12)
    drum(4.22,.59,1.08,'lamp',n=12)
    for a in angles(12):
        pipe(radial(a,1.09,4.21),radial(a,1.09,4.85),.09,'steel')
    drum(4.81,.54,1.33,'patina',.48,n=12)
    stack(0,0,5.21,1.48,.39)
    frost_ring(0,0,2.99,3.51)

    for s in (-1,1):
        x=s*1.99
        drum(.2,.33,.5,'iron',.66,x,-2.97,12)
        drum(.53,.73,.68,'copper',.74,x,-2.97,12)
        drum(1.26,.13,.77,'brass',None,x,-2.97,12)
        drum(1.39,.32,.73,'iron',.21,x,-2.97,12)
        tube([(x,-2.97,1.69),(x,-2.97,2.44),(x,-1.18,2.44)],.115)
        gauge(x,-3.71,.92,.21)
        box((s*1.14,-3.52,1.34),(.16,.16,2.69),'wood')
        box((s*1.12,-3.67,2.09),(.17,.12,.36),'lamp')

    arch(0,-3.36,2.54,1.41,.43,1.55)
    for i in range(3):
        box((0,-3.36-i*.36,.36-i*.122),(2.46,.49,.16),'wood')

    # Brass bowl and three rising lines of steam above the doorway.
    pipe((0,-4.15,2.9),(0,-4.27,2.9),.52,'coal',16)
    drum(2.58,.26,.15,'brass',.38,0,-4.32,10)
    for x in (-.15,0,.15):
        pipe((x,-4.33,2.93),(x-.04,-4.33,3.18),.031,'brass',5)
    # Jacketed steam lines connect the outdoor soup kettles to a roof condenser.
    for s in (-1,1):
        x=s*1.99
        tube([(x,-2.94,2.26),(x,-2.94,3.42),(x,-1.5,4.08),
              (s*.84,-.54,4.38)],.155,'copper')
        tube([(s*2.42,-2.91,1.33),(s*2.42,-2.91,3.21),(s*2.42,-.71,3.87),
              (s*1.04,-.19,4.33)],.092,'patina')
        for j in range(4):
            drum(1.82+j*.284,.088,.207,'brass',None,x,-2.94,8)
        for a in angles(10):
            pipe(radial(a,.663,.55,x,-2.97),radial(a,.741,1.25,x,-2.97),.033,'steel',5)
        wheel(s*2.42,-3.22,2.04,.306)
        pipe((s*2.42,-2.94,2.04),(s*2.42,-3.23,2.04),.086,'brass')
    for i in range(3):
        ring(5.35+i*.22,.72-i*.092,.085,'copper',n=16)
    for a in angles(6):
        pipe(radial(a,1.21,4.88),radial(a,.49,5.88),.044,'brass')
    # Louvered smoke hoods sit on opposite sides of the lantern.
    for s in (-1,1):
        drum(3.04,.81,.53,'copper',.428,s*2.38,0,12)
        for i in range(3):
            drum(3.85+i*.118,.082,.518,'patina',.413,s*2.38,0,12)
        drum(4.18,.18,.554,'steel',.17,s*2.38,0,12)
        for a in angles(8):
            pipe(radial(a,.442,3.8,s*2.38,0),radial(a,.442,4.19,s*2.38,0),.029,'brass',5)
    ring(3.25,3.13,.084,'patina',n=12)
    ring(4.15,1.41,.066,'brass',n=12)
    finish('Canteen')


def glasshouse():
    # Two banks of glazed hotbeds and a narrow clerestory.
    box((0,0,.32),(5.8,7.35,.88),'brick')
    for z in (.25,.76,2.66):
        box((0,0,z),(5.95,7.44,.119),'iron')

    for s in (-1,1):
        for i in range(8):
            y=i-3.5
            pipe((s*2.85,y,.68),(s*2.85,y,2.75),.082,'iron')
            pipe((s*2.9,y,2.74),(s*.45,y,4.21),.087,'patina')
            pipe((s*.45,y,4.21),(s*.45,y,4.65),.058,'steel')
            if i==7:
                continue
            for j in range(3):
                m=rng.choice(['glass','glaze','glaze','frostglass','glass','lamp'])
                box((s*2.84,y+.5,1.08+j*.63),(.069,.946,.59),m)
                m=rng.choice(['glaze','frostglass','glaze','glass','ice'])
                box((s*(2.45-j*.8),y+.5,2.98+j*.48),(.89,.952,.064),m,0,s*.54)
            box((s*.45,y+.5,4.42),(.07,.94,.38),'lamp' if i%3==0 else 'glass')

        for j in range(4):
            pipe((s*(2.87-j*.8),-3.63,2.74+j*.48),(s*(2.87-j*.8),3.63,2.74+j*.48),.051,'steel')
        for z in (1.39,2.03):
            pipe((s*2.89,-3.6,z),(s*2.89,3.6,z),.05,'steel')

        tube([(s*2.31,-3.8,.25),(s*2.31,-3.8,1.04),(s*3.04,-3.8,1.04),(s*3.04,3.54,1.04)],.139)
        for i in range(6):
            x=(i-2.5)*.92
            box((x,3.52*s,1.71),(.87,.083,1.89),'glaze')
        solid([(-2.86,s*3.54,2.69),(2.86,s*3.54,2.69),(0,s*3.54,4.47)],
              [(0,1,2) if s<0 else (2,1,0)],'steel')
        porthole(0,s*3.54,3.31,.425,s)

    box((0,0,4.69),(1.14,7.36,.14),'patina')
    box((0,-3.76,1.35),(1.65,.6,2.62),'wood')
    window_unit(0,-4.1,1.68,0,1.16,.83)
    wheel(1.45,-4.01,1.16,.41)
    banks(2.86,3.5)
    # Pump valves, pressure line and the front glazing bars.
    for s in (-1,1):
        for i in range(3):
            box((s*.92*(i+1),-3.59,1.72),(.075,.104,1.88),'steel')
        tube([(s*2.71,-3.49,2.66),(s*2.71,-3.84,2.66),
              (s*.96,-3.84,2.66),(s*.96,-3.84,.69)],.081,'patina')
        pipe((s*.97,-3.84,1.16),(s*1.46,-3.84,1.16),.113,'brass')
    gauge(-1.45,-3.87,1.16,.33)
    # The two roof fans share a steam supply.
    for s in (-1,1):
        y=s*1.68
        drum(3.86,.77,1.16,'steel',1.07,0,y,20)
        fan_housing(0,y,4.93,1)
        for t in (-1,1):
            pipe((t*1.23,y+.72,3.76),(t*.79,y+.53,4.93),.104,'brass')
        tube([(s*2.94,2.91,1.05),(s*2.94,2.91,2.97),
              (s*1.24,2.91,4.11),(s*1.24,-2.96,4.11),(s*1.24,-2.96,3.43)],.103,'copper')
    finish('GlassFrame')
    fan(1)
    finish('Intake')
    fan(1)
    finish('Outlet')
    mechanism('Hothouse',[('GlassFrame',(0,0,0)),('Intake',(0,-1.68,4.93)),('Outlet',(0,1.68,4.93))])


def coal_heap(x,y,z,r,count):
    for _ in range(count):
        a=rng.random()*tau
        d=r*rng.random()**.54
        p=radial(a,d,z+(r-d)*.49,x,y)
        width=r*rng.uniform(.19,.36)
        box(p,(width,width*.89,width*1.19),rng.choice(['coal','coal','iron']),a,rng.random())


def extractor():
    # A guided vertical ram with a separate rotating crank wheel.
    box((0,0,.19),(5.63,4.34,.55),'steel')
    for s in (-1,1):
        box((0,s*1.94,.56),(5.84,.22,.35),'oak')
        for y in (-1.39,1.39):
            pipe((s*1.66,y,.48),(s*.8,y*.49,6.68),.17,'iron')
            for j in range(3):
                za=.76+j*1.86
                xa=1.65-j*.251
                pipe((s*xa,y*(1-.15*j),za),(-s*(xa-.28),y*(.85-.15*j),za+1.83),.073,'rust')
        pipe((s*.69,0,.38),(s*.69,0,6.69),.105,'rim')
        drum(.49,2.92,.62,'rust',None,s*2.04,.04,12)
        drum(3.39,.49,.64,'copper',.32,s*2.04,.04,12)
        for h in (.57,1.37,3.24):
            drum(h,.12,.68,'iron',None,s*2.04,.04,12)
        stack(s*2.04,.04,3.81,1.47,.19)
        tube([(s*2.03,.22,2.67),(s*2.03,1.52,2.67),(s*.61,1.52,2.67)],.147)
        gauge(s*2.04,-.67,2.37,.291)
        wheel(s*2.04,-.71,1.51,.34)
        coal_heap(s*2.18,-1.61,.69,.91,21)

    for z in (4.46,6.62):
        box((0,0,z),(2.34,2.04,.26),'steel')
        box((0,0,z+.16),(2.29,2.01,.077),'ice')
    drum(4.63,1.85,.56,'copper',n=12)
    for h in (4.69,5.41,6.25):
        drum(h,.14,.63,'brass',n=12)
    drum(6.75,.27,.56,'iron',.23,n=12)
    pipe((0,-1.61,4.47),(0,1.19,4.47),.17,'steel')
    # Steam chest and twin relief whistles on the ram head.
    for s in (-1,1):
        tube([(s*.51,0,5.63),(s*1.08,0,5.63),(s*1.08,0,3.12),(s*1.83,0,3.12)],.14,'copper')
        relief(s*.77,.29,6.75,1.26+s*.27,.211)
        pipe((s*.97,-1.02,6.63),(s*.97,-1.02,7.09),.052,'steel')
        pipe((s*.97,-1.02,7.09),(s*.97,.94,7.09),.048,'brass')
        pipe((s*.97,.94,6.63),(s*.97,.94,7.09),.052,'steel')
    finish('PumpHouse')

    wheel(0,0,0,1.19)
    pipe((.84,-.23,0),(.84,.25,0),.163,'copper')
    finish('Flywheel')

    drum(0,4.66,.236,'rim',n=12)
    drum(0,1.17,.51,'iron',.41,n=12)
    for h in (.12,.84,1.15):
        drum(h,.11,.55,'brass' if h>.8 else 'rust',n=12)
    finish('Ram')

    mechanism('Extractor',[('PumpHouse',(0,0,0)),('Flywheel',(0,-1.58,4.47)),('Ram',(0,0,.54))])


def mine():
    # Fan-shaped wedges of fractured rock around a recessed gallery.
    for i in range(16):
        a=i*pi/16
        b=(i+1)*pi/16
        def edge(t,dist,y):
            return (dist*cos(t),y,2.51+dist*sin(t))
        radius=rng.uniform(4.22,5.28)
        solid([edge(t,r,v) for v in (-.52-rng.random()*.63,3.18) for t,r in
               ((a,2.09),(a,radius),(b,radius),(b,2.09))],
              [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],
              rng.choice(['shale','shale','soot','ash']))
        pipe(edge(a,2.27,-1.49),edge(b,2.27,-1.49),.22,'iron')
        pipe(edge(a,2.34,-1.53),edge(b,2.34,-1.53),.085,'brass')

    box((0,3.09,2.24),(5.36,.31,4.91),'void')
    box((0,.62,.012),(4.66,5.11,.12),'coal')
    box((0,.69,4.34),(4.9,4.84,.4),'coal')
    drum(3.32,.37,.185,'lamp',None,0,.41,8)
    drum(3.68,.21,.33,'iron',.14,0,.41,8)
    for s in (-1,1):
        box((s*3.51,.98,1.23),(2.91,4.33,2.74),'shale')
        for j in range(5):
            box((s*3.69,-1.19,.31+j*.51),(2.61,.14,.44),'steel' if j==0 else 'oak')
        pipe((s*4.64,-1.41,.08),(s*3.12,-1.41,2.76),.151,'iron',6)
        for j in range(5):
            y=-1.47+j*.99
            box((s*2.11,y,1.42),(.43,.48,3.03),'oak')
            pipe((s*2.09,y,2.17),(s*1.07,y,3.93),.16,'wood')
            box((0,y,3.92),(4.38,.33,.32),'wood')
            box((s*2.09,y-.26,1.27),(.5,.13,.36),'steel')
        for z in (.6,1.39,2.99):
            box((s*2.38,-1.7,z),(.83,.56,.29),'iron')
        tube([(s*2.81,-1.58,.22),(s*2.81,-1.58,3.93),(s*1.42,-1.58,5.02)],.151)
        drum(2.43,.71,.205,'lamp',None,s*2.52,-1.98,8)
        drum(3.14,.24,.37,'iron',.077,s*2.52,-1.98,8)
        coal_heap(s*3.28,-1.98,.13,1.43,44)
        for i in range(4):
            cap(s*(2.8+i*.51),-1.08,2.5,.63,.54,.45,n=7)

    box((0,-1.56,4.65),(5.57,.54,.41),'wood')
    wheel(0,-1.93,5.15,.77)
    for j in range(9):
        x=rng.uniform(-2.72,2.72)
        pipe((x,-1.78,4.57),(x,-1.78,4.57-rng.uniform(.2,.73)),.071,'ice',5,.004)
    for j in range(16):
        box((0,2.68-j*.46,.104),(2.33,.24,.15),'oak')
    for s in (-1,1):
        box((s*.66,-.82,.213),(.104,7.69,.136),'rim')
    # A forced-draught fan is bolted to the rock beside the pithead.
    pipe((3.64,.25,3.65),(3.64,-1.57,3.65),1.19,'iron',20)
    fan_housing(3.64,-1.85,3.65,1.02,True)
    tube([(3.81,-1.51,2.39),(3.81,-1.51,1.24),(2.82,-1.51,1.24)],.163,'patina')
    for s in (-1,1):
        pipe((3.64+s*.8,-1.58,2.31),(3.64+s*.8,-1.76,3.45),.099,'steel')
        x=-3.72+s*.431
        receiver(x,-1.53,2.59,.348,1.39,'rust')
        tube([(x,-1.53,4.24),(x,-1.53,4.77),(x,-.56,4.77)],.094)
    finish('Gallery')
    fan(1.02,True)
    finish('DraftFan')

    box((0,0,.55),(1.43,1.94,.21),'iron')
    for s in (-1,1):
        box((s*.77,0,.97),(.126,2.06,.83),'rust',0,s*.14)
        box((0,s*.95,.97),(1.49,.12,.83),'wood')
        for t in (-1,1):
            pipe((s*.54,t*.62,.287),(s*.79,t*.62,.287),.287,'steel',10)
            box((s*.78,t*.64,.97),(.16,.14,.87),'brass',0,s*.14)
        box((s*.86,0,1.42),(.16,2.1,.13),'iron')
        coal_heap(0,s*.38,1.35,.62,23)
    finish('CoalCart')

    mechanism('Mine',[('Gallery',(0,0,0)),('DraftFan',(3.64,-1.85,3.65)),('CoalCart',(0,-2.73,.28))])


canteen()
glasshouse()
extractor()
mine()

for i,obj in enumerate(models):
    obj.location=((i%5-2)*12,(1.5-i//5)*14,0)

show_models()

if bpy.app.background:
    bpy.data.scenes.remove(bpy.data.scenes['Scene'])
    # Keep the library framed on first open, even with the default Blender layout.
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                area.spaces.active.shading.light = 'STUDIO'

    bpy.ops.wm.save_as_mainfile(filepath=str(root/'blender'/'NorthReach.blend'), compress=True)

    bpy.ops.export_scene.gltf(filepath=str(root/'public'/'district.glb'), use_active_scene=True,
                              export_format='GLB', export_yup=True, export_morph_normal=False,
                              export_animations=False)
