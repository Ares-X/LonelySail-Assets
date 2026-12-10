import { PointLight } from 'three';

const instances=new WeakMap();
const clamp01=x=>Math.min(1,Math.max(0,x));

/** Keep this attachment outside the render loop; drive setPower from S.lanternOn. */
export function attachOilLantern(root, { pointLight=false, maxIntensity=.13, reach=1.12 }={}) {
  if(instances.has(root))throw Error('Oil lantern already attached');
  if(!Number.isFinite(maxIntensity)||!Number.isFinite(reach)||maxIntensity<0||reach<=0)throw Error('Oil lantern light budget invalid');
  const flame=root.getObjectByName('LanternFlame'),glass=root.getObjectByName('LanternGlass'),
    housing=root.getObjectByName('LanternHousing'),wick=root.getObjectByName('WickAnchor');
  if(!flame?.isMesh||!glass?.isMesh||!housing?.isMesh||!wick?.isObject3D||flame.parent!==wick)
    throw Error('Oil lantern node contract missing');
  const originalFlame=flame.material,originalGlass=glass.material;
  flame.material=originalFlame.clone();glass.material=originalGlass.clone();
  const p=pointLight?new PointLight('#ffae68',0,reach,2):null;
  if(p){p.name='OilLantern_OptionalPoint';p.position.y=.054;wick.add(p);}
  let last=0,closed=false;

  function setPower(power,time=0) {
    if(closed)throw Error('Oil lantern attachment is disposed');
    if(!Number.isFinite(power)||!Number.isFinite(time))throw Error('Invalid oil lantern controls');
    const x=clamp01(power), strength=x*(.93 + .045*Math.sin(time*7.87)+.019*Math.sin(time*13.1+.45));
    last=x;
    flame.visible=x>0;
    flame.material.opacity=.94*strength;
    flame.material.color.set('#ffa55b');
    flame.material.emissive.set(x?'#ffbb78':0);
    flame.material.emissiveIntensity=1.65*strength;
    flame.scale.set(.81+.18*x,.76+.24*x+.052*x*Math.sin(time*8.9),.81+.18*x);
    flame.rotation.z=.045*x*Math.sin(time*5.9);
    // Keep off glass physically visible as a subtle grey plate, not black/off.
    glass.material.opacity=.37+.075*x;
    glass.material.emissive.set(x?'#e59038':0);
    glass.material.emissiveIntensity=.18*strength;
    if(p)p.intensity=maxIntensity*strength;
  }
  setPower(0);
  const ctl={
    setPower,
    report:()=>({power:last,anchor:wick.position.toArray(),flameVisible:flame.visible,
      flameOpacity:flame.material.opacity,flameEmissive:flame.material.emissive.toArray(),
      glassOpacity:glass.material.opacity,glassEmissive:glass.material.emissive.toArray(),
      glassIntensity:glass.material.emissiveIntensity,lights:p?1:0,pointIntensity:p?.intensity??0}),
    dispose(){
      if(closed)return;
      setPower(0);
      if(p){p.removeFromParent();p.dispose();}
      flame.material.dispose();glass.material.dispose();
      flame.material=originalFlame;glass.material=originalGlass;
      flame.scale.set(1,1,1);flame.rotation.z=0;flame.visible=true;
      instances.delete(root);closed=true;
    }
  };
  instances.set(root,ctl);
  return ctl;
}
