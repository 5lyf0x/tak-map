"""i043 regression: production shared modal, canonical geometry, and runtime deployment."""
import re, shutil, json
from pathlib import Path
import pytest
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]

def test_all_shape_color_controls():
    html=(ROOT/'assets/tak-map-token-mesh-i006.html').read_text();script=re.search(r'<script id="meshV3ScriptI006">(.*?)</script>',html,re.S)[1]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=browser.new_page(viewport={'width':1050,'height':850});page.set_default_timeout(3000)
        page.set_content(re.sub(r'<script[^>]*>.*?</script>','',html,flags=re.S)+'<style>'+(ROOT/'assets/tak-map-theme-i011.css').read_text()+'</style>',wait_until='domcontentloaded')
        page.evaluate('''()=>{window.calls=[];window.refreshLocalData=async()=>{};window.fetch=async(path,opt)=>{if(opt?.body)calls.push([path,JSON.parse(opt.body)]);return {ok:true,json:async()=>({ok:true,memberships:[{meshId:'m',name:'Test',enabled:true,generation:1}],objects:[],results:[]})}};window.openShape=(geom,local)=>TakMapMeshV3I006.properties({uid:'local-test',local,meshId:'m',revision:'1',opId:'1',mission:'Test',scopes:[],kind:geom==='route'?'ROUTE':'AREA',geometry:geom,name:geom,coords:[[34,-118],[34.1,-118.1],[34.1,-118]],properties:{center:[34,-118],measurements:{radius:100,area:100,circumference:100},stroke:'#ff7700',fill:'#00aa44',fillOpacity:20,weight:2,lineStyle:'solid'}})}''');page.add_script_tag(content=script);page.wait_for_function('TakMapMeshV3I006.memberships().length===1')
        for local in [True,False]:
            for geom in ['circle','ellipse','rectangle','square','polygon','freehand','polyline','route']:
                page.evaluate('([g,l])=>openShape(g,l)',[geom,local]);d=page.locator('dialog[open]').first;label='Route Color' if geom=='route' else 'Stroke Color';sw=d.get_by_role('button',name=label,exact=True)
                sw.click();picker=page.locator('dialog.shape-color-picker-i043[open]');assert picker.is_visible();assert picker.evaluate("e=>{const r=e.getBoundingClientRect();return e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))}")
                picker.get_by_label('Hex color',exact=True).fill('#123456');picker.get_by_role('button',name='Apply',exact=True).click();assert sw.get_attribute('title')=='#123456';assert picker.count()==0
                closed=geom not in ['route','freehand','polyline'];assert d.get_by_role('button',name='Fill Color',exact=True).count()==int(closed)
                if closed:
                    fill=d.get_by_role('button',name='Fill Color',exact=True);fill.click();picker.get_by_role('button',name='Select #ff0000').click();picker.get_by_role('button',name='Cancel',exact=True).click();assert fill.get_attribute('title')=='#00aa44';fill.click();picker.get_by_role('button',name='Select #ff0000').click();picker.get_by_role('button',name='Apply',exact=True).click();assert fill.get_attribute('title')=='#ff0000'
                before=page.evaluate('calls.length');d.get_by_role('button',name='Save Changes',exact=True).click();page.wait_for_function('(n)=>calls.length>n',arg=before);changes=page.evaluate('calls.at(-1)[1].changes');assert changes==({'stroke':'#123456','fill':'#ff0000'} if closed else {'stroke':'#123456'}),(geom,local,changes);page.wait_for_function("!document.querySelector('dialog[open]')")
        browser.close()

