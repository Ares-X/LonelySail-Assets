"""Rebuild exact V1 silhouette as coherent timber construction (one game draw by default)."""
import argparse,hashlib,io,json,math,struct
from pathlib import Path
import numpy as np
from PIL import Image

A=argparse.ArgumentParser();A.add_argument('--input',default='input-model.glb');A.add_argument('--out',default='model.glb');A.add_argument('--sections',action='store_true');a=A.parse_args()
SOURCE='1450d70c469a58413045d056a68201172d988766b7a4a982597547b040c59e41'
raw=Path(a.input).read_bytes();assert hashlib.sha256(raw).hexdigest()==SOURCE
YAW=.25985014
C,S=np.cos(YAW),np.sin(YAW)
deckY=-.1128
deckMinZ,deckMaxZ=-.4616,.4609
deckHalfWidth=.178
stockThickness=.0145
baseY=-.21572876
piles=[-.431,-.206,.013,.215,.438]
railZ=[-.397,-.112,.169,.425]
railX=-.145
water=-.170
rng=np.random.default_rng(61384)
parts={}
def world(v):
 x,y,z=v;return (C*x+S*z,y,-S*x+C*z)
def color(v):return np.asarray(v,float)
def glrgb(v):
 c=np.clip(v,.030,.93)
 return np.uint8(np.rint(np.where(c<.04045,c/12.92,((c+.055)/1.055)**2.4)*255))
def append(category, vertices, triangles, uv, col):
 if category not in parts:parts[category]=[[],[],[],[],[]]
 V,N,F,U,K=parts[category]
 # Author exact normals for every beveled / rounded face. Weld for smooth
 # tube normals at mesh construction; no baked lighting in albedo.
 vs=np.asarray(vertices,float);fs=np.asarray(triangles,int)
 base=len(V);V.extend(world(q) for q in vs);F.extend(tuple(q+base) for q in fs);U.extend(uv)
 if np.array(col).shape==(3,):K.extend([col]*len(vs))
 else:
  assert len(col)==len(vs);K.extend(col)
 xx=vs[fs];fn=np.cross(xx[:,1]-xx[:,0],xx[:,2]-xx[:,0]);vsn=np.zeros_like(vs)
 for k in range(3):np.add.at(vsn,fs[:,k],fn)
 nn=np.linalg.norm(vsn,axis=1);assert nn.min()>1.e-10
 N.extend(world(x) for x in (vsn/nn[:,None]))
def face(part,pts,normal,uv,col):
 pts=np.asarray(pts);normal=np.asarray(normal)
 if np.dot(np.cross(pts[1]-pts[0],pts[2]-pts[0]),normal)<0:
  pts=pts[::-1];uv=uv[::-1]
  if len(np.shape(col))==2:col=col[::-1]
 append(part,pts,[(0,i,i+1)for i in range(1,len(pts)-1)],uv,col)
def timber(part,center,span,col,grain='x',angle=0.,bevel=.0021,phase=.0):
 """Eight-corner solid member with true compressed bevels; top face remains flat."""
 w,h,l=np.array(span)/2
 b=min(bevel,w*.36,l*.36,h*.67)
 rx=[(1,-1+b/l),(1,1-b/l),(1-b/w,1),(-1+b/w,1),(-1,1-b/l),(-1,-1+b/l),(-1+b/w,-1),(1-b/w,-1)]
 C,S=math.cos(angle),math.sin(angle)
 def pts(d,y):
  ans=[]
  for X,Z in rx:
   x=X*(w-d);z=Z*(l-d)
   ans.append((center[0]+C*x+S*z,center[1]+y,center[2]-S*x+C*z))
  return ans
 rr=[pts(b,-h),pts(0,-h+b),pts(0,h-b),pts(b,h)]
 base=np.asarray(col)
 def uvs(pts):
  ans=[]
  for X,Y,Z in pts:
   u=(X-center[0])/(2*w)+.5 if grain=='x' else (Z-center[2])/(2*l)+.5
   v=0.117+(Z-center[2])/(2*l)*.106 if grain=='x' else 0.117+(X-center[0])/(2*w)*.106
   ans.append((u*.75+.125+phase*.105,v+phase*.64))
  return ans
 for j in range(3):
  for i in range(8):
   k=(i+1)%8;a,b,c,d=rr[j][i],rr[j][k],rr[j+1][k],rr[j+1][i]
   n=(.5*(a[0]+b[0])-center[0],0,.5*(a[2]+b[2])-center[2])
   cols=base*(.80 if j==0 else 1.025 if j==2 else .87)
   face(part,[a,b,c,d],n,uvs([a,b,c,d]),cols)
 face(part,rr[0],(0,-1,0),uvs(rr[0]),base*.70)
 face(part,rr[3],(0,1,0),uvs(rr[3]),base)
