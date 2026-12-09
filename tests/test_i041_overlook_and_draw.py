"""New i041 browser checks use actual pointer/keyboard events, shipped scripts,
and deterministic Leaflet/Cesium/NDM adapters. No live field claims."""
import re, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
from test_drawing_gesture_i040 import page_setup, ROOT, CORE


def test_polygon_feedback_and_cancel_with_pending_save():
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=page_setup(b)
        page.evaluate('''()=>{
          const svg=document.querySelector('#map svg');const xy=q=>[(q.lng+118)*10000,(34-q.lat)*10000];
          L.layerGroup=()=>{const node=document.createElementNS(svg.namespaceURI,'g');node.dataset.polygonFeedback='1';return {node,addTo(){svg.append(node);return this},remove(){node.remove()}}};
          L.circleMarker=(q,opt)=>({addTo(g){const n=document.createElementNS(svg.namespaceURI,'circle'),a=xy(q);n.setAttribute('cx',a[0]);n.setAttribute('cy',a[1]);n.setAttribute('r',opt.radius);n.setAttribute('fill',opt.color);n.dataset.vertex='1';n.style.pointerEvents='none';g.node.append(n);return this}});
          L.polyline=(q,opt)=>({addTo(g){const n=document.createElementNS(svg.namespaceURI,'polyline');n.setAttribute('points',q.map(v=>xy(v).join(',')).join(' '));n.setAttribute('stroke',opt.color);n.setAttribute('fill','none');n.dataset.segment=opt.dashArray?'next':'committed';n.style.pointerEvents='none';g.node.append(n);return this}});
          Cesium.Cartesian3.fromDegrees=(lon,lat)=>[lon,lat];
          const append=ll=>{v233DrawState.points.push(ll);v233DrawState.liveEnd=null;v236RedrawDrawTemp()};
          document.querySelector('#map').addEventListener('click',e=>{if(activeMapTool==='draw'&&v233DrawState.mode==='polygon')append(map.mouseEventToLatLng(e))});
          document.querySelector('#map').addEventListener('mousemove',e=>{if(activeMapTool==='draw'&&v233DrawState.mode==='polygon'&&v233DrawState.points.length&&!v233DrawState.polygonFinished){v233DrawState.liveEnd=map.mouseEventToLatLng(e);v236RedrawDrawTemp()}});
          const c=document.querySelector('#terrain');c.addEventListener('click',e=>{if(activeMapTool==='draw'&&v233DrawState.mode==='polygon'){const r=c.getBoundingClientRect(),q=terrain3DViewer.scene.globe.pick({x:e.clientX-r.left,y:e.clientY-r.top});append(q)}});
        }''')
        page.evaluate("v233StartDraw('polygon')")
        page.mouse.click(550,350);assert page.locator('[data-vertex]').count()==1;assert page.locator('[data-preview]').count()==0
        page.mouse.move(670,350);assert page.locator('[data-segment=next]').count()==1
        page.mouse.click(670,350);assert page.locator('[data-vertex]').count()==2;assert page.locator('[data-segment=committed]').count()==1;assert page.locator('[data-preview]').count()==0
        page.mouse.click(640,470);assert page.locator('[data-vertex]').count()==3;assert page.locator('[data-preview]').count()==1
        page.locator('#finish').click();page.locator('#drawSaveBackdrop.active').wait_for();page.keyboard.press('Escape');page.wait_for_function("activeMapTool==='move'&& !v233DrawState.__i041Pending")
        assert page.evaluate('saved.length')==0;assert page.evaluate('v233DrawState.points.length')==0;assert page.locator('[data-polygon-feedback]').count()==0;assert page.locator('[data-preview]').count()==0;assert page.locator('#drawSaveBackdrop.active').count()==0
        # Escape with an incomplete draft is equally safe; normal drawing works again.
        page.evaluate("v233StartDraw('polygon')");page.mouse.click(550,350);page.keyboard.press('Escape');assert page.evaluate('saved.length===0&&v233DrawState.points.length===0')
        page.evaluate("v233StartDraw('polygon')");page.mouse.click(550,350);page.mouse.click(670,350);page.mouse.click(640,470);page.locator('#finish').click();page.get_by_role('button',name='Save to Local Data').click();page.wait_for_function('saved.length===1');assert len(page.evaluate('saved[0].geometry.coordinates[0]'))==4
        # 3D uses a dedicated transient entity set; no persistent point or line objects.
        page.evaluate("setTerrain(true);v233StartDraw('polygon')");page.mouse.click(550,350);page.wait_for_function('terrainSources.some(ds=>ds.entities.items.some(x=>x.point))');page.mouse.click(670,350);page.wait_for_function('terrainSources.some(ds=>ds.entities.items.some(x=>x.polyline))');page.mouse.click(640,470);page.wait_for_function('terrainSources.some(ds=>ds.entities.items.some(x=>x.polygon))');page.keyboard.press('Escape');page.wait_for_function('terrainSources.length===0');assert page.evaluate('saved.length')==1;b.close()


