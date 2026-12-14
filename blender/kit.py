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
    "needles":"172e32", "spruce":"293f42", "patina":"386663", "brick":"672b22",
    "coal": "12141a", "iron": "27292b", "steel": "494a49", "rim": "777975",
    "brass": "a97c49", "copper": "81482b", "rust": "50332a", "oxblood": "782d21",
    "wood": "49382d", "pine": "795d44", "oak": "302724", "cloth": "938372",
    "hemp": "856547", "ice": "a3bfd1", "snow": "bcced9", "white": "bab6a5",
    "glass": "324040", "fire": "ff5809", "lamp": "ff922a", "heat": "f4390e",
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

    if key in ('lamp', 'fire', 'heat'):
        node.inputs['Emission Color'].default_value = rgb
        node.inputs['Emission Strength'].default_value = 1.9

    materials[key] = mat

vertices, faces, slots = [], [], []
models = []


def solid(points, polygons, mat):
    start = len(vertices)
    vertices.extend(points)

    for face in polygons:
        faces.append(tuple(start + i for i in face))
        slots.append(mat)


def finish(name):
    mesh = bpy.data.meshes.new(name)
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
    p, q = Vector(start), Vector(end)
    axis = (q-p).normalized()
    up = Vector((0,0,1) if abs(axis.z) < .98 else (0,1,0))
    u = up.cross(axis).normalized()
    v = axis.cross(u)

    solid([center + (u*cos(a) + v*sin(a))*r
           for center, r in ((p, radius), (q, radius if top is None else top)) for a in angles(n)],
          [tuple(reversed(range(n))), tuple(range(n, 2*n))] +
          [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)], mat)


def drum(z, h, r, m, top=None, x=0, y=0, n=32):
    pipe((x,y,z), (x,y,z+h), r, m, n, top)


def ring(z, r, size, m, x=0, y=0, n=32):
    for a in angles(n):
        pipe(radial(a,r,z,x,y), radial(a+tau/n,r,z,x,y), size, m, 6)


def rail(z, r, x=0, y=0, n=24):
    for a in angles(n):
        pipe(radial(a,r,z,x,y), radial(a,r,z+.62,x,y), .038, 'iron', 5)

    for level in (.3, .62):
        ring(z+level,r,.035,'brass' if level > .5 else 'steel',x,y,n)


def stack(x, y, z, height, r):
    drum(z,height,r,'iron',r*.8,x,y,12)

    for t in (.18, .58, .85, .97):
        drum(z+height*t,.1,r*(1.13-.22*t),'copper',None,x,y,12)

    drum(z+height,.025,r*.73,'coal',None,x,y,12)


def furnace():
    # Foundation, firebox, pressure vessel and chimney throat.
    for row in [
        (-.2,.5,3.75,'steel',3.6), (.3,.15,3.63,'snow'), (.44,.4,3.4,'iron',3.1),
        (.8,1.8,2.7,'rust',2.4), (.94,1.17,2.73,'fire',2.53), (2.07,.45,2.58,'iron'),
        (2.42,.18,2.83,'brass'), (2.6,.3,2.85,'steel',2.14), (2.9,1.35,2.1,'iron',1.63),
        (4.24,.2,2.02,'brass'), (4.42,3.42,1.59,'heat'), (4.62,2.97,1.61,'fire'),
        (7.68,.35,1.78,'brass',2.1), (8,.37,2.15,'iron'), (8.36,.1,2.13,'ice'),
        (8.42,.9,1.68,'rust',1.12), (9.31,2.56,1.1,'iron',.94),
        (11.82,.68,1,'copper',1.33), (12.48,.25,1.37,'iron'), (12.72,.09,1.34,'brass'),
        (12.81,.018,1.14,'coal'), (12.83,.025,.94,'heat')
    ]:
        drum(*row)

    for a in angles(24):
        box(radial(a,1.62,6.09),(.19,.13,3.39),'iron',a)
        pipe(radial(a,2.17,2.84),radial(a,1.72,4.28),.09,'steel')
        pipe(radial(a,2.79,.81),radial(a,2.56,2.3),.105,'coal')
        pipe(radial(a,1.1,9.35),radial(a,.99,11.86),.055,'steel',6)
        box(radial(a,2.64,2.27),(.13,.14,.14),'brass',a)

    for z in (1.21,1.48,1.75,4.68,5.9,6.18,7.42,9.42,10.92,11.68):
        r = 2.89-z*.165 if z<2 else 1.73 if z<8 else 1.15-(z-9)*.06
        drum(z,.1,r,'iron' if z<8 else 'brass')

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
    finish('Furnace')



