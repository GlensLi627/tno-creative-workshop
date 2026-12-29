'use strict'
const {load,save}=require('./pixels.js')
const {inspect}=require('./detect.cjs')
const fs=require('node:fs')
const [before,after,out,...opts]=process.argv.slice(2)
if(!out||opts.length%2)throw Error('before.png after.png NEW_DIR [--allow mask.png] [--protect mask.png] [--cloth mask.png] [--projection image.png]')
const masks={}
for(let i=0;i<opts.length;i+=2){
  const key=opts[i].slice(2)
  if(!/^--(allow|protect|cloth|projection)$/.test(opts[i])||key in masks)throw Error(opts[i])
  const im=load(opts[i+1])
  if(key!=='projection'&&!im.d.some((v,j)=>j%4===3&&v===0))throw Error('Mask must include transparent pixels')
  masks[key]=im
}
const b=load(after)
const {result,corrected,review,...counts}=inspect(load(before),b,masks)
const overlay={...b,d:Buffer.from(b.d)}
for(const p of review)overlay.d.set([255,210,0,255],4*p)
for(const p of corrected)overlay.d.set([0,235,255,255],4*p)
fs.mkdirSync(out)
save(out+'/review.png',overlay)
if(masks.allow)save(out+'/result.png',result)
const report={width:b.w,height:b.h,review,corrected,...counts}
fs.writeFileSync(out+'/report.json',JSON.stringify(report,null,2),{flag:'wx'})
console.log('review:',review.length,'corrected:',corrected.length)
