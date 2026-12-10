// Dagon is an optional static Asset Studio idol, not the game myth actor.
export function chooseDagonStatueLOD(projectedDiameterPx, previous='distance') {
 if(!Number.isFinite(projectedDiameterPx)||projectedDiameterPx<0)throw new RangeError('projected diameter');
 if(previous!=='detail'&&previous!=='distance')throw new RangeError('prior tier');
 return projectedDiameterPx>286?'detail':projectedDiameterPx<195?'distance':previous;
}
export function mountDagonStatue(T, root, point, { scale=1, yaw=0, embed=0 }={}) {
 // Parent-local mount, all linear quantities in the same world units as point. Seed a yaw once per site.
 if(![scale,yaw,embed].every(Number.isFinite)||scale<=0||embed<0)throw new RangeError('statue transform');
 const datum=root.getObjectByName('DagonSeat');
 if(!datum)throw new Error('DagonSeat missing');
 const local=datum.getWorldPosition(new T.Vector3());root.worldToLocal(local);
 const off=local.multiplyScalar(scale).applyAxisAngle(new T.Vector3(0,1,0),yaw);
 root.scale.setScalar(scale);root.rotation.set(0,yaw,0);root.position.copy(point).sub(off);root.position.y-=embed;
 root.updateMatrix();
 return root;
}

