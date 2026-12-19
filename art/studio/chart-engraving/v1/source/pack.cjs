// Run with @napi-rs/image 1.16.1 (the game build dependency).
const fs=require('node:fs');
const path=require('node:path');
const {Transformer,ResizeFit}=require('@napi-rs/image');
const edge=384,width=edge*3,height=edge*5;
const pixels=Buffer.alloc(width*height*4);
// Upper nine square plates followed by twelve 2:1 plates. Each source row
// has its own gutters. Retain a clear edge for bilinear sampling.
function pack(name,rows,offset,h){
  const original=fs.readFileSync(path.join(__dirname,'../original/'+name+'.png'));
  for(const [row,[top,bottom,...cuts]] of rows.entries()){
    for(let col=0;col<3;col++){
      const x=cuts[col],w=cuts[col+1]-x;
      const tile=new Transformer(original).crop(x,top,w,bottom-top).pngSync();
      const bytes=new Transformer(tile).resize(edge,h,null,ResizeFit.Fill).rawPixelsSync();
      if(bytes.length!==edge*h*3)throw Error('Expected RGB source');
      for(let j=0;j<h;j++)for(let i=0;i<edge;i++){
        const index=((offset+row*h+j)*width+col*edge+i)*4;
        const density=Math.min(1,Math.max(0,(248-bytes[(j*edge+i)*3])/220));
        const fade=Math.min(1,i/16,(edge-1-i)/16,j/7,(h-1-j)/9);
        // Only the ink is printed. The game's continuous paper supplies all highlights.
        const ink=density*fade;
        pixels[index]=255-Math.round(209*ink);
        pixels[index+1]=255-Math.round(222*ink);
        pixels[index+2]=255-Math.round(232*ink);
        pixels[index+3]=255;
      }
    }
  }
}
pack('coasts',[[0,419,0,419,838,1254],[419,836,0,419,835,1254],[836,1254,0,419,835,1254]],0,edge);
pack('seas',[[0,267,0,498,1019,1536],[267,518,0,491,1008,1536],[519,778,0,486,1012,1536],[778,1024,0,476,1005,1536]],edge*3,edge/2);
fs.writeFileSync(path.join(__dirname,'../../../../../assets/ui/chart-landmarks.webp'),
  Transformer.fromRgbaPixels(pixels,width,height).webpSync(79));
