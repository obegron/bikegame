"""Run with Blender MCP (exec this file) or blender --background --python this file.
Original toy-box street-life kit; dimensions below use Godot's Y-up, -Z-forward.
Writes one vertex-colored mesh/material per GLB and a reviewable source .blend.
"""
import bpy
import math
import json
import sys
from pathlib import Path
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[1] if '__file__' in globals() else Path('/home/egron/source/bikegame')
OUT = ROOT / 'game/assets/models/street_life'
OUT.mkdir(parents=True, exist_ok=True)
# A separate scene preserves any open user scene.
scene = bpy.data.scenes.new('Street Life Kit')
bpy.context.window.scene = scene
mat = bpy.data.materials.new('StreetLife_SatinVertexColor')
mat.use_nodes = True
bsdf = mat.node_tree.nodes.get('Principled BSDF')
bsdf.inputs['Roughness'].default_value = .72
color_node = mat.node_tree.nodes.new('ShaderNodeVertexColor')
color_node.layer_name = 'Color'
mat.node_tree.links.new(color_node.outputs['Color'], bsdf.inputs['Base Color'])
parts = []
assets = []
stats = {}
building_animals = False
DARK = '293c48'
CREAM = 'fff0d1'
GLASS = '365c70'

def rgba(h):
    rgb = [int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(v/12.92 if v < .04045 else ((v+.055)/1.055)**2.4 for v in rgb)+(1,)

def finish_part(o, name, at, size, color, rotation=0):
    o.name = name
    o.location = at
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if rotation:
        o.rotation_euler.z = math.radians(rotation)
    col = o.data.color_attributes.new(name='Color', type='FLOAT_COLOR', domain='CORNER')
    for c in col.data:
        c.color = rgba(color)
    # UV.x stores a rigid part index for the Godot motion shader.
    group={'Wheel':1,'Spoke':1,'Glazing':2,'Lamp':3,'Rear lamp':4,
           'Thigh':5,'Shin':6,'Sneaker':7,'Sole':7,'Sleeve':8,'Hand':8}.get(name,0)
    if building_animals:
        if name in ('Leg','Hoof','Paw','Webbed foot','Haunch'):
            group=1 if at[2] <= 0 else 2
        elif name.startswith('Tail'):
            group=4
        elif name=='Wing':
            group=5
        elif name not in ('Body','Patch','Chest','Collar','Tag','Saddle'):
            group=3
    uv=o.data.uv_layers.active or o.data.uv_layers.new()
    uv.name='Motion'
    for loop in uv.data:
        loop.uv=(group/16,0)
    o.data.materials.clear()
    o.data.materials.append(mat)
    parts.append(o)
    return o

def box(name, at, size, color, rotation=0, bevel=.10):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    mod = o.modifiers.new('Molded edge', 'BEVEL')
    mod.width = min(min(size)*.22, bevel)
    mod.segments = 2
    bpy.ops.object.modifier_apply(modifier=mod.name)
    # Flat main faces and softly shaded bevels.
    for p in o.data.polygons:
        p.use_smooth = p.area < max(size)*min(size)*.15
    return finish_part(o,name,at,(1,1,1),color,rotation)

def oval(name, at, size, color, rotation=0):
    fine = name not in ('Glint','Haunch','Tail curl','Nostril','Tag')
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12 if fine else 8, ring_count=8 if fine else 5, radius=1)
    o = bpy.context.object
    for p in o.data.polygons:
        p.use_smooth = True
    return finish_part(o,name,at,tuple(v*.5 for v in size),color,rotation)

def wheel(at, radius=.34):
    for depth,r,c in [(.24,radius,'162331'),(.255,radius*.55,CREAM),(.27,radius*.22,'71969e')]:
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r, depth=depth)
        o=bpy.context.object
        o.rotation_euler.y=math.pi/2
        bpy.ops.object.transform_apply(location=False,rotation=True,scale=False)
        finish_part(o,'Wheel',at,(1,1,1),c)

def eyes(y,z,x=.13, scale=1):
    for side in [-1,1]:
        oval('Eye white',(side*x,y,z),(.13*scale,.17*scale,.065*scale),CREAM)
        oval('Pupil',(side*x,y,z-.032*scale),(.064*scale,.10*scale,.038*scale),DARK)

