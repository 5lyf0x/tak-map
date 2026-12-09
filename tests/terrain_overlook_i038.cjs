const assert=require('node:assert/strict');
const {geometry,lattice,analyzeGrid,bandPlan,bands,RegionMerge,pickResults,compare,effectiveRadius}=require('../assets/tak-map-terrain-overlook-i037.js');
const src=[{id:'dem',label:'NDM',datum:'unknown',resolution:30},{id:'local',label:'Local',datum:'unknown',resolution:30}];
function analyze(width,height,fn,{step=30,radius=15.24,slope=5,coreCells=60000,split=null,hole=null}={}){
 const rings=[[[0,0],[width,0],[width,height],[0,height]]];if(hole)rings.push(hole);const g={width,height,rings,ll:p=>p};const p=bandPlan(g,step,radius,Math.max(...src.map(s=>s.resolution)),coreCells);const merge=new RegionMerge(),all=[];let evaluated=0,valid=0,qualified=0,steep=0,edge=0,coverage=0,maxCells=0;
 for(const b of bands(p)){const l=lattice(g,step,b),heights=new Float64Array(l.mask.length).fill(NaN),source=new Int32Array(l.mask.length).fill(-1);maxCells=Math.max(maxCells,l.mask.length);for(const c of l.cells){const z=fn(c.coord[0],c.coord[1]);if(z!==null){heights[c.i]=z;source[c.i]=split?.(...c.coord)?1:0}}
 const r=analyzeGrid({...l,heights,source,sources:src,radius,slope,band:true});evaluated+=r.total;valid+=r.valid;qualified+=r.qualified;steep+=r.slopeRejected;edge+=r.edgeRejected;coverage+=r.coverageRejected;for(const row of r.rows)merge.row(row);all.push(...merge.drain())}
 all.push(...merge.finish());return {results:pickResults(all.sort(compare),p.nx,step),regions:all.length,evaluated,valid,qualified,steep,edge,coverage,p,maxCells};
}
for(const deg of [0,1,2,4,6]){let a=analyze(600,600,(x,y)=>100+x*Math.tan(deg*Math.PI/180),{coreCells:100});assert.equal(a.results.length,deg<=5?1:0,JSON.stringify(a));if(deg<=5)assert(a.results[0].maxSlope<=5);else assert(a.steep>0);console.log(`PASS ${deg} degree terrain`)}
assert(Math.abs(effectiveRadius(15.24,30,30)-Math.sqrt(2)*30)<1e-8);console.log('PASS minimum radius fits nine independent samples');
const hill=(x,y,cx,cy,z)=>Math.max(0,z-Math.max(0,Math.hypot(x-cx,y-cy)-180)*.5);
const terrain=(x,y)=>100+Math.max(hill(x,y,1000,1000,500),hill(x,y,5000,3000,300),hill(x,y,9000,8000,400));
const a=analyze(15300,15300,terrain),b=analyze(15300,15300,terrain,{coreCells:20000});assert(a.p.total>261000);assert(a.maxCells<=180000);assert.deepEqual(a.results,b.results);assert.equal(a.evaluated,b.evaluated);assert.equal(a.qualified,b.qualified);assert.deepEqual(a.results.slice(0,3).map(x=>x.elevation),[600,500,400]);console.log(`PASS ${a.p.total} bounding samples, ${a.evaluated} in shape; identical global results with two band sizes; max ${a.maxCells} working cells`);
const flat=analyze(1500,1500,()=>100,{coreCells:153});assert.equal(flat.regions,1);assert.equal(flat.results.length,1);console.log('PASS plateau crosses many batch seams without duplicates');
const split=analyze(1200,1200,(x)=>x<600?100:200,{split:x=>x>=600,coreCells:123});assert.equal(split.results.length,2);assert(split.coverage>0);console.log('PASS mixed source boundary exclusion');
const missing=analyze(1200,1200,(x,y)=>x>450&&x<750?null:100,{coreCells:123});assert(missing.valid<missing.evaluated);assert(missing.coverage>0);assert(missing.results.every(p=>p.maxSlope===0));console.log('PASS missing coverage reported');
const holed=analyze(1200,1200,()=>100,{coreCells:123,hole:[[450,450],[750,450],[750,750],[450,750]]});assert(holed.edge>0);assert(holed.evaluated<1600);console.log('PASS hole excluded from all bands');