def upright(part,x,z,ys,rs,col,steps=12,salt=False,mat='wood',dim=1.):
    v=[];f=[];u=[];colors=[]
    phase=rng.uniform(0,1)
    pulse=np.array([1+.057*np.sin(6.283*i*3/steps+phase*6.28)+.024*np.cos(6.283*i*5/steps+phase) for i in range(steps)])
    for k,(y,r) in enumerate(zip(ys,rs)):
        h=(y-ys[0])/max(.001,ys[-1]-ys[0])
        for i in range(steps):
            t=2*np.pi*i/steps;r0=r*pulse[i]*dim
            v.append((x+np.cos(t)*r0+.0008*h,y,z+np.sin(t)*r0+.0008*h))
            u.append((.09+.84*h,.059+.66*i/steps) if mat=='wood' else (.97,.96))
            if salt:
                edge=np.clip((y-water+.011)/.033,0,1)
                damp=np.clip(.75+.25*np.sin(t*2+phase*4),0,1)
                base=np.asarray(col)*(.48+.52*edge)
                base+=np.array([.035,.048,.020])*(1-edge)*damp
            else:base=np.asarray(col)*(1.04 if k==len(ys)-1 else .96)
            colors.append(base)
    for k in range(len(ys)-1):
        for i in range(steps):
            a=k*steps+i;b=k*steps+(i+1)%steps
            f.extend(((a,a+steps,b+steps),(a,b+steps,b)))
    for i in range(1,steps-1):
        hi=(len(ys)-1)*steps
        f.extend(((0,i,i+1),(hi,hi+i+1,hi+i)))
    append(part,v,f,u,colors)
def rope(part,points,radius,col,n=6):
    pts=np.array(points,float);v=[];u=[];cols=[];f=[]
    dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
    for j,p in enumerate(pts):
        tangent=pts[min(len(pts)-1,j+1)]-pts[max(0,j-1)];tangent/=np.linalg.norm(tangent)
        up=np.array([1.,0,0])if abs(tangent[0])<.89 else np.array([0,1.,0])
        x=np.cross(tangent,up);x/=np.linalg.norm(x);y=np.cross(tangent,x)
        for i in range(n):
            t=2*np.pi*i/n
            v.append(p+radius*(x*np.cos(t)+y*np.sin(t)))
            u.append((.08+(dist[j]*3.65)%0.79,.06+(i/n)*.51))
            cols.append(np.asarray(col)*(.84+.18*(.5+.5*np.cos(t*3+dist[j]*440))))
    for j in range(len(pts)-1):
        for i in range(n):
            a=j*n+i;b=j*n+(i+1)%n
            f += [(a,b,b+n),(a,b+n,a+n)]
    # Endpoints enter the anchored coils/posts, leaving no exposed hole.
    append(part,v,f,u,cols)
hangerContacts=[]
wood=np.array([.465,.420,.354]);tar=np.array([.242,.197,.147]);rpe=np.array([.535,.446,.338]);iron=np.array([.252,.231,.198])
# Built from 30 separate contiguous-over-proxy planks, staggered wear and
# genuine narrow deck joints. The central walking face is exactly level.
count=30
seams=[];flatLimits=[]
step=(deckMaxZ-deckMinZ)/count
widths=(1+.15*np.sin(np.arange(count)*2.9)+.070*np.sin(np.arange(count)*.76+.60))
edges=np.r_[deckMinZ,deckMinZ+np.cumsum(widths)*(deckMaxZ-deckMinZ)/widths.sum()]
for i in range(count):
    left=edges[i];right=edges[i+1];halfGap=0.0 if i in (0,count-1) else rng.uniform(.00055,.00118)
    seams.append((left+halfGap,right-halfGap))
    x=rng.uniform(-.00048,.00048);y=deckY-stockThickness/2
    z=.5*(left+right);grain=rng.uniform(-.037,.041)
    patch=(.018*np.sin(i*1.52)+.010*np.sin(i*.44-1))
    weather=wood+grain+patch+(rng.random()*.033)*np.array([.82,.46,.20])
    phase, bev = rng.random(), rng.uniform(.00063,.00168)
    flatLimits.append((left+halfGap+bev,right-halfGap-bev))
    timber('Deck_A'if i<15 else 'Deck_B',(x,y,z),(2*deckHalfWidth-.0012,stockThickness,right-left-2*halfGap),
      weather,phase=phase,bevel=bev)