def test_canonical_polygon_readback(tmp_path,monkeypatch):
    import tak_dashboard as t
    from token_mesh_v3_i006 import Hub
    from token_mesh_i660 import MeshStore
    monkeypatch.setattr(t,'TAK_MAP_IMPORT_FILE',tmp_path/'imports.json');monkeypatch.setattr(t,'TAK_MAP_IMPORT_DIR',tmp_path)
    monkeypatch.setattr(t,'_load_popup_edits',lambda:{'items':{}})
    uid='local-043polygon0000001';original=[[34,-118],[34.1,-118],[34.1,-117.9],[34,-118]];new=[[34,-118],[34.2,-118],[34.1,-117.9]];center=[34.1,-117.97]
    row=dict(kind='shape',geometry='shape',name='Polygon',object_id=uid,coords=[original],lat=34.05,lon=-118,properties=dict(shape_type='polygon',color='#ff6f2e'))
    t._i682_store_catalog([dict(id='poly',name='Polygon',features=[row])]);t._tak_migrate_local_data_ids(True)
    hub=Hub(tmp_path/'members',MeshStore(tmp_path/'legacy'));monkeypatch.setattr(t,'TOKEN_MESH_V3_I006',hub)
    try:
        payload=dict(key='local:'+uid,source='local',name='Polygon',shape_geometry_i639=dict(kind='polygon',cot_type='u-d-p',uid='',coords=new,center=center,closed=True,name='Polygon'))
        result=t.tak_map_popup_edit_update(payload);assert result['ok'],result;assert result['shape_edit_i639']['canonical_readback_i043'];saved=t.tak_map_imported()['imports'][0]['features'][0];assert saved['coords']==[new+[new[0]]];assert saved['object_id']==uid;assert saved['properties']['color']=='#ff6f2e';assert json.loads((tmp_path/'imports.json').read_text())['imports'][0]['features'][0]['coords']==saved['coords'];assert t.tak_map_imported()['imports'][0]['features'][0]['coords']==saved['coords']
    finally:hub.stop()

def test_altitude_codec_ground_and_explicit():
    from token_mesh_properties_i007 import parse,patch
    from xml.etree import ElementTree as ET
    raw=b'<event uid="p" type="a-f-G"><point lat="34" lon="-118" hae="9999999.0"/><detail><contact callsign="Point"/></detail></event>'
    assert parse(raw,'POINT')['properties']['altitudeSpec']=={'reference':'GROUND','meters':None}
    for ref,val in [('HAE',0),('HAE',-20),('MSL',300),('AGL',20),('GROUND',None)]:
        spec=dict(reference=ref,meters=val);raw=patch(raw,'POINT',{'altitudeSpec':spec});p=parse(raw,'POINT')['properties'];assert p['altitudeSpec']==spec;assert float(ET.fromstring(raw).find('point').get('hae'))==(val if ref=='HAE' else 9999999)

def test_installer_runtime_manifest():
    import tak_dashboard as t
    assets=set((ROOT/'scripts/runtime_assets_i043.txt').read_text().splitlines());assert 'tak-map-drawing-gesture-i040.js' in assets
    for x in re.findall(r'/assets/runtime/([\w./-]+\.(?:js|css))(?=[?"\'<>\s])',t.TAK_MAP_HTML):
        if (ROOT/'assets'/x).is_file():assert x in assets,x
    installer=(ROOT/'install.sh').read_text();assert 'done < scripts/runtime_assets_i043.txt' in installer
    for name in assets:assert f'assets/{name}' in installer and (ROOT/'assets'/name).is_file(),name

def test_all_runtime_routes_authenticated_bytes():
    import tak_dashboard as t,io
    class H:
        def __init__(self,path,auth):
            self.path=path;self.command='GET';self.headers={};self.wfile=io.BytesIO();self.status=None;self.h={};self.client_address=('127.0.0.1',1);self.auth=auth
        def _tak_map_auth_ok(self):return self.auth
        def send_response(self,s,*a):self.status=s
        def send_header(self,k,v):self.h[k.lower()]=v
        def end_headers(self):pass
        def __getattr__(self,k):return getattr(t.Handler,k).__get__(self,type(self))
    protected=set((ROOT/'scripts/runtime_assets_protected_i043.txt').read_text().splitlines())
    assets=(ROOT/'scripts/runtime_assets_i043.txt').read_text().splitlines()
    assert len(assets)==len(set(assets)) and protected.issubset(assets)
    for n in assets:
        url='/assets/runtime/'+n+'?install-check=i043'
        anon=H(url,False);t.Handler.do_GET(anon);assert anon.status==(302 if n in protected else 200),(n,anon.status)
        if n in protected:assert anon.h['location']=='/tak-map/login'
        h=H(url,True);t.Handler.do_GET(h);mime=h.h.get('content-type','');assert h.status==200,(n,h.status);assert h.wfile.getvalue()==(ROOT/'assets'/n).read_bytes(),n;assert 'javascript' in mime if n.endswith('.js') else mime.startswith('text/css')


