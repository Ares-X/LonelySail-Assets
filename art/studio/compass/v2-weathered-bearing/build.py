"""Physical era-style compass, procedural source. Positive clockwise bearing above."""
from pathlib import Path
import math,hashlib,json,struct,io,numpy as np
from PIL import Image,ImageDraw,ImageFont
TAU=math.tau;CX=.018; SEAT=[CX,-.414,0.]; PIVOT=[CX,-.337,0.]; DY=-.355; LENS=-.316
rng=np.random.default_rng(49285)
I=np.eye(3);L=np.array([[0,1,0],[-1,0,0],[0,0,1.]]); Z=np.array([[1,0,0],[0,0,-1],[0,1,0.]])
class Mesh:
 def __init__(self,n,m):self.name=n;self.mat=m;self.v=[];self.n=[];self.t=[];self.uv=[];self.c=[]
 def add(self,p,n,c,uv=(.25,.25)):
  i=len(self.v);self.v.append(tuple(p));self.n.append(tuple(n));self.uv.append(uv);self.c.append(tuple(c));return i
 def face(self,a,b,c):self.t.append((a,b,c))
 def quad(self,a,b,c,d):self.face(a,b,c);self.face(a,c,d)
 def flat(self,p,c):
  p=np.array(p);n=np.cross(p[1]-p[0],p[2]-p[0]);n/=np.linalg.norm(n)
  ix=[self.add(x,n,c)for x in p]
  for i in range(1,len(ix)-1):self.face(ix[0],ix[i],ix[i+1])
def bronze(t,j,wear=.075):
 f=.034*math.sin(5*t+2*j)+.019*math.sin(13*t+6*j)+.012*math.sin(37*t+3*j)
 sx=wear*max(0,math.sin(17*t+j*2.6))**7
 verd=.46*(.5+.5*math.sin(4*t-3.9*j))*max(0,math.sin(11*t+8*j))**2
 return np.array([.33+f+sx,.265+.88*f+.81*sx,.183+.61*f+.56*sx])*(1-verd)+verd*np.array([.105,.234,.180])
def lathe(m,s,at=(0,0,0),frame=I,N=96,style='body',paint=None):
 rows=[]
 for j,(r,y) in enumerate(s):
  a=np.array(s[max(0,j-1)]);b=np.array(s[min(len(s)-1,j+1)])
  dr,dy=b-a;line=math.hypot(dr,dy);R=[]
  for i in range(N+1):
   # UV repeats at 1; coordinates are bit-identical, not an approximate sin(2π).
   t=(i%N)*TAU/N;co,si=math.cos(t),math.sin(t)
   n=frame@np.array([dy*co/line,-dr/line,dy*si/line])
   xyz=np.asarray(at)+frame@np.array([r*co,y,r*si])
   flat=style=='lid' and (j<3 or j>14)
   uv=(.5+.5*r*co/.321,.5+.5*r*si/.321)if flat else (i/N,j/(len(s)-1))
   col=bronze(t,j*.39)if paint is None else paint(t,j)
   R.append(m.add(xyz,n,col,uv))
  rows.append(R)
 for i in range(len(rows)-1):
  for j in range(N):m.quad(rows[i][j],rows[i+1][j],rows[i+1][j+1],rows[i][j+1])
def donut(m,at,R,r,frame=I,N=62,M=7,paint=bronze,ell=1):
 Q=[]
 for i in range(N+1):
  a=(i%N)*TAU/N;c,s=math.cos(a),math.sin(a);row=[]
  for j in range(M+1):
   b=(j%M)*TAU/M;u,v=math.cos(b),math.sin(b)
   n=np.array([c*u/ell,v,s*u]);n/=np.linalg.norm(n)
   p=np.asarray(at)+frame@np.array([(R+r*u)*c*ell,r*v,(R+r*u)*s]);row.append(m.add(p,frame@n,paint(a,j*.4),(i/N,j/M)))
  Q.append(row)
 for i in range(N):
  for j in range(M):m.quad(Q[i][j],Q[i][j+1],Q[i+1][j+1],Q[i+1][j])