# Joists and lower cappings overlap all pile heads and under-deck.
for k,z in enumerate(piles):
    timber('Frame',(0,deckY-.026,z),(.347,.023,.029),wood*.76,phase=.25+k*.099)
    for side in (-1,1):
        x=side*(.155+.0022*np.sin(k*2.4))
        upright('Piles',x,z,[baseY+(.004 if k in (1,3) else 0),water-.003,water+.028,deckY-.0115],
                [.0176,.0180,.0172,.0167],wood*.77,12,True)
        # Connected pin sits on the plank shoulder but remains outside the walk lane.
        upright('Fasteners',x,z,[deckY-.00022,deckY+.00036],[.003,.0028],iron,7,mat='iron')
for side in (-1,1):
    timber('Frame',(side*.145,deckY-.022,0),(.026,.021,.918),tar*1.32,grain='z',phase=.16)
    timber('Edging',(side*.168,deckY-.004,0),(.014,.010,.915),wood*.99,grain='z',phase=.42)
for k,z in enumerate((-.453,.450)):
    timber('Frame',(0,-.1875,z),(.350,.0138,.019),wood*.82,phase=.60+k*.11)
    timber('Frame',(0,deckY-.0243,z),(.353,.0196,.020),wood*.77,phase=.31+k*.5)

# One rope fence and two tall standards exactly on the V1 side. No
# obstruction through the central clearance prism in original units.
heights=[.203,.025,.034,.21536]
ropeY=[-.031,-.032,-.031,-.030]
for i,(z,top,y) in enumerate(zip(railZ,heights,ropeY)):
    big=i in (0,3);rad=.0158 if big else .0144
    upright('Rail',railX,z,[deckY-.006,deckY+.009,deckY+.079,top-.007,top],
      [rad*.99,rad*1.014,rad*.98,rad*.925,rad*.82],wood*.89,14)
    for j,cy in enumerate((y,y+.043 if not big else y+.077)):
        cp=[]
        for k in range(16):
            t=k/15;phi=t*(2*np.pi*2.3)+i*.27;rp=rad+.00115+.00022*np.sin(phi*3)
            cp.append((railX+rp*np.cos(phi),cy-.005+t*.009,z+rp*np.sin(phi)))
        rope('Ropes',cp,.00225,rpe if j else rpe*.93,5)
    # Short, frayed-looking tag end curls away from the walk lane;
    # starts embedded in the knot and falls naturally instead of levitating.
    tail=[]
    for g in range(10):
       t=g/9
       tail.append((railX-rad*.86-.017*t+.004*np.sin(t*4.),y+.008+.008*np.sin(t*2.7)-.020*t,t*0.015+z))
    rope('Ropes',tail,.00186,rpe*.95,5)
    if big:
        # Timber arm and shaped angled support into the pillar. The lamp
        # drops from an actual pinned hook at the arm end, not midair.
        armX=-.067
        timber('Rail',(.5*(railX+armX),top-.028,z),(.089,.0105,.0124),wood*.78,phase=.57)
        aa=np.array((railX,top-.071,z));bb=np.array((armX-.028,top-.029,z))
        nn=np.array([0,0,1.])
        # Beveled slant brace with a sectioned rope-like square cross-section.
        rope('Rail',[aa+.0104*(bb-aa)*i for i in range(97)[::24]],.0052,wood*.83,4)
        cp=[(armX,top-.028,z),(armX+.0012,top-.036,z),(armX-.0009,top-.043,z)]
        rope('Lanterns',cp,.00129,iron,5)
        # Closed oval hanger with no unwelded tube ends. Actual hook passes
        # through the ring's upper volume; lower arc straddles the cap stem.
        cy=top-.046;R=[];V=[];F=[];U=[];N=20;Q=5;rr=.00116
        for i0 in range(N):
          phi=2*np.pi*i0/N;c0,s0=np.cos(phi),np.sin(phi)
          middle=np.array((armX+.0049*c0,cy+.0078*s0,z));R.append(middle)
          direction=np.array((c0,s0,0))
          for j0 in range(Q):
            k0=2*np.pi*j0/Q
            V.append(middle+rr*(np.cos(k0)*direction+np.sin(k0)*np.array((0,0,1.))))
            U.append((.97,.96))
        for x0 in range(N):
          for y0 in range(Q):
            a0=x0*Q+y0;b0=((x0+1)%N)*Q+y0;c0=((x0+1)%N)*Q+(y0+1)%Q;d0=x0*Q+(y0+1)%Q
            F.extend(((a0,b0,c0),(a0,c0,d0)))
        by=top-.077
        def dist_segment(M,A,B):
          A,B=np.asarray(A),np.asarray(B);d=B-A
          t=np.clip(np.dot(M-A,d)/np.dot(d,d),0,1)
          return np.linalg.norm(M-(A+t*d))
        contact=min(dist_segment(v,a,b)for v in R for a,b in zip(cp,cp[1:]))
        capIn=sum(by+.020 < v[1] < by+.030 and np.hypot(v[0]-armX,v[2]-z)<.0055 for v in R)
        assert contact<.00129+rr and capIn>=3,(contact,capIn)
        hangerContacts.append({'stationZ':z,'ringToHookCenterlineM':float(contact),'combinedTubeRadiiM':.00129+rr,'ringNodesInsideCap':int(capIn)})
        append('Lanterns',V,F,U,iron*.89)

        upright('Lanterns',armX,z,[by-.018,by-.014,by-.010],
         [.0130,.0132,.0108],iron,10,mat='iron')
        upright('Lanterns',armX,z,[by+.018,by+.023,by+.028,by+.032],
         [.0084,.0090,.006,.003],iron,10,mat='iron')
        upright('Lanterns',armX,z,[by-.0094,by-.003,by+.011,by+.020],
         [.0097,.0095,.0087,.0080],np.array([.623,.545,.380])*.83,10,mat='iron')
        for k in range(5):
            th=k*2*np.pi/5+.2
            pp=[(armX+rad*np.cos(th),yy,z+rad*np.sin(th)) for yy,rad in [(by-.013,.0114),(by-.003,.0129),(by+.011,.0114),(by+.024,.0079)]]
            rope('Lanterns',pp,.00124,iron,4)