def test_viewshed_covered_points_workflow():
    script=(ROOT/'assets/tak-map-terrain-overlook-i037.js').read_text()
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=b.new_page(viewport={'width':1280,'height':800});page.set_content('<button id="tool3d">Terrain</button>');errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.evaluate('''source=>{const NativeWorker=window.Worker;window.Worker=class extends NativeWorker{constructor(){super(URL.createObjectURL(new Blob([source],{type:'text/javascript'})))}};window.activeMapTool='move';window.setActiveMapTool=t=>activeMapTool=t;window.state={imported:true};window.shape={uid:'s',name:'Area',kind:'shape',geometry:'polygon',coords:[[34,-118],[34,-117.996],[34.003,-117.996],[34.003,-118]]};window.importedFeatures=()=>[shape,{kind:'point',object_id:'local-p',name:'Ground target',lat:34.001,lon:-117.99},{kind:'point',object_id:'local-alt',name:'Elevated target',lat:34.002,lon:-117.99,altitudeSpec:{reference:'AGL',meters:100}},{kind:'point',object_id:'local-absolute',name:'Unknown datum target',lat:34.001,lon:-117.99,altitudeSpec:{reference:'HAE',meters:1000}},{kind:'point',object_id:'far',name:'Outside range',lat:37,lon:-118}];window.TakMapOverlookMeshPointsI043=()=>[{kind:'POINT',uid:'local-p',name:'Duplicate shared point',properties:{center:[34.001,-117.99]}}];window.dataSyncCategory=()=> 'Shapes / Areas';window.calls=[];window.saved=[];window.overlays=[];window.samples=[];window.map={};window.L={layerGroup:()=>({addTo(){overlays=[];return this},remove(){overlays=[]}}),marker:()=>({addTo(){return this},on(){}}),divIcon:o=>o,imageOverlay:(uri,bounds)=>({addTo(){overlays.push({uri,bounds});return this}})};window.TakMapIconRegistryI572={saveOverlookPoint:async p=>{saved.push(p);return {ok:true}}};window.fetch=async (url,opts={})=>{calls.push(String(url));let out;if(String(url).includes('terrain-catalog'))out={ok:true,datasets:[{id:'n',bounds:[-120,32,-116,36],resolution_m:1000}]};else if(String(url).includes('/sample')){let req=JSON.parse(opts.body);samples.push(...req.points);out={ok:true,dataset_ids:['n'],elevations:req.points.map(()=>100)}}else throw Error('unexpected streamed terrain request '+url);return new Response(JSON.stringify(out),{status:200})}}''',script)
        page.add_script_tag(content=script);page.locator('#toolOverlookI037').click();page.locator('[data-action=pick]').click();page.locator('[data-action=shape]').click();assert page.locator('#overlookSepI041').input_value()=='2';page.get_by_label('Analysis tool').select_option('Viewshed');assert page.locator('#overlookSepI041').count()==0;assert page.locator('#overlookHeightI041').input_value()=='6';assert page.locator('#overlookRangeI041').input_value()=='5';page.locator('#overlookHeightI041').fill('1000');page.locator('#overlookRangeI041').select_option('25');page.get_by_label('List Covered Points').check();page.locator('[data-action=analyze]').click();page.wait_for_selector('.ov-result',timeout=30000);assert page.locator('.ov-result').count()==1;assert 'Best estimated viewpoint' in page.locator('#terrainOverlookI037').inner_text();assert page.evaluate('overlays.length===1&&overlays[0].uri.startsWith("data:image/png")');assert page.evaluate('samples.some(p=>p[1]<-118.35)');assert page.evaluate("calls.every(c=>c.includes('ndm/elevation'))");assert page.locator('[data-action=covered]').count()==2;assert 'Ground target' in page.locator('#terrainOverlookI037').inner_text();assert 'Elevated target' in page.locator('#terrainOverlookI037').inner_text();assert '1 undetermined' in page.locator('#terrainOverlookI037').inner_text();assert 'Duplicate shared point' not in page.locator('#terrainOverlookI037').inner_text();assert 'Outside range' not in page.locator('#terrainOverlookI037').inner_text()
        page.locator('#overlookOverlayI041').uncheck();assert page.evaluate('overlays.length')==0;page.locator('#overlookOverlayI041').check();assert page.evaluate('overlays.length')==1
        page.locator('[data-action=names]').click();assert page.locator('[data-name="1"]').input_value()=='Best Viewpoint';page.locator('[data-action=save]').click();page.wait_for_function('saved.length===1');assert page.evaluate('saved[0].analysis.range_m')==40233.6;assert page.evaluate('saved[0].analysis.visible_area_m2')>4.9e9;assert page.evaluate('saved[0].analysis.known_coverage_percent')==100;assert not errors,errors;b.close()

