// Lossless 8-bit RGB/RGBA IO for the Photoshop plate builder.
const fs=require('node:fs'), z=require('node:zlib')
function load(file) {
 let p=fs.readFileSync(file),w=p.readUInt32BE(16),h=p.readUInt32BE(20),c=({2:3,6:4})[p[25]]
 if(!p.subarray(0,8).equals(Buffer.from('89504e470d0a1a0a','hex'))||!w||!h||w*h>16777216||p[24]!=8||!c||p[28])throw Error(file+' format')
 let ids=[]
 for(let pos=8;pos+8<p.length;){let size=p.readUInt32BE(pos);if(p.toString('ascii',pos+4,pos+8)==='IDAT')ids.push(p.subarray(pos+8,pos+size+8));pos+=size+12}
 let size=(w*c+1)*h,raw=z.inflateSync(Buffer.concat(ids),{maxOutputLength:size}),d=Buffer.alloc(4*w*h)
 if(raw.length!==size)throw Error('PNG size')
 for(let y=0,off=0;y<h;y++){
  let filter=raw[off++];if(filter>4)throw Error('PNG filter')
  for(let x=0;x<w;x++){
   let j=(y*w+x)*4
   for(let ch=0;ch<c;ch++){
    let a=x?d[j+ch-4]:0,b=y?d[j+ch-w*4]:0,k=x&&y?d[j+ch-4-w*4]:0
    let l=Math.abs(b-k),m=Math.abs(a-k),r=Math.abs(b+a-k*2)
    let val=filter==0?0:filter==1?a:filter==2?b:filter==3?(a+b)>>1:l<=m&&l<=r?a:m<=r?b:k
    d[j+ch]=val+raw[off++]
   }
   if(c==3)d[j+3]=255
  }
 }
 return {w,h,d}
}
function chunk(kind,data){
 let out=Buffer.alloc(data.length+12)
 out.writeUInt32BE(data.length);out.write(kind,4);data.copy(out,8)
 out.writeUInt32BE(z.crc32(out.subarray(4,-4)),out.length-4);return out
}
function save(file,{w,h,d}){
 const head=Buffer.alloc(13)
 head.writeUInt32BE(w);head.writeUInt32BE(h,4);head[8]=8;head[9]=6
 let raw=Buffer.alloc((w*4+1)*h)
 for(let y=0;y<h;y++)d.copy(raw,(w*4+1)*y+1,y*w*4,(y+1)*w*4)
 fs.writeFileSync(file,Buffer.concat([Buffer.from('89504e470d0a1a0a','hex'),chunk('IHDR',head),chunk('IDAT',z.deflateSync(raw)),chunk('IEND',Buffer.alloc(0))]),{flag:'wx'})
}
module.exports={load,save}
