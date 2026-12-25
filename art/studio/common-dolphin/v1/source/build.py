"""Build the short-beaked common dolphin (Delphinus delphis) of LonelySail from measurements.

    uv run --python 3.12 --with numpy==2.2.6 --with pillow==11.3.0 build.py <out.glb>

No sculpt and no photograph goes in. The trunk is lofted through sections (back, keel, breadth and the height of the
widest line at each station), the fins are lofted aerofoils that grow out of its skin, and the hourglass of the flank is
painted from curves in side view. The frame is that of the humpback, so the game bends both by one spine: head to +z,
back to +y, 15 units from snout to notch, which the game scales to an animal of about 2.1 m. _FIN says how far a vertex
belongs to a flipper; the sign of x tells port from starboard.
"""
import hashlib, io, json, os, struct, sys
import numpy as np
from PIL import Image

HALF=np.pi/2
def curve(points):
    """A smooth curve through (x, y...) points that does not overshoot between them (monotone cubic)."""
    p=np.array(sorted(points),float); x=p[:,0]; Y=p[:,1:]; h=np.diff(x)[:,None]; d=np.diff(Y,axis=0)/h
    m=np.zeros_like(Y); m[0]=d[0]; m[-1]=d[-1]
    a,b=d[:-1],d[1:]; w1=2*h[1:]+h[:-1]; w2=h[1:]+2*h[:-1]
    with np.errstate(divide='ignore',invalid='ignore'): m[1:-1]=np.where(a*b>0,(w1+w2)/(w1/a+w2/b),0)
    def at(q):
        q=np.clip(np.asarray(q,float),x[0],x[-1]); i=np.clip(np.searchsorted(x,q,'right')-1,0,len(x)-2)
        t=((q-x[i])/(x[i+1]-x[i]))[...,None]; H=(x[i+1]-x[i])[...,None]
        r=(1+2*t)*(1-t)**2*Y[i]+t*(1-t)**2*H*m[i]+t*t*(3-2*t)*Y[i+1]+t*t*(t-1)*H*m[i+1]
        return r[...,0] if Y.shape[1]==1 else r
    return at
def smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)

# ---- trunk ------------------------------------------------------------------------------------------------------------
# station: back, keel, half breadth, height of the widest line, fullness above and below it (2 is an ellipse)
trunk=curve([
 (7.02,-.385,-.425,.03,-.405,2,2),(6.985,-.32,-.475,.10,-.40,2,2),(6.88,-.285,-.52,.145,-.40,2.1,2.1),(6.6,-.25,-.575,.185,-.41,2.2,2.2),
 (6.3,-.215,-.63,.225,-.42,2.2,2.2),(6.12,-.165,-.675,.275,-.42,2.1,2.2),(6.02,-.06,-.71,.335,-.40,2,2.2),(5.86,.175,-.755,.445,-.34,2,2.2),
 (5.6,.43,-.81,.575,-.27,2.05,2.2),(5.2,.645,-.875,.71,-.20,2.05,2.2),(4.7,.82,-.945,.83,-.14,2.05,2.2),(4.0,.985,-1.03,.95,-.08,2,2.2),
 (3.0,1.14,-1.13,1.06,-.04,2,2.15),(1.8,1.24,-1.19,1.12,0,2,2.1),(.6,1.24,-1.16,1.09,.02,2,2.05),(-.8,1.13,-1.04,.95,.04,1.95,2),
 (-2.2,.93,-.85,.725,.05,1.85,1.9),(-3.5,.70,-.65,.49,.04,1.75,1.8),(-4.7,.50,-.47,.31,.03,1.65,1.7),(-5.7,.36,-.34,.205,.02,1.6,1.6),
 (-6.5,.255,-.235,.155,.01,1.7,1.7),(-7.1,.155,-.145,.13,.005,2,2),(-7.55,.05,-.05,.09,0,2,2),(-7.62,.01,-.01,.03,0,2,2)])
