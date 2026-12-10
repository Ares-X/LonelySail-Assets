"""Rebuild the rigid shape of the highest crown; fit two tide-gate posts to the rock."""
import numpy as np

def fracture_geometry(pos,nrm,tri):
    p=pos.astype(float).copy()
    # Actual roof at X=.10,Z=.025, above y=.30; give its truncated
    # upper shaft a little sea-facing settlement without moving plinth.
    x,y,z=p.T.copy()
    r2=(x-.10)**2+(z-.025)**2
    t=np.clip((y-.16)/.165,0,1)**1.7 * np.clip((.089-np.sqrt(r2))/.031,0,1)
    p[:,0]+=.009*t
    p[:,2]-=.008*t
    x,y,z=p.T
    # A tilted break, with a shallow jog crossing the high side.
    cut=.284 + .23*(x-.110)-.17*(z-.016) + .008*np.tanh(89.*(x-.110)+68.*(z-.016))-.007*np.sin(113.*z-2.1)
    d=np.where((x-.110)**2+(z-.016)**2<.084**2,y-cut,-1)
    assert d.max()>.1 and (d>0).sum()>300
    positions=[q.copy() for q in p]
    normals=[q.copy() for q in nrm.astype(float)]
    faces=[]; rim={}
    added={}
    def join(a,b):
        k=tuple(sorted((a,b)))
        if k in added:return added[k]
        t=d[a]/(d[a]-d[b])
        q=p[a]+(p[b]-p[a])*t;n=nrm[a]+(nrm[b]-nrm[a])*t
        i=len(positions);positions.append(q);normals.append(n/np.linalg.norm(n))
        added[k]=i
        return i
    removed=clipped=0
    for f in tri:
        crossing=[];poly=[]
        for a,b in zip(f,np.roll(f,-1)):
            if d[a]<=0:poly.append(a)
            if (d[a]<=0)!=(d[b]<=0):
                j=join(a,b);poly.append(j);crossing.append(j)
        if not poly:removed+=1;continue
        for i in range(1,len(poly)-1):faces.append((poly[0],poly[i],poly[i+1]))
        if crossing:
            clipped+=1
            a,b=[tuple(np.round(positions[i],7)) for i in crossing]
            rim.setdefault(a,set()).add(b);rim.setdefault(b,set()).add(a)
    # V1 has small pre-existing holes through the crown tessellation. Pair the
    # exposed endpoints with their nearest neighbor only for bounded gaps.
    bridge_gaps=[]
    loose=[k for k,v in rim.items() if len(v)==1]
    while loose:
        a=loose.pop()
        b=min(loose,key=lambda p: np.linalg.norm(np.array(p)-a))
        gap=float(np.linalg.norm(np.array(b)-a))
        assert gap<.023,(a,b,gap)
        rim[a].add(b);rim[b].add(a);loose.remove(b);bridge_gaps.append(gap)
    assert len(rim)>=32 and all(len(v)==2 for v in rim.values())
    loops=[]
    unseen=set(rim)
    while unseen:
        start=min(unseen);last=None;j=start;ring=[]
        while not ring or j!=start:
            ring.append(j);a,b=sorted(rim[j]);last,j=j,(b if a==last else a)
            assert len(ring)<=len(rim)
        assert len(ring)>=3
        unseen.difference_update(ring)
        loops.append(ring)
    start_cap=len(faces)
    for ring in loops:
        cap=np.array(ring);center=cap.mean(axis=0)
        center[1]-=.009 # physical fractured hollow, not a flat roof disk
        for i in range(len(ring)):
            a,b=cap[i],cap[(i+1)%len(ring)]
            ns=np.cross(a-center,b-center)
            if ns[1]<0:a,b=b,a;ns=-ns
            ns/=np.linalg.norm(ns)
            j=len(positions);positions += [center,a,b]; normals += [ns,ns,ns]
            faces.append((j,j+1,j+2))
    P=np.asarray(positions);N=np.asarray(normals);F=np.asarray(faces)
    used=np.unique(F); ids=np.full(len(P),-1,dtype=int);ids[used]=np.arange(len(used))
    capF=ids[F[start_cap:]]
    return P[used].astype('<f4'),N[used].astype('<f4'),ids[F],set(capF.ravel()),dict(fractureRingNodes=len(rim),fractureLoops=list(map(len,loops)),removedFaces=removed,clippedFaces=clipped,capTriangles=len(rim),bridgedSourceCrownGaps=bridge_gaps)

