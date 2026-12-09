"""i047 regression: asynchronous zoom adapter and actual local catalog/renderer paths."""
import json,shutil,io,re,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
from tak_map_user_settings_i045 import DEFAULTS
ROOT=Path(__file__).resolve().parents[1]; ASSET=ROOT/'assets'

def test_animated_wheel_queue():
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=b.new_page();page.set_content('<div id="map" style="width:500px;height:300px"><div id="tile">Existing tile</div></div>')
        page.evaluate('''prefs=>{window.fetch=async()=>({ok:true,json:async()=>({ok:true,user_key:'a'.repeat(64),revision:0,preferences:prefs})});window.z=10;window.moves=[];window.native=0;const el=document.querySelector('#map');window.tile=el.firstChild;let cb;window.map={getContainer:()=>el,getZoom:()=>z,getMinZoom:()=>1,getMaxZoom:()=>13,scrollWheelZoom:{enabled:()=>true},mouseEventToContainerPoint:e=>({x:e.clientX,y:e.clientY}),once:(event,f)=>{cb=f},off:(event,f)=>{if(cb===f)cb=null},setZoomAround:(point,n,opts)=>{if(map._animatingZoom)throw Error('overlapping transition');moves.push({point,n,opts});map._animatingZoom=true;setTimeout(()=>{z=n;map._animatingZoom=false;const f=cb;cb=null;f?.()},100)}};window.terrain3DActive=false;el.addEventListener('wheel',()=>native++);window.send=(delta,ctrl=false)=>el.dispatchEvent(new WheelEvent('wheel',{deltaY:delta,deltaMode:1,ctrlKey:ctrl,bubbles:true,cancelable:true,clientX:55,clientY:70}));}''',DEFAULTS)
        page.add_script_tag(path=str(ASSET/'tak-map-user-settings-i045.js'));page.wait_for_function('TakMapUserSettingsI045.loaded');page.evaluate('send(-2);send(-2);send(-2);send(-2);send(2)');assert page.evaluate('moves.length')==1
        page.wait_for_function('moves.length===4&&!map._animatingZoom');assert page.evaluate('moves.map(m=>m.n)')==[11,12,13,12];assert page.evaluate('moves.every(m=>m.opts.animate===true&&m.point.x===55&&m.point.y===70)');assert page.evaluate('document.querySelector("#tile")===tile&&native===0');page.evaluate('send(2,true)');assert page.evaluate('native')==1;b.close()