def skin(z,a,bump=True):
    """The point of the trunk at station z and angle a: -pi/2 on the keel, 0 on the widest line, pi/2 on the back."""
    z,a=np.broadcast_arrays(np.asarray(z,float),np.asarray(a,float)); s=trunk(z)
    up=np.sin(a)>=0; e=2/np.where(up,s[...,4],s[...,5])
    c,k=np.abs(np.cos(a)),np.abs(np.sin(a))
    x=s[...,2]*c**e*np.sign(np.cos(a)); y=s[...,3]+np.where(up,s[...,0]-s[...,3],s[...,1]-s[...,3])*k**e
    if bump:
        # The lids stand a little proud; the mouth is a fold that runs up toward them.
        r=np.hypot((z-EYE[1])/1.25,y-EYE[0]); swell=.035*np.exp(-(r/.15)**2)
        fold=-.022*np.exp(-((y-mouth(z))/.030)**2)*smooth(5.18,5.36,z)*smooth(7.0,6.9,z)
        grow=1+(swell+fold)/np.maximum(np.hypot(x,y-s[...,3]),.08); x=x*grow; y=s[...,3]+(y-s[...,3])*grow
    return np.stack([x,y,z],-1)
EYE=(-.155,4.93)
mouth=curve([(5.1,-.375),(5.35,-.455),(5.7,-.50),(6.1,-.475),(6.6,-.43),(7.02,-.41)])
def skin_normal(z,a):
    h=1e-3; u=skin(z+h,a,False)-skin(z-h,a,False); v=skin(z,np.asarray(a)+h,False)-skin(z,np.asarray(a)-h,False)
    n=np.cross(u,v); n/=np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-12); p=skin(z,a,False)
    out=p-np.stack([0*p[...,0],trunk(z)[...,3],p[...,2]],-1)
    return n*np.where((n*out).sum(-1,keepdims=True)<0,-1,1)

verts,norms,uvs,fins,tris=[],[],[],[],[]
def add(P,N,UV,F,T):
    base=sum(len(v) for v in verts); verts.append(P.reshape(-1,3)); norms.append(N.reshape(-1,3)); uvs.append(UV.reshape(-1,2)); fins.append(np.broadcast_to(F,P.shape[:-1]).reshape(-1)); tris.append(np.asarray(T)+base)
def sheet(rows,cols,closed):
    """Triangles of a grid of rings."""
    T=[]
    for i in range(rows-1):
        for j in range(cols if closed else cols-1):
            a,b,c,d=i*cols+j,i*cols+(j+1)%cols,(i+1)*cols+(j+1)%cols,(i+1)*cols+j; T+=[(a,b,c),(a,c,d)]
    return np.array(T)
def mesh_normals(P,T):
    n=np.zeros_like(P); f=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]])
    for k in range(3): np.add.at(n,T[:,k],f)
    return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)

# Closer rings over the beak, the crease and the eye. The two flanks share one painting, so v runs keel to back on both.
stations=np.unique(np.concatenate([np.linspace(-7.62,-5,16),np.linspace(-5,4.2,37),np.linspace(4.2,5.6,17),np.linspace(5.6,6.3,15),np.linspace(6.3,6.85,8),np.array([6.92,6.97,7.0,7.02])]))
AROUND=44; ring=np.arange(AROUND)*2*np.pi/AROUND-HALF
P=skin(stations[:,None],ring[None,:]); P[[0,-1]]=P[[0,-1]].mean(1,keepdims=True); folded=np.arcsin(np.clip(np.sin(ring),-1,1))
BODY=.70   # share of the painting's height the trunk takes; the fins lie above it
U=(stations+8)/15.2; UV=np.stack(np.broadcast_arrays(U[:,None],BODY*(folded[None,:]/np.pi+.5)),-1)
T=sheet(len(stations),AROUND,True); N=mesh_normals(P.reshape(-1,3),T)
if (N.reshape(P.shape)[40]*(P[40]-P[40].mean(0))).sum()<0: T=T[:,::-1]; N=-N
add(P,N,UV,0.,T)