def export(name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active=parts[0]
    bpy.ops.object.join()
    obj=bpy.context.object
    # Bake origin at the agent's ground plane, then convert to Blender Z-up.
    bpy.context.scene.cursor.location=(0,0,0)
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    obj.data.transform(Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1))))
    obj.name=name
    # Joining identical material slots can otherwise create multiple draw surfaces.
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    for p in obj.data.polygons: p.material_index=0
    obj.data.calc_loop_triangles()
    stats[name]={'triangles':len(obj.data.loop_triangles),'materials':1}
    traffic = name.startswith('person_') or name in ('car','taxi','pickup','truck','bus','formula')
    if ('--animals-only' not in sys.argv or not traffic) and ('--traffic-only' not in sys.argv or traffic) and ('--formula-only' not in sys.argv or name == 'formula'):
        bpy.ops.export_scene.gltf(filepath=str(OUT/(name+'.glb')),export_format='GLB',use_selection=True,use_active_scene=True,export_cameras=False,export_lights=False)
    assets.append(obj)
    parts.clear()

def shell(name, levels, color):
    # Horizontal rounded rectangles lofted through the beltline and roof.
    verts, faces = [], []
    for height, width, front, rear, radius in levels:
        for x,z,a in [(width-radius,rear-radius,0),(-width+radius,rear-radius,90),
                      (-width+radius,front+radius,180),(width-radius,front+radius,270)]:
            for step in range(4):
                t=math.radians(a+30*step)
                verts.append((x+radius*math.cos(t),height,z+radius*math.sin(t)))
    faces.append(tuple(range(16)))
    for base in range(0,len(verts)-16,16):
        for i in range(16):
            j=(i+1)%16
            faces.append((base+i,base+i+16,base+j+16,base+j))
    faces.append(tuple(reversed(range(len(verts)-16,len(verts)))))
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    return finish_part(obj,name,(0,0,0),(1,1,1),color)

def trim(name, at, size, color, angle=0):
    bpy.ops.mesh.primitive_cube_add(size=1)
    return finish_part(bpy.context.object,name,at,size,color,angle)