def test_overlook_standard_point_and_icon_roundtrip(tmp_path,monkeypatch):
    import tak_dashboard as t
    from token_mesh_api_i006 import local_feature,local_update,feature_revision,serialize_feature,parse_properties
    from token_mesh_v3_i006 import Hub
    from token_mesh_i660 import MeshStore
    monkeypatch.setattr(t,'TAK_MAP_IMPORT_FILE',tmp_path/'imports.json');monkeypatch.setattr(t,'TAK_MAP_IMPORT_DIR',tmp_path);monkeypatch.setattr(t,'_load_popup_edits',lambda:{'items':{}})
    registry=json.loads((ASSET/'icon-registry/icon-registry.json').read_text());mil=json.loads((ASSET/'mil2525/icons.json').read_text());mountain=next(i for i in registry['icons'] if i['iconsetpath'].endswith('/Hiking/mountain.png'));ant=registry['icons'][0];newpath=ant['iconsetpath'];oldpath=mountain['iconsetpath'];assert hashlib.sha256((ASSET/'icon-registry'/ant['internal_path']).read_bytes()).hexdigest()==ant['sha256']
    class Handler:
        def __init__(self,path,data):
            raw=(f'--BOUND\r\nContent-Disposition: form-data; name="files"; filename="{path}"\r\nContent-Type: application/geo+json\r\n\r\n').encode()+json.dumps(data).encode()+b'\r\n--BOUND--\r\n';self.headers={'Content-Type':'multipart/form-data; boundary=BOUND','Content-Length':str(len(raw))};self.rfile=io.BytesIO(raw)
        def _send_json(self,data,code=200,headers=None):return code,data
    hub=Hub(tmp_path/'members',MeshStore(tmp_path/'legacy'));ns=vars(t)
    try:
      with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=b.new_page();page.set_content('<html data-tak-map-runtime="ready"><body><div id="milPicker" class="mil-picker"></div><div id="marker"></div></body></html>');page.evaluate('''({mil,registry})=>{window.v233PointState={};window.v233MilIcons=mil;window.renderMilPicker=()=>{};window.openMilPicker=()=>{};window.closeMilPicker=()=>{};window.posts=[];window.L={divIcon:o=>o};window.dataSyncIcon=o=>({html:'base'});window.fetch=async(url,opts)=>{url=String(url);let v={ok:true};if(url==='/api/tak-map/icon-registry')v={ok:true,...registry};else if(url.startsWith('/api/tak-map/icon-registry/icons?')){let uid=new URLSearchParams(url.split('?')[1]).get('set_uid');v={ok:true,icons:registry.icons.filter(i=>i.iconset_uid===uid)}}else if(url==='/api/tak-map/import'){const f=opts.body.get('files');posts.push({path:f.name,data:JSON.parse(await f.text())})}return new Response(JSON.stringify(v),{status:200,headers:{'Content-Type':'application/json'}})}}''',{'mil':mil,'registry':registry})
        page.add_script_tag(path=str(ASSET/'tak-map-icon-registry-i572.js'));page.wait_for_function('window.TakMapIconRegistryI572?.summary()?.sets?.length===10');page.add_script_tag(content=re.search(r'function terrainBillboardImage\(o\)\{.*?\n\}',(ASSET/'tak-map-core-i553.js').read_text(),re.S)[0]);
        for i,mode in enumerate(['Peaks','Viewshed','Line of Sight','Legacy']):
            token=f'd7e0f7f6-80e9-42a8-a93c-5d89d8d4706{i}';pt=dict(id=token,name=mode,lat=34,lon=-118,notes='Elevation source: terrain\nAnalysis: '+mode,analysis={'mode':mode},elevation=100);page.evaluate('p=>TakMapIconRegistryI572.saveOverlookPoint(p)',pt);post=page.evaluate('posts.at(-1)');props=post['data']['features'][0]['properties'];assert props['source']=='TAK Map Point Tool i556' and props['iconsetpath']==oldpath and props['cot_type']=='a-u-G';assert 'terrain_overlook' not in props and 'terrain_elevation_m' not in props
            if mode=='Legacy':props.update(source='Terrain Overlook',iconsetPath=oldpath,usericon_path=oldpath)
            code,out=t.handle_tak_map_import_upload(Handler(**post));assert code==200,out;uid=out['added'][0]['features'][0]['object_id'];f=local_feature(ns,uid);before=f['coords'];res=local_update(ns,hub,dict(uid=uid,revision=feature_revision(ns,f),scopes=[],changes={'symbol':{'kind':'custom','iconsetpath':newpath,'cot_type':'a-u-G','affiliation':'unknown'}}));assert res['ok'],res;f=local_feature(ns,uid);assert f['coords']==before and f['name']==mode;assert res['feature']['object_id']==uid
            for obj in (f,f['properties'],f['native_display_i007']):assert all(obj[k]==newpath for k in ('iconsetpath','iconset_path','iconsetPath')),obj
            pr=parse_properties(serialize_feature(ns,f,'POINT',uid,hub.device),'POINT')['properties'];assert pr['iconsetpath']==newpath and mode in pr['remarks'];assert pr.get('altitudeSpec') is None or pr['altitudeSpec'].get('reference') in ('GROUND','Ground Level'),pr
            # Deliberately poison legacy aliases to reproduce stale-import precedence.
            f['iconsetPath']=oldpath;f['properties']['iconsetpath']=oldpath
            result=page.evaluate('''o=>{const r=TakMapIconRegistryI572.resolveObjectSymbol(o);document.querySelector('#marker').innerHTML=dataSyncIcon(o).html;return {path:r?.iconsetpath,html:document.querySelector('#marker').innerHTML,terrain:terrainBillboardImage(o)}}''',f);assert result['path']==newpath and 'ant.png' in result['html'] and 'ant.png' in result['terrain'],result
            code,retry=t.handle_tak_map_import_upload(Handler(**post));assert code==200,retry;assert local_feature(ns,uid)['iconsetpath']==newpath
        assert len(t.load_json_file(t.TAK_MAP_IMPORT_FILE,{})['imports'])==4;b.close()
    finally:hub.stop()
