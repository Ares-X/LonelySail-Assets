"""Straighten the author's humpback sculpt along its spine and pack it for the game.

    blender -b --python-exit-code 1 --python pack.py -- <v1/model.glb> <out.glb>

The v1 sculpt swims upward with its tail raised. The game bends the body itself, so the pack lays the
spine along +z (head) with the back at +y, 15 m from snout to notch of the flukes, and writes how far
each vertex belongs to a pectoral fin as _FIN (port and starboard share it; the sign of x tells them apart).
Only the vertex frame changes: topology, UVs and the sculptor's paint are his own.
"""
import hashlib, io, json, struct, sys, tempfile, os
import numpy as np
import bpy
src, out = sys.argv[sys.argv.index('--')+1:][:2]
raw = open(src,'rb').read()
assert hashlib.sha256(raw).hexdigest()=='aa9b27eb682fbe79ef44c92007e4a514c6c86afa7c773eaa54fa9fa89d6a9266'
n = struct.unpack_from('<I',raw,12)[0]; doc = json.loads(raw[20:20+n]); body = raw[28+n:]
def view(i):
    v=doc['bufferViews'][i]; o=v.get('byteOffset',0); return body[o:o+v['byteLength']]
def accessor(i):
    a=doc['accessors'][i]; T={5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']]; k={'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']]
    return np.frombuffer(view(a['bufferView']),T,a['count']*k,a.get('byteOffset',0)).reshape(-1,k)
prim=doc['meshes'][0]['primitives'][0]
P=accessor(prim['attributes']['POSITION']).astype(float)*[-1,1,-1]   # snout to +z
N=accessor(prim['attributes']['NORMAL']).astype(float)*[-1,1,-1]
UV=accessor(prim['attributes']['TEXCOORD_0']); I=accessor(prim['indices']).reshape(-1)
x,y,z=P.T

# The midline of the body, from the height of its flanks at each station. Fins stand out past the flanks and are left out.
stations=np.linspace(-.44,.475,31); mid=[]
for s in stations:
    near=(abs(z-s)<.02)&(abs(x)<.045)
    mid.append((y[near].min()+y[near].max())/2)
fit=np.polynomial.Polynomial.fit(stations,mid,6)
slope=fit.deriv()
# Arc length along the midline, zero at the middle of the body.
fine=np.linspace(-.55,.55,4401); arc=np.concatenate([[0],np.cumsum(np.hypot(np.diff(fine),np.diff(fit(fine))))]); arc-=np.interp(0,fine,arc)
# The point of the midline each vertex stands over, along the midline's normal.
s=z.copy()
for _ in range(30): s-=((s-z)+(fit(s)-y)*slope(s))/(1+slope(s)**2)
s=np.clip(s,-.52,.52)
a=np.arctan(slope(s)); c,k=np.cos(a),np.sin(a)
up=(y-fit(s))*c-(z-s)*k; along=(z-s)*c+(y-fit(s))*k+np.interp(s,fine,arc)
Q=np.stack([x,up,along],1); M=np.stack([N[:,0],N[:,1]*c-N[:,2]*k,N[:,2]*c+N[:,1]*k],1)
scale=15/(Q[:,2].max()-Q[:,2].min()); Q*=scale
Q[:,2]-=Q[:,2].max()-7
M/=np.linalg.norm(M,axis=1,keepdims=True)

# A pectoral fin leaves the flank at the shoulder. Its weight runs from none at the root to one a metre out.
def girth(q):
    # Half breadth of the trunk at each station, read from the vertices above the shoulder line.
    bins=np.linspace(-8,7,61); half=np.zeros(61)
    trunk=q[:,1]>-.1
    for i,b in enumerate(bins):
        near=trunk&(abs(q[:,2]-b)<.3)
        half[i]=abs(q[near,0]).max() if near.any() else 0
    return np.interp(q[:,2],bins,half)
flank=girth(Q)
span=(Q[:,2]>-1.5)&(Q[:,2]<4.6)
reach=np.clip((abs(Q[:,0])-flank)*1.0+np.clip(-Q[:,1]-.4,0,None)*.0,0,None)
fin=np.where(span,np.clip(reach/.9,0,1),0); fin=fin*fin*(3-2*fin)
print('length',scale,'bounds',Q.min(0),Q.max(0))
for b in np.arange(-7.5,7.1,1):
    near=(abs(Q[:,2]-b)<.25)&(fin<.02); q=Q[near]; print('z %5.1f  half %.2f  top %.2f  belly %.2f'%(b,abs(q[:,0]).max(),q[:,1].max(),q[:,1].min()))
f=Q[fin>.95]; print('fin',len(f),f.min(0),f.max(0)); r=Q[(fin>.02)&(fin<.3)&(Q[:,0]>0)]; print('root',r.mean(0),r.min(0),r.max(0))
t=Q[np.argmax(Q[:,0]*(Q[:,2]>-4))]; print('fin tip',t)

def picture(i,size,quality):
    path=tempfile.mktemp(suffix='.img'); open(path,'wb').write(view(doc['images'][i]['bufferView']))
    im=bpy.data.images.load(path); im.colorspace_settings.name='Non-Color'; print(doc['images'][i]['name'],tuple(im.size))
    im.scale(size,size)
    sc=bpy.context.scene; sc.render.image_settings.file_format='JPEG'; sc.render.image_settings.quality=quality
    sc.view_settings.view_transform='Raw'
    jpg=tempfile.mktemp(suffix='.jpg'); im.filepath_raw=jpg; im.file_format='JPEG'; im.save(quality=quality)
    b=open(jpg,'rb').read(); os.remove(path); os.remove(jpg); return b
names=[i['name'] for i in doc['images']]
colour=picture(names.index('Color'),2048,84); normal=picture(names.index('Normal'),1024,86)

LIMIT=9.0
pos=np.zeros((len(Q),4),'<i2'); pos[:,:3]=np.round(Q/LIMIT*32767)
nor=np.zeros((len(Q),4),'i1'); nor[:,:3]=np.round(M*127)
col=np.zeros((len(Q),4),'u1'); col[:,0]=np.round(fin*255)
chunks=[]; views=[]; at=0
def put(b,target=None,stride=None):
    global at
    v={'buffer':0,'byteOffset':at,'byteLength':len(b)}
    if target: v['target']=target
    if stride: v['byteStride']=stride
    b+=b'\0'*(-len(b)%4); chunks.append(b); at+=len(b); views.append(v); return len(views)-1
acc=[{'bufferView':put(pos.tobytes(),34962,8),'componentType':5122,'normalized':True,'count':len(Q),'type':'VEC3',
      'min':[int(v) for v in pos[:,:3].min(0)],'max':[int(v) for v in pos[:,:3].max(0)]},
     {'bufferView':put(nor.tobytes(),34962,4),'componentType':5120,'normalized':True,'count':len(Q),'type':'VEC3'},
     {'bufferView':put(np.round(UV*65535).astype('<u2').tobytes(),34962,4),'componentType':5123,'normalized':True,'count':len(Q),'type':'VEC2'},
     {'bufferView':put(col.tobytes(),34962,4),'componentType':5121,'normalized':True,'count':len(Q),'type':'SCALAR'},
     {'bufferView':put(I.astype('<u2').tobytes(),34963),'componentType':5123,'count':len(I),'type':'SCALAR'}]
images=[{'name':'Skin','mimeType':'image/jpeg','bufferView':put(colour)},{'name':'Relief','mimeType':'image/jpeg','bufferView':put(normal)}]
g={'asset':{'version':'2.0','generator':'humpback-whale v3 pack.py'},'extensionsUsed':['KHR_mesh_quantization'],'extensionsRequired':['KHR_mesh_quantization'],
   'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'name':'Humpback','mesh':0,'scale':[LIMIT]*3}],
   'meshes':[{'name':'Humpback','primitives':[{'attributes':{'POSITION':0,'NORMAL':1,'TEXCOORD_0':2,'_FIN':3},'indices':4,'material':0}]}],
   'materials':[{'name':'Skin','pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicFactor':0,'roughnessFactor':.5},'normalTexture':{'index':1}}],
   'textures':[{'source':0,'sampler':0},{'source':1,'sampler':0}],'samplers':[{'magFilter':9729,'minFilter':9987}],'images':images,
   'accessors':acc,'bufferViews':views,'buffers':[{'byteLength':at}]}
j=json.dumps(g,separators=(',',':')).encode(); j+=b' '*(-len(j)%4); b=b''.join(chunks)
open(out,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(j)+len(b))+struct.pack('<I',len(j))+b'JSON'+j+struct.pack('<I',len(b))+b'BIN\0'+b)
print('bytes',os.path.getsize(out),'colour',len(colour),'normal',len(normal),'sha',hashlib.sha256(open(out,'rb').read()).hexdigest())