def tidal_gate(pos,nrm,tri,cap_ids):
    # Sea-facing recess, outside original walls. Fit the real rock rather
    # than putting decorative arches over an assumed horizontal plinth.
    angle=-.14;C,S=np.cos(angle),np.sin(angle)
    center=np.array([.319,.181])
    tnx=np.array([C,S]); tz=np.array([-S,C])
    rock=tri[(pos[tri][:,:,1]<-.19).all(axis=1)]
    rp=pos[rock]; q=rp[:,:, [0,2]]
    a=q[:,0];e=q[:,1]-a;d=q[:,2]-a
    det=e[:,0]*d[:,1]-e[:,1]*d[:,0]
    def world(x,z):return center+tnx*x+tz*z
    def surf(x,z):
        p=world(x,z); dx=p-a
        safe=np.where(abs(det)>1e-10,det,1.)
        k=(dx[:,0]*d[:,1]-dx[:,1]*d[:,0])/safe
        l=(e[:,0]*dx[:,1]-e[:,1]*dx[:,0])/safe
        ok=(abs(det)>1e-10)&(k>=-1e-6)&(l>=-1e-6)&(k+l<=1.000001)
        if not ok.any():raise RuntimeError('gate foot misses source rock')
        y=rp[:,0,1]+k*(rp[:,1,1]-rp[:,0,1])+l*(rp[:,2,1]-rp[:,0,1])
        return float(y[ok].max())
    L,R=-.044,.048
    width=.028;z0=-.012;z1=.016
    baseL=min(surf(L+u,z) for u in (-width,width) for z in (z0,z1))-.01
    baseR=min(surf(R+u,z) for u in (-width,width) for z in (z0,z1))-.01
    highL=max(surf(L+u,z) for u in (-width,width) for z in (z0,z1))
    highR=max(surf(R+u,z) for u in (-width,width) for z in (z0,z1))
    # Shorter broken footing on the open side. The main lintel rests fully
    # over the left and right post heads; the useful negative space is real.
    door_y=max(highL,highR)+.072
    assert door_y<-.12 and door_y>-.31
    P=[p for p in pos];N=[n for n in nrm];F=[tuple(f)for f in tri]
    first=len(P)
    def mesh(rings):
        pts=[];tri0=[]
        k=len(rings[0])
        for row in rings:pts.extend(row)
        for r in range(len(rings)-1):
            for i in range(k):
                a=r*k+i;b=r*k+(i+1)%k
                tri0.extend([(a,b,b+k),(a,b+k,a+k)])
        for i in range(1,k-1):
            tri0.extend([(0,i+1,i),((len(rings)-1)*k,(len(rings)-1)*k+i,(len(rings)-1)*k+i+1)])
        for f in tri0:
            a,b,c=[np.asarray(pts[j]) for j in f]
            n=np.cross(b-a,c-a);ll=np.linalg.norm(n)
            assert ll>1.e-10
            j=len(P);P.extend((a,b,c));N.extend((n/ll,n/ll,n/ll));F.append((j,j+1,j+2))
    shape=[(-1,-.57),(-.65,-1),(.58,-.88),(1,-.62),(.90,.70),(.51,1),(-.62,.88),(-.92,.43)]
    for cx,base,up,w,lean in [(L,baseL,door_y+.002,width,-.011),(R,baseR,door_y-.001,width*.87,.004)]:
        rings=[]
        for t,s in [(0,1.1),(.10,1),(.65,.95),(.89,.89),(1,.84)]:
            row=[]
            for j,(u,v) in enumerate(shape):
                xx,zz=world(cx+u*w*s+t*lean+.0034*np.sin(t*9.4+j*3.4),.006+v*.02*s+.006*t*(j%3-1)+.002*np.sin(t*17+j*2))
                yy=base+(up-base)*t+t*.011*((j*7%9)-4)/4
                row.append((xx,yy,zz))
            rings.append(row)
        mesh(rings)
    # Broad single lintel slants in plan; small chips cut its outline. Its
    # ends overlap both posts vertically, instead of visibly floating.
    rings=[]
    for t,scale in ((0,1),(.20,1.04),(.74,.94),(1,.87)):
        row=[]
        for j,(u,v) in enumerate(shape):
            xx,zz=world(-.004+u*.085*scale+t*.009+.006*np.sin(t*7.4+j*4.1),.006+v*.027*scale+.007*u+.004*np.sin(j*2.3-t*6.1))
            yy=door_y-.011+.031*t-.013*u+.007*np.sin(j*4.7)+.0025*np.cos(t*11.3+j*2)
            row.append((xx,yy,zz))
        rings.append(row)
    mesh(rings)
    return np.asarray(P,dtype='<f4'),np.asarray(N,dtype='<f4'),np.asarray(F),set(range(first,len(P))),dict(gateVertices=len(P)-first,baseY=[baseL,baseR],sourceRockY=[highL,highR],localLintelY=door_y,clearGapWidth=.04)
