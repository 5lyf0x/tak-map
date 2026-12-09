"""Chromium UI regressions; application scripts with deterministic map and transport doubles."""
from pathlib import Path
import re,shutil,math
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]

def test_overlapping_selection():
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=b.new_page(viewport={'width':1000,'height':750});page.set_default_timeout(3000)
        page.set_content('<div id="map" style="position:fixed;left:100px;top:60px;width:800px;height:600px"><button id="target" style="position:absolute;left:100px;top:100px">Marker</button></div><button id="tool3d">Terrain</button>')
        page.evaluate('''()=>{window.activeMapTool='move';window.setActiveMapTool=t=>activeMapTool=t;window.selected=[];window.actions=[];window.TakMapContextSidebarI572={showObject:(o,s,l,c)=>selected.push([o.uid,c])};window.TakMapMeshV3I006={showDetails:o=>selected.push([o.uid,false])};const make=(uid,kind,source,coords,visible=true)=>({visible,options:{},__takMapObjectI037:{object:{uid,name:uid,kind,geometry:kind==='AREA'?'polygon':'point',coords,mission:'Test'},source},_containsPoint:()=>false});const area=[[0,0],[0,2],[2,2],[2,0]],inner=[[.5,.5],[.5,1.5],[1.5,1.5],[1.5,.5]];window.marker=make('Marker','POINT','local',[[1,1]]);marker._icon=document.querySelector('#target');window.layers=[marker,make('Outer','AREA','local',area),make('Inner','AREA','mesh',inner),make('Outer','AREA','mesh',area),make('Hidden','AREA','local',inner,false)];window.map={_findEventTargets:()=>[marker],_fireDOMEvent(e,t){actions.push(t)},mouseEventToLatLng:()=>({lat:1,lng:1}),latLngToLayerPoint:()=>({x:1,y:1}),latLngToContainerPoint:()=>({x:1,y:1}),hasLayer:l=>l.visible,eachLayer:f=>layers.filter(l=>l.visible).forEach(f),fire:(t,e)=>actions.push(activeMapTool)};document.querySelector('#map').addEventListener('click',e=>map._fireDOMEvent(e,'click'));window.L={DomEvent:{stopPropagation(){}},latLng:(lat,lng)=>({lat,lng})};window.importedFeatures=()=>[layers[1].__takMapObjectI037.object];window.dataSyncCategory=()=> 'Shapes / Areas';window.TakMapOverlookMeshShapesI037=()=>[layers[2].__takMapObjectI037.object]}''')
        page.add_script_tag(content=(ROOT/'assets/tak-map-terrain-overlook-i037.js').read_text());page.locator('#target').click();menu=page.locator('#takObjectChooserI039');assert menu.is_visible();assert '3 objects' in menu.inner_text();assert 'Hidden' not in menu.inner_text();menu.get_by_role('button',name='Inner Polygon · Mesh · Test').click();assert page.evaluate('selected')==[['Inner',False]];assert menu.count()==0
        page.evaluate("activeMapTool='pointdropper'");page.locator('#target').click();assert page.evaluate('actions.at(-1)')=='pointdropper';assert menu.count()==0
        page.evaluate("activeMapTool='move'");page.locator('#target').click();page.keyboard.press('Escape');assert menu.count()==0
        page.locator('#toolOverlookI037').click();page.locator('[data-action=pick]').click();page.locator('#target').click();assert '2 objects' in menu.inner_text();assert 'Marker' not in menu.inner_text();menu.get_by_role('button',name='Inner Polygon · Mesh · Test').click();assert page.locator('[data-action=pick]').inner_text()=='Select Shape';assert 'Inner' in page.locator('#terrainOverlookI037 .ov-caption').all_inner_texts()
        page.evaluate('''()=>{window.terrain3DViewer={scene:{drillPick:()=>layers.slice(0,4).map(l=>({id:{__takObjectI039:l.__takMapObjectI037}})),globe:{pick:()=>null}},camera:{getPickRay:()=>null}};window.Cesium={};}''');assert page.evaluate('TakMapObjectSelectionI039.terrainChoose({x:80,y:100})');assert '3 objects' in menu.inner_text();b.close()