for i in range(3):
    za,zb=railZ[i:i+2];ya,yb=ropeY[i:i+2];pp=[]
    for k in range(21):
        t=k/20;z=za+(zb-za)*t;x=railX+.0118+.003*np.sin(t*np.pi)*(-1)**i
        y=ya+(yb-ya)*t-.040*(1-((math.cosh(1.8*(2*t-1))-1)/(math.cosh(1.8)-1)))
        pp.append((x,y,z))
    rope('Ropes',pp,.00315,rpe*.93,6)
    highA=ya+(.077 if i==0 else .043); highB=yb+(.077 if i==2 else .043)
    drop=(.023,.036,.028)[i]
    pp=[]
    for k in range(18):
        t=k/17;z=za+(zb-za)*t
        x=railX+.0124-.0042*np.sin(t*np.pi)*(1 if i==1 else -.5)
        y=highA+(highB-highA)*t-drop*(1-((math.cosh(2.15*(2*t-1))-1)/(math.cosh(2.15)-1)))
        pp.append((x,y,z))
    rope('Ropes',pp,.00270,rpe*1.03,5)

# 1024×512 shared atlas with lengthwise grain, weather worn knots and
# cleft end-looking highlights. Wood grows along U, which all main beams
# respect; metal uses neutral texels, not fake painted plank grain.
W,H=1024,512
Y,X=np.mgrid[:H,:W];u=X/(W-1);v=Y/(H-1)
warp=v+.014*np.sin(np.pi*1.8*u+3*v)+.0061*np.sin(u*11.1+v*7.9)
knots=np.zeros((H,W));marks=np.zeros((H,W))
for x,y,r in ((.21,.19,.073),(.44,.58,.089),(.74,.31,.093),(.88,.72,.086),(.61,.44,.077),(.28,.76,.065)):
 d=((u-x)/r)**2+((v-y)/.032)**2
 warp+=.0251*np.tanh((v-y)*50)*np.exp(-d*.59)
 rr=np.sqrt(d)
 knots+=.207*np.exp(-d*1.05)+.106*np.exp(-((rr-.93)/.21)**2)
 marks+=.046*np.exp(-((rr-1.36)/.34)**2)*np.maximum(.12,.7+.3*np.cos(u*75.1+v*48.6))

