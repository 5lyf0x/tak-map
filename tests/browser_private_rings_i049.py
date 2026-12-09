from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]/'assets'
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page(viewport={'width':1000,'height':750});page.set_default_timeout(5000)
 server={'revision':0,'sets':[]};calls=[]
 def handle(body):
  global server
  if body is not None:
   calls.append(body);assert body['revision']==server['revision'];server={'revision':server['revision']+1,'sets':body['sets']}
  return {'ok':True,**server}
 page.expose_function('privateTransport',handle)
 errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 def load():
  page.set_content('<!doctype html><div id="floatingMapToolbar"><button id="toolMove">Pan</button></div><div id="map" style="position:fixed;top:60px;left:100px;width:800px;height:600px"></div>')
  page.evaluate('''()=>{window.fetch=async(path,opt)=>({ok:true,json:()=>privateTransport(opt?.body?JSON.parse(opt.body):null)});window.activeMapTool='move';window.setActiveMapTool=t=>activeMapTool=t;window.selected=[];window.TakMapContextSidebarI572={showObject:o=>selected.push(o.uid)};window.layers=[];const container=document.querySelector('#map');window.map={getContainer:()=>container,getCenter:()=>({lat:34,lng:-118}),_findEventTargets:()=>[],_fireDOMEvent(){},mouseEventToLatLng:()=>({lat:34,lng:-118}),latLngToLayerPoint:()=>({x:300,y:300}),latLngToContainerPoint:()=>({x:300,y:300}),hasLayer:l=>layers.includes(l),eachLayer:f=>layers.slice().forEach(f),on(){},off(){},fire(){},addLayer(g){layers.push(...g.items)},removeLayer(g){layers=layers.filter(l=>!g.items.includes(l))}};container.addEventListener('click',e=>map._fireDOMEvent(e,'click'));function marker(pos,opts){return {pos,options:opts,on(){return this},addTo(g){g.items.push(this);return this}}}window.L={layerGroup:()=>({items:[],addTo(m){m.addLayer(this);return this}}),polyline:(pts,opts)=>({pts,options:opts,_containsPoint:()=>true,addTo(g){g.items.push(this);return this}}),marker,divIcon:o=>o,DomEvent:{stopPropagation(){}},latLng:(lat,lng)=>({lat,lng})};}''')
  page.add_script_tag(content=(root/'tak-map-range-rings-i669.js').read_text());page.add_script_tag(content=(root/'tak-map-terrain-overlook-i037.js').read_text());page.wait_for_function("!document.getElementById('toolRangeRingsI669').disabled")
 load();page.locator('#toolRangeRingsI669').click();page.locator('#trNameI669').fill('Base Camp');page.locator('#trApplyI669').click();page.wait_for_function('TakMapRangeRingsI669.sets.length===1');assert server['sets'][0]['name']=='Base Camp';assert page.locator('#takRangeModalI669').is_hidden()
 page=b.new_page(viewport={'width':1000,'height':750});page.set_default_timeout(5000);page.expose_function('privateTransport',handle);page.on('pageerror',lambda e:errors.append(str(e)));load();page.wait_for_function('TakMapRangeRingsI669.sets.length===1');assert page.evaluate('TakMapRangeRingsI669.sets[0].name')=='Base Camp'
 # Multiple rings for one group + overlapping ordinary marker, one row per identity.
 page.evaluate('''()=>{layers.push({options:{},__takMapObjectI037:{object:{uid:'marker-x',kind:'POINT',name:'Other Marker'},source:'local'},_containsPoint:()=>true})}''')
 page.mouse.click(400,350);menu=page.locator('#takObjectChooserI039');assert menu.is_visible(),errors;assert '2 objects' in menu.inner_text();assert 'Temporary · Private' in menu.inner_text();menu.get_by_role('button',name='Base Camp Range Rings · Temporary · Private').click();assert page.locator('#trNameI669').input_value()=='Base Camp';page.locator('#trNameI669').fill('Edited Camp');page.locator('#trApplyI669').click();page.wait_for_function("TakMapRangeRingsI669.sets[0].name==='Edited Camp'");assert server['sets'][0]['name']=='Edited Camp'
 page.evaluate('TakMapRangeRingsI669.openEdit(TakMapRangeRingsI669.sets[0].id)');page.locator('#trClearI669').click();page.wait_for_function('TakMapRangeRingsI669.sets.length===0');assert server['sets']==[];assert not errors,errors
 print('PASS Chromium fixture: apply, fresh page restore, overlapping rings deduplicated in chooser, edit, delete')
 b.close()
