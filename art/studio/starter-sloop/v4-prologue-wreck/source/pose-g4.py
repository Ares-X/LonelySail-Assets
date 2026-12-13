import bpy, sys, math
from mathutils import Vector
W=sys.argv[sys.argv.index('--')+1]
O=bpy.data.objects
O['hatch.companion.slide'].location.y -= .42          # game +Z = blender -Y
O['hatch.locker.hinge'].rotation_euler.x = 1.9        # game X keeps its sign through the Y-up conversion
O['helm.rotor.Y-pivot'].rotation_euler.z = .6         # game Y = blender Z
O['rig.boom.pivot'].rotation_euler.z = .5
O['rig.gaff.pivot'].rotation_euler.z = .5
S=bpy.context.scene
try: S.render.engine='BLENDER_EEVEE_NEXT'
except TypeError: S.render.engine='BLENDER_EEVEE'
S.render.resolution_x=1280; S.render.resolution_y=760; S.view_settings.exposure=-1.2
w=S.world or bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True
bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND'); bg.inputs[0].default_value=(.35,.4,.48,1); bg.inputs[1].default_value=.35
cam=S.camera
def shot(name,loc,aim,lens=35):
    cam.location=Vector(loc); cam.rotation_euler=(Vector(aim)-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.type='PERSP'; cam.data.lens=lens
    S.render.filepath=f'{W}/pose-{name}.png'; bpy.ops.render.render(write_still=True)
shot('three-quarter',(-6.5,5.5,4.5),(0,0,1.6))
shot('foredeck',(1.6,-1.2,2.4),(0,-2.25,.6),30)
shot('helm',(-1.8,4.6,2.2),(0,3.3,.7),35)