def test_live_circle_radius_and_units():
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=page_setup(b)
        # about:blank fixture has an opaque origin, so supply a local preference adapter.
        page.evaluate("Object.defineProperty(window,'localStorage',{value:{getItem:k=>k==='tak-circle-units-i039'?'mi':null,setItem(){}}});v233StartDraw('circle')")
        page.mouse.move(550,350);page.mouse.down();page.mouse.move(620,390,steps=4);lab=page.locator('#takCircleRadiusI041');lab.wait_for();a=lab.inner_text();assert a.endswith(' mi');page.mouse.move(720,440,steps=4);assert lab.inner_text()!=a;page.mouse.up();final=lab.inner_text();expected=page.evaluate('i020Distance(v233DrawState.points[0],v233DrawState.liveEnd)/1609.344');assert abs(float(final.split()[1].replace(',',''))-expected)<.006
        page.mouse.move(450,550);assert lab.inner_text()==final;page.keyboard.press('Escape');assert lab.count()==0;assert page.evaluate('saved.length')==0
        page.evaluate("setTerrain(true);v233StartDraw('circle')");page.mouse.move(550,350);page.mouse.down();page.mouse.move(700,420,steps=3);lab.wait_for();page.mouse.up();assert lab.is_visible();page.keyboard.press('Escape');assert lab.count()==0;b.close()


def test_pan_is_not_select_and_3d_click_still_selects():
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=b.new_page();page.set_content('<div id="map" style="width:500px;height:400px;background:#234"><div id="shape" style="width:500px;height:400px"></div></div><canvas id="globe" width="500" height="400"></canvas>')
        page.evaluate('''()=>{window.activeMapTool='move';window.selected=0;window.panned=0;const el=document.querySelector('#map'),shape={uid:'a',kind:'shape',geometry:'polygon',coords:[[0,0],[0,1],[1,1],[1,0]]},layer={__takMapObjectI037:{object:shape,source:'local'}};window.map={getContainer:()=>el,_findEventTargets:()=>[layer],_fireDOMEvent(e,t){if(t==='click')selected++},mouseEventToLatLng:()=>({lat:.5,lng:.5})};el.addEventListener('click',e=>map._fireDOMEvent(e,'click'));el.addEventListener('pointermove',e=>{if(e.buttons)panned++});window.TakMapContextSidebarI572={showObject:()=>selected++};const canvas=document.querySelector('#globe');window.terrain3DViewer={scene:{canvas,drillPick:()=>[{id:{__takObjectI039:{object:shape,source:'local'}}}],globe:{pick:()=>null}},camera:{getPickRay:()=>null}};window.Cesium={};canvas.addEventListener('pointerup',()=>TakMapObjectSelectionI039.terrainChoose({x:10,y:10}));}''')
        page.add_script_tag(content=(ROOT/'assets/tak-map-terrain-overlook-i037.js').read_text());page.mouse.move(100,100);page.mouse.down();page.mouse.move(150,150,steps=5);page.mouse.up();assert page.evaluate('panned>0&&selected===0');page.mouse.click(120,120);assert page.evaluate('selected')==1
        r=page.locator('#globe').bounding_box();page.mouse.move(r['x']+60,r['y']+50);page.mouse.down();page.mouse.move(r['x']+100,r['y']+90,steps=4);page.mouse.up();assert page.evaluate('selected')==1;page.mouse.click(r['x']+60,r['y']+50);assert page.evaluate('selected')==2;b.close()