def window_unit(x, y, z, a, width=.85, height=.87):
    def piece(d, w, h, m, offset=0):
        box((x+d*sin(a),y-d*cos(a),z+offset),(w,.065,h),m,a)

    width *= .76
    height *= .81
    piece(.035,width+.16,height+.13,'oak')
    piece(.079,width,height,'glass' if rng.random()<.33 else 'lamp')
    for i in range(-1,2):
        box((x+.12*sin(a)+width*i*.25*cos(a),y-.12*cos(a)+width*i*.25*sin(a),z),(.036,.07,height),'iron',a)

    for t in (-.16,.16):
        piece(.118,width,.04,'iron',t*height)
    piece(.14,width+.23,.095,'ice',-height/2-.035)


def gable(x, w, d, z, rise, mat):
    solid([(x+u,v,h) for v in (-d/2,d/2)
           for u,h in ((-w/2,z),(w/2,z),(0,z+rise))],
          [(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)],mat)
    a = atan2(rise,w/2)
    length = hypot(w/2,rise)+.39

    for s in (-1,1):
        def slab(y, shift, h, size, m):
            box((x+s*(w/4+shift*cos(a)),y,z+rise/2-shift*sin(a)+h),size,m,0,s*a)

        slab(0,0,.03,(length,d+.55,.15),'iron')
        slab(0,0,.12,(length-.13,d+.44,.08),'steel')
        rows = int(d/.16)

        for i in range(rows):
            y = (d+.42)*(i/rows-.5)
            slab(y,0,.171,(length-.05,.038,.041),'iron')

        # Windblown drifts thinning out along the seam and eaves.
        verts, polys = [], []
        for i in range(57):
            v = (d+.44)*(i/56-.5)
            drift = (.71 if s<0 else .52) + .12*sin(v*4) + .09*cos(9*v) + rng.uniform(-.075,.075)

            for j in range(11):
                t = j/10
                shift = length*(t*drift-.5)
                depth = .16 + (.131+rng.uniform(-.026,.026)) * sin(t*pi)**.44
                verts.append((x+s*(w/4+shift*cos(a)),v,z+rise/2-shift*sin(a)+depth))
                if i*j:
                    k = i*11+j
                    face = (k-12,k-11,k,k-1)
                    polys.append(face if s>0 else face[::-1])

        solid(verts,polys,'snow')
        for i in range(33):
            slab((d+.44)*(i/33-.5),length*.46,.171,(rng.uniform(.04,.32),d/32,.062),'ice')

        for i in range(5):
            y = (d+.45)*(i/4-.5)
            slab(y,0,.24,(length,.075,.055),'steel')

        for i in range(21):
            y = rng.uniform(-d/2,d/2)
            pipe((x+s*(w/2+.14),y,z),(x+s*(w/2+.14),y,z-rng.uniform(.16,.51)),.029,'ice',5,.008)

    box((x,0,z+rise+.24),(.18,d+.6,.18),'steel')


def wheel(x,y,z,r):
    def point(a, radius):
        return (x+radius*cos(a),y,z+radius*sin(a))

    for a in angles(32):
        pipe(point(a,r),point(a+tau/32,r),.068*r,'rust',6)
        box(point(a,r*1.06),(.14*r,.18*r,.132*r),'steel',0,-a)

    for a in angles(8):
        pipe((x,y,z),point(a,r),.052*r,'brass',6)

    pipe((x,y-.19,z),(x,y+.24,z),.18*r,'iron',12)
    pipe((x,y-.23,z),(x,y-.18,z),.114*r,'brass',12)