def sleeve(m,at,r,H,frame=I,N=24,paint=None):
 lathe(m,[(.00035,-H/2),(r*.86,-H/2),(r,-H*.39),(r,H*.39),(r*.86,H/2),(.00035,H/2)],at,frame,N,paint=paint)
def box(m,p,s,c):
 x,y,z=s
 q=[np.asarray(p)+[a*x,b*y,d*z]for a,b,d in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
 for f in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(3,7,6,2),(0,4,7,3),(1,2,6,5)]:m.flat([q[j] for j in f],c)
def screw(m,p,r,a):
 sleeve(m,p,r,.0068,N=20)
 def pos(u,v):return np.array(p)+[u*math.cos(a)+v*math.sin(a),.0037,-u*math.sin(a)+v*math.cos(a)]
 m.flat([pos(-.0009,-r*.77),pos(-.0009,r*.77),pos(.0009,r*.77),pos(.0009,-r*.77)],[.065,.047,.031])
case=Mesh('CompassBowl',0)
body=[(.0004,-.414),(.205,-.414),(.283,-.414),(.309,-.410),(.324,-.403),(.330,-.392),(.331,-.384),(.328,-.380),(.328,-.364),(.331,-.359),(.333,-.351),(.331,-.344),(.329,-.330),(.333,-.324),(.334,-.315),(.332,-.307),(.328,-.302),(.322,-.301),(.311,-.302),(.305,-.308),(.303,-.314),(.303,-.328),(.298,-.334),(.296,-.342),(.290,-.349),(.284,-.359),(.283,-.381),(.275,-.388),(.001,-.391)]
lathe(case,body,(CX,0,0),I,96)
warm=lambda a,j:bronze(a,j,.126)
dark=lambda a,j:bronze(a,j,.028)*[.67,.72,.71]
for y,rr,r,N,M,f in [(-.371,.329,.0034,72,5,dark),(-.310,.319,.0043,76,6,warm),(-.352,.291,.0031,72,5,dark),(-.344,.0176,.0021,38,6,warm)]:
 donut(case,(CX,y,0.),rr,r,N=N,M=M,paint=f)
sleeve(case,(.345,-.374,0),.030,.054,L)
donut(case,(.377,-.372,0),.029,.0090,L,44,8)
donut(case,(.440,-.375,0),.047,.0087,I,64,8,ell=1.18)
for z in [-.061,.061]:
 sleeve(case,(-.316,-.320,z),.025,.037,Z,26)
 sleeve(case,(-.329,-.299,z),.020,.037,Z,26)
 box(case,(-.342,-.278,z),(.0125,.024,.0135),[.32,.256,.165])
 screw(case,(-.337,-.255,z),.0055,.86)
sleeve(case,(-.325,-.312,0),.012,.179,Z,28,paint=dark)
for sg in [-1,1]:sleeve(case,(-.325,-.312,sg*.0955),.018,.012,Z,22)
for i,a in enumerate([.24,2.03,3.39,5.17]):screw(case,(CX+.317*math.sin(a),-.303,-.317*math.cos(a)),.0064,a+.1*i)
sleeve(case,(CX,-.349,0),.023,.012,I,28)
lid=Mesh('CompassLid',0); lc=(-.359,.043,0.)
p=[(.001,-.049),(.196,-.048),(.267,-.046),(.294,-.039),(.309,-.029),(.316,-.016),(.319,-.005),(.318,.008),(.316,.018),(.312,.026),(.307,.031),(.300,.033),(.292,.031),(.287,.024),(.285,.016),(.280,.005),(.269,-.005),(.25,-.010),(.001,-.011)]
def lidcolor(a,j):
 c=bronze(a,j*.36,.124)
 if j>14:return c*.16+np.array([.069,.144,.127])*(.81+.35*(.5+.5*math.sin(a*7+j*.62))**4)
 return c
