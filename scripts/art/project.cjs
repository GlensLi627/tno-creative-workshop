'use strict'
// Standalone projection proof. No project plate or game texture required.
const {load,save}=require('./pixels.js')
const drape=require('./drape.js')
const [source,dest,shape='26',side='left']=process.argv.slice(2)
if(!dest||!['9','26','39'].includes(shape)||!['left','right'].includes(side))throw Error('IN.png NEW.png [9|26|39] [left|right]')
const input=load(source),right=side==='right'
const uv=drape(Number(shape),right?3:1)
const w=144,h=96,d=Buffer.alloc(w*h*4)
for(let y=0;y<h;y++)for(let x=0;x<w;x++){
  const sum=[0,0,0,0]
  for(let i=0;i<4;i++)for(let j=0;j<4;j++){
    const [v,u]=uv(x+(i+.5)/4,y+(j+.5)/4)
    if(u<0||v<0||u>=1||v>=1)continue
    const col=Math.floor(u*input.w)
    const k=4*(Math.floor(v*input.h)*input.w+(right?input.w-1-col:col))
    const alpha=input.d[k+3]
    for(let c=0;c<3;c++)sum[c]+=input.d[k+c]*alpha
    sum[3]+=alpha
  }
  if(sum[3])d.set([...sum.slice(0,3).map(n=>Math.round(n/sum[3])),Math.round(sum[3]/16)],(y*w+x)*4)
}
save(dest,{w,h,d})