knot=.50+.5*np.sin(warp*314.+2.13*np.sin(u*19.+v*44.))
fr=.5+.5*np.sin(warp*1010+2.9*np.sin(u*57.2+v*61.8))
wet=.5+.5*np.sin(u*16.2+v*12.8)*np.cos(u*7.19+v*21.8)
coarse=.5+.5*np.sin(warp*140.+v*3.5)
scar=np.maximum(0,np.sin(warp*429.+u*6.6)*np.sin(u*19.4+v*111.)-.47)
weather=np.sin(u*28.9+v*23.7)*np.cos(v*61.8-u*18.5)
fleck=np.maximum(0,np.sin(u*105.2-v*145.7)*np.cos(v*185.6+u*98.3)-.37)
saltStreak=(.055*np.maximum(0,np.sin(warp*209.+2*np.sin(u*8.1))*np.sin(u*17.+v*9.)-.26)
           +.038*np.maximum(0,np.sin(u*119.*v+v*91.)*np.cos(v*139.+u*22.)-.40))
grain=np.clip(saltStreak+.759+.083*knot+.083*fr+.058*wet+.060*coarse-.075*scar+.040*weather+.036*fleck-knots+marks+rng.normal(0,.010,knot.shape),.48,1.0)
base=np.stack((grain,grain*.985,grain*.976),2)
base[-20:,:,:]=1.
depth=.0020*knot+.00093*fr-.0034*scar-.0015*knots+.0008*fleck
dy,dx=np.gradient(depth)
normal=np.stack((-dx*1040,dy*585,np.ones_like(dx)),2);normal/=np.linalg.norm(normal,axis=2)[:,:,None]
normal[-20:,:,:]=[0.,0.,1.]
rough=np.clip(.56+.22*wet+.089*knot-.047*scar,.47,.92)
orm=np.stack((np.ones_like(rough),rough,np.zeros_like(rough)),2)
orm[-20:,:,:]=[1.,.8,0.]
def image(A,mode):
 b=io.BytesIO();img=Image.fromarray(np.uint8(np.rint(np.clip(A,0,1)*255)))
 img.save(b,format=mode,**(dict(optimize=True,quality=92,subsampling=0) if mode=='JPEG' else dict(optimize=True)));return b.getvalue()

js={'asset':{'version':'2.0','generator':'LonelySail tideweather modular pier'},'scenes':[{'nodes':[0]}],'scene':0,
 'nodes':[],'meshes':[],'accessors':[],'bufferViews':[],'images':[],'textures':[],
 'samplers':[{'wrapS':10497,'wrapT':33071,'magFilter':9729,'minFilter':9987}]}
bin=bytearray()
def view(p,target=None,stride=None):
    bin.extend(b'\0'*(-len(bin)%4));d=dict(buffer=0,byteOffset=len(bin),byteLength=len(p))
    if target:d['target']=target
    if stride:d['byteStride']=stride
    js['bufferViews'].append(d);bin.extend(p);return len(js['bufferViews'])-1
def acc(p,ty,ct,target,limits=False,norm=False,stride=None):
    d=dict(bufferView=view(p.tobytes(),target,stride),componentType=ct,type=ty,count=len(p))
    if norm:d['normalized']=True
    if limits:d.update(min=p.min(axis=0).tolist(),max=p.max(axis=0).tolist())
    js['accessors'].append(d);return len(js['accessors'])-1
allv=np.concatenate([np.asarray(x[0])for x in parts.values()])
Tc=sum(len(x[2]) for x in parts.values())
assert Tc<8400,Tc
def export_mesh(name,data):
    pos,nr,idx,uv,tint=data
    pos=np.array(pos,dtype='<f4');nr=np.array(nr,dtype='<f4')
    assert len(pos)<65535
    idx=np.asarray(idx,dtype='<u2').ravel()
    uv=np.asarray(uv,dtype='<f4')
    color=np.column_stack((glrgb(np.asarray(tint)),np.full(len(pos),255,dtype=np.uint8)))
    prim={'attributes':{'POSITION':acc(pos,'VEC3',5126,34962,True),'NORMAL':acc(nr,'VEC3',5126,34962),
     'TEXCOORD_0':acc(uv,'VEC2',5126,34962),'COLOR_0':acc(color,'VEC4',5121,34962,norm=True,stride=4)},
        'indices':acc(idx,'SCALAR',5123,34963),'material':0}
    js['meshes'].append({'name':name,'primitives':[prim]})
    return len(js['meshes'])-1
