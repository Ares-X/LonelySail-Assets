"""blender -b --python-exit-code 1 --python pack.py -- <v2-1-fog/lod-0.glb> <out.glb>

The author's Cthulhu, brought to what a body half lost in fog needs. The 29 morph targets of lod-0 become four vertex
attributes that the game's shader moves. Everything stays in the sculpt's own unit (one across the wings), with the face to +z and
the foot of the body at y=0.

  _HEAD   how far the vertex follows the head, 0 to 1
  _SWAY   where the tentacles go on the sine of their common stroke
  _CURL   and on its cosine
  _SPREAD the wing opening, or the flanks filling with breath (the wings do not breathe)
"""
import bpy,json,struct,sys,os,tempfile,hashlib
import numpy as np
src,out=sys.argv[sys.argv.index('--')+1:][:2]
b=open(src,'rb').read()
assert hashlib.sha256(b).hexdigest()=='1c38286a97ed7d9c4d0dd0df8ab3812db86b2dfa8c85a7e3ae7aca06a64d7c87'
n=struct.unpack_from('<I',b,12)[0]; doc=json.loads(b[20:20+n]); BIN=b[28+n:]
KIND={5126:'<f4',5123:'<u2',5125:'<u4',5122:'<i2',5120:'i1',5121:'u1'}
def raw(view,offset,kind,count):
    v=doc['bufferViews'][view]; return np.frombuffer(BIN,kind,count,v.get('byteOffset',0)+offset)
def acc(i):
    a=doc['accessors'][i]; k={'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']]; T=KIND[a['componentType']]
    assert not a.get('normalized')
    r=raw(a['bufferView'],a.get('byteOffset',0),T,a['count']*k).reshape(-1,k).astype(float) if 'bufferView' in a else np.zeros((a['count'],k))
    if 'sparse' in a:
        q=a['sparse']; r=r.copy()
        r[raw(q['indices']['bufferView'],q['indices'].get('byteOffset',0),KIND[q['indices']['componentType']],q['count'])]=raw(q['values']['bufferView'],q['values'].get('byteOffset',0),T,q['count']*k).reshape(-1,k)
    return r
prim=doc['meshes'][0]['primitives'][0]; names=doc['meshes'][0]['extras']['targetNames']
turn=lambda v:np.stack([-v[:,2],v[:,1],v[:,0]],1)          # the node's quarter turn
P=turn(acc(prim['attributes']['POSITION'])); P[:,1]-=P[:,1].min()
N=turn(acc(prim['attributes']['NORMAL'])); UV=acc(prim['attributes']['TEXCOORD_0']); I=acc(prim['indices']).reshape(-1)
D={name:turn(acc(t['POSITION'])) for name,t in zip(names,prim['targets'])}

# The yaw target turns the head about an upright axis: its crown moves rigidly, which gives the axis and the angle.
Y=D['HeadYaw']; crown=(P[:,1]>.36)&(abs(P[:,0])<.12)&(np.linalg.norm(Y,axis=1)>1e-4)
# delta x = a (z - cz) + b (x - cx), delta z = -a (x - cx) + b (z - cz)
x,z=P[crown,0],P[crown,2]; o=np.ones_like(x); q=np.zeros_like(x)
A=np.concatenate([np.stack([z,x,o,q],1),np.stack([-x,z,q,o],1)]); s,res,_,_=np.linalg.lstsq(A,np.concatenate([Y[crown,0],Y[crown,2]]),rcond=None)
a,c,tx,tz=s; M=np.array([[-c,-a],[a,-c]]); cx,cz=np.linalg.solve(M,[tx,tz])
print('yaw %.4f'%a,'axis x %.4f z %.4f'%(cx,cz),'residual',res)
full=np.stack([a*(P[:,2]-cz)+c*(P[:,0]-cx),-a*(P[:,0]-cx)+c*(P[:,2]-cz)],1)
H=np.clip((Y[:,[0,2]]*full).sum(1)/np.maximum((full*full).sum(1),1e-9),0,1); H[np.linalg.norm(Y,axis=1)<1e-5]=0
print('head weight',(H>.5).sum(),'heights at .5',np.percentile(P[(H>.4)&(H<.6),1],[5,50,95]))

# All twelve arms keep one slow time, each a golden step behind the last. Their strokes then add up to a single pair of
# fields, continuous where one arm lies over another.
sway=np.zeros_like(P); curl=np.zeros_like(P)
for i in range(1,13):
    lag=i*2.399963; S,C=D[f'Tentacle{i:02}_Sin'],D[f'Tentacle{i:02}_Cos']
    sway+=np.cos(lag)*S-np.sin(lag)*C; curl+=np.sin(lag)*S+np.cos(lag)*C
