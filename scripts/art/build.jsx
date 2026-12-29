(function(){
var job=ICON_JOB,root=job.root+'/',output=job.output+'/',u=app.preferences.rulerUnits,q=app.displayDialogs,own=[],sid=stringIDToTypeID,cid=charIDToTypeID,prev=app.documents.length?app.activeDocument:null;
function openSource(rel){
 var f=File(root+rel),a=null,opened=false;if(!f.exists)throw Error('Missing '+rel);
 for(var i=0;i<app.documents.length;i++){try{if(app.documents[i].fullName.fsName==f.fsName){a=app.documents[i];break}}catch(e){}}
 if(!a){a=app.open(f);opened=true}
 app.activeDocument=a;var b=a.duplicate('source copy');own.push(b);if(opened)a.close(SaveOptions.DONOTSAVECHANGES);app.activeDocument=b;return b
}
function closeCopy(t){t.close(SaveOptions.DONOTSAVECHANGES);own.pop()}
#include "modern.jsx"
#include "material.jsx"
function place(d,s){
 if(!s.file && s.color)return paint(d,s);
 var t=openSource(s.file);
 if(s.crop)t.crop(s.crop);
 if(t.mode!=DocumentMode.RGB)t.changeMode(ChangeMode.RGB);
 if(t.bitsPerChannel!=BitsPerChannelType.EIGHT)t.bitsPerChannel=BitsPerChannelType.EIGHT;
 if(t.layers.length>1){t.artLayers.add();t.mergeVisibleLayers()}
 if(!s.texture)t.trim(TrimType.TRANSPARENT);
 if(typeof s.saturation=="number" && s.saturation<0){
var gray=t.activeLayer.duplicate();
t.activeLayer=gray;
executeAction(cid("Dstt"),new ActionDescriptor(),DialogModes.NO);
gray.opacity=Number(Math.min(100,-s.saturation));
gray.merge();
}
 if(s.contrast)t.activeLayer.adjustBrightnessContrast(0,s.contrast);
 if(s.angle)t.rotateCanvas(s.angle);
 if(s.angle)t.trim(TrimType.TRANSPARENT);
 var scale=s.texture?Math.max(d.width.value/t.width.value,d.height.value/t.height.value):Math.min(s.w/t.width.value,s.h/t.height.value);
 t.resizeImage(Math.max(1,Math.round(t.width.value*scale)),null,72,ResampleMethod.BICUBICSHARPER);
 var l=t.activeLayer.duplicate(d,ElementPlacement.PLACEATBEGINNING);closeCopy(t);app.activeDocument=d;d.activeLayer=l;l.name=s.name;
 var b=l.bounds;l.translate(Math.round(s.x-(b[0].value+b[2].value)/2),Math.round(s.y-(b[1].value+b[3].value)/2));
 if(s.fx&&s.fx!='none')throw Error('Use effects instead of private style presets');
 if(s.texture){l.blendMode=BlendMode.SOFTLIGHT;l.grouped=true}
 l.opacity=s.opacity===undefined?100:s.opacity;return l
}
function light(d,s,bright){
 var l=d.artLayers.add();l.name=bright?'定向受光 · 暖银':'下缘与背光 · 冷灰';l.grouped=true;l.blendMode=bright?BlendMode.SOFTLIGHT:BlendMode.MULTIPLY;
 var x=s.x,y=s.y,w=s.w,h=s.h,c=new SolidColor();c.rgb.hexValue=bright?'FFE9C4':'13202A';
 var z=bright?[[x-.6*w,y-.6*h],[x+.55*w,y-.6*h],[x-.55*w,y+.27*h]]:[[x-.6*w,y+.45*h],[x+.6*w,y-.14*h],[x+.6*w,y+.65*h],[x-.6*w,y+.65*h]];
 d.selection.select(z,SelectionType.REPLACE,Math.max(1,Math.round(h*.11)),true);d.selection.fill(c);d.selection.deselect();l.opacity=bright?s.light:s.shade;
}
try{
 app.displayDialogs=DialogModes.NO;app.preferences.rulerUnits=Units.PIXELS;

 var o=new PhotoshopSaveOptions();o.layers=true;o.embedColorProfile=true;
 for(var k=0;k<job.items.length;k++){
 var a=job.items[k];
 if(!/^[A-Za-z0-9_-]+$/.test(a.id)||File(output+a.id+'.psd').exists||File(output+a.id+'.png').exists)throw Error('Invalid or existing output');
 var d=app.documents.add(a.width,a.height,72,a.id,NewDocumentMode.RGB,DocumentFill.TRANSPARENT,1,BitsPerChannelType.EIGHT,'sRGB IEC61966-2.1');own.push(d);var blank=d.activeLayer;
 for(var j=0;j<a.layers.length;j++){
 var s=a.layers[j],l=place(d,s);
 filterLayer(d,l,s);modern(d,l,s);material34(d,l,s);
 if(s.shade)light(d,s,false);if(s.light)light(d,s,true);
 }
 blank.remove();d.saveAs(File(output+a.id+'.psd'),o,true,Extension.LOWERCASE);
 d.saveAs(File(output+a.id+'.png'),new PNGSaveOptions(),true);closeCopy(d)
 }
 return 'OK'
}catch(e){throw e}
finally{for(var i=own.length-1;i>=0;i--)try{own[i].close(SaveOptions.DONOTSAVECHANGES)}catch(e){}app.preferences.rulerUnits=u;app.displayDialogs=q;if(prev)try{app.activeDocument=prev}catch(e){}}
})();
