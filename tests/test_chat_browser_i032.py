from pathlib import Path
import shutil
from playwright.sync_api import sync_playwright

def test_delayed_send_and_reconciliation():
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=browser.new_page(viewport={'width':1000,'height':800});page.goto('http://localhost:8999/',wait_until='commit') if False else page.set_content('<div id="tokenMeshCardI660"></div>')
        page.evaluate('''()=>{const mesh='11111111-1111-4111-8111-111111111111',own='a'.repeat(64),fp='f'.repeat(64);window.sends=[];window.rows=[];window.finish=[];let uid=0;if(!crypto.randomUUID)Object.defineProperty(crypto,'randomUUID',{value:()=> '11111111-1111-4111-8111-'+String(++uid).padStart(12,'0')});window.fetch=async(path,opts)=>{const u=new URL(path,'https://example.test'),b=opts?.body?JSON.parse(opts.body):null;let j={ok:true};if(u.pathname.endsWith('/status'))j.memberships=[{meshId:mesh,name:'Test',enabled:true}];if(u.pathname.endsWith('/chat'))Object.assign(j,{endpointId:own,fingerprint:fp,endpoints:[],messages:rows,nextCursor:null,unread:0,preferences:null});if(u.pathname.endsWith('/chat-send')){sends.push(b);await new Promise(resolve=>finish.push(()=>{const id=String(sends.indexOf(b)+1).padStart(64,'0');j.id=id;rows.push({id,requestId:b.requestId,createdAtMs:Date.now(),endpointId:own,seq:sends.indexOf(b)+1,callsign:'Me',audience:'group',recipient:null,text:b.text,incoming:false,status:'Sent',roomStatus:'Sent',delivered:0,readCount:0});resolve()}));}return {ok:true,json:async()=>j}}}''')
        page.add_script_tag(path=str(Path(__file__).resolve().parents[1]/'assets/tak-map-chat-i016.js'));page.locator('#meshChatToggleI034').click();page.wait_for_function("document.querySelector('#meshChatI016 strong').textContent.includes('unread')")
        field=page.locator('#meshChatI016 textarea');field.fill('first message');field.press('Enter');page.get_by_text('first message',exact=True).wait_for(timeout=500);assert field.input_value()=='';assert page.evaluate('document.activeElement===document.querySelector("#meshChatI016 textarea")');assert 'Pending' in page.locator('.msg').first.inner_text()
        field.fill('second');field.press('Shift+Enter');assert field.input_value()=='second\n';field.press('Enter');page.get_by_text('second',exact=True).wait_for(timeout=500);assert field.input_value()=='';assert page.evaluate('sends.length')==1
        page.evaluate('finish[0]()');page.wait_for_function('sends.length===2');page.evaluate('finish[1]()');page.wait_for_function("document.querySelectorAll('#meshChatI016 .msg').length===2&&[...document.querySelectorAll('#meshChatI016 .msg')].every(r=>r.innerText.includes('Sent'))");assert page.locator('.msg').count()==2;browser.close()

def test_twenty_message_fifo_and_ambiguous_retry():
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=b.new_page(viewport={'width':1000,'height':800});page.set_content('<div id="tokenMeshCardI660"></div>');page.bring_to_front()
        page.evaluate('''()=>{const mesh='11111111-1111-4111-8111-111111111111',own='a'.repeat(64),fp='f'.repeat(64);window.sends=[];window.rows=[];window.admitted=[];let uid=0;let fail=true;if(!crypto.randomUUID)Object.defineProperty(crypto,'randomUUID',{value:()=> '11111111-1111-4111-8111-'+String(++uid).padStart(12,'0')});window.fetch=async(path,opts)=>{const u=new URL(path,'https://example.test'),body=opts?.body?JSON.parse(opts.body):null;let j={ok:true};if(u.pathname.endsWith('/status'))j.memberships=[{meshId:mesh,name:'Test',enabled:true}];if(u.pathname.endsWith('/chat'))Object.assign(j,{endpointId:own,fingerprint:fp,endpoints:[],messages:rows,nextCursor:null,unread:0,preferences:null});if(u.pathname.endsWith('/chat-send')){sends.push(body);await new Promise(r=>setTimeout(r,50));if(fail){fail=false;throw Error('Simulated lost response')}let old=rows.find(x=>x.requestId===body.requestId);if(!old){admitted.push(body.text);old={id:String(rows.length+1).padStart(64,'0'),requestId:body.requestId,createdAtMs:1000,endpointId:own,seq:rows.length+1,callsign:'Me',audience:'group',recipient:null,text:body.text,incoming:false,status:'Sent',roomStatus:'Sent',delivered:0,readCount:0};rows.push(old)}j.id=old.id;}return {ok:true,json:async()=>j}}}''')
        page.add_script_tag(path=str(Path(__file__).resolve().parents[1]/'assets/tak-map-chat-i016.js'));page.locator('#meshChatToggleI034').click();page.wait_for_function("document.querySelector('#meshChatI016 strong').textContent.includes('unread')")
        field=page.locator('#meshChatI016 textarea');expected=[f'burst {i:02}' for i in range(20)]
        for text in expected:field.fill(text);field.press('Enter')
        page.wait_for_function("document.querySelectorAll('.msg').length===20")
        assert page.evaluate('sends.length')==1
        assert page.locator('.msg').first.get_by_role('button',name='Retry').count()==1
        page.locator('.msg').first.get_by_role('button',name='Retry').click();page.wait_for_function('admitted.length===20',timeout=15000)
        page.wait_for_function("document.querySelectorAll('.msg').length===20&&[...document.querySelectorAll('.msg')].every(x=>x.innerText.includes('Sent'))",timeout=10000)
        assert page.evaluate('sends[0].requestId===sends[1].requestId')
        assert page.evaluate('admitted')==expected
        assert page.locator('.msg > div').all_text_contents()==expected
        b.close()
