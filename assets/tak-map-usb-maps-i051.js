/* i051: temporary external basemaps and server-side copy importer. */
(function(W,D){'use strict';
const API='/api/tak-map/usb-maps-i051',el=id=>D.getElementById(id),selected=new Set();
let inventory={maps:[],basemaps:[],jobs:[],free_bytes:0},lastSignature='',lastComplete='',lastInternal='',busy=false,dialog=null,error='',source='all';
const h=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const bytes=x=>{x=Number(x)||0;return x>=1e9?(x/1e9).toFixed(2)+' GB':x>=1e6?(x/1e6).toFixed(1)+' MB':(x/1e3).toFixed(1)+' KB'};
function cfg(){try{return config}catch(_){return null}}
function sync(data){
 const c=cfg();if(!c||!Array.isArray(c.basemaps))return;
 const fresh=data.basemaps||[],old=c.basemaps.filter(b=>b.temporary||String(b.id).startsWith('usb_'));
 const sig=JSON.stringify(fresh);if(sig===lastSignature&&JSON.stringify(old)===sig)return;
 lastSignature=sig;
 const remaining=c.basemaps.filter(b=>!b.temporary&&!String(b.id).startsWith('usb_'));
 c.basemaps=[...remaining,...fresh];
 try{renderBasemaps()}catch(_){W.TakMapBaseStackI673?.syncCatalog()}
 try{if(typeof terrain3DActive!=='undefined'&&terrain3DActive)refreshTerrain3DBaseLayer()}catch(_){}
}
async function request(path,body){const r=await fetch(path,{credentials:'same-origin',cache:'no-store',...(body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{})});const j=await r.json();if(!r.ok||!j.ok)throw Error(j.error||'HTTP '+r.status);return j}
async function poll(){if(busy||!cfg())return;busy=true;try{
 const j=await request(API);inventory=j;
 const present=new Set(j.maps.map(x=>x.id));for(const id of selected)if(!present.has(id))selected.delete(id);
 const complete=j.jobs.filter(x=>x.completed>0).map(x=>x.id+':'+x.completed).join('|');
 if(complete!==lastComplete||j.internal_signature!==lastInternal){lastComplete=complete;lastInternal=j.internal_signature;try{await refreshOfflineMaps(true)}catch(_){}}
 sync(j);
 if(dialog?.open)render();
 }catch(e){if(dialog?.open){error=String(e.message||e);render()}}finally{busy=false}}
function filtered(){return inventory.maps.filter(x=>source==='all'||x.source===source)}
function render(){if(!dialog)return;const rows=filtered(),groups=new Map();for(const m of rows){const k=m.region||'Other maps';if(!groups.has(k))groups.set(k,[]);groups.get(k).push(m)}
 const current=rows.filter(m=>selected.has(m.id)),total=current.reduce((n,m)=>n+Number(m.size_bytes||0),0),jobs=inventory.jobs||[],active=jobs.some(j=>['queued','copying'].includes(j.state));
 const scroll=el('usbListI051')?.scrollTop||0;
 el('usbListI051').innerHTML=groups.size?[...groups].map(([name,maps])=>`<div class="usb-group-i051"><strong>${h(name)}</strong><button type="button" data-group="${h(name)}">Select Group</button></div>`+maps.map(m=>`<label class="usb-row-i051"><input type="checkbox" data-map="${h(m.id)}" ${selected.has(m.id)?'checked':''}><span><b>${h(m.name)}</b><small>${h(m.source==='usb'?'USB':'Server directory')} · z${m.min_zoom}–${m.max_zoom} · ${h(m.format.toUpperCase())} ${m.partial?'· Partial':''}</small></span><small>${bytes(m.size_bytes)}</small></label>`).join('')).join(''):'<p class="muted">No eligible maps detected. Connect USB storage containing XTAK-VEIL-MAPS or raster MBTiles.</p>';
 el('usbListI051').scrollTop=scroll;
 el('usbListI051').querySelectorAll('[data-map]').forEach(x=>x.onchange=()=>{x.checked?selected.add(x.dataset.map):selected.delete(x.dataset.map);render()});
 el('usbListI051').querySelectorAll('[data-group]').forEach(x=>x.onclick=()=>{const group=groups.get(x.dataset.group),all=group.every(m=>selected.has(m.id));group.forEach(m=>all?selected.delete(m.id):selected.add(m.id));render()});
 el('usbSummaryI051').textContent=`${current.length} selected · ${bytes(total)} required · ${bytes(inventory.free_bytes)} free`;
 el('usbStatusI051').textContent=error||inventory.scan_error||(inventory.verifying?`Verifying ${inventory.verifying} map file(s) in background…`:'Verified maps are ready. USB maps can be used directly in Basemaps.');
 el('usbStartI051').disabled=!current.length||total>inventory.free_bytes||active;
 el('usbJobsI051').innerHTML=jobs.slice(-5).reverse().map(j=>`<div class="usb-job-i051"><b>${h(j.state)} · ${j.completed}/${j.count} maps</b><small>${h(j.current)}</small><progress max="${Math.max(1,j.total)}" value="${j.done}"></progress><small>${bytes(j.done)} / ${bytes(j.total)}${j.state==='copying'?' · '+bytes(j.speed)+'/s · '+Math.ceil((j.total-j.done)/Math.max(1,j.speed))+'s remaining':''}</small>${j.error?`<small>${h(j.error)}</small>`:''}${['queued','copying'].includes(j.state)?`<button type="button" data-cancel="${h(j.id)}">Cancel Import</button>`:''}</div>`).join('');
 el('usbJobsI051').querySelectorAll('[data-cancel]').forEach(x=>x.onclick=async()=>{try{await request('/api/tak-map/usb-cancel-i051',{id:x.dataset.cancel});await poll()}catch(e){error=e.message;render()}});
}
function open(){if(!dialog){dialog=D.createElement('dialog');dialog.id='usbImportI051';dialog.innerHTML=`<header><b>Import Maps</b><button type="button" id="usbCloseI051" aria-label="Close">×</button></header><main><p>Copy selected maps to internal storage. USB maps are automatically available as temporary basemaps while connected.</p><div class="usb-actions-i051"><select id="usbSourceI051" aria-label="Map source"><option value="all">All server sources</option><option value="usb">USB storage</option><option value="server">Configured server directories</option></select><button type="button" id="usbAllI051">Select All</button></div><div id="usbStatusI051" role="status"></div><div id="usbListI051"></div><div id="usbJobsI051"></div></main><footer><small id="usbSummaryI051"></small><button type="button" id="usbStartI051">Import Selected Maps</button></footer>`;D.body.append(dialog);el('usbCloseI051').onclick=()=>dialog.close();el('usbSourceI051').onchange=e=>{source=e.target.value;render()};el('usbAllI051').onclick=()=>{const rows=filtered(),all=rows.every(m=>selected.has(m.id));rows.forEach(m=>all?selected.delete(m.id):selected.add(m.id));render()};el('usbStartI051').onclick=async()=>{try{error='';el('usbStartI051').disabled=true;await request('/api/tak-map/usb-import-i051',{ids:filtered().filter(m=>selected.has(m.id)).map(m=>m.id)});selected.clear();await poll()}catch(e){error=e.message;render()}}}
 if(!dialog.open)dialog.showModal();render();poll();}
function attach(){const host=el('offlineMapRows');if(host&&!el('usbImportButtonI051')){const b=D.createElement('button');b.id='usbImportButtonI051';b.type='button';b.className='layer-button';b.textContent='Import Maps';b.onclick=open;host.insertAdjacentElement('beforebegin',b)}}
const css=D.createElement('style');css.textContent=`#usbImportI051{width:min(620px,calc(100vw - 32px));max-height:calc(100dvh - 32px);padding:0;background:#152631;color:#e5eff6;border:1px solid #486475;border-radius:10px;box-shadow:0 16px 60px #0009}#usbImportI051[open]{display:flex;flex-direction:column}#usbImportI051::backdrop{background:#0007}#usbImportI051 header,#usbImportI051 footer{padding:12px;display:flex;align-items:center;justify-content:space-between;gap:10px;flex:none;background:#1b303d}#usbImportI051 main{overflow:auto;min-height:0;padding:12px}#usbImportI051 button,#usbImportI051 select{background:#263e4d;border:1px solid #49677b;border-radius:5px;color:#e5eff6;padding:7px 10px}#usbImportI051 button:disabled{opacity:.45}#usbImportI051 p,#usbImportI051 small,#usbStatusI051{font-size:12px;color:#afc5d2}#usbListI051{max-height:340px;overflow:auto;margin:10px 0;border:1px solid #425969;border-radius:6px}#usbListI051 p{padding:10px}#usbImportI051 .usb-row-i051{display:flex;align-items:center;gap:10px;padding:9px;border-bottom:1px solid #2f4653}#usbImportI051 .usb-row-i051 span{flex:1;min-width:0;overflow-wrap:anywhere}#usbImportI051 small{display:block}#usbImportI051 .usb-group-i051,#usbImportI051 .usb-actions-i051{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:8px}#usbImportI051 .usb-group-i051{background:#1c3544}#usbImportI051 .usb-job-i051{display:grid;gap:5px;border:1px solid #425969;padding:8px;margin:5px 0;border-radius:6px}#usbImportI051 progress{width:100%;accent-color:#81aec5}#usbStatusI051{padding:7px 0}`;D.head.append(css);
W.TakMapUSBMapsI051={open,poll,sync,attach};setInterval(()=>{attach();poll()},2500);attach();poll();
})(window,document);
