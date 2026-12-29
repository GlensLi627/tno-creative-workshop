'use strict'
const assert=require('node:assert/strict'),{inspect}=require('../scripts/art/detect.cjs')
const image=()=>({w:14,h:12,d:Buffer.alloc(14*12*4)})
const a=image(),b=image(),allow=image(),protect=image(),projection=image(),cloth=image()
const white=[183,178,174,255],red=[135,16,22,255],old=[54,9,9,255]
for(let y=2;y<=9;y++)for(let x=1;x<=11;x++){
 const j=(y*14+x)*4
 a.d.set(old,j);b.d.set(x<=2?old:x>=10?red:white,j)
 if(x>=3)cloth.d[j+3]=255
}
const p=14*5+2
allow.d[4*p+3]=protect.d[4*p+3]=255
const scan=(opts={})=>inspect(a,b,{cloth,...opts})
assert(scan().review.includes(p))
assert.equal(scan().corrected.length,0)
const pass=scan({allow})
assert.deepEqual(pass.corrected,[p])
assert.equal(pass.outside,1)
assert.deepEqual(inspect(a,pass.result,{allow,cloth}).corrected,[])
assert(scan({allow,protect}).result.d.equals(b.d))
projection.d.set(red,p*4)
assert(scan({allow,projection}).result.d.equals(b.d))
projection.d.fill(0)
projection.d.set(red,(p+1)*4)
assert(scan({allow,projection}).result.d.equals(b.d))
projection.d.set(white,(p+1)*4)
assert(scan({allow,projection}).result.d.equals(pass.result.d))
const alpha=Buffer.from(b.d);alpha[3]=129
assert.throws(()=>inspect(a,{...b,d:alpha}),/alpha/)
assert.throws(()=>inspect(a,b,{protect:{...protect,w:13}}),/canvas/)
assert(pass.result.d.subarray(4*p+4).equals(b.d.subarray(4*p+4)))
assert(pass.result.d.subarray(0,4*p).equals(b.d.subarray(0,4*p)))
for(const colour of [[190,115,30,255],[85,12,10,0],[4,3,4,255]]){
 a.d.set(colour,4*p);b.d.set(colour,4*p)
 assert(scan({allow}).result.d.equals(b.d))
}
console.log('PASS outside rim, allow/protect, red print, gold, transparent, alpha, dimensions, idempotence')
