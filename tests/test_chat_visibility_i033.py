from pathlib import Path
import shutil
from playwright.sync_api import sync_playwright

def test_read_requires_unobscured_continuous_visibility():
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=b.new_page(viewport={'width':1000,'height':800});page.set_content('<div id="tokenMeshCardI660"></div><dialog id="cover">Cover</dialog>');page.bring_to_front()
        page.evaluate('''()=>{const mesh='11111111-1111-4111-8111-111111111111';window.reads=[];window.rows=[];window.active=0;window.maxActive=0;window.fetch=async(path,opts)=>{let j={ok:true};const u=new URL(path,'https://example.test');if(u.pathname.endsWith('/status'))j.memberships=[{meshId:mesh,name:'Test',enabled:true}];if(u.pathname.endsWith('/chat')){active++;maxActive=Math.max(maxActive,active);await new Promise(r=>setTimeout(r,650));active--;Object.assign(j,{endpointId:'a'.repeat(64),fingerprint:'f'.repeat(64),endpoints:[],messages:rows,nextCursor:null,unread:rows.filter(r=>!r.read).length,preferences:null})}if(u.pathname.endsWith('/chat-read')){let ids=JSON.parse(opts.body).ids;reads.push(...ids);rows=rows.map(r=>ids.includes(r.id)?{...r,read:true}:r)}return {ok:true,json:async()=>j}};window.addMessage=()=>rows.push({id:'1'.repeat(64),endpointId:'b'.repeat(64),seq:1,createdAtMs:Date.now(),text:'Unseen message',incoming:true,audience:'group',callsign:'Peer',read:false})}''')
        page.add_script_tag(path=str(Path(__file__).resolve().parents[1]/'assets/tak-map-chat-i016.js'));page.locator('#meshChatToggleI034').click();page.wait_for_function("document.querySelector('#meshChatI016 strong').textContent.includes('unread')")
        page.evaluate("document.querySelector('#cover').showModal();addMessage()")
        page.get_by_text('Unseen message',exact=True).wait_for();page.wait_for_timeout(450);assert page.evaluate('reads.length')==0
        page.evaluate("document.querySelector('#cover').close()")
        page.wait_for_timeout(150);assert page.evaluate('reads.length')==0
        page.wait_for_function('reads.length===1',timeout=4000);assert page.evaluate('maxActive')==1
        b.close()