def vehicle(kind, paint):
    half={'bus':2.175,'truck':1.875,'pickup':1.8}.get(kind,1.6)
    work=kind in ('pickup','truck')
    bus=kind=='bus'
    glass='224358'
    rubber='182633'
    shell('Sill',[(.23,.73,-half+.06,half-.06,.24),(.36,.84,-half,half,.27),
                  (.45,.85,-half,half,.26)],rubber)
    shell('Coachwork',[(.36,.81,-half,half,.24),(.49,.87,-half-.02,half+.02,.25),
                       (.78,.86,-half,half,.24),(.88,.81,-half+.07,half-.07,.24),
                       (.93,.75,-half+.24,half-.16,.19)],paint)
    front=-half+.06 if bus else (-1.30 if work else -1.02)
    rear=half-.06 if bus else (.05 if work else (1.0 if kind=='taxi' else 1.33))
    top=1.94 if bus else (1.58 if work else 1.48)
    rake=.09 if bus else (.32 if work else .53)
    back=.05 if bus or work else (.38 if kind=='taxi' else .23)
    w=.77 if bus else .65
    shell('Glazing',[(.90,.77,front,rear,.16),(top-.08,w,front+rake,rear-back,.15)],glass)
    shell('Roof',[(top-.09,w+.025,front+rake-.035,rear-back+.035,.17),
                  (top-.02,w,front+rake,rear-back,.17),
                  (top+.035,w-.11,front+rake+.11,rear-back-.11,.14)],CREAM if kind in ('car','bus') else paint)
    for s in (-1,1):
        for i in range(4 if bus else 1):
            z=-1.24+i*.85 if bus else rear-(.28 if work else .68)
            pillar=trim('Pillar',(s*(.78+w)*.5,(top+.81)*.5,z),(.042,top-.94,.09),paint)
            pillar.rotation_euler.z=s*math.atan2(.77-w,top-.98)
        box('Mirror',(s*.866,1.01,front+.18),(.23,.135,.18),paint)
        trim('Mirror lens',(s*.87,1.02,front+.271),(.16,.085,.014),glass)
        trim('Belt',(s*.867,.72,0),(.016,.047,half*2-.55),CREAM)
        if not bus:
            trim('Handle',(s*.859,.793,rear-.44),(.033,.045,.18),rubber)
        if kind=='taxi':
            for i in range(9):
                trim('Check',(s*.87,.68,-.64+.16*i),(.015,.14,.16),rubber if i%2 else CREAM)
        if kind=='pickup':
            box('Rail',(s*.74,1.01,.92),(.17,.31,1.53),paint)
    if kind=='pickup':
        box('Bed',(0,.937,.92),(1.38,.05,1.52),rubber)
        box('Tailgate',(0,1.02,half-.11),(1.52,.30,.15),paint)
    if kind=='truck':
        box('Cargo',(0,1.46,.92),(1.69,1.24,1.69),CREAM)
        for s in (-1,1):
            trim('Stripe',(s*.85,1.28,.92),(.021,.18,1.46),paint)
            trim('Parcel',(s*.86,1.49,.92),(.025,.55,.57),paint)
            trim('Ribbon',(s*.88,1.49,.92),(.02,.55,.09),CREAM)
        trim('Doors',(0,1.47,1.77),(.03,1.03,.02),DARK)
    if bus or kind=='taxi':
        y,z=(1.68,front+.02) if bus else (1.6,.12)
        box('Sign',(0,y,z),(.79,.19,.24),rubber)
        for x in [-.22,-.11,0,.11,.22]:
            trim('Route',(x,y,z-.124),(.069,.10,.018),'ffca41')
    box('Grille',(0,.53,-half-.02),(.88,.22,.059),rubber)
    for y in [.49,.56]:
        trim('Chrome',(0,y,-half-.055),(.72,.023,.014),'829ca5')
    for s in [-1,1]:
        box('Bumper',(0,.39,s*(half+.014)),(1.37,.084,.085),'c5d5cf')
        box('Plate',(0,.53 if s>0 else .704,s*(half+.042)),(.38,.115,.033),CREAM)
        trim('Plate lettering',(0,.53 if s>0 else .704,s*(half+.061)),(.25,.035,.01),DARK)
        box('Lamp bezel',(s*.582,.684,-half+.018),(.38,.218,.14),rubber)
        box('Lamp',(s*.582,.697,-half-.044),(.29,.133,.05),'fff4c2')
        box('Rear lamp',(s*.572,.687,half-.004),(.38,.175,.102),'bd2338')
        trim('Reflector',(s*.562,.70,half+.052),(.245,.039,.018),'ff8264')
        for z in [-half+.62,half-.62]:
            wheel((s*.82,.34,z))
            for i in range(3):
                spoke=trim('Spoke',(s*.957,.34,z),(.016,.304,.043),'50616c')
                spoke.rotation_euler.x=math.pi*i/3
    export(kind)

for kind,paint in [('car','dc7062'),('taxi','f0bf51'),('bus','63a9a1'),('pickup','6e9ab9'),('truck','9a81b7')]:
    vehicle(kind,paint)