# ---- fins -------------------------------------------------------------------------------------------------------------
def foil(n):
    """Loop round an aerofoil from the trailing edge over one face and back: place along the chord, half thickness."""
    t=np.arange(n)*2*np.pi/n; c=.5*(1+np.cos(t)); y=2.9*(.2969*np.sqrt(c)-.126*c-.3516*c**2+.2843*c**3-.1015*c**4)
    return c,np.sign(np.sin(t))*np.maximum(y,.018)*(np.abs(np.sin(t))>1e-6)
def fin(sections,across,foot,patch,weight,n=26):
    """Loft a fin through sections (leading edge, trailing edge, half thickness), grown out of the skin.

    across: the way its faces look. foot(c,t,grow): where the loop lies on the skin, and the skin's normal there.
    """
    c,t=foil(n); lead,trail,thick=sections
    body=lead[:,None]*(1-c[None,:,None])+trail[:,None]*c[None,:,None]+across*(thick[:,None]*t[None,:])[...,None]
    rows=[]; grown=[]
    for reach,grow in [(0,1.42),(.10,1.20),(.32,1.07),(.68,1.015)]:       # the fillet at the root
        on,out=foot(c,t,grow); k=reach**1.5; rows.append((on-.035*out)*(1-k)+body[0]*k); grown.append(out)
    Q=np.concatenate([np.array(rows),body]); Tn=sheet(len(Q),n,True); M=mesh_normals(Q.reshape(-1,3),Tn).reshape(Q.shape)
    centre=Q.mean(1,keepdims=True)
    if ((Q[6]-centre[6])*M[6]).sum()<0: Tn=Tn[:,::-1]; M=-M
    for k,share in enumerate([1,.72,.40,.12]): M[k]=M[k]*(1-share)+grown[k]*share
    M/=np.linalg.norm(M,axis=-1,keepdims=True)
    k=np.concatenate([np.array([0,.02,.05,.09]),np.linspace(.12,1,len(lead))]); u0,u1=patch
    V=np.stack(np.broadcast_arrays(u0+(u1-u0)*(.04+.92*c[None,:]),BODY+.02+(.96-BODY)*k[:,None]),-1)
    F=np.concatenate([np.array([0,.05,.15,.30]),smooth(-.35,.45,np.linspace(0,1,len(lead)))])[:,None] if weight else 0.
    # Close the tip.
    tip=len(Q)-1; q=Q.shape[0]*n; Pq=np.concatenate([Q.reshape(-1,3),Q[tip].mean(0)[None]]); Mq=np.concatenate([M.reshape(-1,3),(Q[tip].mean(0)-Q[tip-1].mean(0))[None]]); Mq[-1]/=np.linalg.norm(Mq[-1])
    cap=[(tip*n+j,tip*n+(j+1)%n,q) for j in range(n)]; cap=np.array(cap); 
    if np.dot(np.cross(Pq[cap[2,1]]-Pq[cap[2,0]],Pq[q]-Pq[cap[2,0]]),Mq[-1])<0: cap=cap[:,::-1]
    # The caps above follow their own test; the sheet's winding is set by its normals.
    Vq=np.concatenate([V.reshape(-1,2),V[tip].mean(0)[None]]); Fq=np.concatenate([np.broadcast_to(F,Q.shape[:2]).reshape(-1),[1. if weight else 0.]])
    add(Pq,Mq,Vq,Fq,np.concatenate([Tn,cap]))
def outline(lead,trail,thick,count,ease=1.25):
    s=1-(1-np.linspace(0,1,count))**ease; return s,curve(lead)(s),curve(trail)(s),curve(thick)(s)

# Dorsal: tall, swept, its trailing edge hollow, the tip hooked.
s,le,te,th=outline([(0,.52,1.18),(.25,-.02,1.62),(.5,-.52,2.08),(.75,-1.17,2.46),(.92,-1.67,2.64),(1,-1.98,2.67)],
                   [(0,-1.42,1.02),(.25,-1.36,1.42),(.5,-1.38,1.87),(.75,-1.60,2.28),(.92,-1.88,2.56),(1,-2.05,2.645)],
                   [(0,.125),(.5,.075),(.85,.035),(1,.012)],15)
