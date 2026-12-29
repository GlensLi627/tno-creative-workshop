#target photoshop
// Run this file from Photoshop. The example creates new documents only.
var baseDir=File($.fileName).parent.parent.parent;
var demoDir=Folder(baseDir.fsName+'/outputs');
if(!demoDir.exists&&!demoDir.create())throw Error('Cannot create outputs');
var dest=Folder(demoDir.fsName+'/study-'+new Date().getTime());
if(dest.exists||!dest.create())throw Error('Choose a fresh output');
var ICON_JOB={root:baseDir.fsName,output:dest.fsName,items:[
 {id:'study',width:120,height:120,layers:[
  {name:'Disc',color:'71685B',x:60,y:60,w:96,h:96,effects:[{type:'shadow',color:'151922',dy:3,blur:2}]},
  {name:'Steel',file:'art/materials/metal_plate_04.jpg',texture:true,x:60,y:60,opacity:40},
  {name:'Plate',color:'BBB199',points:[[25,42],[95,42],[95,78],[25,78]],material:'metal',
   darkArea:[[25,66],[95,70],[95,78],[25,78]],litArea:[[25,42],[95,42],[95,46],[25,48]]}
 ]}
]};
#include "build.jsx"
ICON_JOB.items=[{id:'finish',width:120,height:120,layers:[{file:'outputs/'+dest.name+'/study.psd'}],
 finish:{reduce:[],levels:[5,248,1],desat:12,dark:18,shadows:[[[25,78],[95,78],[95,82],[25,82]]],
 textures:[['rusty_iron_02.jpg',0,0,720,1.4,'Wear',22]],specular:true}}];
#include "patina.jsx"
alert(dest.fsName);