def formula():
    """Compact single seater. The red panels carry the per-car paint."""
    carbon, white, red = '18222f', 'fff3d4', 'ed3749'
    def fairing(sections, color):
        # Elliptical sections along the length of the car.
        verts, faces = [], []
        for z, y, w, h in sections:
            for i in range(12):
                a = math.tau*i/12
                verts.append((w*math.cos(a), y+h*math.sin(a), z))
        faces.append(tuple(reversed(range(12))))
        for base in range(0,len(verts)-12,12):
            for i in range(12):
                j=(i+1)%12
                faces.append((base+i,base+j,base+j+12,base+i+12))
        faces.append(tuple(range(len(verts)-12,len(verts))))
        mesh=bpy.data.meshes.new('Fairing')
        mesh.from_pydata(verts,[],faces)
        mesh.update()
        for poly in mesh.polygons:
            poly.use_smooth=True
        obj=bpy.data.objects.new('Fairing',mesh)
        scene.collection.objects.link(obj)
        bpy.context.view_layer.objects.active=obj
        obj.select_set(True)
        finish_part(obj,'Fairing',(0,0,0),(1,1,1),color)

    def rod(a,b,r,color):
        from mathutils import Vector
        delta=Vector(b)-Vector(a)
        bpy.ops.mesh.primitive_cylinder_add(vertices=8,radius=r,depth=delta.length)
        obj=bpy.context.object
        obj.rotation_euler=delta.to_track_quat('Z','Y').to_euler()
        finish_part(obj,'Brace',(Vector(a)+Vector(b))*.5,(1,1,1),color)

    box('Floor',(0,.127,.29),(1.54,.085,2.38),carbon)
    fairing([(-2.28,.25,.088,.07),(-2.08,.293,.123,.11),
             (-1.24,.434,.19,.162),(-.62,.47,.29,.238),
             (-.24,.457,.367,.262),(.75,.424,.36,.25),
             (1.84,.319,.19,.155)],red)
    fairing([(.35,.565,.24,.18),(.61,.695,.26,.374),
             (.85,.65,.25,.342),(1.84,.455,.12,.12)],red)
    oval('Intake',(0,.931,.531),(.31,.185,.16),carbon)
    box('Cockpit',(0,.68,.052),(.49,.125,.64),carbon)
    oval('Helmet',(0,.784,.087),(.414,.45,.426),'ffce39')
    oval('Glazing',(0,.814,-.029),(.428,.166,.291),'173556')
    rod((0,.706,-.391),(0,.893,-.304),.023,carbon)
    # Front wing, rear wing, diffuser and central rain light.
    box('Front plane',(0,.138,-2.14),(1.91,.083,.4),carbon)
    trim('Wing stripe',(0,.195,-2.078),(1.80,.049,.153),white)
    trim('Front flap',(0,.236,-1.993),(1.79,.055,.086),red)
    box('Diffuser',(0,.194,1.916),(1.33,.149,.41),carbon)
    trim('Rear lamp',(0,.368,2.061),(.135,.157,.068),'ee2949')
    box('Main plane',(0,.862,2.083),(1.37,.132,.408),carbon)
    box('Rear flap',(0,.976,2.214),(1.38,.107,.223),red)
    trim('Pinstripe',(0,.917,2.295),(1.32,.031,.023),white)
    for s in (-1,1):
        box('Endplate',(s*.921,.226,-2.136),(.064,.269,.382),red)
        trim('Rear endplate',(s*.69,.849,2.094),(.057,.398,.479),red)
        rod((s*.092,.327,1.83),(s*.092,.82,2.069),.038,carbon)
        box('Pod',(s*.471,.399,.326),(.511,.414,1.444),red)
        box('Radiator',(s*.48,.426,-.397),(.363,.239,.05),carbon)
        trim('Flash',(s*.73,.421,.329),(.014,.064,1.204),white)
        box('Mirror',(s*.445,.713,-.278),(.171,.086,.102),white)
        rod((s*.225,.618,-.291),(s*.445,.692,-.28),.018,carbon)
        rod((0,.893,-.304),(s*.246,.891,-.169),.025,carbon)
        rod((s*.246,.891,-.169),(s*.265,.854,.294),.025,carbon)
        rod((s*.265,.854,.294),(s*.255,.64,.376),.027,carbon)
        for z in (-1.55,1.55):
            for dy in (-.086,.086):
                rod((s*.143,.354+dy,z-.275),(s*.77,.34,z),.026,carbon)
                rod((s*.143,.354+dy,z+.275),(s*.77,.34,z),.026,carbon)
            for depth,r,c in [(.366,.34,'161c26'),(.375,.286,'ffca40'),
                              (.384,.266,'202c37'),(.393,.162,'53606b')]:
                bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=r,depth=depth)
                obj=bpy.context.object
                obj.rotation_euler.y=math.pi/2
                bpy.ops.object.transform_apply(location=False,rotation=True,scale=False)
                for poly in obj.data.polygons:
                    poly.use_smooth=len(poly.vertices)==4
                finish_part(obj,'Wheel',(s*.78,.34,z),(1,1,1),c)
            for i in range(3):
                spoke=trim('Spoke',(s*.981,.34,z),(.016,.318,.037),carbon)
                spoke.rotation_euler.x=math.pi*i/3
    export('formula')

formula()