at=lambda q:np.stack([0*s,q[:,1],q[:,0]],-1)
def foot(c,t,grow):
    z=-.45+(.99*(1-c)-.99*c)*(1+.6*(grow-1)); a=HALF-(t*.125*grow+.10*np.sign(t)*(grow-1))/np.maximum(trunk(z)[:,2],.2)
    return skin(z,a,False),skin_normal(z,a)
fin((at(le),at(te),th),np.array([1.,0,0]),foot,(.02,.24),False)
# Flippers: from low on the shoulder, out, down and back.
for side in (1,-1):
    s,le,te,th=outline([(0,.86,-.86,3.42),(.25,1.15,-1.13,3.18),(.5,1.45,-1.38,2.75),(.75,1.70,-1.58,2.16),(.92,1.83,-1.68,1.66),(1,1.86,-1.71,1.42)],
                       [(0,.80,-.88,2.36),(.25,1.08,-1.14,2.18),(.5,1.37,-1.38,1.98),(.75,1.64,-1.57,1.72),(.92,1.80,-1.67,1.47),(1,1.85,-1.705,1.36)],
                       [(0,.115),(.5,.075),(.85,.035),(1,.012)],14)
    flip=np.array([side,1,1.])
    def foot(c,t,grow):
        z=2.89+(.53*(1-c)-.53*c)*(1+.35*(grow-1)); a=-.86+t*.115*grow/1.05
        return skin(z,a,False)*flip,skin_normal(z,a)*flip
    n=np.array([.62,.78,0]); fin((le*flip,te*flip,th),n*flip,foot,(.27,.49),True)
# Flukes: one blade from tip to tip through the end of the tail, a notch in the middle of its trailing edge.
half=1.78; w=np.sin(np.linspace(-HALF,HALF,41)); c,t=foil(26); k=np.abs(w)
lead=curve([(0,-6.42),(.1,-6.50),(.3,-6.80),(.55,-7.24),(.8,-7.78),(.94,-8.16),(1,-8.38)])(k)
trail=curve([(0,-7.86),(.045,-7.96),(.14,-8.08),(.35,-8.06),(.6,-8.08),(.85,-8.28),(1,-8.42)])(k)
thick=curve([(0,.15),(.12,.115),(.4,.07),(.8,.03),(1,.008)])(k)
Q=np.stack(np.broadcast_arrays((half*w)[:,None],(-.05*k**2)[:,None]+thick[:,None]*t[None],lead[:,None]*(1-c[None])+trail[:,None]*c[None]),-1)
T=sheet(41,26,True); M=mesh_normals(Q.reshape(-1,3),T)
if M.reshape(Q.shape)[20,6,1]*t[6]<0: T=T[:,::-1]; M=-M
V=np.stack(np.broadcast_arrays(.52+.44*(.02+.96*c[None]),BODY+.02+(.96-BODY)*k[:,None]),-1); add(Q,M,V,0.,T)

P=np.concatenate(verts); N=np.concatenate(norms); UV=np.concatenate(uvs); F=np.concatenate(fins); I=np.concatenate(tris)
# Drop what has no area, then make every face look the way its normals do.
f=np.cross(P[I[:,1]]-P[I[:,0]],P[I[:,2]]-P[I[:,0]]); I=I[np.linalg.norm(f,axis=1)>1e-7]
f=np.cross(P[I[:,1]]-P[I[:,0]],P[I[:,2]]-P[I[:,0]]); back=(f*N[I].sum(1)).sum(1)<0; print('turned',back.sum(),'of',len(I)); I[back]=I[back][:,::-1]

