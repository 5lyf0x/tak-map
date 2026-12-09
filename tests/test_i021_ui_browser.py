"""i021 action styles and network selection in real Chromium with mocked API."""
from pathlib import Path
import unittest
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class I021Browser(unittest.TestCase):
 def test_details_button_style(self):
  with sync_playwright() as p:
   b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);page=b.new_page(viewport={'width':1000,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   page.set_content('<html><body><div id="map" style="position:relative;width:1000px;height:850px"></div></body></html>')
   page.evaluate('''() => {window.map={getContainer:()=>document.getElementById('map'),getZoom:()=>12,panTo:()=>{},getSize:()=>({x:1000,y:850}),getBounds:()=>({contains:()=>true}),on:()=>{}};window.TakMapMeshV3I006={openLocal:()=>{},chooseDestinations:()=>{},deleteLocal:()=>{window.scoped=true}};window.layerPopupForObject=()=>`<div class="tak-v322-popup"><div class="tak-v322-inner"><div class="tak-v322-table"><div class="tak-v322-row"><b>Center</b><span>1,2</span></div></div><details class="popup-edit"><summary>Edit</summary><div class="popup-edit-actions"><button>Save</button></div></details></div></div>`;}''')
   page.add_script_tag(path=str(ROOT/'assets/tak-map-context-sidebar-i572.js'))
   page.evaluate("TakMapContextSidebarI572.showObject({kind:'polygon',name:'Circle',object_id:'local-circle',coords:[[1,2],[1.1,2],[1,2.1]]},'local',null,false)")
   body=page.locator('#takMapContextSidebarBodyI572');body.wait_for();page.wait_for_timeout(400)
   # The actual context renderer creates DELETE and the unified EDIT/PUBLISH row.
   for label in ['Delete Shape','EDIT','PUBLISH']:
    button=body.get_by_role('button',name=label,exact=True);button.wait_for();details=button.evaluate('''e=>{let s=getComputedStyle(e),r=e.getBoundingClientRect(),p=document.getElementById('takMapContextSidebarBodyI572').getBoundingClientRect();return {height:r.height,left:r.left-p.left,right:p.right-r.right,bg:s.backgroundImage,font:s.fontSize,color:s.color,radius:s.borderRadius}}''');self.assertGreaterEqual(details['height'],35.9);self.assertGreaterEqual(details['left'],15.5);self.assertGreaterEqual(details['right'],15.5);self.assertEqual(details['font'],'14px');self.assertIn('224, 229, 232',details['bg']);self.assertEqual(details['radius'],'8px')
   gap=body.locator('.tak-context-publish-actions-i021').evaluate('''e=>{let a=e.children[0].getBoundingClientRect(),b=e.children[1].getBoundingClientRect(),p=document.getElementById('takMapContextSidebarBodyI572').getBoundingClientRect();return [b.left-a.right,p.bottom-a.bottom]}''');self.assertAlmostEqual(gap[0],8,delta=.5);self.assertAlmostEqual(gap[1],16,delta=.5)
   body.get_by_role('button',name='Delete Shape').click();self.assertTrue(page.evaluate('window.scoped'));self.assertFalse(errors,errors)
   b.close()
 def test_conventional_chat_in_widget(self):
  with sync_playwright() as p:
   b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);page=b.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_content('<html><body><div id="tokenMeshCardI660"></div></body></html>')
   page.evaluate('''() => {window.requests=[];if(!crypto.randomUUID)crypto.randomUUID=()=> '11111111-1111-4111-8111-111111111111';window.fetch=async(path,options)=>{requests.push([path,options?.body]);return {ok:true,json:async()=>path.includes('conventional-chat')?{ok:true,available:true,messages:[{incoming:true,callsign:'Peer',room:'All Chat Rooms',text:'Conventional only'}]}:{ok:true,memberships:[]}}}}''')
   page.add_script_tag(path=str(ROOT/'assets/tak-map-chat-i016.js'));page.locator('#meshChatLaunchI016').click();page.get_by_role('button',name='All Chat Rooms',exact=True).click();page.get_by_text('Conventional only',exact=True).wait_for();self.assertEqual(page.locator('dialog[open]').count(),0);page.get_by_placeholder('Conventional TAK message').fill('Hi');page.get_by_role('button',name='Send',exact=True).click();page.wait_for_function("requests.some(([p,b])=>p.includes('conventional-chat')&&b&&JSON.parse(b).text==='Hi')",timeout=5000);self.assertFalse(page.evaluate("requests.some(([p,b])=>p.includes('chat-send'))"));page.get_by_role('button',name='Token Mesh',exact=True).click();self.assertFalse(page.get_by_text('Conventional only',exact=True).is_visible());self.assertFalse(errors,errors);b.close()
if __name__=='__main__':unittest.main()