for index in range(4):
    skin=['dca477','915f45','efc39c','bd805c'][index]
    coat=['628cae','d97865','73a589','b585b4'][index]
    hair=['513b31','302d32','815334','60443a'][index]
    oval('Jacket',(0,.97,0),(.57,.70,.40),coat)
    box('Hem',(0,.69,0),(.47,.14,.34),coat)
    box('Zip',(0,.98,-.202),(.026,.39,.022),CREAM)
    oval('Head',(0,1.57,-.015),(.58,.62,.53),skin)
    oval('Hair cap',(0,1.79,.035),(.59,.26,.51),hair)
    oval('Fringe',(-.14,1.72,-.19),(.27,.17,.17),hair,-20)
    oval('Nose',(0,1.55,-.28),(.14,.14,.12),skin)
    eyes(1.63,-.26,.125,.72)
    box('Smile',(0,1.43,-.262),(.11,.024,.025),'9a554a')
    for s in [-1,1]:
        oval('Ear',(s*.286,1.58,0),(.12,.18,.13),skin)
        box('Thigh',(s*.145,.57,0),(.22,.37,.25),DARK)
        box('Shin',(s*.145,.285,0),(.212,.33,.239),DARK)
        box('Sneaker',(s*.145,.13,-.07),(.25,.20,.40),CREAM)
        box('Sole',(s*.145,.048,-.075),(.26,.065,.41),coat)
        oval('Sleeve',(s*.35,1.0,0),(.23,.52,.27),coat,s*12)
        oval('Hand',(s*.40,.72,-.015),(.18,.22,.19),skin)
    if index==0:
        box('Cap brim',(0,1.82,-.23),(.63,.07,.38),coat)
        oval('Cap',(0,1.87,.01),(.61,.22,.54),coat)
    elif index==1:
        oval('Hair bun',(0,1.88,.14),(.34,.32,.32),hair)
        box('Scarf',(0,1.30,-.03),(.44,.13,.39),'eabd59')
        box('Scarf end',(.13,1.17,-.23),(.15,.28,.07),'eabd59',-12)
    elif index==2:
        box('Backpack',(0,1.0,.25),(.44,.49,.23),'deaf64')
        for s in [-1,1]: box('Strap',(s*.19,1.03,-.18),(.07,.46,.065),'deaf64')
    else:
        for s in [-1,1]: box('Glasses',(s*.13,1.63,-.296),(.21,.17,.04),DARK)
        box('Glasses bridge',(0,1.64,-.31),(.10,.03,.025),DARK)
    export('person_'+str(index))

