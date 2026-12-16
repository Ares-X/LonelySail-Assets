import bpy, sys
from mathutils import Vector
W=sys.argv[sys.argv.index('--')+1]; tag=sys.argv[sys.argv.index('--')+2]
S=bpy.context.scene
try: S.render.engine='BLENDER_EEVEE_NEXT'
except TypeError: S.render.engine='BLENDER_EEVEE'
S.render.resolution_x=1280; S.render.resolution_y=760
w=S.world or bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True
bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND'); bg.inputs[0].default_value=(.35,.4,.48,1); bg.inputs[1].default_value=.35; S.view_settings.exposure=-1.2
cam=S.camera
def shot(name,loc,aim,lens=35):
    cam.location=Vector(loc); cam.rotation_euler=(Vector(aim)-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type='PERSP'; cam.data.lens=lens
    S.render.filepath=f'{W}/{tag}-{name}.png'; bpy.ops.render.render(write_still=True)
shot('three-quarter',(-6.5,5.5,4.5),(0,0,1.6))
shot('stern-close',(-2.2,4.9,2.0),(0,2.4,0.8))
shot('bow-quarter',(4.5,-6.0,2.2),(0,-.5,1.0))
shot('deck-top',(0.01,0.3,9.5),(0,0.3,0),30)
shot('inside-rib',(0.15,0.45,1.05),(-0.98,0.87,0.64),40)
