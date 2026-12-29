// Local, artist-assigned receiving areas only. No automatic flare or full-canvas grade.
function material34(d,l,s){
 if(!s.material)return;
 var table={metal:[1.0,25,37,'FFF2CD'],cloth:[2.9,18,23,'FFDBBB'],paper:[2.0,12,17,'FFF2DC'],skin:[3.4,11,15,'FFD8C4'],mist:[4.4,6,9,'D9E1EA']};
 var cfg=table[s.material],top=l;
 function tone(points,isLight){
  if(!points)return;
  d.activeLayer=top;
  var layer=d.artLayers.add(); layer.name=s.material+(isLight?' · 受光面':' · 背光面');
  layer.grouped=true;
  layer.blendMode=isLight?(s.material=='metal'?BlendMode.SCREEN:BlendMode.SOFTLIGHT):BlendMode.MULTIPLY;
  var c=isLight?(s.lightColor||cfg[3]):(s.shadowColor||'251D22');
  var feather=Math.max(0.4,cfg[0]*Math.min(d.width.value,d.height.value)/120);
  d.selection.select(points,SelectionType.REPLACE,feather,true);
  d.selection.fill(ink(c),ColorBlendMode.NORMAL,100,false);d.selection.deselect();
  layer.opacity=cfg[isLight?2:1];top=layer;
 }
 tone(s.darkArea,false);tone(s.litArea,true);
}