building_animals = True
for kind in ['dog','fox','horse','cow','pig','goose']:
    if kind=='goose':
        oval('Body',(0,.46,.07),(.48,.49,.76),CREAM)
        oval('Neck',(0,.83,-.20),(.19,.78,.22),CREAM)
        oval('Head',(0,1.18,-.27),(.31,.31,.35),CREAM)
        box('Bill',(0,1.13,-.48),(.20,.11,.28),'e9a14b')
        for s in [-1,1]:
            box('Leg',(s*.12,.225,-.04),(.073,.35,.08),'e58839')
            oval('Wing',(s*.23,.50,.13),(.145,.34,.56),'d8dccc')
            box('Webbed foot',(s*.12,.06,-.04),(.16,.10,.29),'e9a14b')
            oval('Wing',(s*.245,.455,.29),(.112,.18,.44),'b5c7c4')
        oval('Tail',(0,.52,.42),(.32,.23,.38),CREAM)
        eyes(1.22,-.409,.09,.42)
    else:
        big=kind in ['horse','cow']
        pig=kind=='pig'
        y=1.12 if big else .48
        width=1.0 if big else .55
        length=1.95 if big else (1.12 if pig else .92)
        coat={'dog':'b88758','fox':'d9814c','horse':'a26c4b','cow':'f0e6ce','pig':'e5a0a1'}[kind]
        oval('Body',(0,y,0),(width,.91 if big else .53,length),coat)
        hy=1.96 if kind=='horse' else (1.47 if big else .72)
        hz=-1.04 if big else -.53
        if kind=='horse': oval('Neck',(0,1.58,-.72),(.51,1.17,.57),coat,-8)
        if kind=='cow':
            oval('Neck',(0,1.31,-.76),(.61,.67,.67),coat)
        oval('Head',(0,hy,hz),(.65 if big else .48,.70 if big else .49,.67 if big else .48),coat)
        muzzle='cb9790' if kind in ['cow','pig'] else CREAM
        if kind=='horse':
            bridge=oval('Bridge',(0,hy-.08,hz-.244),(.396,.56,.45),coat)
            bridge.rotation_euler.x=math.radians(33)
            oval('Muzzle',(0,hy-.244,hz-.426),(.47,.33,.41),'e9be8c')
        else:
            oval('Muzzle',(0,hy-.12,hz-.31),(.56 if big else .36,.31 if big else .25,.42 if big else .30),muzzle)
        eye_z=hz-(.28 if big else .205)
        eyes(hy+.055,eye_z,.163 if big else .111,1 if big else .77)
        for s in [-1,1]:
            oval('Glint',(s*(.163 if big else .111)-.009,hy+.072,eye_z-(.05 if big else .038)),(.021,.025,.014),'ffffff')
            if kind=='horse':
                oval('Nostril',(s*.119,hy-.233,hz-.60),(.083,.066,.044),DARK)
            elif pig or big:
                oval('Nostril',(s*(.13 if big else .08),hy-.13,hz-.493 if big else hz-.44),(.075,.05,.027),DARK)
            for z in [-length*.32,length*.32]:
                leg_height=y-.04
                box('Leg',(s*width*.29,leg_height*.5,z),(.20 if big else .15,leg_height,.20 if big else .16),coat)
                oval('Haunch',(s*width*.29,leg_height*.84,z),(.31 if big else .185,.56 if big else .24,.39 if big else .20),coat)
                box('Hoof' if big or pig else 'Paw',(s*width*.29,.09,z-.025),(.24 if big else .18,.17,.28 if big else .22),DARK if big or pig else CREAM)
            ear_size=(.23,.38,.17) if kind in ['fox','horse'] else (.30,.18,.21)
            if kind=='dog': ear_size=(.18,.46,.24)
            ey=hy+.30 if kind!='dog' else hy+.03
            ear_color={'dog':'79513e','cow':DARK}.get(kind,coat)
            oval('Ear',(s*(.29 if big else .23),ey,hz+.035),ear_size,ear_color,s*-22)
            if kind in ['fox','pig']:
                oval('Inner ear',(s*.23,ey+.02,hz-.04),(.105,.18,.065),'efbbab',s*-22)
        if kind in ['dog','fox']:
            oval('Nose',(0,hy-.07,hz-.46),(.14,.11,.10),DARK)
            oval('Chest',(0,.56,-.32),(.38,.42,.27),CREAM)
            oval('Tail',(0,.63,.63),(.30,.32,.72) if kind=='fox' else (.185,.195,.64),coat)
            oval('Tail tip',(0,.69,.91),(.235,.245,.31),CREAM if kind=='fox' else '79513e')
            if kind=='dog':
                oval('Collar',(0,.62,-.365),(.55,.142,.40),'16877f')
                oval('Tag',(0,.518,-.49),(.112,.13,.057),'ffbd36')
            else:
                for s in [-1,1]:
                    oval('Cheek',(s*.174,.652,-.62),(.238,.172,.24),CREAM,s*20)
        elif kind=='horse':
            for i in range(4): oval('Mane',(0,1.38+i*.19,-.51-i*.08),(.17,.30,.34),DARK)
            oval('Tail',(0,.95,.94),(.23,.95,.35),DARK)
            oval('Blaze',(0,2.045,-1.37),(.136,.31,.123),CREAM)
            oval('Forelock',(.046,2.22,-1.238),(.305,.17,.285),DARK,25)
        elif kind=='cow':
            for s in [-1,1]:
                oval('Patch',(s*.467,1.19,.25*s),(.10,.53,.67),DARK,s*16)
                oval('Horn',(s*.24,1.91,hz+.03),(.13,.36,.14),'dfbc7c',s*-20)
            oval('Face patch',(-.195,hy+.092,hz-.169),(.286,.381,.224),DARK,18)
            oval('Patch',(0,1.482,.24),(.77,.207,.78),DARK)
            oval('Tail',(0,.89,.965),(.10,.76,.17),coat)
            oval('Tail tuft',(0,.56,.99),(.17,.23,.17),DARK)
        else:
            # A chunky curled tail remains legible without a thin curve mesh.
            for i in range(5):
                a=i*math.pi/4
                oval('Tail curl',(.09*math.sin(a),.57+.09*math.cos(a),.544),(.08,.08,.09),'c97f86')
    export(kind)

# Arrange the source scene as an asset shelf, after exporting local transforms.
for i,obj in enumerate(assets): obj.location=((i%5)*4.5,(i//5)*4.8,0)
(OUT/'mesh_budget.json').write_text(json.dumps(stats,indent=2)+'\n')
source_dir = ROOT / 'art/street_life'
source_dir.mkdir(parents=True, exist_ok=True)
bpy.data.libraries.write(str(source_dir/'street_life.blend'), {scene}, fake_user=True, compress=True)
result={'output':str(OUT),'assets':stats}
