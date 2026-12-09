"""Real Chromium pointer gestures against rendered DOM layers and the shipped drawing/save scripts.
Leaflet and Cesium map adapters are deterministic doubles; no downloaded map engine needed.
"""
from pathlib import Path
import json, shutil
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'assets'
CORE=(ASSETS/'tak-map-core-i553.js').read_text()
GEOMETRY=CORE[:CORE.index('let map,config=')]
MANIFEST=json.loads((ASSETS/'tak-map-deferred-i553.json').read_text())
SAVE=next(x['code'] for x in MANIFEST['scripts'] if x['id']=='v344ShapeWorkflowScrollAndRouteMarkerPatch')
LOCK=next(x['code'] for x in MANIFEST['scripts'] if x['id']=='v345ShapePublishUiPatch')
HTML='''<style>body{margin:0}#map{position:absolute;left:40px;top:60px;width:800px;height:600px;background:#abc;touch-action:none}.leaflet-pane{position:absolute;inset:0}.leaflet-marker-icon{position:absolute;width:36px;height:36px;background:#fd0;border:1px solid #555;z-index:5}.leaflet-pane svg{position:absolute;inset:0;width:100%;height:100%}.leaflet-control{position:absolute;right:8px;top:8px;z-index:9}#terrain{position:absolute;left:40px;top:60px;width:800px;height:600px;touch-action:none;background:#678;display:none}</style><div id="map" class="leaflet-container"><div class="leaflet-pane"><svg><rect x="100" y="100" width="450" height="300" fill="#5555" id="shape"/><rect x="140" y="140" width="400" height="300" fill="#3394" id="meshshape"/></svg></div><div id="markers" class="leaflet-pane" style="pointer-events:none"></div><button class="leaflet-control" id="control">Control</button></div><canvas id="terrain" width="800" height="600"></canvas><button id="finish" style="position:absolute;top:5px;left:40px">Finish</button>'''
FIXTURE='''()=>{
window.activeMapTool='move';window.terrain3DActive=false;window.v233DrawState={mode:'',points:[],layer:null,color:'#ff6f2e',fill:true,fillOpacity:.2};window.saved=[];window.legacy=[];window.clicks=[];window.dragEvents=[];window.markerCoords={};window.freehandFinishes=0;
const box=document.querySelector('#map'),svg=box.querySelector('svg');const xy=(ll)=>[(ll.lng+118)*10000,(34-ll.lat)*10000];const ll=(x,y)=>({lat:34-y/10000,lng:-118+x/10000});let pan=true;
window.map={_targets:{},getContainer:()=>box,mouseEventToLatLng:e=>{const r=box.getBoundingClientRect();return ll(e.clientX-r.left,e.clientY-r.top)},distance:(a,b)=>i020Distance(a,b),dragging:{enabled:()=>pan,disable:()=>{pan=false},enable:()=>{pan=true}},removeLayer:l=>l?.node?.remove(),on(){},latLngToContainerPoint:p=>{const v=xy(p);return{x:v[0],y:v[1]}},containerPointToLatLng:p=>ll(p.x,p.y)};
window.L={latLng:(lat,lng)=>typeof lat==='object'?{lat:lat.lat,lng:lat.lng}:{lat,lng},polygon:(pts,opt)=>{const node=document.createElementNS('http://www.w3.org/2000/svg','polygon');node.setAttribute('points',pts.map(p=>xy(p).join(',')).join(' '));node.setAttribute('fill',opt.fill===false?'none':'#d448');node.setAttribute('stroke','#d40');node.setAttribute('stroke-width','3');node.setAttribute('data-preview','1');if(opt.interactive===false)node.style.pointerEvents='none';return{node,pts,options:opt,addTo(){svg.append(node);return this}}},DomEvent:{stop(){}},point:(x,y)=>({x,y})};
window.setActiveMapTool=t=>{activeMapTool=t;window.TakMapDrawingGestureI040?.sync()};window.v233StartDraw=m=>{v233DrawState.mode=m;v233DrawState.points=[];setActiveMapTool('draw')};window.v233ClearDraw=()=>{if(v233DrawState.layer)map.removeLayer(v233DrawState.layer);v233DrawState.layer=null;v233DrawState.points=[];v233DrawState.liveEnd=null};window.v233UploadGeoJson=async(n,f)=>{saved.push(f);return{ok:true}};window.fetch=async()=>({ok:true,json:async()=>({})});document.querySelector('#finish').onclick=()=>v233FinishDraw();
for(const [i,name] of ['local','mesh','eud'].entries()){const x=180+i*100,y=190+i*40,icon=document.createElement('div');icon.id=name;icon.className='leaflet-marker-icon';icon.setAttribute('role','button');icon.style.cssText+=`left:${x-18}px;top:${y-36}px;pointer-events:auto`;icon.innerHTML='<span>ICON</span>';document.querySelector('#markers').append(icon);icon._leaflet_id=i+1;markerCoords[name]=ll(x,y);map._targets[i+1]={getLatLng:()=>markerCoords[name]};let drag=false;icon.addEventListener('pointerdown',()=>{drag=true;dragEvents.push([name,'down'])});window.addEventListener('pointermove',e=>{if(drag){markerCoords[name]=map.mouseEventToLatLng(e);dragEvents.push([name,'move'])}});window.addEventListener('pointerup',()=>{if(drag)dragEvents.push([name,'up']);drag=false});icon.addEventListener('click',()=>clicks.push(name))}
for(const t of ['mousedown','mousemove','mouseup','click'])box.addEventListener(t,e=>{if(activeMapTool==='draw'&&e.target.id!=='control')legacy.push(t)});document.querySelector('#control').onclick=()=>clicks.push('control');
const canvas=document.querySelector('#terrain');let ds=[];window.terrainSources=ds;const C=window.Cesium={Cartesian2:class{constructor(x,y){this.x=x;this.y=y}},Cartesian3:{fromDegreesArray:a=>a},Cartographic:{fromCartesian:a=>({latitude:a.lat,longitude:a.lng})},Math:{toDegrees:x=>x},Color:{fromCssColorString:s=>({s,withAlpha:a=>({s,a})})},HeightReference:{CLAMP_TO_GROUND:1},PolygonHierarchy:class{constructor(p){this.positions=p}},CustomDataSource:class{constructor(){const a=[];this.entities={items:a,removeAll:()=>a.splice(0),add:x=>a.push(x)}}}};window.terrain3DViewer={scene:{canvas,screenSpaceCameraController:{enableInputs:true},pick:p=>p.x>160&&p.x<200&&p.y>150&&p.y<200?{id:{billboard:{},position:{getValue:()=>ll(180,190)}}}:null,globe:{pick:p=>ll(p.x,p.y)},requestRender(){}},camera:{getPickRay:p=>p},clock:{},dataSources:{add:x=>{ds.push(x);return Promise.resolve(x)},remove:x=>{const i=ds.indexOf(x);if(i>=0)ds.splice(i,1)}}};window.setTerrain=v=>{terrain3DActive=v;canvas.style.display=v?'block':'none';box.style.display=v?'none':'block';TakMapDrawingGestureI040.sync()};canvas.addEventListener('pointerdown',()=>dragEvents.push(['camera','down']));
}'''

