'use strict'
const assert=require('node:assert/strict')

const hash=b=>require('node:crypto').createHash('sha256').update(b).digest('hex')
const {abs,min,max,round}=Math
const red=(d,i)=>d[i]-max(d[i+1],d[i+2])
const change=(a,b,i)=>max(abs(a[i]-b[i]),abs(a[i+1]-b[i+1]),abs(a[i+2]-b[i+2]))
// Three boundaries are different: original paint, projected cloth, visible delta.
// A narrow strip of unchanged red can sit *outside* the projection.
function inspect(original,current,{cloth,projection,allow,protect}={}){
 const {w,h,d:a}=original,b=current.d
 for(const im of [current,cloth,projection,allow,protect].filter(Boolean)){
  assert(im.w===w&&im.h===h,'canvas mismatch')
  assert.equal(im.d.length,w*h*4)
 }
 const corrected=[],review=[],d=Buffer.from(b),changed=new Uint8Array(w*h)
 let protectedPixels=0,outside=0
 for(let p=0;p<w*h;p++){
  const j=4*p
  assert.equal(a[j+3],b[j+3],'original alpha mismatch at '+p)
  changed[p]=b[j+3]>0&&change(a,b,j)>11?1:0
 }
 for(let p=0;p<w*h;p++){
  const j=p*4,r=b[j],g=b[j+1],z=b[j+2]
  if(!b[j+3]||red(a,j)<3||red(b,j)<=max(2,.08*r))continue
  const x=p%w,y=Math.floor(p/w),isCloth=!!cloth?.d[j+3]
  const radius=4.2
  let nearest=Infinity,warm=Infinity,inside=false,out=false,neutral=0,printed=Infinity,printedRed=Infinity
  for(let v=max(0,y-4);v<=min(h-1,y+4);v++)for(let u=max(0,x-4);u<=min(w-1,x+4);u++){
   const q=v*w+u,k=q*4,dist=(x-u)**2+(y-v)**2
   if(dist>4.2**2)continue
   if(cloth?cloth.d[k+3]:changed[q])inside=true
   else out=true
   if(projection?.d[k+3]>24){
    printed=min(printed,dist)
    if(red(projection.d,k)>max(4,.07*projection.d[k]))printedRed=min(printedRed,dist)
   }
   if(!changed[q])continue
   if(red(b,k)<=max(3,.034*b[k])){nearest=min(nearest,dist);neutral++}
   if(red(b,k)>max(6,.20*b[k]))warm=min(warm,dist)
  }
  const suspect=inside&&out&&nearest<=4.2**2&&neutral>=2&&change(a,b,j)<=10
  if(!suspect)continue
  if(protect?.d[j+3]||(allow&&!allow.d[j+3])){protectedPixels++;continue}
  const redPrint=!!projection&&(printed===Infinity||printedRed<=printed+1||(projection.d[j+3]&&red(projection.d,j)>max(4,.07*projection.d[j])))
  const gold=g>.52*r&&z<g*.71
  const safe=(!projection||printed<=radius**2)&&!redPrint&&!gold&&warm>nearest&&nearest<=radius**2&&neutral>=2&&change(a,b,j)<=10

  const permitted=safe&&allow?.d[j+3]
  if(!permitted){
   if(suspect&&!gold&&!redPrint&&warm>nearest&&red(b,j)>=7&&red(b,j)>.16*r)review.push(p)
   else protectedPixels++
   continue
  }
  // Match the approved luminance response. Never flatten alpha or paint new detail.
  const l=round(.30*r+.53*g+.17*z)
  d.set([l,l,min(255,round(l*1.012))],j)
  corrected.push(p)
  if(cloth&&!isCloth)outside++
 }

 return {result:{w,h,d},corrected,review,protectedPixels,outside:cloth?outside:null}
}
module.exports={inspect,hash}
