"""Production account modules with deterministic API responses and actual theme."""
import json,re,shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
from tak_map_user_settings_i045 import DEFAULTS
ROOT=Path(__file__).resolve().parents[1]; A=ROOT/'assets'

def test_account_split():
    import tak_dashboard as app
    manifest=json.loads((A/'tak-map-deferred-i553.json').read_text()); scripts={s['id']:s['code'] for s in manifest['scripts']}
    stable=re.search(r'<script id="takMapStableAccountIdentity">(.*?)</script>',app.TAK_MAP_HTML,re.S)[1]
    version=(ROOT/'VERSION').read_text().strip(); iteration=version.rsplit('-',1)[1]
    assert manifest['version']==version and app.TAK_MAP_ITERATION==iteration
    assert f'tak-map-account-i052.js?v={iteration}' in app.TAK_MAP_HTML and f'tak-map-account-i052.css?v={iteration}' in app.TAK_MAP_HTML
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
        for admin in [True,False]:
            p=b.new_page(viewport={'width':1440,'height':900});p.set_default_timeout(6000);errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
            p.set_content('<html><head></head><body><div class="topbar" style="display:flex;justify-content:flex-end;height:40px"><div class="top-actions"></div></div></body></html>')
            p.add_style_tag(path=str(A/'tak-map-theme-i011.css'));p.add_style_tag(path=str(A/'tak-map-account-i052.css'))
            p.evaluate('''({admin,prefs})=>{window.requests=[];window.session={ok:true,username:admin?'administrator':'operator',callsign:'TEST CALL',selected_callsign:'TEST CALL',tak_uid:'TAKMAP-TEST-11111111-1111-1111-1111-111111111111',identity_source:'Local',connection_state:'Authenticated',is_admin:admin};window.identity={username:session.username,callsign:session.callsign,selected_callsign:session.callsign,team_color:'Orange',team_role:'RTO',team_colors:['Orange','Blue'],team_roles:['RTO','Team Member'],configured:true};window.logoutTakMap=()=>window.didLogout=true;window.openConfigureOTS=()=>window.didConfigure=true;window.fetch=async (path,opt)=>{path=String(path);let v={ok:true};if(path.endsWith('/ots/session'))v=session;else if(path.endsWith('/account/tak-identity')){if(opt?.method==='POST'){const d=JSON.parse(opt.body);requests.push(d);identity={...identity,...d,selected_callsign:d.callsign};session.callsign=d.callsign;}v={ok:true,identity,user_presence:{state:'Disconnected'}}}else if(path.endsWith('/account/sentinel-hub'))v={ok:true,configured:false};else if(path.endsWith('/user-settings-i045'))v={ok:true,user_key:'a'.repeat(64),revision:0,preferences:prefs};return {ok:true,status:200,json:async()=>JSON.parse(JSON.stringify(v))}}}''',{'admin':admin,'prefs':DEFAULTS})
            for k in ['takMapOtsIdentityV511','takMapAccountsV512','takMapNativeDataSyncI526','takMapSelfServiceIdentityI534','takMapSentinelHubI535']:p.add_script_tag(content=scripts[k])
            p.add_script_tag(content=stable);p.add_script_tag(path=str(A/'tak-map-user-settings-i045.js'));p.add_script_tag(path=str(A/'tak-map-account-i052.js'))
            p.wait_for_selector('#takMapAccountBtnV511');p.locator('#takMapAccountBtnV511').click();p.wait_for_selector('#takCallsignI534');p.wait_for_selector('#userSettingsI045');p.wait_for_selector('#configureSentinelHubI535')
            if admin:
                p.wait_for_selector('.i052-body'); assert p.locator('#configureV512').inner_text()=='Configure Server';assert p.locator('#userSettingsI045').inner_text()=='User Settings'
                assert p.locator('.i052-logout #logoutV512').count()==1 and p.locator('.i052-workspace #takMapIdentityI534').count()==1 and p.locator('.i052-workspace #takSentinelAccountI535').count()==1
                p.locator('#takCallsignI534').fill('UNSAVED TEST');p.wait_for_timeout(5300);assert p.locator('#takCallsignI534').input_value()=='UNSAVED TEST';assert p.locator('#takMapAccountBtnV511').inner_text()=='administrator ▾'
                p.locator('#saveTakIdentityI534').click();p.wait_for_function('requests.some(r=>r.callsign==="UNSAVED TEST")');assert p.locator('#takIdentityEffectiveI534').inner_text().startswith('UNSAVED TEST')
                for w,h,z in [(1440,900,1),(1024,700,1.25),(800,500,1),(420,640,1),(1440,900,.8)]:
                    p.set_viewport_size({'width':w,'height':h});p.evaluate('(z)=>document.documentElement.style.zoom=String(z)',z);p.wait_for_timeout(100)
                    geom=p.locator('#takMapAccountMenuV511').evaluate('(m)=>{let r=m.getBoundingClientRect(),a=m.querySelector(".i052-rail").getBoundingClientRect(),b=m.querySelector(".i052-workspace").getBoundingClientRect();return {left:r.left,right:r.right,bottom:r.bottom,top:r.top,ratio:a.width/(a.width+b.width),sw:m.scrollWidth,cw:m.clientWidth}}')
                    assert geom['left']>=-1 and geom['right']<=w+1 and geom['bottom']<=h+1 and abs(geom['ratio']-.43)<.02 and geom['sw']<=geom['cw']+2,geom
                p.set_viewport_size({'width':1440,'height':900});p.evaluate("document.documentElement.style.zoom='1'");p.wait_for_timeout(100);p.locator('#takMapAccountMenuV511').screenshot(path='/tmp/i052-admin.png')
                p.locator('#configureV512').click();assert p.evaluate('didConfigure');p.locator('#takMapAccountBtnV511').click()
            else: assert not p.locator('#configureV512').count() and not p.locator('.i052-body').count()
            p.locator('#userSettingsI045').click();p.wait_for_selector('#takUserSettingsI045[open]');p.locator('#takUserSettingsI045').get_by_role('button',name='Cancel').click();p.locator('#takMapAccountBtnV511').click();p.locator('#configureSentinelHubI535').click();p.wait_for_selector('#takSentinelModalI535.open');p.evaluate("document.getElementById('takSentinelModalI535').classList.remove('open')");p.locator('#takMapAccountBtnV511').click();p.locator('#logoutV512').click();assert p.evaluate('didLogout')
            assert not errors,errors;p.close()
        b.close()
