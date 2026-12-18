"""Blender 4.x. Run via blender -b --factory-startup --python-exit-code 1 -P phone.py -- ..."""
import bpy as b, sys, argparse, math
from mathutils import Vector
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('screen',type=Path);p.add_argument('out',type=Path)
p.add_argument('--hdri',type=Path);p.add_argument('--width',type=int,default=1080)
p.add_argument('--frames',type=int,default=120);p.add_argument('--fps',type=int,default=60)
p.add_argument('--samples',type=int,default=48);p.add_argument('--preview',action='store_true')
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
a.out=a.out.resolve()
a.out.mkdir(parents=True,exist_ok=False)
b.ops.wm.read_factory_settings(use_empty=True)
sc=b.context.scene; sc.render.engine='CYCLES';sc.cycles.samples=a.samples
sc.cycles.use_denoising=False
sc.render.resolution_x=a.width;sc.render.resolution_y=round(a.width*16/9);sc.render.resolution_percentage=100
sc.frame_start=1;sc.frame_end=a.frames;sc.render.fps=a.fps;sc.render.fps_base=1
sc.render.film_transparent=True;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA'
sc.view_settings.view_transform='AgX'; sc.render.use_motion_blur=True;sc.render.motion_blur_shutter=.38
world=b.data.worlds.new("Studio");sc.world=world;world.use_nodes=True
bg=world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.24,.26,.31,1);bg.inputs[1].default_value=.32
if a.hdri:
    tex=world.node_tree.nodes.new('ShaderNodeTexEnvironment')
    tex.image=b.data.images.load(str(a.hdri.resolve()))
    world.node_tree.links.new(tex.outputs[0],bg.inputs[0])
def mat(name,c,metal,rough):
    m=b.data.materials.new(name);m.use_nodes=True
    node=m.node_tree.nodes.get('Principled BSDF')
    node.inputs['Base Color'].default_value=(*c,1)
    node.inputs['Metallic'].default_value=metal;node.inputs['Roughness'].default_value=rough
    return m,node

titanium,_=mat('Brushed alloy',(.28,.29,.34),.95,.22)
edge,_=mat('Gloss black',(.004,.006,.008),.25,.12)
glass,n=mat('Display glass',(.01,.01,.01),0,.16)
n.inputs['Coat Weight'].default_value=.32
n.inputs['Emission Strength'].default_value=1.5
tex=glass.node_tree.nodes.new('ShaderNodeTexImage')
tex.image=b.data.images.load(str(a.screen.resolve()))
glass.node_tree.links.new(tex.outputs['Color'],n.inputs['Emission Color'])
lens,_=mat('Sapphire',(.012,.035,.075),.62,.08)
b.ops.object.empty_add(type='PLAIN_AXES');rig=b.context.object;rig.name='Phone'
def roundbox(label,w,h,r,z,depth,material,x=0,y=0):
    pts=[]
    for j,(sx,sy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
        for k in range(13):
            t=(j+k/12)*math.pi/2
            pts.append(((w/2-r)*sx+r*math.cos(t),(h/2-r)*sy+r*math.sin(t)))
    count=len(pts)
    coords=[(u,v,d) for d in (-depth/2,depth/2) for u,v in pts]
    faces=[tuple(reversed(range(count))),tuple(range(count,2*count))]
    for i in range(count):
        j=(i+1)%count;faces.append((i,j,count+j,count+i))
    mesh=b.data.meshes.new(label);mesh.from_pydata(coords,[],faces);mesh.update()
    uv=mesh.uv_layers.new()
    for loop in mesh.loops:
        u,v,_=coords[loop.vertex_index]
        uv.data[loop.index].uv=(u/w+.5,v/h+.5)
    obj=b.data.objects.new(label,mesh);sc.collection.objects.link(obj)
    obj.parent=rig;obj.location=(x,y,z);obj.data.materials.append(material)
    bevel=obj.modifiers.new('Rim','BEVEL');bevel.width=min(.032,depth*.29);bevel.segments=5
    obj.modifiers.new('Normals','WEIGHTED_NORMAL')

roundbox('Chassis',3.24,6.78,.51,0,.37,titanium)
roundbox('Bezel',3.18,6.72,.49,.18,.086,edge)
roundbox('Screen',3.01,6.55,.427,.228,.022,glass)
roundbox('Camera',.79,.205,.10,.245,.01,edge,0,3.008)
roundbox('Lens',.11,.11,.053,.252,.007,lens,.27,3.008)
for y in [1.32,.56]:roundbox('Volume',.094,.57,.046,.01,.17,titanium,-1.62,y)
roundbox('Power',.096,.85,.046,0,.16,titanium,1.62,.53)
def aim(obj,target=(0,0,0)):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
for pos,energy,color,width,height in [((-6,3,5),700,(.9,.95,1),3,9),((5,-1,2),250,(1,.86,.72),1.3,7),((0,5,-3),950,(.72,.83,1),6,2)]:
    b.ops.object.light_add(type='AREA',location=pos)
    lamp=b.context.object;lamp.data.energy=energy;lamp.data.color=color
    lamp.data.shape='RECTANGLE';lamp.data.size=width;lamp.data.size_y=height;aim(lamp)
b.ops.object.camera_add(location=(0,0,15));cam=b.context.object;sc.camera=cam
cam.data.lens=56;cam.data.dof.use_dof=True;cam.data.dof.focus_object=rig;cam.data.dof.aperture_fstop=8
for k,angles,pos in [(1,(13,-58,11),(-.8,.4,16)),(max(2,round(a.frames*.62)),(-6,13,-6),(.55,-.25,15.2)),(a.frames,(0,0,0),(0,0,14))]:
    rig.rotation_euler=tuple(map(math.radians,angles));rig.keyframe_insert('rotation_euler',frame=k)
    cam.location=pos;cam.rotation_euler=(-math.atan2(pos[1],pos[2]),math.atan2(pos[0],pos[2]),0);cam.keyframe_insert('location',frame=k);cam.keyframe_insert('rotation_euler',frame=k)
sc.render.filepath=str(a.out/'phone-');sc.frame_set(1)
b.ops.file.pack_all()
b.ops.wm.save_as_mainfile(filepath=str(a.out/'phone.blend'))
if a.preview:
    sc.frame_set(max(2,round(a.frames*.62)));sc.render.filepath=str(a.out/'preview.png')
    b.ops.render.render(write_still=True)
