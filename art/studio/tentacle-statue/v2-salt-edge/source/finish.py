"""Apply material authored in existing stone coordinates, never global palette noise."""
import argparse,hashlib,io,json,struct
from pathlib import Path
from PIL import Image,ImageFilter
import numpy as np
from data import extract,accessor

PIN='f2dfe32b4689632d763e9f879252e340a2a5af089f11c70ec9fdab0cb87dd3ee'

def tex_views(j):
 m=j['materials'][0];p=m['pbrMetallicRoughness']
 slots={'albedo':p['baseColorTexture'],'normal':m['normalTexture'],'material':p['metallicRoughnessTexture']}
 out={}
 for label,slot in slots.items():
    image=j['images'][j['textures'][slot['index']]['source']]
    out[label]=(image,j['bufferViews'][image['bufferView']])
 return out

def smooth(a,b,x):
 q=np.clip((x-a)/(b-a),0,1);return q*q*(3-2*q)

def zone(x,y,z):
 r=np.hypot(x,z);theta=np.arctan2(z,x)
 # Half-dry salt appears around actual round projecting lips; keep it irregular and broken.
 # No procedural noise over the rest of the stone, and no invented inscription.
 rip=.0016*np.sin(7*theta+.4)+.00135*np.sin(11*theta-1.3)
 high=np.exp(-((y-(-.451+rip))/.0108)**2)
 low=.45*np.exp(-((y-(-.477-rip*.45))/.0064)**2)
 rim=smooth(.208,.258,r)
 exposure=np.clip(.57+.29*np.cos(3*theta+1.23)+.15*np.cos(8*theta-2.08),.10,1)
 salt=np.clip((high+low)*rim*exposure,0,1)
 # Two narrow erased-by-water trails on the front edge below the existing carving.
 # Keep the original engraved center and upper carved plate outside this mask.
 front=smooth(.093,.134,x)
 v=smooth(-.343,-.293,y)*(1-smooth(.03,.109,y))
 sh=.113+(.028*(-y-.075))+.005*np.sin(y*17.2+np.sign(z)*.9)
 lines=np.exp(-((abs(z)-sh)/.012)**2)
 runoff=front*v*lines
 return salt,runoff

def project(X,UV,F,shape):
 h,w=shape; painted=np.zeros((h,w,2),dtype='f4'); keep=np.zeros((h,w,2),dtype='f4')
 hit=np.zeros((h,w),dtype=bool); count=0
 for a,b,c in F:
    t=UV[[a,b,c]]*np.array([w,h])
    x0=max(0,int(np.floor(t[:,0].min())));x1=min(w,int(np.ceil(t[:,0].max())))
    y0=max(0,int(np.floor(t[:,1].min())));y1=min(h,int(np.ceil(t[:,1].max())))
    if x0>=x1 or y0>=y1:continue
    da=t[1]-t[0];db=t[2]-t[0];det=da[0]*db[1]-da[1]*db[0]
    if abs(det)<1e-6:continue
    xx,yy=np.meshgrid(np.arange(x0,x1,dtype='f8')+.5-t[0,0],np.arange(y0,y1,dtype='f8')+.5-t[0,1])
    u=(xx*db[1]-yy*db[0])/det;v=(da[0]*yy-da[1]*xx)/det
    ok=(u>=-1.e-6)&(v>=-1.e-6)&(u+v<=1+1.e-6)
    if not ok.any():continue
    p=X[a]+u[ok,None]*(X[b]-X[a])+v[ok,None]*(X[c]-X[a])
    k=np.stack(zone(*p.T),axis=1).astype('f4')
    dest=painted[y0:y1,x0:x1];context=keep[y0:y1,x0:x1];vis=hit[y0:y1,x0:x1]
    dest[ok]=np.maximum(dest[ok],k);context[ok]=np.maximum(context[ok],1-k)
    vis|=ok;count+=1
 # Shared-UV islands cannot tint unrelated stone. Dilation touches only padding, for clean mip edges.
 seam_guard=np.minimum(painted,1-keep);packed=[]
 for i in range(2):
    q=seam_guard[:,:,i]
    extension=np.asarray(Image.fromarray(np.uint8(np.clip(q,0,1)*255)).filter(ImageFilter.MaxFilter(5))).astype('f4')/255
    packed.append(np.where(hit,q,extension))
 return np.stack(packed,axis=-1),{'coveredUVTexels':int(hit.sum()),'renderedUVTriangles':count}