# ---- paint ------------------------------------------------------------------------------------------------------------
W,H=2048,1024; rng=np.random.default_rng(1758)
def noise(shape,cells,seed):
    g=np.random.default_rng(seed).random((cells[1]+3,cells[0]+3)); y=np.linspace(0,cells[1],shape[0]); x=np.linspace(0,cells[0],shape[1])
    i,j=y.astype(int),x.astype(int); f,g2=(y-i)[:,None],(x-j)[None]; f=f*f*(3-2*f); g2=g2*g2*(3-2*g2)
    return (g[i][:,j]*(1-f)+g[i+1][:,j]*f)*(1-g2)+(g[i][:,j+1]*(1-f)+g[i+1][:,j+1]*f)*g2
u=(np.arange(W)+.5)/W; v=1-(np.arange(H)+.5)/H     # v up; the image is written from the top
z=np.broadcast_to(u*15.2-8,(H,W)); a=np.clip(v[:,None]/BODY-.5,-.5,.5)*np.pi*np.ones((1,W))
p=skin(np.clip(z,-7.62,7.02),a,False); y=p[...,1]
wide=noise((H,W),(26,9),1)-.5; fine=noise((H,W),(150,60),2)-.5; grain=noise((H,W),(700,340),3)-.5; brush=noise((H,W),(40,220),4)-.5
rgb=lambda *c:np.array(c,float)/255
def lay(under,colour,cover): return under*(1-cover[...,None])+colour*cover[...,None]
cape,flank,sand,white,dark=rgb(43,41,43),rgb(120,122,123),rgb(181,157,115),rgb(208,205,197),rgb(23,22,24)
# Belly first; the sand of the chest and the grey of the tail stock over it; the cape last, down to a point under the fin.
ink=np.ones((H,W,3))*white
low=curve([(-7.6,-.60),(-5,-.55),(-3.6,-.47),(-2.2,-.52),(-.8,-.62),(.6,-.66),(2.4,-.62),(3.6,-.54),(4.6,-.50),(5.6,-.55),(7,-.6)])(z)
ink=lay(ink,sand,smooth(low-.24,low+.30,y+.10*wide)*smooth(-1.6,.2,z)*smooth(5.7,4.6,z)*(.92+.3*brush))
ink=lay(ink,sand*.35+white*.65,smooth(4.5,5.4,z)*smooth(-.75,-.45,y)*.6)
rear=smooth(.75,-.85,z+1.15*(y+.30)+.10*wide+.05*fine); keel=curve([(-7.6,-1),(-4.6,-.62),(-3.4,-.50),(-2,-.62),(-.4,-.86),(1,-1.0),(7,-1)])(z)
ink=lay(ink,flank*(1+.10*brush[...,None]),rear*smooth(keel-.10,keel+.16,y+.07*wide))
edge=curve([(-7.6,.02),(-6.2,.06),(-5,.20),(-3.8,.30),(-2.7,.23),(-1.8,.02),(-1.15,-.26),(-.72,-.50),(-.25,-.38),(.45,.02),(1.3,.33),(2.3,.50),(3.3,.53),(4.2,.44),(4.8,.30),(5.3,.16),(5.75,.02),(6.05,-.17),(7,-.36)])(z)
soft=curve([(-7.6,.32),(-4,.29),(-2.4,.21),(-1,.12),(.5,.11),(3,.12),(4.6,.09),(7,.05)])(z)
over=smooth(edge-soft,edge+soft,y+.045*wide+.030*fine)
ink=lay(ink,cape*(1+.16*wide[...,None]+.10*brush[...,None]),over)
# A paler bloom where the cape meets the sand, and the back almost black along the ridge.
ink=lay(ink,rgb(96,90,84),.35*np.exp(-((y-edge-.10)/.13)**2)*smooth(.2,1.4,z)*smooth(5,4.2,z))
ink=lay(ink,dark,.55*smooth(.62,1.0,(y-trunk(np.clip(z,-7.62,7.02))[...,3])/np.maximum(trunk(np.clip(z,-7.62,7.02))[...,0]-trunk(np.clip(z,-7.62,7.02))[...,3],.01)))
ink=lay(ink,cape,.85*smooth(-5.9,-7.0,z))
# Head: the eye in its black patch, the thin line from it to the crease, the lips, the dark beak, the stripe to the flipper.
near=lambda q,width:np.exp(-(q/width)**2)
line=curve([(4.93,-.155),(5.35,-.10),(5.75,-.13),(6.05,-.21)])(z); ink=lay(ink,dark,.80*near(y-line,.050)*smooth(4.95,5.1,z)*smooth(6.12,6.0,z))
ink=lay(ink,rgb(150,146,136),.45*near(y-line-.13,.055)*smooth(4.95,5.3,z)*smooth(6.0,5.75,z))
ink=lay(ink,dark,.90*smooth(1.25,.75,np.hypot((z-EYE[1]-.02)/.21,(y-EYE[0])/.125)+.25*fine))
ink=lay(ink,rgb(128,124,120),.62*smooth(line-.02,line+.12,y)*smooth(4.75,5.15,z)*(1-over))
stripe=curve([(2.6,-.92),(3.2,-.84),(3.9,-.71),(4.6,-.61),(5.4,-.60),(6.1,-.62)])(z); ink=lay(ink,rgb(92,89,88),.72*smooth(.115,.045,np.abs(y-stripe)+.05*wide)*smooth(2.7,3.0,z)*smooth(6.15,5.7,z))
beak=smooth(5.98,6.16,z+.12*(y+.4)); lips=mouth(np.clip(z,5.1,7.02))
ink=lay(ink,cape*.72,beak*smooth(lips-.03,lips+.02,y)); ink=lay(ink,rgb(104,100,98),beak*.8*smooth(lips+.01,lips-.03,y)*smooth(lips-.26,lips-.08,y)); ink=lay(ink,cape*.8,smooth(6.72,6.93,z))
ink=lay(ink,rgb(18,17,18),.92*near(y-lips,.020)*smooth(5.12,5.3,z))
# Blowhole: a crescent on the crown, its horns forward.
q=np.hypot(p[...,0]/.20,(z-4.72)/.17); ink=lay(ink,rgb(14,13,14),(y>0)*.92*near(q-1,.20)*smooth(4.74,4.66,z)*(p[...,0]<.21))
eye=np.hypot((z-EYE[1])/1.15,y-EYE[0]); ink=lay(ink,rgb(120,112,104),.13*near(eye-.078,.014)); ink=lay(ink,rgb(9,8,9),smooth(.068,.055,eye))
# Fins, on their own strip: chord across, root to tip upward.
s=np.clip((v[:,None]-BODY-.02)/(.96-BODY),0,1)*np.ones((1,W)); strip=v[:,None]*np.ones((1,W))>BODY+.006
def blade(u0,u1,root,middle,edgeing):
    cc=np.clip(((u-u0)/(u1-u0)-.04)/.92,0,1)[None]*np.ones((H,1)); here=strip&(u[None]>=u0-.012)&(u[None]<=u1+.012)
    c=np.ones((H,W,3))*dark*1.25; c=lay(c,middle,edgeing*smooth(.10,.38,cc)*smooth(.95,.62,cc)*smooth(.02,.22,s)*smooth(.92,.55,s)); c=lay(c,root,smooth(.13,.03,s)); return here,c*(1+.10*brush[...,None])