def test_circle_properties_live():
    html=(ROOT/'assets/tak-map-token-mesh-i006.html').read_text();script=re.search(r'<script id="meshV3ScriptI006">(.*?)</script>',html,re.S)[1]
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=b.new_page(viewport={'width':1000,'height':850});page.set_default_timeout(3000)
        page.set_content(re.sub(r'<script[^>]*>.*?</script>','',html,flags=re.S),wait_until='domcontentloaded');page.evaluate('''()=>{window.calls=[];window.previews=[];window.TakMapCirclePreviewI039=(o,r)=>{previews.push(r);return()=>previews.push('clear')};window.refreshLocalData=async()=>{};window.fetch=async(path,opt)=>{if(opt?.body)calls.push([path,JSON.parse(opt.body)]);return {ok:true,json:async()=>({ok:true,memberships:[{meshId:'m',name:'Test',enabled:true,generation:1}],objects:[],results:[]})}};window.circle={uid:'local-circle-test',local:true,revision:'1',scopes:[],kind:'AREA',geometry:'circle',name:'Circle',properties:{center:[34,-118],measurements:{radius:16093.44,area:1,circumference:1},stroke:'#ff7700',fill:'#ff7700',fillOpacity:0,weight:2.5,lineStyle:'solid'}}}''')
        page.add_script_tag(content=script);page.evaluate('TakMapMeshV3I006.properties(circle)');d=page.locator('dialog[open]');r=d.get_by_label('Radius',exact=True);u=d.get_by_label('Radius unit');u.select_option('mi');assert abs(float(r.input_value())-10)<1e-8;assert '314.16 mi²' in d.inner_text();assert '62.83 mi' in d.inner_text();r.fill('');assert d.get_by_role('button',name='Save Changes').is_disabled();r.press_sequentially('25');assert '1,963.5 mi²' in d.inner_text();assert '157.08 mi' in d.inner_text();assert page.evaluate('previews.filter(x=>typeof x==="number")')==[2*1609.344,25*1609.344];assert page.evaluate('calls.length')==0
        tiles=d.locator('.circle-metrics-i039 > div');rects=[tiles.nth(i).bounding_box() for i in range(3)];assert max(x['y'] for x in rects)-min(x['y'] for x in rects)<1;assert abs(r.bounding_box()['y']-u.bounding_box()['y'])<5
        u.select_option('km');assert abs(float(r.input_value())-40.2336)<1e-8;assert 'km²' in d.inner_text();d.get_by_role('button',name='Cancel',exact=True).click();assert page.evaluate('calls.length')==0;page.wait_for_function("previews.at(-1)==='clear'");assert page.evaluate('previews.at(-1)')=='clear';page.evaluate('TakMapMeshV3I006.properties(circle)');d=page.locator('dialog[open]');d.get_by_label('Radius unit').select_option('m');d.get_by_label('Radius',exact=True).fill('1234.5');d.get_by_role('button',name='Save Changes').click();page.wait_for_function('calls.some(x=>x[0].endsWith("local-edit"))');assert page.evaluate('calls.find(x=>x[0].endsWith("local-edit"))[1].changes')=={'radiusM':1234.5};b.close()

def test_chat_map_viewport_and_footer():
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=b.new_page(viewport={'width':1100,'height':850});page.set_default_timeout(3000)
        page.set_content('<div id="tokenMeshCardI660"></div><div class="topbar" style="position:fixed;inset:0 0 auto;height:54px"></div><div id="map" style="position:fixed;left:300px;right:0;top:54px;bottom:0"></div><div id="mapStatusBanner" style="position:fixed;left:300px;right:0;top:54px;height:30px"></div>')
        page.evaluate('''()=>{window.fetch=async(path,opt)=>{const j={ok:true};if(path.endsWith('status'))j.memberships=[{meshId:'m',name:'Test',enabled:true}];if(path.includes('/chat?'))Object.assign(j,{fingerprint:'f'.repeat(64),endpointId:'a'.repeat(64),messages:[],endpoints:[],preferences:{x:-300,y:-500,width:400,height:500,collapsed:false}});return {ok:true,json:async()=>j}}}''');page.add_script_tag(content=(ROOT/'assets/tak-map-chat-i016.js').read_text());panel=page.locator('#meshChatI016');page.wait_for_function("document.querySelector('#meshChatI016').style.width==='400px'");page.locator('#meshChatToggleI034').click()
        def contained():
            x=panel.bounding_box();m=page.locator('#map').bounding_box();assert x['x']>=m['x']-.5 and x['y']>=84-.5 and x['x']+x['width']<=m['x']+m['width']+.5 and x['y']+x['height']<=m['y']+m['height']+.5,(x,m)
        def drag(loc,x,y):
            r=loc.bounding_box();page.mouse.move(r['x']+r['width']/2,r['y']+r['height']/2);page.mouse.down();page.mouse.move(x,y,steps=5);page.mouse.up();contained()
        contained();drag(panel.locator('.chatFooterGripI039'),1095,840);assert panel.bounding_box()['x']>500;drag(panel.locator('header strong'),5,5);assert abs(panel.bounding_box()['x']-300)<1;assert abs(panel.bounding_box()['y']-84)<1
        page.evaluate("document.querySelector('#map').style.left='780px'");page.wait_for_function("document.querySelector('#meshChatI016').getBoundingClientRect().left>=780");contained();page.set_viewport_size({'width':1000,'height':550});page.wait_for_timeout(600);contained();page.locator('#meshChatToggleI034').click();contained();b.close()

