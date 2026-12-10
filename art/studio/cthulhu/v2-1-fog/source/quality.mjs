// Engine-independent quality/placement; render size is the internal drawing buffer.
export const QUALITY=Object.freeze(['low','standard','high']);
export const WING_SPAN_NORMALIZED=.99951171875;
export const HEIGHT_NORMALIZED=.45849609375;
export const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
export const smoothstep=x=>{x=clamp(x,0,1);return x*x*(3-2*x)};
export const DEFAULT_PRESET=Object.freeze({wingSpan:800,submerge:65,eyeIntensity:1.15,riseSeconds:36,retreatSeconds:42,spawnDistance:600,fogExtinction:.004});
export const qualityCap=cap=>clamp(Math.trunc(Number.isFinite(cap)?cap:1),0,2);
export function dimensions(wingSpan=800,submerge=65){
 if(!(Number.isFinite(wingSpan)&&wingSpan>0&&Number.isFinite(submerge)&&submerge>=0))throw new RangeError('invalid size');
 const scale=wingSpan/WING_SPAN_NORMALIZED,height=HEIGHT_NORMALIZED*scale;
 if(!Number.isFinite(scale)||!Number.isFinite(height))throw new RangeError('size overflow');
 return {scale,height,visibleHeight:Math.max(0,height-submerge)};
}
export function placementY(waterY,wingSpan,submerge,presence){
 if(!Number.isFinite(waterY)||!Number.isFinite(presence))throw new RangeError('invalid water level or presence');
 const {height}=dimensions(wingSpan,submerge);
 const y=waterY-submerge-(1-smoothstep(presence))*Math.max(0,height-submerge+20);
 if(!Number.isFinite(y))throw new RangeError('placement overflow');
 return y;
}
export function pickQuality(cap,projectedSpanPx,previous='standard'){
 const max=qualityCap(cap);
 const index=QUALITY.indexOf(previous),old=index<0?1:index;
 if(projectedSpanPx===undefined||projectedSpanPx===Infinity)return QUALITY[max];
 if(!Number.isFinite(projectedSpanPx))return QUALITY[Math.min(max,old)];
 const px=Math.max(0,projectedSpanPx);
 let desired=old;
 if(old===0){if(px>340)desired=1;if(px>1050)desired=2}
 else if(old===1){if(px<220)desired=0;else if(px>1050)desired=2}
 else{if(px<220)desired=0;else if(px<780)desired=1}
 return QUALITY[Math.min(max,desired)];
}
export function projectedWidth(wingSpan,distance,verticalFovRadians,renderHeightPx){
 if(!(Number.isFinite(wingSpan)&&wingSpan>0&&Number.isFinite(distance)&&Number.isFinite(verticalFovRadians)&&
      verticalFovRadians>0&&verticalFovRadians<Math.PI&&Number.isFinite(renderHeightPx)&&renderHeightPx>=0))
  throw new RangeError('invalid projection inputs');
 if(renderHeightPx===0)return 0; // zero-sized/hidden drawing buffer, even if the camera is at the anchor
 if(distance<=0)return Infinity;
 return wingSpan/distance*(renderHeightPx/(2*Math.tan(verticalFovRadians/2)));
}