def test_viewshed_mode_full_range_and_overlay_save():
    script=(ROOT/'assets/tak-map-terrain-overlook-i037.js').read_text()
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=b.new_page(viewport={'width':1280,'height':800});page.set_content('<button id="tool3d">Terrain</button>');errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.evaluate('''source=>{const NativeWorker=window.Worker;window.Worker=class extends NativeWorker{constructor(){super(URL.createObjectURL(new Blob([source],{type:'text/javascript'})))}};window.activeMapTool='move';window.setActiveMapTool=t=>activeMapTool=t;window.state={imported:true};window.shape={uid:'s',name:'Area',kind:'shape',geometry:'polygon',coords:[[34,-118],[34,-117.996],[34.003,-117.996],[34.003,-118]]};window.importedFeatures=()=>[shape];window.dataSyncCategory=()=> 'Shapes / Areas';window.calls=[];window.saved=[];window.overlays=[];window.samples=[];window.map={};window.L={layerGroup:()=>({addTo(){overlays=[];return this},remove(){overlays=[]}}),marker:()=>({addTo(){return this},on(){}}),divIcon:o=>o,imageOverlay:(uri,bounds)=>({addTo(){overlays.push({uri,bounds});return this}})};window.TakMapIconRegistryI572={saveOverlookPoint:async p=>{saved.push(p);return {ok:true}}};window.fetch=async (url,opts={})=>{calls.push(String(url));let out;if(String(url).includes('terrain-catalog'))out={ok:true,datasets:[{id:'n',bounds:[-120,32,-116,36],resolution_m:1000}]};else if(String(url).includes('/sample')){let req=JSON.parse(opts.body);samples.push(...req.points);out={ok:true,dataset_ids:['n'],elevations:req.points.map(()=>100)}}else throw Error('unexpected streamed terrain request '+url);return new Response(JSON.stringify(out),{status:200})}}''',script)
        page.add_script_tag(content=script);page.locator('#toolOverlookI037').click();page.locator('[data-action=pick]').click();page.locator('[data-action=shape]').click();assert page.locator('#overlookSepI041').input_value()=='2';page.get_by_role('radio',name='Viewshed').check();assert page.locator('#overlookSepI041').count()==0;assert page.locator('#overlookHeightI041').input_value()=='6';assert page.locator('#overlookRangeI041').input_value()=='5';page.locator('#overlookHeightI041').fill('1000');page.locator('#overlookRangeI041').select_option('25');page.locator('[data-action=analyze]').click();page.wait_for_selector('.ov-result',timeout=30000);assert page.locator('.ov-result').count()==1;assert 'Best estimated viewpoint' in page.locator('#terrainOverlookI037').inner_text();assert page.evaluate('overlays.length===1&&overlays[0].uri.startsWith("data:image/png")');assert page.evaluate('samples.some(p=>p[1]<-118.35)');assert page.evaluate("calls.every(c=>c.includes('ndm/elevation'))")
        page.locator('#overlookOverlayI041').uncheck();assert page.evaluate('overlays.length')==0;page.locator('#overlookOverlayI041').check();assert page.evaluate('overlays.length')==1
        page.locator('[data-action=names]').click();assert page.locator('[data-name="1"]').input_value()=='Best Viewpoint';page.locator('[data-action=save]').click();page.wait_for_function('saved.length===1');assert page.evaluate('saved[0].analysis.range_m')==40233.6;assert page.evaluate('saved[0].analysis.visible_area_m2')>4.9e9;assert page.evaluate('saved[0].analysis.known_coverage_percent')==100;assert not errors,errors;b.close()