lathe(lid,p,lc,L,90,'lid',lidcolor)
lathe(lid,[(.001,-.136),(.024,-.136),(.044,-.129),(.052,-.117),(.055,-.102),(.054,-.081),(.050,-.060),(.057,-.051),(.060,-.046),(.001,-.046)],lc,L,40)
donut(lid,(-.330,.043,0),.305,.0037,L,72,7,warm)
donut(lid,(-.387,.043,0),.297,.0032,L,64,6,dark)
donut(lid,(-.365,.043,0),.188,.0016,L,56,5,warm)
for i in range(8):
 t=i*TAU/8;d=np.array([math.sin(t),-math.cos(t)]);s=np.array([-d[1],d[0]])
 points=[(d*(.170 if i%2==0 else .121),.002),(d*.041-s*.025,0.),(-d*.006,.006),(d*.041+s*.025,0.)]
 lid.flat([np.array((-.366,.043,0))+L@np.array([q[0],y,q[1]]) for q,y in points],([.35,.261,.143]if i%2==0 else [.20,.171,.103]))
sleeve(lid,(-.355,.043,0),.038,.012,L,38)
sleeve(lid,(-.397,.361,0),.017,.027,I,24)
donut(lid,(-.393,.376,0),.0295,.0068,L,46,7)
def disk(m,r,y,N=112):
 k=m.add((CX,y,0),(0,1,0),(1,1,1),(.5,.5));Q=[]
 for i in range(N+1):
  a=(i%N)*TAU/N;x,z=math.cos(a),math.sin(a)
  Q.append(m.add((CX+r*x,y,r*z),(0,1,0),(1,1,1),(.5+.5*x,.5+.5*z)))
 for i in range(N):m.face(k,Q[i+1],Q[i])
dial=Mesh('CompassDial',1);disk(dial,.289,DY)
lens=Mesh('CompassLens',3);disk(lens,.298,LENS)
needle=Mesh('CompassNeedle',2)
N=[(0,-.199),(-.022,-.043),(-.026,-.01),(-.011,.017),(.011,.017),(.026,-.01),(.022,-.043)]
S=[(0,.172),(.03,.126),(.016,.054),(.022,.016),(.011,-.012),(-.011,-.012),(-.022,.016),(-.016,.054),(-.03,.126)]
def pointer(out,C0,C1):
 a=np.array(out);z=a[:,1]
 v=[(x,.003+.010*math.exp(-((t+.05)/.114)**2),t)for x,t in out];c=(0,.0172,float(z.mean()))
 for i,U in enumerate(v):
  V=v[(i+1)%len(v)]
  if np.cross(np.subtract(V,U),np.subtract(c,U))[1]<0:needle.flat([V,U,c],C0 if U[0]+V[0]<0 else C1)
  else:needle.flat([U,V,c],C0 if U[0]+V[0]<0 else C1)
  needle.flat([U,(U[0],-.004,U[2]),(V[0],-.004,V[2]),V],np.asarray(C0)*.73)
 B=[(x,-.004,t)for x,t in out]
 for i in range(1,len(B)-1):
  if np.linalg.norm(np.cross(np.subtract(B[i],B[0]),np.subtract(B[i+1],B[0])))>1e-10:
   needle.flat([B[0],B[i],B[i+1]],np.asarray(C0)*.64)
pointer(N,[.43,.067,.035],[.31,.041,.027]);pointer(S,[.35,.26,.14],[.234,.191,.111])
sleeve(needle,(0,.004,0),.020,.019,I,29,paint=warm)
donut(needle,(0,.0125,0),.0174,.0028,I,32,6,warm)
def noise(W,H,K,L):
 return np.asarray(Image.fromarray(rng.integers(0,255,(L,K),dtype='u1')).resize((W,H),Image.Resampling.BICUBIC),np.float32)/127.5-1
