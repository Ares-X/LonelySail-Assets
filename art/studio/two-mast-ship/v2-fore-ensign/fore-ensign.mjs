// Scoped secondary cloth visual. Call with ship-local apparent air velocity,
// +X toward the bow, +Y upward. Units here are normalized native asset units.
// This is neither a CFD solver nor a steering implementation.
export const FORE_ENSIGN_LIMITS={lockedShipX:.152,freeLength:.102,maxWindMps:24};
const zclip=v=>Math.max(-1,Math.min(1,v));
const uclip=v=>Math.max(0,Math.min(1,v));
export function bindForeEnsign(root){
 const mesh=root.getObjectByName('ForeEnsignCloth'), frame=root.getObjectByName('ForeEnsignHalyardFrame');
 if(!mesh?.isMesh||!frame||mesh.parent!==frame||!root.getObjectByName('ForeEnsignMastTies'))throw Error('Expected native independent fore ensign and real mast ties');
 const base=mesh.geometry,geometry=mesh.geometry=base.clone(),P=geometry.attributes.position,N=geometry.attributes.normal;
 const p0=P.array.slice(),n0=N.array.slice(),dye=mesh.material.color.clone();
 let removed=false;
 function restore(){P.array.set(p0);N.array.set(n0);P.needsUpdate=N.needsUpdate=true;geometry.computeBoundingSphere();}
 const frameX=frame.position.x;
 function frameStep({x=0,z=0,t=0}={}){
  if(removed)throw Error('Fore ensign controller disposed');
  if(![x,z,t].every(Number.isFinite))throw TypeError('Wind and time must be finite');
  const wind=Math.min(FORE_ENSIGN_LIMITS.maxWindMps,Math.hypot(x,z));
  if(wind<1e-7){restore();return;}
  const w=uclip(wind/22),loaded=Math.sqrt(w),side=zclip(z/(3+wind));
  const gust=.72+.28*Math.sin(t*1.83+w*3);
  const a=.0033+.0019*loaded, b=.0056*loaded, frequency=3.7+4.4*w;
  const f=(k,v)=>{
   const u=uclip((k+frameX-FORE_ENSIGN_LIMITS.lockedShipX)/FORE_ENSIGN_LIMITS.freeLength),e=u*u;
   const phi=Math.PI*(1.76*u+3.2*v)-frequency*t,wave=e*loaded;
   const f2=3.96*Math.PI*u+9*v-(frequency*.72)*t;
   return [-e*loaded*a*(.52+.48*Math.abs(side)),wave*(-.0029*(1-.55*w)+.0015*Math.sin(f2)),
      e*.014*side*loaded*gust+wave*(b*Math.sin(phi)+.0014*Math.sin(f2))];
  };
  const h=.00004;
  for(let i=0;i<p0.length;i+=3){
   const k=p0[i],v=p0[i+1];
   if(k+frameX<=FORE_ENSIGN_LIMITS.lockedShipX)continue;
   const q=f(k,v),a=f(k+h,v),b=f(k-h,v),c=f(k,v+h),d=f(k,v-h);
   P.array[i]=p0[i]+q[0];P.array[i+1]=p0[i+1]+q[1];P.array[i+2]=p0[i+2]+q[2];
   // Exact inverse transpose of the local triangular warp Jacobian, with
   // a centered finite estimate for the local bend. Keeps original normal
   // ownership across UV chart seams (unlike recomputing vertex smoothing).
   const jxx=1+(a[0]-b[0])/(2*h),jyx=(a[1]-b[1])/(2*h),jzx=(a[2]-b[2])/(2*h);
   const jyy=1+(c[1]-d[1])/(2*h),jzy=(c[2]-d[2])/(2*h);
   const nz=n0[i+2],ny=(n0[i+1]-jzy*nz)/jyy,nx=(n0[i]-jyx*ny-jzx*nz)/jxx;
   const len=Math.hypot(nx,ny,nz)||1;
   N.array[i]=nx/len;N.array[i+1]=ny/len;N.array[i+2]=nz/len;
  }
  P.needsUpdate=N.needsUpdate=true;
  geometry.computeBoundingSphere();
 }
 function setDye(r,g,b){
  if(removed)throw Error('Fore ensign controller disposed');
  if(![r,g,b].every(Number.isFinite))throw TypeError('Dye channels must be finite');
  mesh.material.color.setRGB(uclip(r),uclip(g),uclip(b));
 }
 return {frame, mesh, frameStep, setDye, restore,
   dispose(){if(removed)return;mesh.material.color.copy(dye);mesh.geometry=base;geometry.dispose();removed=true;}};
}