def test_polygon_geometry_mesh_scope_and_stale_overlay(tmp_path,monkeypatch):
    import tak_dashboard as t
    from token_mesh_api_i006 import local_feature,serialize_feature,parse_properties,live_scopes
    from token_mesh_v3_i006 import Hub
    from token_mesh_i660 import MeshStore
    monkeypatch.setattr(t,'TAK_MAP_IMPORT_FILE',tmp_path/'imports.json');monkeypatch.setattr(t,'TAK_MAP_IMPORT_DIR',tmp_path)
    uid='local-043polygon0000002';old=[[34,-118],[34.1,-118],[34.1,-117.9]];new=[[34,-118],[34.2,-118],[34.1,-117.9]];center=[34.1,-117.97]
    base=dict(kind='polygon',cot_type='u-d-p',uid='',coords=old,center=[34.05,-118],closed=True,name='Old name')
    monkeypatch.setattr(t,'_load_popup_edits',lambda:{'items':{'local:'+uid:{'shape_geometry_i639':base,'name':'Old name','notes':'Old notes'}}})
    row=dict(kind='shape',geometry='shape',name='Polygon',object_id=uid,coords=[old+[old[0]]],lat=34.05,lon=-118,properties=dict(shape_type='polygon',color='#ff6f2e'))
    t._i682_store_catalog([dict(id='poly',name='Polygon',features=[row])]);t._tak_migrate_local_data_ids(True);hub=Hub(tmp_path/'members',MeshStore(tmp_path/'legacy'));monkeypatch.setattr(t,'TOKEN_MESH_V3_I006',hub)
    try:
        mid=hub.create('Test')['meshId'];store=hub.get(mid).store;raw=serialize_feature(vars(t),local_feature(vars(t),uid),'AREA',uid,hub.device);op=store.local('AREA',uid,raw)['operation']
        payload=dict(key='local:'+uid,source='local',name='New name',notes='New notes',shape_geometry_i639=dict(base,coords=new,center=center,name='New name',notes='New notes'))
        res=t.tak_map_popup_edit_update(payload);assert res['ok'],res;assert res['meshSync'] and all(x['ok'] for x in res['meshSync']),res
        f=t.tak_map_imported()['imports'][0]['features'][0];assert f['coords']==[new+[new[0]]] and f['name']=='New name' and f['notes']=='New notes',f
        head=live_scopes(hub,'AREA',uid)[0][2];assert head['op_id']!=op['opId'];parsed=parse_properties(bytes(head['payload']),'AREA');assert parsed['coords']==new+[new[0]] and parsed['properties']['name']=='New name',parsed
    finally:hub.stop()

def test_altitude_persistence_and_clear(tmp_path,monkeypatch):
    import tak_dashboard as t
    from token_mesh_api_i006 import local_feature,local_update,feature_revision,serialize_feature,parse_properties,live_scopes
    from token_mesh_v3_i006 import Hub
    from token_mesh_i660 import MeshStore
    monkeypatch.setattr(t,'TAK_MAP_IMPORT_FILE',tmp_path/'imports.json');monkeypatch.setattr(t,'TAK_MAP_IMPORT_DIR',tmp_path);monkeypatch.setattr(t,'_load_popup_edits',lambda:{'items':{}})
    uid='local-043point000000001';row=dict(kind='point',name='Point',object_id=uid,coords=[[34,-118]],lat=34,lon=-118,properties={'cot_type':'a-f-G','notes':'Keep'})
    t._i682_store_catalog([dict(id='point',name='Point',features=[row])]);t._tak_migrate_local_data_ids(True);hub=Hub(tmp_path/'members',MeshStore(tmp_path/'legacy'))
    try:
        ns=vars(t);mid=hub.create('Test')['meshId'];store=hub.get(mid).store;f=local_feature(ns,uid);raw=serialize_feature(ns,f,'POINT',uid,hub.device);assert parse_properties(raw,'POINT')['properties']['altitudeSpec']['reference']=='GROUND';op=store.local('POINT',uid,raw)['operation']
        for spec in [dict(reference='AGL',meters=40),dict(reference='HAE',meters=0),dict(reference='GROUND',meters=None)]:
            f=local_feature(ns,uid);head=live_scopes(hub,'POINT',uid)[0][2];req=dict(uid=uid,revision=feature_revision(ns,f),scopes=[dict(meshId=mid,opId=head['op_id'],generation=store.generation)],changes={'altitudeSpec':spec});res=local_update(ns,hub,req);assert res['ok'] and all(x['ok'] for x in res['results']),res
            f=local_feature(ns,uid);assert f['altitudeSpec']==spec and f['coords']==[[34,-118]];assert parse_properties(serialize_feature(ns,f,'POINT',uid,hub.device),'POINT')['properties']['altitudeSpec']==spec;head=live_scopes(hub,'POINT',uid)[0][2];assert parse_properties(bytes(head['payload']),'POINT')['properties']['altitudeSpec']==spec
    finally:hub.stop()

