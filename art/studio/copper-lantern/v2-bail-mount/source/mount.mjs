// Optional static dock-reference support, not baked into the original lantern geometry.
// The document is generated from exact source-cavity and swept-pin checks.
export function createCopperBailMount(THREE,doc){
 const p=doc.pin,q=doc.bracket;
 if(p.facetCount!==64||p.axis[0]!==1||doc.bodyIntersectionsAtSeat!==0||
    doc.intersectionsDuringInsertion!==0)throw new Error('Expected the measured static copper bail assembly');
 const {Vector3,Group,Mesh,MeshStandardMaterial,BufferGeometry,Float32BufferAttribute,BoxGeometry}=THREE;
 const root=new Group();root.name='CopperLanternStaticMount';
 const material=new MeshStandardMaterial({color:'#60574b',roughness:.76,metalness:.32});
 function rod(name,a0,b0,r,n=64){
  const a=new Vector3(...a0),b=new Vector3(...b0),w=b.clone().sub(a).normalize();
  const v=w.clone().cross(new Vector3(0,0,1)).normalize(),u=w.clone().cross(v).normalize(),points=[];
  for(const pos of [a,b])for(let k=0;k<n;k++){
   const t=2*Math.PI*k/n;
   points.push(...pos.clone().addScaledVector(u,r*Math.cos(t)).addScaledVector(v,r*Math.sin(t)).toArray());
  }
  const f=[];
  for(let k=0;k<n;k++){const h=(k+1)%n;f.push(k,n+h,h,k,n+k,n+h);}
  for(let k=1;k<n-1;k++)f.push(0,k,k+1,n,n+k+1,n+k);
  const g=new BufferGeometry();g.setAttribute('position',new Float32BufferAttribute(points,3));g.setIndex(f);g.computeVertexNormals();
  const m=new Mesh(g,material);m.name=name;root.add(m);return m;
 }
 const b=q.plate;
 const plate=new Mesh(new BoxGeometry(...b.map(v=>v[1]-v[0])),material);
 plate.position.fromArray(b.map(v=>(v[0]+v[1])*.5));plate.name='MountWallPlate';root.add(plate);
 const pin=rod('BailPin',[p.xSpan[0],p.ySeat,p.zCenter],[p.xSpan[1],p.ySeat,p.zCenter],p.radius,p.facetCount);
 rod('FixedLoadBrace',q.braceStart,q.braceEnd,q.braceRadius);
 const stop=rod('RemovablePinStop',q.capStart,q.capEnd,q.capRadius);
 let disposed=false;
 function dispose(){
  if(disposed)return;disposed=true;root.removeFromParent();
  for(const m of root.children)m.geometry.dispose();material.dispose();
 }
 return {root,pin,plate,stop,dispose};
}
