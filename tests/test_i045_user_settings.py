"""Account isolation, revision safety, real browser settings and conversions."""
import io,json,re,shutil
from pathlib import Path
import pytest
from playwright.sync_api import sync_playwright
from tak_map_user_settings_i045 import Settings,DEFAULTS
ROOT=Path(__file__).resolve().parents[1]
A='a'*64;B='b'*64

def test_account_store(tmp_path):
    s=Settings(tmp_path);assert s.read(A)['preferences']==DEFAULTS;assert s.read(A,False)['preferences']['readReceipts'] is False
    p=dict(DEFAULTS,altitude='m',distance='metric',readReceipts=False,strokeColor='#123456');r=s.write(A,0,p);assert r['revision']==1
    assert Settings(tmp_path).read(A)['preferences']==p;assert s.read(B)['preferences']==DEFAULTS
    assert s.write(A,0,DEFAULTS)['conflict'];assert s.receipt(A) is False;assert s.receipt(B) is None
    s.receipt(A,True);assert s.read(A)['revision']==2;assert s.read(A)['preferences']['readReceipts'] is True
    assert s.read(A)['preferences']['strokeColor']=='#123456'
    for bad in [dict(DEFAULTS,altitude='yards'),dict(DEFAULTS,strokeColor='url(test)'),dict(DEFAULTS,eudSize=True),dict(DEFAULTS,account=B)]:
        with pytest.raises(ValueError):s.write(A,2,bad)
    with pytest.raises(PermissionError):s.read('../escape')
    assert not (tmp_path/'escape.json').exists()

def test_account_api(tmp_path,monkeypatch):
    import tak_dashboard as t
    monkeypatch.setattr(t,'_USER_SETTINGS_I045',Settings(tmp_path));monkeypatch.setattr(t,'_i045_legacy_receipts',lambda k:True)
    monkeypatch.setattr(t,'_i016_chat_identity',lambda s:(s['key'],'Test'))
    monkeypatch.setattr(t,'_i512_forced_change',lambda s:False)
    class H:
        def __init__(self,key=A,body=None,auth=True,secure=True,origin='https://test.local'):
            raw=json.dumps(body).encode() if body is not None else b'';self.headers={'Content-Type':'application/json','Content-Length':str(len(raw)),'Host':'test.local','Origin':origin};self.rfile=io.BytesIO(raw);self.key=key;self.auth=auth;self.secure=secure;self.path=t._I045_SETTINGS_ROUTE
        def _tak_map_auth_ok(self):return self.auth
        def _tak_map_session(self):return {'key':self.key}
        def _is_secure_request(self):return self.secure
        def _send_json(self,j,code=200,headers=None):return code,j
    def req(h,post=False):return (t.Handler.do_POST if post else t.Handler.do_GET)(h)
    assert req(H(auth=False)) is None;assert req(H(secure=False)) is None
    assert req(H())[1]['revision']==0
    p=dict(DEFAULTS,altitude='m');assert req(H(body={'revision':0,'preferences':p}),True)[0]==200
    assert req(H(B))[1]['preferences']['altitude']=='ft';assert req(H())[1]['preferences']['altitude']=='m'
    assert req(H(body={'revision':0,'preferences':p}),True)[0]==409
    assert req(H(body={'revision':1,'preferences':p,'account':B}),True)[0]==400
    assert req(H(body={'revision':1,'preferences':DEFAULTS},origin='https://other.local'),True) is None
    assert req(H())[1]['revision']==1