def test_native_symbol_drag_prevention():
    # Real DOM IMG and real Chromium input; the production map adapter is a double.
    from test_drawing_gesture_i040 import page_setup,draw,assert_circle
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=page_setup(b)
        page.evaluate('''()=>{const layer=document.querySelector('#local');layer.innerHTML='<img class="tak-mil2525-img" draggable="true" style="width:36px;height:36px" src="data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 width=%2236%22 height=%2236%22%3E%3Crect width=%2236%22 height=%2236%22 fill=%22red%22/%3E%3C/svg%3E">';window.nativeDrags=0;layer.querySelector('img').addEventListener('dragstart',()=>nativeDrags++);window.markerEnabled=true;const marker=map._targets[layer._leaflet_id];marker.dragging={enabled:()=>markerEnabled,disable:()=>{markerEnabled=false},enable:()=>{markerEnabled=true}};map.eachLayer=fn=>fn(marker);v233StartDraw('circle')}''')
        assert page.evaluate('markerEnabled===false');r=page.locator('#local img').bounding_box();x=r['x']+18;y=r['y']+18;before=page.evaluate('structuredClone(markerCoords.local)');draw(page,x,y,x+180,y+70);assert_circle(page,before);assert page.evaluate('nativeDrags===0&&JSON.stringify(markerCoords.local)===JSON.stringify('+json.dumps(before)+')');page.evaluate("setActiveMapTool('move')");assert page.evaluate('markerEnabled');b.close()

def test_altitude_editor_empty_ground_and_units():
    html=(ROOT/'assets/tak-map-token-mesh-i006.html').read_text();script=re.search(r'<script id="meshV3ScriptI006">(.*?)</script>',html,re.S)[1]
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=b.new_page();page.set_content(re.sub(r'<script[^>]*>.*?</script>','',html,flags=re.S),wait_until='domcontentloaded');page.evaluate('''()=>{window.calls=[];window.refreshLocalData=async()=>{};window.fetch=async(path,opt)=>{if(opt?.body)calls.push(JSON.parse(opt.body));return {ok:true,json:async()=>({ok:true,memberships:[],objects:[],results:[]})}};window.obj={local:true,uid:'local-a',revision:'1',scopes:[],kind:'POINT',geometry:'point',name:'Point',symbol:{},properties:{center:[34,-118],altitudeSpec:{reference:'GROUND',meters:null}}}}''');page.add_script_tag(content=script);page.evaluate('TakMapMeshV3I006.properties(obj)');d=page.locator('dialog[open]');alt=d.get_by_label('Altitude',exact=True);assert alt.input_value()=='';d.get_by_label('Altitude reference').select_option('AGL');alt.fill('100');d.get_by_label('Altitude unit').select_option('ft');assert abs(float(alt.input_value())-100/.3048)<1e-8;d.get_by_role('button',name='Save Changes').click();page.wait_for_function('calls.length===1');assert abs(page.evaluate('calls[0].changes.altitudeSpec.meters')-100)<1e-8;assert page.evaluate('calls[0].changes.altitudeSpec.reference')=='AGL';page.wait_for_function("!document.querySelector('dialog[open]')");page.evaluate("obj.properties.altitudeSpec={reference:'AGL',meters:100};TakMapMeshV3I006.properties(obj)");d=page.locator('dialog[open]');d.get_by_label('Altitude',exact=True).fill('');d.get_by_role('button',name='Save Changes').click();page.wait_for_function('calls.length===2');assert page.evaluate('calls[1].changes.altitudeSpec')=={'reference':'GROUND','meters':None};b.close()
