// The marker is separate from the authored procedural game tablet.
export function chooseMonolithLOD(projectedDiameterPx, previous='distance') {
 if(!Number.isFinite(projectedDiameterPx)||projectedDiameterPx<0)throw new RangeError('projected diameter');
 if(previous!=='detail'&&previous!=='distance')throw new RangeError('prior tier');
 return projectedDiameterPx>260?'detail':projectedDiameterPx<175?'distance':previous;
}
export function mountMonolith(T, root, point, { scale=1, yaw=0, embed=0 }={}) {
 // Parent-local mount, all linear quantities in the same world units as point. Seed a yaw once per site.
 if(![scale,yaw,embed].every(Number.isFinite)||scale<=0||embed<0)throw new RangeError('monolith transform');
 const datum=root.getObjectByName('MonolithSeat');
 if(!datum)throw new Error('MonolithSeat missing');
 const local=datum.getWorldPosition(new T.Vector3());root.worldToLocal(local);
 const off=local.multiplyScalar(scale).applyAxisAngle(new T.Vector3(0,1,0),yaw);
 root.scale.setScalar(scale);root.rotation.set(0,yaw,0);root.position.copy(point).sub(off);root.position.y-=embed;
 root.updateMatrix();
 return root;
}