def metal():
 W,H=1024,256;a,b=np.mgrid[0:H,0:W].astype(float);a=a/H;b=b/W
 x=3*np.sin(a*93.7+.31*np.sin(b*TAU*3))+2*np.sin(211*a+3*b)+5*np.sin(b*TAU*6+7*a)+13*noise(W,H,100,36)+rng.normal(0,2.4,(H,W))
 pit=np.maximum(0,np.sin(b*TAU*5+7*a))*np.maximum(0,np.cos(b*TAU*13-2*a))**4
 im=Image.fromarray(np.clip(np.stack([191+x-25*pit,177+x-11*pit,159+x+pit],-1),80,237).astype('u1'))
 g=ImageDraw.Draw(im,'RGBA')
 for i in range(280):
  X=int(rng.integers(0,W));Y=int(rng.integers(0,H));g.line((X,Y,X+int(rng.integers(2,17)),Y),fill=(239,213,170,int(rng.integers(16,110))),width=1)
 return im
def card():
 S=1024;y,x=np.mgrid[0:S,0:S].astype(float);x=x/S*2-1;y=y/S*2-1
 rad=np.hypot(x,y);ang=np.arctan2(x,-y)
 v=49+5.7*noise(S,S,41,41)+3.1*noise(S,S,143,143)+rng.normal(0,1.9,(S,S))+5*np.exp(-(rad/.36)**2)-19*np.maximum(0,rad-.69)**2*np.maximum(0,np.sin(14*ang))
 im=Image.fromarray(np.clip(np.stack([v*.88,v*.960,v*1.019],-1),32,98).astype('u1'));d=ImageDraw.Draw(im,'RGBA')
 def pol(r,t):return S*(.5+.5*r*math.sin(t)),S*(.5-.5*r*math.cos(t))
 for r,w,a in [( .968,4,215),(.938,2,160),(.847,2,174),(.600,2,125),(.425,1,96),(.130,2,116)]:
  d.ellipse((S*(.5-.5*r),S*(.5-.5*r),S*(.5+.5*r),S*(.5+.5*r)),outline=(211,173,111,a),width=w)
 for i in range(72):
  a=i*TAU/72;ll=.862 if i%6==0 else (.886 if i%3==0 else .913)
  d.line([pol(ll,a),pol(.951,a)],fill=(225,189,133,222 if i%6==0 else 177),width=4 if i%6==0 else 2)
 for i in range(8):
  a=i*TAU/8;tip=pol(.55 if i%2==0 else .42,a);r=pol(.077,a);p=pol(.15,a+.45);q=pol(.15,a-.45)
  d.polygon([tip,p,r],fill=(150,138,115,169 if i%2==0 else 114));d.polygon([tip,r,q],fill=(56,93,100,174))
 font='/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf'
 B=ImageFont.truetype(font,73);m=ImageFont.truetype(font,32);sm=ImageFont.truetype(font,24)
 for i,x in enumerate('NESW'):
  d.text(pol(.788,i*TAU/4),x,font=B,anchor='mm',fill=((240,202,132,253)if i==0 else (222,200,161,240)))
 for i in [1,2,4,5,7,8,10,11]:
  d.text(pol(.765,i*TAU/12),str(i*30),font=m,anchor='mm',fill=(214,192,153,211))
 d.text((512,416),'N° 07',font=sm,anchor='mm',fill=(180,161,124,174))
 d.text((512,607),'L O N E  S A I L',font=sm,anchor='mm',fill=(180,161,124,179))
 for i in range(165):
  x,y=pol(float(rng.uniform(.82,1.015)),float(rng.uniform(0,TAU)))
  d.ellipse((x,y,x+1.9,y+1.9),fill=(139,105,65,85))
 return im