def page_setup(b):
    page=b.new_page(viewport={'width':1000,'height':780});page.set_default_timeout(4000);page.set_content(HTML);page.add_script_tag(content=GEOMETRY);page.evaluate(FIXTURE);page.add_script_tag(content=(ASSETS/'tak-map-drawing-gesture-i040.js').read_text());page.add_script_tag(content=SAVE);page.add_script_tag(content=LOCK);page.wait_for_function('window.__v344ShapeWorkflowPatched && window.__v345CircleLock');return page

def draw(page,x,y,ex,ey):
    page.mouse.move(x,y);page.mouse.down();page.mouse.move(ex,ey,steps=5)
    assert page.evaluate('v233DrawState.liveEnd!==null && v233DrawState.points.length>=1')
    page.mouse.up();page.wait_for_timeout(120)

def assert_circle(page,expected):
    assert page.evaluate('v233DrawState.points[0]')==expected
    assert page.evaluate('v233DrawState.points.length')==2
    assert page.evaluate('v233DrawState.liveEnd!==null')
    assert page.locator('[data-preview]').count()==1
    assert page.evaluate('i020Distance(v233DrawState.points[0],v233DrawState.liveEnd)>0')
    assert all(x=='mousemove' for x in page.evaluate('legacy'))

def test_marker_center_gesture_and_actual_save():
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=page_setup(b)
        initial=page.evaluate('structuredClone(markerCoords)')
        for name in ['local','mesh','eud']:
            page.evaluate("v233StartDraw('circle');legacy=[];dragEvents=[]")
            box=page.locator('#'+name).bounding_box();x=box['x']+9;y=box['y']+8 # intentionally not the marker anchor
            draw(page,x,y,x+150,y+100);assert_circle(page,initial[name]);assert page.evaluate('markerCoords')==initial;assert page.evaluate('dragEvents')==[]
            before=page.evaluate('v233DrawState.liveEnd');page.mouse.move(720,500);assert page.evaluate('v233DrawState.liveEnd')==before
            page.locator('#control').click();assert 'control' in page.evaluate('clicks');assert_circle(page,initial[name])
        # An accidental click does not erase a completed preview.
        page.mouse.click(700,550);assert_circle(page,initial['eud'])
        expected=page.evaluate('i020Distance(v233DrawState.points[0],v233DrawState.liveEnd)');page.locator('#finish').click();page.locator('#drawSaveName').fill('Test circle');page.get_by_role('button',name='Save to Local Data').click();page.wait_for_function('saved.length===1');f=page.evaluate('saved[0]');assert f['properties']['center']==[initial['eud']['lng'],initial['eud']['lat']];assert abs(f['properties']['circle_radius_m_i020']-expected)<1e-6;assert len(f['geometry']['coordinates'][0])==97;assert page.evaluate('activeMapTool')=='move';assert page.locator('[data-preview]').count()==0
        # Ordinary marker drag and map panning are available again after save.
        assert page.evaluate('map.dragging.enabled()');box=page.locator('#local').bounding_box();page.mouse.move(box['x']+10,box['y']+10);page.mouse.down();page.mouse.move(box['x']+75,box['y']+30,steps=3);page.mouse.up();assert page.evaluate('markerCoords.local')!=initial['local'];assert page.evaluate('dragEvents.some(x=>x[0]==="local"&&x[1]==="move")');b.close()

