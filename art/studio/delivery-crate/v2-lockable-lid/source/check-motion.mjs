import assert from 'node:assert/strict';
import {bindDeliveryCrate} from './delivery-crate-motion.mjs';
function seed(){
 const lid = {rotation:{x:.007}}, slide = {parent:lid,position:{y:-.31}};
 const ctl=bindDeliveryCrate({getObjectByName:n=>n.endsWith('_slide')?slide:lid});
 return {lid,slide,ctl};
}
for(const dt of [.333,1/30,1/60,1/120]){
 const {lid,slide,ctl}=seed();
 for(let i=0;i<1/dt;i++){ctl.step(dt,true); if(lid.rotation.x<.007-1e-8)assert(Math.abs(slide.position.y-(-.26))<1e-8);}
 assert(Math.abs(lid.rotation.x-.007+100*Math.PI/180)<1e-8);
 for(let i=0;i<1/dt;i++){ctl.step(dt,false);if(slide.position.y<-.26-1e-8)assert(Math.abs(lid.rotation.x-.007)<1e-8);}
 ctl.reset();assert.equal(slide.position.y,-.31);assert.equal(lid.rotation.x,.007);
}
const {lid,slide,ctl}=seed();ctl.step(.12,true);assert.equal(lid.rotation.x,.007);ctl.step(.7,false);assert.equal(slide.position.y,-.31);assert.equal(lid.rotation.x,.007);
console.log('PASS: staged unlock/open/close, 4 step sizes and interrupted unlock.');