wing=D['WingLeft']+D['WingRight']; winged=np.linalg.norm(wing,axis=1)>1e-5
spread=np.where(winged[:,None],wing,D['Breath']); print('wing',winged.sum(),'breath under a wing',(np.linalg.norm(D['Breath'],axis=1)[winged]>1e-4).sum())

names_=[i['name'] for i in doc['images']]
def view(i): v=doc['bufferViews'][i]; o=v.get('byteOffset',0); return BIN[o:o+v['byteLength']]
def load(i):
    path=tempfile.mktemp(suffix='.img'); open(path,'wb').write(view(doc['images'][i]['bufferView'])); im=bpy.data.images.load(path); im.colorspace_settings.name='Non-Color'; return im
eye=load(1); w,h=eye.size; E=np.array(eye.pixels[:]).reshape(h,w,4)[:,:,:3].max(2)
u=np.clip((UV[:,0]*w).astype(int),0,w-1); v=np.clip(((1-UV[:,1])*h).astype(int),0,h-1); lit=E[v,u]>.3
for side in (-1,1):
    m=lit&(np.sign(P[:,0])==side)
    if m.any(): print('eye',P[m].mean(0).round(4),'from',P[m].min(0).round(4),'to',P[m].max(0).round(4))
im=load(0); im.scale(2048,2048); jpg=tempfile.mktemp(suffix='.jpg'); im.filepath_raw=jpg; im.file_format='JPEG'; im.save(quality=80); colour=open(jpg,'rb').read()

REACH=.52; STIR=max(np.abs(v).max() for v in (sway,curl,spread)); print('stir',STIR,'verts',len(P),'triangles',len(I)//3)
chunks=[];views=[];acc_=[];at=0
def put(b,target=None,stride=None):
    global at
    v={'buffer':0,'byteOffset':at,'byteLength':len(b)}
    if target: v['target']=target
    if stride: v['byteStride']=stride
    b+=b'\0'*(-len(b)%4); chunks.append(b); at+=len(b); views.append(v); return len(views)-1
def attribute(values,kind,component,type_,limit=False):
    top={'<i2':32767,'i1':127,'u1':255,'<u2':65535}[kind]; k=values.shape[1]; size=np.dtype(kind).itemsize; wide=-(-k*size//4)*4//size
    q=np.zeros((len(values),wide),kind); q[:,:k]=np.round(values*top)
    entry={'bufferView':put(q.tobytes(),34962,wide*size),'componentType':component,'normalized':True,'count':len(values),'type':type_}
    if limit: entry.update(min=[int(v) for v in q[:,:k].min(0)],max=[int(v) for v in q[:,:k].max(0)])
    acc_.append(entry); return len(acc_)-1
at_={'POSITION':attribute(P/REACH,'<i2',5122,'VEC3',True),'NORMAL':attribute(N,'i1',5120,'VEC3'),'TEXCOORD_0':attribute(UV,'<u2',5123,'VEC2'),
     '_HEAD':attribute(H[:,None],'u1',5121,'SCALAR'),'_SWAY':attribute(sway/STIR,'<i2',5122,'VEC3'),'_CURL':attribute(curl/STIR,'<i2',5122,'VEC3'),'_SPREAD':attribute(spread/STIR,'<i2',5122,'VEC3')}
acc_.append({'bufferView':put(I.astype('<u2').tobytes(),34963),'componentType':5123,'count':len(I),'type':'SCALAR'})
g={'asset':{'version':'2.0','generator':'cthulhu v3 pack.py'},'extensionsUsed':['KHR_mesh_quantization'],'extensionsRequired':['KHR_mesh_quantization'],
   'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'name':'Cthulhu','mesh':0,'scale':[REACH]*3,'extras':{'stir':STIR,'neck':[cx,cz]}}],
   'meshes':[{'name':'Cthulhu','primitives':[{'attributes':at_,'indices':len(acc_)-1,'material':0}]}],
   'materials':[{'name':'Hide','doubleSided':True,'pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicFactor':0,'roughnessFactor':.6}}],
   'textures':[{'source':0,'sampler':0}],'samplers':[{'magFilter':9729,'minFilter':9987}],'images':[{'name':'Hide','mimeType':'image/jpeg','bufferView':put(colour)}],
   'accessors':acc_,'bufferViews':views,'buffers':[{'byteLength':at}]}
j=json.dumps(g,separators=(',',':')).encode(); j+=b' '*(-len(j)%4); b=b''.join(chunks)
open(out,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(j)+len(b))+struct.pack('<I',len(j))+b'JSON'+j+struct.pack('<I',len(b))+b'BIN\0'+b)
print('bytes',os.path.getsize(out),'colour',len(colour),'sha',hashlib.sha256(open(out,'rb').read()).hexdigest())