def test_shapes_and_release_outside_cancel_and_terrain():
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=page_setup(b)
        for mode in ['circle','ellipse','rectangle','square']:
            page.evaluate('(m)=>{v233StartDraw(m);legacy=[]}',mode);draw(page,560,340,910,720);assert page.locator('[data-preview]').count()==1;assert page.evaluate('v233DrawState.points.length')==2;assert all(x=='mousemove' for x in page.evaluate('legacy'));page.evaluate('setActiveMapTool("move")');assert page.locator('[data-preview]').count()==0
        page.evaluate("v233StartDraw('circle');legacy=[]");draw(page,570,330,700,440);before=page.evaluate('JSON.stringify(v233DrawState.points)');page.mouse.move(620,380);page.mouse.down();page.mouse.move(680,500);page.evaluate("window.dispatchEvent(new Event('blur'))");page.mouse.up();assert page.evaluate('JSON.stringify(v233DrawState.points)')==before;assert page.locator('[data-preview]').count()==1
        page.evaluate('v233ClearDraw();TakMapDrawingGestureI040.sync()');assert page.locator('[data-preview]').count()==0
        # Freehand invokes the established finish workflow exactly once, only after release.
        page.evaluate("v233StartDraw('freehand');window.v233FinishDraw=()=>{freehandFinishes++};void 0");page.mouse.move(560,340);page.mouse.down();page.mouse.move(650,380,steps=5);page.mouse.move(610,450,steps=5);assert page.evaluate('freehandFinishes')==0;page.mouse.up();assert page.evaluate('freehandFinishes')==1;assert page.locator('[data-preview]').count()==1;page.evaluate('setActiveMapTool("move")')
        page.evaluate("setTerrain(true);v233StartDraw('circle');dragEvents=[]");page.mouse.move(210,230);page.mouse.down();assert page.evaluate('terrain3DViewer.scene.screenSpaceCameraController.enableInputs') is False;page.mouse.move(400,400,steps=6);assert page.evaluate('terrainSources.length')==1;page.mouse.up();page.wait_for_timeout(150);assert page.evaluate('terrain3DViewer.scene.screenSpaceCameraController.enableInputs');assert page.evaluate('terrainSources.length')==1;assert page.evaluate('terrainSources[0].entities.items.length')>=1;assert page.evaluate('v233DrawState.points[0]')=={'lat':33.981,'lng':-117.982};assert page.evaluate('dragEvents')==[];page.evaluate('setActiveMapTool("move")');assert page.evaluate('terrainSources.length')==0;b.close()