parts=[case,lid,dial,lens,needle]
D={'asset':{'version':'2.0','generator':'LonelySail compass CAD'},'scene':0,'scenes':[{'nodes':[0]}],
'nodes':[{'name':'StormCompass','children':list(range(1,8))},*({'name':m.name,'mesh':i}for i,m in enumerate(parts[:4])),
 {'name':'CompassNeedlePivot','mesh':4,'translation':PIVOT,'extras':{'axis':'Y','dialNorth':'-Z','positiveBearing':'clockwise-from-above'}},
 {'name':'CompassSeat','translation':SEAT},{'name':'CompassNorthDatum','translation':[CX,DY,-.25]}],
 'materials':[
 {'name':'Aged bronze','pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicFactor':.67,'roughnessFactor':.65}},
 {'name':'Slate engraved dial','pbrMetallicRoughness':{'baseColorTexture':{'index':1},'metallicFactor':.06,'roughnessFactor':.73}},
 {'name':'Steel and weighted bronze needle','pbrMetallicRoughness':{'metallicFactor':.31,'roughnessFactor':.53}},
 {'name':'Thin protective glass','pbrMetallicRoughness':{'baseColorFactor':[.89,.946,1,.065],'metallicFactor':0,'roughnessFactor':.15},'alphaMode':'BLEND','doubleSided':True}],
 'meshes':[],'accessors':[],'bufferViews':[],'buffers':[],'images':[],'textures':[],
 'samplers':[{'minFilter':9987,'magFilter':9729,'wrapS':10497,'wrapT':10497},{'minFilter':9987,'magFilter':9729,'wrapS':33071,'wrapT':33071}]}
blob=bytearray()
def put(b,target=None):
 blob.extend(bytes(-len(blob)%4));i=len(D['bufferViews']);v={'buffer':0,'byteOffset':len(blob),'byteLength':len(b)}
 if target:v['target']=target
 D['bufferViews'].append(v);blob.extend(b);return i
def attrib(a,cs,typ,t,**extra):
 i=len(D['accessors']);D['accessors'].append(dict(bufferView=put(a.tobytes(),t),componentType=cs,type=typ,count=len(a),**extra));return i
stock={}
for obj in parts:
 p=np.asarray(obj.v,'<f4');n=np.asarray(obj.n,'<f4');t=np.asarray(obj.t,'<u2');c=np.round(np.clip(np.c_[obj.c,np.ones(len(p))],0,1)*255).astype('u1')
 a=np.linalg.norm(np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]]),axis=1)
 assert a.min()>1e-12 and len(p)<65536 and np.max(abs(np.linalg.norm(n,axis=-1)-1))<1e-5
 lo=p.min(0).tolist();hi=p.max(0).tolist();attr=dict(POSITION=attrib(p,5126,'VEC3',34962,min=lo,max=hi),NORMAL=attrib(n,5126,'VEC3',34962))
 if obj.mat in [0,1]:attr['TEXCOORD_0']=attrib(np.asarray(obj.uv,'<f4'),5126,'VEC2',34962)
 if obj.mat!=3:attr['COLOR_0']=attrib(c,5121,'VEC4',34962,normalized=True)
 D['meshes'].append({'name':obj.name,'primitives':[{'attributes':attr,'indices':attrib(t.ravel(),5123,'SCALAR',34963),'material':obj.mat}]})
 stock[obj.name]=dict(tris=len(t),verts=len(p),min=lo,max=hi)
for k,(name,img,quality) in enumerate([('Brushed Lathe Brass',metal(),89),('Engraved Cold Dial',card(),92)]):
 fp=io.BytesIO();img.save(fp,format='JPEG',quality=quality,subsampling=0,optimize=True)
 D['images'].append(dict(bufferView=put(fp.getvalue()),mimeType='image/jpeg',name=name));D['textures'].append(dict(source=k,sampler=k))
blob.extend(bytes(-len(blob)%4));D['buffers']=[dict(byteLength=len(blob))]
j=json.dumps(D,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
data=struct.pack('<4sII',b'glTF',2,len(blob)+len(j)+28)+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(blob),b'BIN\0')+blob
Path('model.glb').write_bytes(data)
d=dict(sourceSHA='0c698bada552a02286339072c56b4f6d2ac398d5e1d5882ee2591db4f3c0471f',sha256=hashlib.sha256(data).hexdigest(),bytes=len(data),triangles=sum(x['tris'] for x in stock.values()),primitives=5,parts=stock,seat=SEAT,pivot=PIVOT,dialY=DY,lensY=LENS)
Path('build-proof.json').write_text(json.dumps(d,indent=2)+'\n')

