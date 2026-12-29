const clamp=(v,a=0,b=1)=>Math.max(a,Math.min(v,b)),bell=x=>Math.exp(-x*x)
function makeDrape(n,r){
 const single=n===9,ship=n===26,right=r===3,baseX=n===39?4:0,baseY=n===39?3:0
 const inv=right?(single?127:ship?133:106):0
 const ax=single?15.35:15.92,ay=single?15.5:10
 const bx=single?33.7:ship?33.86:33.45,by=single?44.35:ship?41.68:40.78
 const cx=single?5.48:ship?(right?5.55:6.20):5.96,cy=single?60.4:ship?55.15:54.20
 const dx=single?16.48:ship?16.32:16.56,dy=single?78.65:ship?72.48:71.08
 function xy(p,q){
   // Coons surface with the measured curvature of the three free edges.
   const u=clamp(p),v=clamp(q),bend=4*v*(1-v),hem=4*u*(1-u)
   let off=single?-.03:(right?-.78:-.33)
   const outer=single? .17*bend : bend*(off-3.1*v*v+.71*Math.sin(6.08*v))
   const inner=single?-.90*bend:-(ship?5.20:3.65)*bend*bell((v-.398)/.406)
   const bottom=single?-.89*hem:-(ship?1.04:.98)*hem
   return [ax+(bx-ax)*p+(cx-ax)*q+(dx-cx-bx+ax)*p*q+outer*(1-u)+inner*u+bottom*v,
   ay+(by-ay)*p+(cy-ay)*q+(dy-cy-by+ay)*p*q+(single?.2:.16)*hem*v]
 }
 return (x,y)=>{
   x=(right?inv-x:x)-baseX;y-=baseY
   let p=clamp((x-ax+.218*(y-ay))/24,-.3,1.3),q=clamp((y-ay-(by-ay)*p)/42,-.25,1.25)
   for(let j=0;j<6;j++){
     let [tx,ty]=xy(p,q),[px,py]=xy(p+.001,q),[qx,qy]=xy(p,q+.001)
     let a=(px-tx)*1000,b=(qx-tx)*1000,c=(py-ty)*1000,d=(qy-ty)*1000,det=a*d-b*c
     if(det<64)break
     p+=clamp(((x-tx)*d-b*(y-ty))/det,-.24,.24)
     q+=clamp(((y-ty)*a-c*(x-tx))/det,-.24,.24)
     if(Math.abs(x-tx)+Math.abs(y-ty)<.0005)break
   }
   let a=clamp(p),b=clamp(q)
   // Preserve the slight rolling of the silk on each side of the middle fold.
   p+=Math.sin(a*2*Math.PI-1.4*b)*.014*Math.sin(a*Math.PI)*Math.sin(b*Math.PI)
   q+=.016*Math.sin((a-.15)*Math.PI*2+.8*b)*Math.sin(b*Math.PI)
   return [q,p]
 }
}

module.exports=makeDrape
