// Evaluated within build.jsx. Coordinates and blur radii use final canvas pixels.
function ink(hex){var c=new SolidColor();c.rgb.hexValue=hex;return c}
function mode(m){
 var t={soft:BlendMode.SOFTLIGHT,overlay:BlendMode.OVERLAY,screen:BlendMode.SCREEN,multiply:BlendMode.MULTIPLY,color:BlendMode.COLORBLEND,normal:BlendMode.NORMAL};
 if(!t[m])throw Error("Unknown blend "+m);return t[m]
}
function poly(d,p,h,feather,op){
 d.selection.select(p,SelectionType.REPLACE,feather||0,true);
 d.selection.fill(ink(h),ColorBlendMode.NORMAL,op||100,false);d.selection.deselect()
}
function circle(d,x,y,rx,ry,hex,op){
 var p=[];for(var i=0;i<48;i++){var a=i*Math.PI/24;p.push([x+rx*Math.cos(a),y+ry*Math.sin(a)])}
 poly(d,p,hex,0,op)
}
function paint(d,s){
 var l=d.artLayers.add();l.name=s.name;var x=s.x,y=s.y,w=s.w,h=s.h;
 if(s.points)poly(d,s.points,s.color,s.feather);
 else circle(d,x,y,w/2,h/2,s.color);
 return l
}
function filterLayer(d,l,s){
 var w=d.width.value,h=d.height.value;
 d.activeLayer=l;
 if(s.mask){d.selection.select(s.mask,SelectionType.REPLACE,s.feather||0,true);d.selection.invert();d.selection.clear();d.selection.deselect()}
 if(s.blur)l.applyGaussianBlur(s.blur);
 if(s.motion)l.applyMotionBlur(s.motion[0],s.motion[1]);
 if(s.blend)l.blendMode=mode(s.blend);
 if(s.clip)l.grouped=true;
 if(s.opacity!==undefined)l.opacity=s.opacity;
 if(s.tint){l.transparentPixelsLocked=true;d.selection.selectAll();d.selection.fill(ink(s.tint),ColorBlendMode.COLOR,s.strength||90,true);d.selection.deselect();l.transparentPixelsLocked=false}
}
function modern(d,l,s){
 var fx=s.effects||[],w=d.width.value,h=d.height.value,top=l;
 for(var i=0;i<fx.length;i++){
 var e=fx[i],t=e.type,n=e.name||t,m,p,x,y;
 function dup(title,under){
 d.activeLayer=l;var a=l.duplicate();a.move(under?l:top,under?ElementPlacement.PLACEAFTER:ElementPlacement.PLACEBEFORE);d.activeLayer=a;a.name=title;a.grouped=false;if(!under)top=a;return a
 }
 function wash(a,c,blend){a.transparentPixelsLocked=true;d.selection.selectAll();d.selection.fill(ink(c),blend||ColorBlendMode.NORMAL,100,true);d.selection.deselect();a.transparentPixelsLocked=false}
 function add(title){d.activeLayer=top;var a=d.artLayers.add();a.name=title;top=a;return a}
 if(t=='rim'||t=='shadow'||t=='ghost'||t=='motion'){
 m=dup(n,true);
 if(e.color)wash(m,e.color,t=='ghost'?ColorBlendMode.COLOR:ColorBlendMode.NORMAL);
 m.translate(e.dx||0,e.dy||0);
 if(t=='motion')m.applyMotionBlur(e.angle||0,e.distance||10);
 if(e.blur)m.applyGaussianBlur(e.blur);
 m.opacity=e.opacity||60;
 }else if(t=='split'){
 for(var z=0;z<2;z++){
 m=dup(n+(z?' R':' B'),true);wash(m,z?'FF2033':'00EFFF',ColorBlendMode.MULTIPLY);m.translate((e.distance||2)*(z?1:-1),0);m.opacity=e.opacity||85;
 }
 }else if(t=='chips'){
 for(var k=0;k<e.parts.length;k++){p=e.parts[k];m=dup(n+' '+(k+1),false);d.selection.select(p[0]);d.selection.invert();d.selection.clear();d.selection.deselect();m.translate(p[1],p[2]);if(p[3])m.rotate(p[3]);d.activeLayer=l;d.selection.select(p[0]);d.selection.clear();d.selection.deselect()}
 }else if(t=='grain'||t=='print'||t=='grade'){
 m=add(n);m.grouped=true;
 if(t=='print'){
 for(y=1;y<h;y+=e.step||3)poly(d,[[0,y],[w,y],[w,y+1],[0,y+1]],e.color||'100E14');
 }else{
 if(e.area)d.selection.select(e.area,SelectionType.REPLACE,e.feather||0,true);else d.selection.selectAll();
 d.selection.fill(ink(e.color||'808080'));d.selection.deselect();
 if(t=='grain')m.applyAddNoise(e.amount||30,NoiseDistribution.GAUSSIAN,true)
 }
 m.blendMode=mode(e.blend||(t=='grade'?'color':t=='print'?'multiply':'soft'));m.opacity=e.opacity||30;
 }else if(t=='flare'||t=='smoke'){
 m=add(n);x=e.x;y=e.y;var r=e.r;
 if(t=='flare'){
 circle(d,x,y,r,r,e.color,70);m.applyGaussianBlur(r*.45);
 m=add(n+' · core');circle(d,x,y,r*.39,r*.39,'FFF8DF',100);circle(d,x,y,r*1.7,0.65,e.color,72);m.applyGaussianBlur(Math.max(0.6,r*.13));
 }else{
 for(var j=0;j<17;j++)circle(d,x+(j-8)*r*.24,y+Math.cos(j*3)*r*.36,r*(.35+.24*Math.sin(j*5)),r*(.33+.16*Math.cos(j*2)),e.color,38);
 m.applyGaussianBlur(r*.22)
 }
 m.blendMode=BlendMode.SCREEN;m.opacity=e.opacity||70
 }else throw Error('Unknown effect '+t);
 }
 d.activeLayer=top;
}