for part in [blade(.02,.24,cape,rgb(104,99,95),.50),blade(.27,.49,rgb(92,89,88),rgb(74,71,71),.5),blade(.52,.96,cape,rgb(76,74,75),.5)]: ink=np.where(part[0][...,None],part[1],ink)
# Old tooth rakes and scuffs, faint, mostly behind the fin.
for _ in range(34):
    u0,v0=rng.uniform(.12,.85),rng.uniform(.22,.95)*BODY; ang=rng.normal(.25,.5); length=rng.uniform(.012,.045); gap=rng.uniform(.0035,.006); faint=rng.uniform(.10,.30)
    for k in range(rng.integers(2,5)):
        du,dv=(u[None]-u0)*np.cos(ang)+(v[:,None]-v0-k*gap)*np.sin(ang)*.5,(v[:,None]-v0-k*gap)*np.cos(ang)*.5-(u[None]-u0)*np.sin(ang)
        ink=lay(ink,rgb(168,164,158),(~strip)*faint*near(dv,.00055)*smooth(length,length*.6,np.abs(du))*(.6+.8*np.abs(grain)))
ink=np.clip(ink*(1+.045*grain[...,None]+.05*fine[...,None]),0,1)
buffer=io.BytesIO(); Image.fromarray(np.round(ink*255).astype('u1')).save(buffer,'JPEG',quality=88,subsampling=0); colour=buffer.getvalue()