node0=dict(name='TideweatherPier',children=[],extras={'defaultPose':'fixed','normalizedArtUnits':True,
 'axis':'geometry local-z corridor, +0.25985014 Y-up orientation', 'wetLineY':water})
js['nodes']=[node0]
if a.sections:
    for k,g in parts.items():js['nodes'].append(dict(name=k,mesh=export_mesh(k,g)))
else:
    V=[];N=[];F=[];U=[];T=[]
    for v,n,f,u,t in parts.values():
        F.extend(tuple(k+len(V)for k in q)for q in f);V.extend(v);N.extend(n);U.extend(u);T.extend(t)
    js['nodes'].append(dict(name='PierVisual',mesh=export_mesh('Tideweather wood and wrought fittings',(V,N,F,U,T))))
quat=[0,math.sin(YAW/2),0,math.cos(YAW/2)]
js['nodes'].append(dict(name='PierWalkDatum',translation=world((.049,deckY,0)),rotation=quat,
    extras={'halfWidth':.086,'localCenterX':.049,'zMin':deckMinZ+.001,'zMax':deckMaxZ-.001,'maxPlankGap':max(y[0]-x[1] for x,y in zip(flatLimits,flatLimits[1:])),
            'deckY':deckY,'sourcePlanYaw':YAW,'units':'normalized source', 'walkThroughSceneNotIntegrated':True}))
for name,z in [('PierSocket_Start',deckMinZ),('PierSocket_End',deckMaxZ)]:
    js['nodes'].append(dict(name=name,translation=world((0,deckY,z)),rotation=quat))
for name,z in [('PierLanternAnchor_Start',railZ[0]),('PierLanternAnchor_End',railZ[-1])]:
    jy=heights[0] if z<0 else heights[-1]
    js['nodes'].append(dict(name=name,translation=world((-.067,jy-.079,z))))
node0['children']=list(range(1,len(js['nodes'])))
for k,content,mime in [('Weathered pine length grain',image(base,'JPEG'),'image/jpeg'),('Native cracks and knots',image(normal*.5+.5,'PNG'),'image/png'),('Damp timber roughness',image(orm,'JPEG'),'image/jpeg')]:
    js['images'].append(dict(name=k,bufferView=view(content),mimeType=mime))
    js['textures'].append(dict(source=len(js['images'])-1,sampler=0))
js['materials']=[{'name':'Salt-soaked timber, hemp and dull wrought fittings','pbrMetallicRoughness':{
 'baseColorTexture':{'index':0},'baseColorFactor':[1,1,1,1], 'roughnessFactor':.94,'metallicFactor':0,
 'metallicRoughnessTexture':{'index':2}},'normalTexture':{'index':1,'scale':.56}}]
bin.extend(b'\0'*(-len(bin)%4));js['buffers']=[dict(byteLength=len(bin))]
j=json.dumps(js,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
out=struct.pack('<4sII',b'glTF',2,28+len(j)+len(bin))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(bin),b'BIN\0')+bin
Path(a.out).write_bytes(out)
print(json.dumps(dict(sourceSHA=SOURCE,sha=hashlib.sha256(out).hexdigest(),sourceBytes=len(raw),bytes=len(out),
sourceTriangles=1980032,triangles=Tc,meshes=len(js['meshes']),bounds=[allv.min(0).tolist(),allv.max(0).tolist()],
sourceLocalDeckApprox=[-.17806675,-.46177155,.17919354,.46113348],deck=dict(y=deckY,width=deckHalfWidth*2,z=[deckMinZ,deckMaxZ],
 postsPerSide=len(piles),railPosts=len(railZ),lanterns=2,stockCount=count,ropeRows=2,endOpeningY=[-.1806,deckY-.0341],tileGap=max(y[0]-x[1] for x,y in zip(seams,seams[1:])),
 centerWidth=.172,maxFlatGap=max(y[0]-x[1] for x,y in zip(flatLimits,flatLimits[1:]))),usableSections=list(parts),hangerContacts=hangerContacts),indent=2))
