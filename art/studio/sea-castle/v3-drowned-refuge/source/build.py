"""Bake one deterministic linear vertex-color material from the exact Sea Castle v1 GLB."""
from argparse import ArgumentParser
import hashlib
import io
import json
from pathlib import Path
import struct
import numpy as np
from PIL import Image
from drowned_geometry import fracture_geometry, tidal_gate

SOURCE = "58fa76f71cb5e2a8144052337659b0762d13a8276f8dbdcb506ea8c57da25b23"

def load_glb(blob):
    magic, version, total = struct.unpack_from('<4s2I', blob)
    assert (magic, version, total) == (b'glTF', 2, len(blob))
    size, kind = struct.unpack_from('<I4s', blob, 12)
    count, data_kind = struct.unpack_from('<I4s', blob, size + 20)
    assert kind == b'JSON' and data_kind == b'BIN\0' and size + count + 28 == len(blob)
    return json.loads(blob[20:20+size]), blob[28+size:]

def values(spec, data, i, dtype, dim):
    a = spec['accessors'][i]
    bv = spec['bufferViews'][a['bufferView']]
    assert "byteStride" not in bv
    return np.frombuffer(data, dtype=dtype, count=a['count']*dim,
                         offset=bv.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,dim)

def smooth(a,b,x):
    t = np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)

def mix(a,b,m):
    return a+(b-a)*np.asarray(m)[...,None]

def noise(p, scale, seed):
    """Deterministic trilinear value-noise, no external bitmap or random state."""
    q=p*np.asarray(scale, dtype=np.float64)
    lo=np.floor(q).astype(np.int64)
    g=q-lo;g=g*g*(3-2*g)
    result=np.zeros(len(p),np.float64)
    for dx in (0,1):
        for dy in (0,1):
            for dz in (0,1):
                b=np.array([dx,dy,dz]);a=lo+b
                h=(a[:,0]*73856093)^(a[:,1]*19349663)^(a[:,2]*83492791)^seed
                h=h.astype(np.uint32)
                h=(h^(h>>16))*np.uint32(0x7feb352d)
                h=(h^(h>>15))*np.uint32(0x846ca68b)
                v=(h^(h>>16)).astype(float)/4294967295
                result += (v-.5)*np.prod(np.where(b==1,g,1-g),axis=1)
    return result

def welded_islands(p, triangles):
    # Use rounded world positions to avoid counting split shading normals as gaps.
    v, inv=np.unique(np.round(p,6),axis=0,return_inverse=True)
    parents=list(range(len(v)))
    def root(i):
        while parents[i] != i:
            parents[i]=parents[parents[i]]
            i=parents[i]
        return i
    for a,b,c in inv[triangles]:
        k=root(a)
        for j in (b,c):
            parents[root(j)] = k
    ids=np.array([root(i) for i in range(len(v))])[inv]
    face_ids=ids[triangles[:,0]]
    assert np.all(ids[triangles]==face_ids[:,None])
    return ids,face_ids

def masonry_png():
    """One supplemental 512² image. Lower 4 rows are a white neutral swatch."""
    rng=np.random.default_rng(4239)
    H=W=512
    py,px=np.mgrid[:H,:W]
    # Staggered ashlar laid in irregular courses. Use the real tangent chart
    # widths, so courses remain horizontal and not image-projected.
    row=np.clip(np.int32((py+3.1*np.sin(px*.032)+2.2*np.sin(px*.013+py*.075))*24/H),0,23)
    row_start=np.floor(row*H/24)
    row_y=(py+3.1*np.sin(px*.032)+2.2*np.sin(px*.013+py*.075)-row_start)/(H/24)
    levels=rng.uniform(.892,.998,(24,24))
    width_by_row=rng.uniform(31.,46.,24)
    uu=(px+np.where(row%2==0,13.7,0.)+rng.uniform(-9.1,9.1,24)[row])/width_by_row[row]
    col=np.floor(uu).astype(int)
    fx=uu-col
    assert col.min()>=-1 and col.max()<23
    inside=(smooth(.008,.106,row_y)*smooth(.008,.106,1-row_y)
           *smooth(.006,.077,fx)*smooth(.006,.077,1-fx))
    facet=(1-np.exp(-((.12-row_y)/.07)**2))*.022
    pores=rng.normal(0,.008,(H,W))+np.sin(2.6*px+6*py)*.008
    gray=np.clip(.817+inside*(levels[row,col+1]-.817-facet+pores),.75,1.)
    stain=(np.clip(np.sin(px*.071+1.3*np.sin(py*.009))+.56*np.sin(px*.149+py*.018)-.87,0,1))*.062
    breakdown=(np.clip(np.sin(px*.108+py*.047)+np.cos(py*.142-px*.083)-1.17,0,1))*.060
    gray=np.clip(gray-stain+breakdown,.71,1.)
    gray[-6:,:]=1.
    result=io.BytesIO()
    Image.fromarray(np.uint8(np.rint(gray*255)),mode='L').save(result,format='PNG',optimize=True)
    return result.getvalue()