# ---- pack -------------------------------------------------------------------------------------------------------------
LIMIT=9.; pos=np.zeros((len(P),4),'<i2'); pos[:,:3]=np.round(P/LIMIT*32767); nor=np.zeros((len(P),4),'i1'); nor[:,:3]=np.round(N*127); col=np.zeros((len(P),4),'u1'); col[:,0]=np.round(F*255)
chunks=[]; views=[]; at=0
def put(b,target=None,stride=None):
    global at
    view={'buffer':0,'byteOffset':at,'byteLength':len(b)}
    if target: view['target']=target
    if stride: view['byteStride']=stride
    b+=b'\0'*(-len(b)%4); chunks.append(b); at+=len(b); views.append(view); return len(views)-1
uv=UV.copy(); uv[:,1]=1-uv[:,1]
acc=[{'bufferView':put(pos.tobytes(),34962,8),'componentType':5122,'normalized':True,'count':len(P),'type':'VEC3','min':[int(q) for q in pos[:,:3].min(0)],'max':[int(q) for q in pos[:,:3].max(0)]},
     {'bufferView':put(nor.tobytes(),34962,4),'componentType':5120,'normalized':True,'count':len(P),'type':'VEC3'},
     {'bufferView':put(np.round(np.clip(uv,0,1)*65535).astype('<u2').tobytes(),34962,4),'componentType':5123,'normalized':True,'count':len(P),'type':'VEC2'},
     {'bufferView':put(col.tobytes(),34962,4),'componentType':5121,'normalized':True,'count':len(P),'type':'SCALAR'},
     {'bufferView':put(I.astype('<u2').tobytes(),34963),'componentType':5123,'count':int(I.size),'type':'SCALAR'}]
g={'asset':{'version':'2.0','generator':'common-dolphin v1 build.py'},'extensionsUsed':['KHR_mesh_quantization'],'extensionsRequired':['KHR_mesh_quantization'],
   'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'name':'CommonDolphin','mesh':0,'scale':[LIMIT]*3}],
   'meshes':[{'name':'CommonDolphin','primitives':[{'attributes':{'POSITION':0,'NORMAL':1,'TEXCOORD_0':2,'_FIN':3},'indices':4,'material':0}]}],
   'materials':[{'name':'Skin','pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicFactor':0,'roughnessFactor':.35}}],
   'textures':[{'source':0,'sampler':0}],'samplers':[{'magFilter':9729,'minFilter':9987}],'images':[{'name':'Skin','mimeType':'image/jpeg','bufferView':put(colour)}],
   'accessors':acc,'bufferViews':views,'buffers':[{'byteLength':at}]}
j=json.dumps(g,separators=(',',':')).encode(); j+=b' '*(-len(j)%4); b=b''.join(chunks); out=sys.argv[1]
open(out,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(j)+len(b))+struct.pack('<I',len(j))+b'JSON'+j+struct.pack('<I',len(b))+b'BIN\0'+b)
print('triangles',len(I),'vertices',len(P),'bytes',os.path.getsize(out),'colour',len(colour),'bounds',P.min(0).round(2),P.max(0).round(2),'sha256',hashlib.sha256(open(out,'rb').read()).hexdigest())