def test_radius_codec():
    from token_mesh_properties_i007 import parse,patch
    from xml.etree import ElementTree as ET
    import pytest
    raw=b'<event uid="circle-a" type="u-d-c-c"><point lat="34" lon="-118" hae="0"/><detail><contact callsign="Circle"/><strokeColor value="-1"/><shape><ellipse major="100" minor="100" angle="360"/></shape></detail></event>'
    result=patch(raw,'AREA',{'radiusM':1234.567});o=parse(result,'AREA');assert o['properties']['measurements']['radius']==1234.567;assert o['properties']['center']==[34,-118];assert ET.fromstring(result).get('uid')=='circle-a';assert len(o['coords'])==96;assert o['properties']['stroke']=='#ffffff'
    for bad in [0,-1,float('nan'),float('inf'),10000001]:
        with pytest.raises(ValueError):patch(raw,'AREA',{'radiusM':bad})

def test_local_circle_persist_and_mesh_revision(tmp_path,monkeypatch):
    # Use production catalog and native CoT serializer, plus a real Mesh store.
    import tak_dashboard as tak
    from native_geometry_i027 import perimeter
    from token_mesh_api_i006 import local_feature,local_update,feature_revision,serialize_feature,parse_properties,live_scopes
    from token_mesh_v3_i006 import Hub
    from token_mesh_i660 import MeshStore
    from datetime import datetime,timezone
    monkeypatch.setattr(tak,'TAK_MAP_IMPORT_FILE',tmp_path/'imports.json')
    monkeypatch.setattr(tak,'TAK_MAP_IMPORT_DIR',tmp_path)
    center=[34.1,-118.4];uid='local-039circle000000001';radius=1000.0;ring=perimeter(center,radius,radius,0)
    f={'kind':'shape','shape_type':'circle','name':'Circle','object_id':uid,'coords':ring,'lat':center[0],'lon':center[1],'properties':{'name':'Circle','shape_type':'circle','center':[center[1],center[0]],'circle_radius_m_i020':radius}}
    tak._i682_store_catalog([{'id':'circle-fixture','name':'Fixture','features':[f]}]);tak._tak_migrate_local_data_ids(True)
    ns=vars(tak);f=local_feature(ns,uid);hub=Hub(tmp_path/'members',MeshStore(tmp_path/'legacy'))
    try:
        mid=hub.create('Synthetic test')['meshId'];store=hub.get(mid).store;raw=serialize_feature(ns,f,'AREA',uid,hub.device);before=parse_properties(raw,'AREA');assert before['geometry']=='circle';op=store.local('AREA',uid,raw)['operation'];req=dict(uid=uid,revision=feature_revision(ns,f),scopes=[dict(meshId=mid,opId=op['opId'],generation=store.generation)],changes={'radiusM':2345.678});result=local_update(ns,hub,req);assert result['ok'] and all(r['ok'] for r in result['results']),result
        saved=local_feature(ns,uid);assert len(saved['coords'])==96;assert saved['object_id']==uid;reloaded=parse_properties(serialize_feature(ns,saved,'AREA',uid,hub.device),'AREA');assert reloaded['properties']['center']==before['properties']['center'];assert reloaded['properties']['measurements']['radius']==2345.678
        scope=live_scopes(hub,'AREA',uid)[0][2];shared=parse_properties(bytes(scope['payload']),'AREA');assert shared['properties']['measurements']['radius']==2345.678;assert shared['properties']['center']==before['properties']['center'];assert scope['op_id']!=op['opId']
    finally:hub.stop()

def test_later_legacy_circle_geometry_takes_precedence():
    import tak_dashboard as tak
    from native_geometry_i027 import perimeter
    center=[34.1,-118.4];uid='local-039legacycircle0001';key='local:'+uid
    def edit(radius,center=center):
        return {'items':{key:{'updated':'2026-01-01T00:00:00Z','shape_geometry_i639':{'uid':uid,'kind':'circle','center':center,'coords':perimeter(center,radius,radius,0),'major_m':radius,'minor_m':radius,'angle_deg':0}}}}
    original={'object_id':uid,'kind':'shape','shape_type':'circle','coords':perimeter(center,1000,1000,0),'lat':center[0],'lon':center[1],'properties':{'shape_type':'circle'}}
    old=edit(1500);sig=tak._i039_geometry_overlay_signature(tak._i007_popup_before(original,old));assert sig
    radius=2000;fields=dict(lat=center[0],lon=center[1],center=center[::-1],circle_radius_m_i020=radius,major_m_i636=radius,minor_m_i636=radius,angle_deg_i636=0)
    obj=dict(original,coords=perimeter(center,radius,radius,0),native_display_i007=fields,native_properties_i007={'radiusM':radius},native_radius_overlay_base_i039=sig)
    same=tak._apply_popup_edit(obj,old);assert same['circle_radius_m_i020']==radius and same['coords']==obj['coords']
    later=tak._apply_popup_edit(obj,edit(3500,[34.2,-118.5]));assert later['circle_radius_m_i020']==3500 and later['lat']==34.2 and len(later['coords'])==96 and 'radiusM' not in later['native_properties_i007']