def service_wall(w,d,h,works):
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
        pipe(p,q,.083,'copper')
        pipe(q,(w*.24,y,q[2]),.083,'copper')

    wheel(x,y-.52,1.31,.31)
    if works:
        wheel(-w*.28,-d/2-.34,2.97,1.19)
        wheel(-w*.42,-d/2-.34,1.36,.56)

    for s in (-1,1):
        for i in range(2):
            x = s*(w*.5-.14-i*.23)
            pipe((x,-d/2-.27,.24),(x,-d/2-.27,h+.23+i*.42),.08,'copper')
            pipe((x,-d/2-.27,h+.23+i*.42),(x,.5,h+.23+i*.42),.08,'copper')


def building(name, w, d, h, roof):
    clinic = name=='Hospital'
    works = name=='Foundry'
    box((0,0,.18),(w+.45,d+.46,.56),'steel')
    box((0,0,h/2),(w,d,h),'rust' if works else 'wood')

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
            stack(s*1.23,d*.32,h+roof-.48,5.92 if s>0 else 4.18,.43)
            pipe((s*w*.56,-2,.22),(s*w*.56,-2,h+.41),.16,'copper')
            pipe((s*w*.56,-2,h+.41),(s*w*.38,-2,h+.41),.16,'copper')
            box((s*w/4,-d/2-.06,h+.31),(1.51,.1,.43),'fire')

    else:
        gable(0,w,d,h,roof,'oak')
        stack(w*.25,d*.21,h+roof*.44,1.81,.22)
        window_unit(0,d/2,h+.41,pi,.64,.54)

    y = -d/2
    box((0,y-.09,1.2),(1.42,.16,2.31),'oak')
    box((0,y-.2,1.22),(1.14,.09,2.08),'pine')
    window_unit(0,y-.24,1.63,0,.75,.48)

    for s in (-1,1):
        box((s*.88,y-.85,1.23),(.13,.14,2.49),'iron')
        box((s*.71,y-.17,2.03),(.14,.22,.31),'lamp')

    for i in range(3):
        box((0,y-.6-i*.31,.37-i*.14),(2.14,.72,.17),'pine' if i<2 else 'ice')

    box((0,y-.5,2.46),(2.23,1.32,.18),'iron')
    box((0,y-.5,2.6),(2.16,1.3,.14),'snow')

    if clinic:
        for s in (-1,1):
            box((0,s*(d/2+.14),4.38),(1.56,.21,1.54),'white')
            box((0,s*(d/2+.26),4.38),(.37,.05,1.18),'oxblood')
            box((0,s*(d/2+.26),4.38),(1.18,.05,.37),'oxblood')

        box((0,0,h+roof+.44),(.16,1.54,.83),'white')
        box((0,0,h+roof+.9),(.16,.39,2.01),'oxblood')
        box((0,0,h+roof+.9),(.17,1.36,.4),'oxblood')

    elif not works:
        window_unit(0,y,h+.44,0,.86,.59)

    service_wall(w,d,h,works)
    finish(name)


furnace()
building('Lodge',4.8,6.5,2.84,1.53)
building('Hospital',5.55,6.21,4.42,1.68)
building('Foundry',6.56,6.86,3.8,1.42)


def tent():
    box((0,0,.15),(3.91,4.66,.45),'oak')
    gable(0,3.62,4.3,.37,2.87,'cloth')

    for s in (-1,1):
        for y in (-2.43,-1.3,0,1.3,2.43):
            pipe((s*2.08,y,.12),(0,y,3.65),.036,'hemp')
            pipe((s*2.18,y,0),(s*2.03,y,.66),.074,'pine')

        box((0,s*2.19,1.28),(1.34,.09,1.84),'hemp')
        box((0,s*2.24,1.18),(.82,.05,1.62),'fire')
        box((0,s*2.29,1.18),(.07,.05,1.62),'oak')
        box((0,s*2.26,2.32),(1.66,.19,.15),'wood')

    stack(.99,1.23,1.42,2.42,.145)
    finish('Tent')


tent()


