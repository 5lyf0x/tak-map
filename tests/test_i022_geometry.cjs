const fs=require('fs'),vm=require('vm'),assert=require('assert');
const src=fs.readFileSync(require('path').join(__dirname,'../assets/tak-map-context-sidebar-i572.js'),'utf8');
function extract(name,next){const a=src.indexOf('  function '+name+'('),b=src.indexOf('  function '+next+'(',a+1);assert(a>=0&&b>a);return src.slice(a,b)}
const ctx=vm.createContext({text:x=>String(x??''),finite:x=>x!=null&&Number.isFinite(Number(x))});
vm.runInContext(extract('haversineMeters','formatDistanceMeters')+'\n'+extract('explicitShapeTypeI022','cloneI639')+'\n'+extract('xyFromI639','makeShapeDraftI640'),ctx);
vm.runInContext(`
if(shapeKindI639({properties:{shape_type:'circle'},cot_type:'u-d-f'})!=='circle')throw Error('Circle type');
if(shapeKindI639({properties:{shape_type:'square'}})!=='rectangle')throw Error('Square type');
const origin=[34,-118],points=[[0,0],[100,0],[100,100],[0,100]].map(p=>llFromI639(origin,p));
if(!squareI022({shape_type:'square'},points))throw Error('Square detection');
if(squareI022({shape_type:'rectangle'},points))throw Error('Explicit rectangle must stay rectangle');
const out=constrainedCornerI022(points,2,llFromI639(origin,[170,80]),true),sides=out.map((p,i)=>haversineMeters(p,out[(i+1)%4]));
if(Math.max(...sides)-Math.min(...sides)>.01)throw Error('Square side equality');
const rect=constrainedCornerI022(points,2,llFromI639(origin,[170,80]),false),a=xyFromI639(rect[0],rect[1]),b=xyFromI639(rect[0],rect[3]);
if(Math.abs(a[0]*b[0]+a[1]*b[1])>.01)throw Error('Rectangle right angle');
for(let i=0;i<72;i++)if(Math.abs(haversineMeters(origin,destinationI639(origin,i*5,1000))-1000)>2)throw Error('Circle distance');
`,ctx);
console.log('PASS: actual source shape classification, explicit rectangle retention, square side equality, rectangle orthogonality, circle geodesic radius');
