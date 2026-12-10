import copy, hashlib, json, struct
from pathlib import Path
from collections import defaultdict
D=Path(__file__).parent
raw=(D/'stock.glb').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='a4a91a47ca31f0a02dd072da1aada99b0a7f1f4ad58ddf7d94acb88e69241b49'
l,=struct.unpack_from('<I',raw,12);j=json.loads(raw[20:20+l]);b=bytearray(raw[28+l:]);original=bytes(b)
def accessor(i):
 a=j['accessors'][i];v=j['bufferViews'][a['bufferView']]
 offset=v.get('byteOffset',0)+a.get('byteOffset',0)
 pat={'VEC3':'<fff','SCALAR':{5121:'<B',5123:'<H',5125:'<I'}.get(a['componentType'])}[a['type']]
 s=v.get('byteStride',struct.calcsize(pat))
 return a,v,offset,pat,s,[struct.unpack_from(pat,b,offset+n*s) for n in range(a['count'])]
stock=j['meshes'][0];parts=[[],[]];details={};changes=[]
for p in stock['primitives']:
 m=j['materials'][p['material']]['name']
 idx,view,offset,form,stride,ids=accessor(p['indices']);assert stride==struct.calcsize(form)
 _,__,___,____,_____,vs=accessor(p['attributes']['POSITION'])
 tris=[tuple(q[0] for q in ids[k:k+3])for k in range(0,len(ids),3)]
 if m=='walnut':
  groups=[tris,[]]
 elif m=='leather':
  adj=defaultdict(set)
  key=lambda i:tuple(round(x,6)for x in vs[i])
  for n,t in enumerate(tris):
   for i in t:adj[key(i)].add(n)
  groups=[[],[]];pending=set(range(len(tris)))
  while pending:
   x=pending.pop();C=[x];M=[x]
   while C:
    for i in tris[C.pop()]:
     for k in adj[key(i)]&pending:pending.remove(k);C.append(k);M.append(k)
   low=max(vs[i][1]for k in M for i in tris[k])<.061
   groups[0 if low else 1].extend(M)
  groups=[[tris[k]for k in sorted(kk)]for kk in groups]
 else:groups=[[],tris]
 details[m]=list(map(len,groups))
 data=[x for subset in groups for t in subset for x in t]
 assert len(data)==len(ids);oldidx=idx.copy()
 if all(groups):
  for i,x in enumerate(data):struct.pack_into(form,b,offset+i*stride,x)
  changes.append((offset,offset+len(data)*stride))
 for k,subset in enumerate(groups):
  if not subset:continue
  q=copy.deepcopy(p)
  if all(groups):
   if k:q['indices']=len(j['accessors'])
   entry={**oldidx,'count':len(subset)*3,'byteOffset':oldidx.get('byteOffset',0)+(len(groups[0])*3*stride if k else 0)}
   if k:j['accessors'].append(entry)
   else:j['accessors'][q['indices']]=entry
  parts[k].append(q)
assert all(x==y or any(a<=i<b for a,b in changes)for i,(x,y) in enumerate(zip(original,b)))
assert sum(a for a,_ in details.values())==1812 and sum(z for _,z in details.values())==5152,details
j['meshes']=[{'name':'Spyglass_Cradle','primitives':parts[0]},{'name':'Spyglass_Telescope','primitives':parts[1]}]
j['nodes']=[{'name':'cabin_spyglass','children':[1,2]},{'name':'Spyglass_Cradle','mesh':0},{'name':'Spyglass_Telescope','mesh':1}]
s=json.dumps(j,separators=(',',':')).encode();s+=b' '*((-len(s))%4)
out=struct.pack('<5I',0x46546c67,2,28+len(s)+len(b),len(s),0x4e4f534a)+s+struct.pack('<2I',len(b),0x004e4942)+b
(D/'spyglass-separated.glb').write_bytes(out)
(D/'partition-proof.json').write_text(json.dumps(dict(details=details,digest=hashlib.sha256(out).hexdigest(),onlyIndexBytesChanged=True),indent=2))
print(details,hashlib.sha256(out).hexdigest())