def test_real_leaflet_if_available():
    """Opt-in actual Leaflet test; provide the same 1.9.4 JS used by production via a local file."""
    import os, pytest
    candidate=Path(os.environ.get('TAK_MAP_TEST_LEAFLET_JS',ASSETS/'vendor/leaflet-1.9.4/leaflet.js'))
    if not candidate.is_file():
        pytest.skip('Leaflet 1.9.4 JS unavailable locally; set TAK_MAP_TEST_LEAFLET_JS to enable real-engine test')
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=b.new_page(viewport={'width':1000,'height':780});page.set_default_timeout(5000)
        page.set_content('<style>body{margin:0}#map{position:absolute;left:40px;top:60px;width:800px;height:600px;background:#abc}.test-marker{background:#ff9a00;border:2px solid #222}</style><div id="map"></div><button id="finish">Finish</button>');page.add_style_tag(path=str(ASSETS/'vendor/leaflet-1.9.4/leaflet.css'));page.add_script_tag(path=str(candidate));page.add_script_tag(content=GEOMETRY)
        page.evaluate('''()=>{window.activeMapTool='move';window.terrain3DActive=false;window.map=L.map('map',{zoomControl:false,attributionControl:false}).setView([34,-118],12);window.v233DrawState={mode:'',points:[],color:'#ff6f2e',fill:true,fillOpacity:.2};window.setActiveMapTool=t=>{activeMapTool=t;window.TakMapDrawingGestureI040?.sync()};window.v233StartDraw=m=>{v233DrawState.mode=m;v233DrawState.points=[];setActiveMapTool('draw')};window.saved=[];window.v233UploadGeoJson=async(n,f)=>{saved.push(f);return{ok:true}};window.fetch=async()=>({ok:true,json:async()=>({})});window.testMarker=L.marker([34,-118],{icon:L.divIcon({className:'test-marker',iconSize:[32,32],iconAnchor:[16,32]}),draggable:true,bubblingMouseEvents:false}).addTo(map);window.markerMoves=0;testMarker.on('dragstart',()=>markerMoves++);L.circle([34,-118],{radius:3000,fillOpacity:.1,bubblingMouseEvents:false}).addTo(map);document.querySelector('#finish').onclick=()=>v233FinishDraw() }''')
        page.add_script_tag(content=(ASSETS/'tak-map-drawing-gesture-i040.js').read_text());page.add_script_tag(content=SAVE);page.add_script_tag(content=LOCK);page.wait_for_function('window.__v344ShapeWorkflowPatched && window.__v345CircleLock');page.evaluate("v233StartDraw('circle')");r=page.locator('.test-marker').bounding_box();draw(page,r['x']+5,r['y']+5,r['x']+120,r['y']+90);assert page.evaluate('testMarker.getLatLng().lat===34 && testMarker.getLatLng().lng===-118 && markerMoves===0');assert page.evaluate('map.hasLayer(v233DrawState.layer) && v233DrawState.points[0].lat===34 && v233DrawState.points[0].lng===-118');page.locator('#finish').click();page.get_by_role('button',name='Save to Local Data').click();page.wait_for_function('saved.length===1');assert page.evaluate('saved[0].properties.center')==[-118,34];assert page.evaluate('saved[0].properties.circle_radius_m_i020')>0;assert page.evaluate('activeMapTool')=='move';r=page.locator('.test-marker').bounding_box();page.mouse.move(r['x']+10,r['y']+10);page.mouse.down();page.mouse.move(r['x']+90,r['y']+55,steps=6);page.mouse.up();assert page.evaluate('markerMoves===1');b.close()
