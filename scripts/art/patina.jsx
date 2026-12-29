(function(){
var job=ICON_JOB,root=job.root+'/',output=job.output+'/',sid=stringIDToTypeID,cid=charIDToTypeID;
var u=app.preferences.rulerUnits,q=app.displayDialogs,prev=app.documents.length?app.activeDocument:null,d,base,top,active=[],f;
function copy(path){
 var file=File(root+path),a=null;
 for(var i=0;i<app.documents.length;i++)try{if(app.documents[i].fullName.fsName==file.fsName)a=app.documents[i]}catch(e){}
 var opened=!a;if(opened)a=app.open(file);app.activeDocument=a;var z=a.duplicate();active.push(z);if(opened)a.close(SaveOptions.DONOTSAVECHANGES);app.activeDocument=z;return z
}
function closeDoc(z){z.close(SaveOptions.DONOTSAVECHANGES);active.pop()}
function col(c){var v=new SolidColor();v.rgb.hexValue=c;return v}
function set(l,n,m,o,clip){d.activeLayer=l;l.name=n;l.blendMode=m;l.opacity=o;if(clip)l.grouped=true;top=l;return l}
function layer(n,m,o,c){d.activeLayer=top;return set(d.artLayers.add(),n,m,o,c)}
function clone(n,m,o){d.activeLayer=base;var l=base.duplicate();if(top!=base)l.move(top,ElementPlacement.PLACEBEFORE);d.activeLayer=l;l.rasterize(RasterizeType.ENTIRELAYER);return set(l,n,m,o,true)}
function fill(p,c,op){d.selection.select(p,SelectionType.REPLACE,0,true);d.selection.fill(col(c),ColorBlendMode.NORMAL,op,false);d.selection.deselect()}
function disc(x,y,w,h,c,o){var p=[];for(var i=0;i<32;i++){var a=i*Math.PI/16;p.push([x+w*Math.cos(a),y+h*Math.sin(a)])}fill(p,c,o)}
function texture(t){
 var z=copy('art/materials/'+t[0]);z.crop([t[1],t[2],t[1]+t[3],t[2]+t[3]]);z.resizeImage(Math.max(d.width.value,d.height.value),null,72,ResampleMethod.BICUBICSHARPER);
 executeAction(cid('Dstt'),new ActionDescriptor(),DialogModes.NO);var l=z.activeLayer.duplicate(d,ElementPlacement.PLACEATBEGINNING);closeDoc(z);app.activeDocument=d;d.activeLayer=l;
 var b=l.bounds;l.translate(-b[0].value,-b[1].value);l.applyHighPass(t[4]);l.adjustLevels(98,158,1,0,255);set(l,t[5],BlendMode.SOFTLIGHT,t[6],true);
 if(t[7]){d.selection.select(t[7],SelectionType.REPLACE,4,true);d.selection.invert();d.selection.clear();d.selection.deselect()}
}
function beam(b){
 var x=b[0],y=b[1],dx=b[2]-x,dy=b[3]-y,len=Math.sqrt(dx*dx+dy*dy),ux=-dy/len,uy=dx/len,c=b[4],r=b[5];
 function point(k,v){return [x+k*dx+ux*v,y+k*dy+uy*v]}
 var l=layer('斜射光 · 漫反射',BlendMode.SOFTLIGHT,79,true);fill([point(-.12,-6),point(-.12,6),point(1,r),point(1,-r)],c,100);l.applyGaussianBlur(6);
 l=layer('斜射光 · 尘隙',BlendMode.SCREEN,b[6],true);
 var g=[[-.91,-.72,.73,46],[-.60,-.54,.91,69],[-.38,.13,.83,63],[.22,.36,1,57],[.58,.82,.69,32]];
 for(var j=0;j<g.length;j++){var h=g[j];fill([point(0,h[0]*4),point(0,h[1]*4),point(h[2],r*h[1]),point(h[2],r*h[0])],c,h[3])}
 l.applyGaussianBlur(1.15);
 l=layer('光源 · 空气散射',BlendMode.SCREEN,b[7],false);disc(x,y,b[8],b[8],c,100);l.applyGaussianBlur(b[8]*.73);
 l=layer('光源 · 高光',BlendMode.SCREEN,b[7],false);disc(x,y,b[8]*.44,b[8]*.4,'FFF9E9',100);l.applyGaussianBlur(1.6)
}
try{
 app.preferences.rulerUnits=Units.PIXELS;app.displayDialogs=DialogModes.NO;
 var opts=new PhotoshopSaveOptions();opts.layers=true;opts.embedColorProfile=true;
 for(var k=0;k<job.items.length;k++){
 var a=job.items[k];if(!/^[A-Za-z0-9_-]+$/.test(a.id)||File(output+a.id+'.psd').exists||File(output+a.id+'.png').exists)throw Error('Invalid or existing output');
 f=a.finish;d=copy(a.layers[0].file);
 if(d.width.value!=a.width||d.height.value!=a.height)throw Error('Surface pass must match the source canvas');
 if(f.beam && (f.beam.length!=9||(f.beam[0]==f.beam[2]&&f.beam[1]==f.beam[3])))throw Error('Invalid beam');
 if(!f.beam && f.glints && f.glints.length)throw Error('Specify beam before glints');
 for(var i=0;i<d.layers.length;i++){var item=d.layers[i];for(var j=0;j<f.reduce.length;j++)if(item.name.indexOf(f.reduce[j][0])==0)item.opacity=Math.min(item.opacity,f.reduce[j][1])}
 d.activeLayer=d.layers[d.layers.length-1];var ref=new ActionReference(),desc=new ActionDescriptor();ref.putIdentifier(sid('layer'),d.layers[0].id);desc.putReference(cid('null'),ref);desc.putEnumerated(sid('selectionModifier'),sid('selectionModifierType'),sid('addToSelectionContinuous'));desc.putBoolean(sid('makeVisible'),false);executeAction(cid('slct'),desc,DialogModes.NO);executeAction(sid('newPlacedLayer'),new ActionDescriptor(),DialogModes.NO);
 base=top=d.activeLayer;base.name='原始构图 · 双击编辑部件';
 var l=clone('银盐 · 密度曲线',BlendMode.NORMAL,100);l.adjustLevels(f.levels[0],f.levels[1],f.levels[2],1,248);
 var g=l.duplicate();set(g,'褪色 · 保留政治色',BlendMode.NORMAL,f.desat,true);executeAction(cid('Dstt'),new ActionDescriptor(),DialogModes.NO);
 for(j=0;j<f.textures.length;j++)texture(f.textures[j]);
 l=layer('背光 · 局部压暗',BlendMode.MULTIPLY,f.dark,true);
 for(j=0;j<f.shadows.length;j++)fill(f.shadows[j],'110F17',100);l.applyGaussianBlur(6);
 l=clone('边缘 · 细节对比',BlendMode.OVERLAY,42);l.applyHighPass(1.35);
 if(f.beam||f.specular===true){l=clone('反射 · 仅高亮处',BlendMode.SCREEN,42);l.adjustLevels(189,255,.85,0,255);l.applyGaussianBlur(1.3);}
 if(f.beam){
 beam(f.beam);
 if(f.glints&&f.glints.length){
 l=layer('反光 · 材质亮边',BlendMode.SCREEN,77,true);
 for(j=0;j<f.glints.length;j++){var h=f.glints[j];disc(h[0],h[1],h[2],h[3],f.beam[4],93)}l.applyGaussianBlur(.55);
 }}
 d.saveAs(File(output+a.id+'.psd'),opts,true,Extension.LOWERCASE);d.saveAs(File(output+a.id+'.png'),new PNGSaveOptions(),true);closeDoc(d)
 }
 return 'OK'
}catch(e){throw e}
finally{for(var i=active.length-1;i>=0;i--)try{active[i].close(SaveOptions.DONOTSAVECHANGES)}catch(e){}app.preferences.rulerUnits=u;app.displayDialogs=q;if(prev)try{app.activeDocument=prev}catch(e){}}
})();