def greenhouse():
    drum(-.2,.7,3.42,'iron')
    drum(.47,1.05,3.17,'fire')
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
            m='lamp' if rng.random()<.21 else 'ice' if i>=4 and rng.random()<.55 else 'glass'
            solid([pt(i,a),pt(i,b),pt(i+1,b),pt(i+1,a)],[(0,1,2,3)],m)

    for a in angles(24):
        pipe(radial(a,3.2,.42),radial(a,3.2,1.61),.108,'iron')

    drum(4.34,.42,.76,'iron')
    drum(4.75,.4,.94,'snow',.12)
    box((0,-3.12,1.12),(1.56,1.24,2.3),'wood')
    window_unit(0,-3.76,1.18,0,.84,1.54)
    box((0,-3.17,2.32),(1.83,1.47,.22),'snow')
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
        space.region_3d.view_distance = 66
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

    drum(7.39,.79,1.98,'snow',.22)
    stack(0,0,8,1.07,.16)
    for s in (-1,1):
        pipe((s*.32,-1.98,0),(s*.32,-1.98,7.5),.05,'steel')
    for i in range(23):
        pipe((-.32,-1.98,i*.33),(.32,-1.98,i*.33),.035,'steel')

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
    finish('Freight')

    for z,h,r,m,t in [(0,.31,.39,'iron',.3),(.3,.93,.204,'steel',.15),(1.2,2.93,.11,'iron',.08),
                      (4.1,.49,.16,'brass',.019)]:
        drum(z,h,r,m,t,n=10)
    for s in (-1,1):
        pipe((0,0,3.29),(s*.69,0,4.06),.047,'copper')
        pipe((0,0,4.06),(s*.85,0,4.06),.058,'iron')
        drum(3.39,.43,.141,'lamp',.19,s*.77,0,6)
        drum(3.82,.27,.29,'iron',.044,s*.77,0,6)
        drum(3.31,.09,.19,'brass',None,s*.77,0,6)
        for a in angles(4):
            pipe(radial(a,.15,3.37,s*.77),radial(a,.194,3.81,s*.77),.018,'coal',4)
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
    finish('Heater')


suspension()
water()
crane()
props()


def winter_tree(name, height, floors, radius):
    # Split tiers into drooping, irregular whorls with snow on the top planes.
    drum(-.44,height+.44,.185,'oak',.034,n=7)
    for i in range(17):
        a = i*2.4
        z = .7+i*height*.05
        length = (1-i*.028)*rng.uniform(.74,1.42)
        tip = radial(a,length,z+length*.25)
        elbow = radial(a,length*.67,z-.11)
        pipe((0,0,z),elbow,.065,'wood',5,.042)
        pipe(elbow,tip,.042,'wood',5,.009)
        pipe(elbow,radial(a+.32,length*.9,z+.35),.034,'oak',5,.008)
        if i%3!=0:
            pipe((0,0,z+.052),radial(a,length*.67,z-.074),.044,'ice',4,.023)

    for i in range(floors):
        t = i/floors
        z = height*(1-(1-t)*(.83 if name=='Spruce' else .59))
        width = radius*(1-t*.73)*rng.uniform(.86,1.06)
        sides = 16 if i<floors-2 else 12
        offset = rng.random()*tau
        lower, upper = [], []
        top = min(height+.27,z+height*(.29 if name=='Spruce' else .25))
        for j,a in enumerate(angles(sides)):
            reach = width*rng.uniform(.83,1.14)*(.65 if j%2 else 1)
            tip = z+(.13 if j%2 else -.18)+rng.uniform(-.15,.14)
            lower.append(radial(a+offset,reach,tip))
            upper.append(radial(a+offset,reach*rng.uniform(.82,.98),tip+.16+.19*rng.random()))

        for j in range(sides):
            k=(j+1)%sides
            solid([lower[j],lower[k],upper[k],upper[j],(0,0,z+.05)],
                  [(0,1,2,3),(0,4,1)],'needles' if j%3 else 'spruce')
            solid([upper[j],upper[k],(.04,0,top)],[(0,1,2)],
                  'snow' if rng.random()<.79 else 'ice')

    finish(name)


winter_tree('Spruce',6.6,8,1.54)
winter_tree('Pine',7.5,5,1.86)
winter_tree('Snag',4.8,0,0)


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
                              export_format='GLB', export_yup=True)
