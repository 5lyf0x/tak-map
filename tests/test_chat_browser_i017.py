"""Chromium fixture: real widget with mocked API, not an authenticated deployment."""
import shutil,unittest
from pathlib import Path
from urllib.parse import urlparse,parse_qs
try:from playwright.sync_api import sync_playwright
except ImportError:sync_playwright=None

@unittest.skipUnless(sync_playwright and shutil.which('chromium'),'Chromium/Playwright unavailable')
class ChatBrowser(unittest.TestCase):
 def test_tabs_scoped_pagination(self):
  mid='11111111-1111-1111-1111-111111111111';own='a'*64;other='b'*64;cid='m:'+mid;direct='d:'+mid+':'+own+':'+other
  def msg(i,c):return dict(id=f'{i:064x}',createdAtMs=1700000000000+i,endpointId=other,seq=i,callsign='Peer',audience='group' if c==cid else 'direct',recipient=None if c==cid else own,conversationId=c,text='Group '+str(i) if c==cid else 'Private '+str(i),incoming=True,verified=True,read=True)
  with sync_playwright() as p:
   browser=p.chromium.launch(executable_path=shutil.which('chromium'),headless=True,args=['--no-sandbox'])
   page=browser.new_page();page.set_content('<html><body><div id="tokenMeshCardI660"></div></body></html>')
   page.evaluate("""fixture=>{window.requests=[];window.fetch=async path=>{const u=new URL(path,'https://fixture.invalid'),q=u.searchParams;let j={ok:true};if(u.pathname.endsWith('/status'))j.memberships=[{meshId:fixture.mid,name:'Field',enabled:true}];if(u.pathname.endsWith('/chat')){const c=q.get('conversationId')||'',before=q.get('before')||'';window.requests.push([c,before]);let rows=c===fixture.cid?fixture.rows:c===fixture.direct?fixture.privateRows:[];if(before)rows=rows.filter(r=>r.id<before);Object.assign(j,{endpointId:fixture.own,fingerprint:'f'.repeat(64),endpoints:[{endpointId:fixture.other,callsign:'Peer',origin:'origin',verified:true,blocked:false,fingerprint:'e'.repeat(64)}],messages:rows.slice(-200),nextCursor:rows.length>200?rows[rows.length-200].id:null,unread:0,preferences:null})}return {ok:true,json:async()=>j}}}""",dict(mid=mid,cid=cid,direct=direct,own=own,other=other,rows=[msg(i,cid) for i in range(1,206)],privateRows=[msg(501,direct)]))
   page.add_script_tag(path=str(Path(__file__).resolve().parents[1]/'assets/tak-map-chat-i016.js'));page.locator('#meshChatToggleI034').click()
   page.get_by_text('Group 205',exact=True).wait_for();self.assertEqual(page.get_by_text('Group 1',exact=True).count(),0)
   for collapsed in (False,True,False):
    head=page.locator('#meshChatI016 header');toggle=head.locator('button').nth(1)
    if collapsed != page.locator('#meshChatI016').evaluate("e=>e.classList.contains('collapsed')"):toggle.click()
    bounds=head.evaluate("e=>{const r=e.getBoundingClientRect(),b=e.querySelectorAll('button');return [r.right,b[1].getBoundingClientRect().right,b[0].getBoundingClientRect().right,b[1].getBoundingClientRect().left]}")
    self.assertLess(abs(bounds[0]-bounds[1]),2);
    if not collapsed:self.assertLess(bounds[3]-bounds[2],10)
   page.get_by_role('button',name='Load older messages').click();page.get_by_text('Group 1',exact=True).wait_for();self.assertEqual(page.locator('#meshChatI016 .msg').count(),205)
   page.get_by_label('Recipient').select_option(other);page.get_by_text('Private 501',exact=True).wait_for();self.assertEqual(page.locator('#meshChatI016 .msg').count(),1);self.assertIn([direct,''],page.evaluate('window.requests'))
   page.get_by_label('Recipient').select_option('group');page.get_by_text('Group 205',exact=True).wait_for();self.assertEqual(page.get_by_text('Private 501',exact=True).count(),0);browser.close()
if __name__=='__main__':unittest.main()