def painting(raw_path,outfile):
 source=raw_path.read_bytes();assert hashlib.sha256(source).hexdigest()==PIN
 j,raw=extract(raw_path);p=j['meshes'][0]['primitives'][0];a=p['attributes']
 slot=tex_views(j)
 def image(label):
   _i,v=slot[label];d=v.get('byteOffset',0)
   return Image.open(io.BytesIO(raw[d:d+v['byteLength']])).convert('RGB')
 albedo=image('albedo');base=image('material');normal=image('normal')
 X=accessor(j,raw,a['POSITION']).astype('f8')
 UV=accessor(j,raw,a['TEXCOORD_0']).astype('f8')
 F=accessor(j,raw,p['indices']).reshape(-1,3)
 m,stats=project(X,UV,F,(albedo.height,albedo.width))
 A=np.asarray(albedo,dtype='f4')/255
 C=A.copy()
 # The vivid moss is original; prevent salt tinting its concentrations.
 moss=smooth(.07,.19,A[:,:,1]-A[:,:,0])*smooth(.055,.145,A[:,:,1]-A[:,:,2])
 salt=m[:,:,0]*(1-.93*moss)
 rain=m[:,:,1]
 aweight=(.37*salt)[...,None];bweight=(.23*rain)[...,None]
 C=C*(1-bweight)+np.array([.091,.150,.178])*bweight
 C=C*(1-aweight)+np.array([.60,.666,.679])*aweight
 OUT=np.uint8(np.clip(C*255+.5,0,255))
 ORM=np.asarray(base,dtype='f4').copy()
 O=ORM.copy()
 O[:,:,1]+=(218-O[:,:,1])*(.46*salt)
 O[:,:,2]*=(1-.78*salt)
 P=np.uint8(np.clip(O+.5,0,255))
 stats.update(authoredSaltTexels=int(np.sum(salt>.055)),selectedRainTexels=int(np.sum(rain>.08)),
  changedColorTexels=int(np.sum((OUT!=np.asarray(albedo)).any(axis=2))),atlasPixels=albedo.width*albedo.height,
  tintAlphaMax=float(aweight.max()),sourceSha=PIN)
 assert 3000<stats['authoredSaltTexels']<350000,stats
 assert 500<stats['selectedRainTexels']<160000,stats
 np.savez_compressed(outfile,albedo=OUT,material=P)
 outfile.with_suffix('.json').write_text(json.dumps(stats,indent=2)+'\n')
 print(json.dumps(stats,sort_keys=True))

def finish(raw_path,paint,mesh_path,out,size,neutral=False):
 sj,raw=extract(raw_path);j,d=extract(mesh_path)
 maps=tex_views(sj);dest=tex_views(j)
 n=json.loads(paint.with_suffix('.json').read_text());assert n['sourceSha']==PIN
 A=np.load(paint)
 images={}
 for label,(im,view)in maps.items():
    o=view.get('byteOffset',0)
    native=Image.open(io.BytesIO(raw[o:o+view['byteLength']])).convert('RGB')
    if label in A and not neutral:native=Image.fromarray(A[label])
    target={'albedo':size,'normal':max(256,min(size//2,1024)),'material':max(256,min(size//2,1024))}[label]
    native.thumbnail((target,target),Image.Resampling.LANCZOS)
    st=io.BytesIO()
    if label=='material':
       rgba=np.asarray(native,dtype='u2').copy()
       rgba[:,:,1:]=np.minimum(255,((rgba[:,:,1:]+2)//4)*4)
       native=Image.fromarray(rgba.astype('u1'))
       native.save(st,'PNG',optimize=True);mime='image/png'
    else:native.save(st,'JPEG',quality=92 if label=='normal'else 93,subsampling=0,optimize=True);mime='image/jpeg'
    f=dest[label][0];f['mimeType']=mime
    images[f['bufferView']]=st.getvalue()
 # All UVs/geometry stay unchanged from the protected mesh export. Repack each aligned binary view.
 pieces=[];pos=0
 for i,v in enumerate(j['bufferViews']):
    at=v.get('byteOffset',0)
    z=images.get(i,d[at:at+v['byteLength']])
    pad=(-len(z))%4;v.update(buffer=0,byteOffset=pos,byteLength=len(z));pos+=len(z)+pad
    pieces.append(z+b'\0'*pad)
 j['buffers']=[{'byteLength':pos}]
 j['asset']['generator']='LonelySail Tentacle Obelisk salt-edge finish'
 c=json.dumps(j,separators=(',',':')).encode();c+=b' '*((-len(c))%4)
 b=b'glTF'+struct.pack('<III',2,28+len(c)+pos,len(c))+b'JSON'+c+struct.pack('<I',pos)+b'BIN\0'+b''.join(pieces)
 out.write_bytes(b)
 print(json.dumps({'file':str(out),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()},sort_keys=True))

if __name__=='__main__':
 p=argparse.ArgumentParser()
 sp=p.add_subparsers(dest='kind',required=True)
 q=sp.add_parser('paint');q.add_argument('source',type=Path);q.add_argument('out',type=Path)
 q=sp.add_parser('finish')
 for n in ('source','paint','mesh','out'):q.add_argument(n,type=Path)
 q.add_argument('--size',choices=[512,1024,2048],type=int,required=True);q.add_argument('--neutral',action='store_true')
 a=p.parse_args()
 if a.kind=='paint':painting(a.source,a.out)
 else:finish(a.source,a.paint,a.mesh,a.out,a.size,a.neutral)