def main():
    parser=ArgumentParser()
    parser.add_argument('source',type=Path)
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    raw=args.source.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==SOURCE, 'Source hash mismatch: regenerate masks for different geometry'
    j,bin_data=load_glb(raw)
    assert len(j['meshes'])==len(j['materials'])==1 and not j.get('extensionsRequired')
    surface=j['meshes'][0]['primitives'][0]
    pos=values(j,bin_data,surface['attributes']['POSITION'],'<f4',3)
    normal=values(j,bin_data,surface['attributes']['NORMAL'],'<f4',3)
    tri=values(j,bin_data,surface['indices'],'<u2',1).reshape(-1,3)
    assert len(pos)==22849 and len(tri)==44140
    src_vertices,src_triangles=len(pos),len(tri)
    source_bounds=[pos.min(axis=0).tolist(),pos.max(axis=0).tolist()]
    pos,normal,tri,cap_ids,fracture=fracture_geometry(pos,normal,tri)
    pos,normal,tri,gate_ids,gate=tidal_gate(pos,normal,tri,cap_ids)
    x,y,z=pos.T; nx,ny,nz=normal.T
    ids,fids=welded_islands(pos,tri)
    counts=np.bincount(fids)
    rocks=np.zeros(len(pos),dtype=bool)
    for k in np.flatnonzero(counts):
        f=ids==k
        if y[f].max() < -.185:
            rocks |= f
    assert counts[ids[np.argmin(y)]]==24888
    assert np.count_nonzero(rocks) > len(pos)*.53
    large=noise(pos,(6.,7.,6.),4529)
    soft=noise(pos,(20.,24.,20.),997)
    detail=noise(pos,(66.,70.,66.),5323)
    meander=noise(pos,(11.,3.7,11.),8541)
    # Lower plinth: saturated only very slightly where wet; fracture streaks are
    # world-space so they continue across the native decoded normal seams.
    rocks[list(gate_ids)]=False
    fract=noise(pos,(7.,93.,7.),2144)
    damp=(1-smooth(-.465,-.335,y + .045*soft))*(.70+.30*smooth(-.15,.65,ny))
    ledge=smooth(.40,.91,ny)*smooth(-.34,-.185,y)*smooth(.04,.29,large+.65*soft)
    rock_gray=.260+.196*large+.098*soft+.052*detail+.108*fract
    rock_gray+=.042*smooth(.25,.91,ny)-.115*damp
    rock_rgb=rock_gray[:,None]*np.array([.91,1.025,1.045])
    rock_rgb+=damp[:,None]*np.array([-.018,-.004,.009])
    rock_rgb=mix(rock_rgb,np.array([.31,.355,.276]),.67*ledge)

    # Stone facades: warm but subdued granite, intermittent course marks with
    # broken vertical runoff. Dense ornamental geometry keeps natural lighting.
    n_facing=smooth(-.27,.55,ny)
    wall=1-smooth(.45,.85,ny)
    wash=noise(pos,(19.,4.,19.),6891)
    drips=smooth(.115,.35,meander+.42*wash)*wall*(.35+.65*(1-smooth(-.06,.4,y)))
    course=(y+ .0014*soft)*56
    mortar=(1-smooth(.019,.101,np.minimum(np.mod(course,1),1-np.mod(course,1))))*wall
    tide_stain=smooth(-.275,-.10,y+.035*large)
    crust=smooth(.105,.26,soft+.53*large+.38*detail)*(0.35+.65*wall)
    cleavage=noise(pos,(37.,88.,13.),1382)
    worn=.117*large+.081*soft+.043*detail+.044*n_facing-.163*drips-.017*mortar+.098*crust+.031*cleavage
    stone=np.array([.387,.423,.395])+worn[:,None]*np.array([1.04,1,.94])
    stone-=((1-tide_stain)*.068)[:,None]*np.array([1.06,1,.92])

    # Roof regions from geometric envelopes, not color guesses. Only exterior
    # sloping surfaces get the charcoal slate; keep vertical shafts granite.
    roofs=np.zeros(len(pos),dtype=np.float64)
    def roof(cx,cz,r,a,b):
        nonlocal roofs
        rr=np.hypot(x-cx,z-cz)
        con=(1-smooth(r*.77,r,rr))*smooth(a,b,y)
        roofs=np.maximum(roofs,con)
    roof(.126,.007,.082,.286,.317)  # highest tower
    roof(-.202,-.051,.047,-.044,-.030)
    roof(-.024,.215,.051,.057,.076)
    roof(.036,-.116,.048,.047,.065)
    roof(.230,-.010,.048,.000,.016)
    roof(.124,.005,.060,.163,.187)
    roof(-.071,.050,.091,.128,.177)
    roofs *= ~rocks
    slate=(.201+.086*large+.069*soft+.031*detail+.034*smooth(.15,.82,ny))[:,None]*np.array([.80,1.03,1.045])
    color=mix(stone,slate,.98*roofs)
    color=np.where(rocks[:,None],rock_rgb,color)
    cap=np.array(sorted(cap_ids),dtype=int)
    gate_id=np.array(sorted(gate_ids),dtype=int)
    color[cap]=np.array([.362,.385,.364])+(.084*soft[cap]+.081*cleavage[cap])[:,None]
    gate_wet=(1-smooth(-.40,-.30,y[gate_id]))
    gate_chip=smooth(.10,.30,soft[gate_id]+.47*cleavage[gate_id]+.36*detail[gate_id])
    color[gate_id]=np.array([.252,.291,.270])+(.203*soft[gate_id]+.088*cleavage[gate_id]+.056*n_facing[gate_id]+.080*gate_chip-.087*gate_wet)[:,None]
    # Store RGBA normalized uint8 in LINEAR space (vertex colors are not sRGB).
    color=np.clip(color,.06,.57)
    linear=np.where(color<=.04045,color/12.92,((color+.055)/1.055)**2.4)
    packed=np.full((len(pos),4),255,dtype=np.uint8)
    packed[:,:3]=np.round(linear*255).astype(np.uint8)
    # Partition only the broad wall surfaces into planar X/Y or Z/Y
    # charts. Rest of this same single primitive samples the neutral swatch.
    fn=np.cross(pos[tri[:,1]]-pos[tri[:,0]],pos[tri[:,2]]-pos[tri[:,0]])
    lenfn=np.linalg.norm(fn,axis=1)
    fn/=np.maximum(lenfn,1.e-12)[:,None]
    rock_or_cut=rocks.copy();rock_or_cut[cap]=True;rock_or_cut[gate_id]=True
    wall=(~rock_or_cut[tri].any(axis=1)) & (roofs[tri].mean(axis=1)<.24) & (abs(fn[:,1])<.46)
    chart=np.where(wall,np.where(abs(fn[:,0])>abs(fn[:,2]),2,1),0)
    keys=tri.astype(np.int64)*3+chart[:,None]
    flat_keys, remap=np.unique(keys.ravel(),return_inverse=True)
    orig=flat_keys//3; chart_of_vertex=flat_keys%3
    # Preserve triangle vertex order, effective positions, and normals exactly.
    assert len(orig)<65536 and np.array_equal(orig[remap],tri.ravel())
    assert np.array_equal(pos[orig[remap]],pos[tri.ravel()])
    assert np.array_equal(normal[orig[remap]],normal[tri.ravel()])
    uv=np.empty((len(orig),2),dtype='<u2')
    uv[:,0]=np.rint(np.clip(.5+np.where(chart_of_vertex==2,pos[orig,2],pos[orig,0]),.003,.997)*65535)
    uv[:,1]=np.rint(np.where(chart_of_vertex==0,509/512,
                              np.clip(.476-pos[orig,1]*.936,.012,.975))*65535)
    uv[chart_of_vertex==0,0]=32768
    assert (chart>0).sum()>1000
    padded_data=b''
    j['accessors']=[];j['bufferViews']=[]
    def append(payload,target=None,stride=None):
        nonlocal padded_data
        padded_data+=b'\0'*(-len(padded_data)%4)
        spec=dict(buffer=0,byteOffset=len(padded_data),byteLength=len(payload))
        if target is not None:spec['target']=target
        if stride is not None:spec['byteStride']=stride
        j['bufferViews'].append(spec)
        padded_data+=payload
        return len(j['bufferViews'])-1
    def attr(array,dim,component,count,target,norm=False,stride=None,limits=False):
        a=dict(bufferView=append(array.tobytes(),target,stride),componentType=component,count=count,type=dim)
        if norm:a['normalized']=True
        if limits:a.update(min=array.min(axis=0).tolist(),max=array.max(axis=0).tolist())
        j['accessors'].append(a);return len(j['accessors'])-1
    surface['attributes']={
        'POSITION':attr(pos[orig],'VEC3',5126,len(orig),34962,limits=True),
        'NORMAL':attr(normal[orig],'VEC3',5126,len(orig),34962),
        'TEXCOORD_0':attr(uv,'VEC2',5123,len(orig),34962,norm=True,stride=4),
        'COLOR_0':attr(packed[orig],'VEC4',5121,len(orig),34962,norm=True,stride=4),
    }
    surface['indices']=attr(remap.astype('<u2'),'SCALAR',5123,len(remap),34963)
    img_index=append(masonry_png())
    j['images']=[dict(name='Drowned dark slab patina',bufferView=img_index,mimeType='image/png')]
    j['samplers']=[dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071)]
    j['textures']=[dict(sampler=0,source=0)]
    material=j['materials'][0]
    material['name']='Drowned slate, cold salt and tide-worn rock'
    material['pbrMetallicRoughness']={'baseColorTexture':{'index':0},'baseColorFactor':[1,1,1,1],
                                     'roughnessFactor':.91,'metallicFactor':0}
    j['buffers'][0]['byteLength']=len(padded_data)
    padded_data+=b'\0'*(-len(padded_data)%4)
    md=json.dumps(j,separators=(',',':')).encode()
    md+=b' '*(-len(md)%4)
    output=struct.pack('<4sII',b'glTF',2,28+len(md)+len(padded_data))+struct.pack('<I4s',len(md),b'JSON')+md+struct.pack('<I4s',len(padded_data),b'BIN\0')+padded_data
    target_spec, target_bin=load_glb(output)
    assert target_spec['buffers'][0]['byteLength']<=len(target_bin)
    args.out.write_bytes(output)
    print(json.dumps({
        'source_sha256':SOURCE,'sha256':hashlib.sha256(output).hexdigest(),
        'source_vertices':src_vertices,'source_triangles':src_triangles,'vertices':len(orig),'triangles':len(tri),'rock_vertices':int(rocks.sum()),
        'thresh_slate_vertices':int((roofs>.5).sum()),
        'matte_roughness':.91,'draw_primitives':1,
        'source_bytes':len(raw),'bytes':len(output),'v2_color_format':'normalized uint8 RGBA linear',
        'indexed_output_preserves_built_corners':True,
        'real_geometry_edits':dict(fracture=fracture,tideGate=gate),
        'textured_wall_triangles':int(wall.sum()),'texture_edge':512,
        'source_bounds':source_bounds, 'target_bounds':[pos.min(axis=0).tolist(),pos.max(axis=0).tolist()],
    },indent=2))
if __name__=='__main__':main()