def test_browser_settings():
    script=(ROOT/'assets/tak-map-user-settings-i045.js').read_text();store={'revision':0,'preferences':DEFAULTS.copy()}
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=b.new_page(viewport={'width':420,'height':700});page.set_default_timeout(5000)
        page.set_content('<html><head></head><body><div><button id="logoutV512">Logout</button></div></body></html>')
        page.evaluate("""s=>{window.store=s;window.fetch=async(path,opt)=>{if(opt?.method==='POST'){const b=JSON.parse(opt.body);if(b.revision!==store.revision)return {ok:false,json:async()=>({ok:false,error:'Conflict'})};store={revision:store.revision+1,preferences:b.preferences}}return {ok:true,json:async()=>({ok:true,user_key:'a'.repeat(64),...store})}}}""",store)
        page.add_script_tag(content=script);page.wait_for_function('TakMapUserSettingsI045.loaded')
        assert page.evaluate("TakMapUserSettingsI045.pointAltitude({properties:{altitudeSpec:{meters:100,reference:'HAE'}}})")=='328.08 ft HAE';assert page.evaluate('TakMapUserSettingsI045.pointAltitude({})')=='Ground Level'
        page.locator('#userSettingsI045').click();d=page.locator('#takUserSettingsI045');d.get_by_label('Altitude / Elevation').select_option('"m"');d.get_by_label('Distance',exact=True).select_option('"metric"');d.get_by_label('Coordinates').select_option('"DMS"');d.get_by_role('tab',name='Map').click();d.get_by_label('EUD icon size').select_option('125');d.get_by_role('tab',name='Drawing').click();d.get_by_role('button',name='#FF6F2E').first.click();c=page.locator('.tak-user-color-i045');c.get_by_label('Stroke color hexadecimal').fill('#123456');c.get_by_role('button',name='Apply').click();d.get_by_role('tab',name='Chat').click();d.get_by_label('Read receipts').select_option('false');d.get_by_role('tab',name='Display').click();d.get_by_label('Time zone').select_option('"UTC"');d.get_by_label('Time format').select_option('"24"');d.get_by_label('Date format').select_option('"YMD"');d.get_by_role('button',name='Save Changes').click();page.wait_for_function('!document.querySelector("#takUserSettingsI045")');store=page.evaluate('store');assert store['revision']==1 and store['preferences']['strokeColor']=='#123456' and store['preferences']['readReceipts'] is False
        assert page.evaluate('TakMapUserSettingsI045.altitude(100)')=='100 m';assert page.evaluate('TakMapUserSettingsI045.distance(1500)')=='1.5 km';assert page.evaluate('TakMapUserSettingsI045.dateTime("2026-12-08T19:03:00Z")')=='2026-12-08 19:03 UTC'
        assert '60.0″' not in page.evaluate('TakMapUserSettingsI045.coord(12.9999999,15.9999999)')
        page.locator('#userSettingsI045').click();d.get_by_role('button',name='Restore Defaults').click();d.get_by_role('button',name='Cancel').click();page.wait_for_function('!document.querySelector("#takUserSettingsI045")');assert page.evaluate('store.revision')==1
        other=b.new_page();other.set_content('<html><head></head><body></body></html>');other.evaluate("s=>window.fetch=async()=>({ok:true,json:async()=>({ok:true,user_key:'a'.repeat(64),...s})})",store);other.add_script_tag(content=script);other.wait_for_function('TakMapUserSettingsI045.loaded');assert other.evaluate('TakMapUserSettingsI045.preferences.altitude')=='m';b.close()

def test_mesh_point_display_and_editor_use_account_units():
    html=(ROOT/'assets/tak-map-token-mesh-i006.html').read_text();script=re.search(r'<script id="meshV3ScriptI006">(.*?)</script>',html,re.S)[1]
    settings=(ROOT/'assets/tak-map-user-settings-i045.js').read_text()
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=b.new_page();page.set_content(re.sub(r'<script[^>]*>.*?</script>','',html,flags=re.S),wait_until='domcontentloaded');page.set_default_timeout(5000)
        page.evaluate('''prefs=>{window.calls=[];window.pref=prefs;window.refreshLocalData=async()=>{};window.fetch=async(path,opt)=>{if(path.includes('user-settings-i045'))return {ok:true,json:async()=>({ok:true,user_key:'a'.repeat(64),revision:0,preferences:pref})};if(opt?.body)calls.push(JSON.parse(opt.body));return {ok:true,json:async()=>({ok:true,memberships:[{meshId:'m',name:'Test',enabled:true,generation:1}],objects:[],results:[]})}};window.obj={local:true,uid:'local-test',meshId:'m',mission:'Test',opId:'1',revision:'1',scopes:[],kind:'POINT',geometry:'point',name:'Point',symbol:{},properties:{center:[34,-118],altitudeSpec:{reference:'HAE',meters:100},status:'F',remarks:'Keep these notes'}};window.TakMapContextSidebarI572={showExternalDetails(x){window.detail=x.content();return true},closeExternalDetails(){}}}''',DEFAULTS)
        page.add_script_tag(content=settings);page.wait_for_function('TakMapUserSettingsI045.loaded');page.add_script_tag(content=script);page.wait_for_function('TakMapMeshV3I006.memberships().length===1')
        page.evaluate('TakMapMeshV3I006.showDetails(obj)');assert '328.08 ft HAE' in page.evaluate('detail.textContent')
        for local in [True,False]:
            page.evaluate('(local)=>{obj.local=local;TakMapMeshV3I006.properties(obj)}',local);d=page.locator('dialog[open]');assert d.get_by_label('Altitude unit').input_value()=='ft';assert abs(float(d.get_by_label('Altitude',exact=True).input_value())-100/.3048)<1e-8;d.get_by_label('Altitude unit').select_option('m');assert abs(float(d.get_by_label('Altitude',exact=True).input_value())-100)<1e-8;d.get_by_role('button',name='Cancel',exact=True).click();page.wait_for_function('!document.querySelector("dialog[open]")')
        page.evaluate('async()=>{pref.altitude="m";await TakMapUserSettingsI045.load();TakMapMeshV3I006.showDetails(obj)}');assert '100 m HAE' in page.evaluate('detail.textContent');assert page.evaluate('obj.properties.altitudeSpec.meters')==100;assert page.evaluate('calls.length')==0;b.close()
