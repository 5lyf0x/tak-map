"""Native select hit targets: real Chromium mouse/keyboard, shipped theme and settings controller."""
import os
import shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
from tak_map_user_settings_i045 import DEFAULTS

ROOT=Path(__file__).resolve().parents[1]
A=ROOT/'assets'

def test_settings_dropdown_click_targets():
    source=Path(os.environ.get('TAK_SETTINGS_TEST_SOURCE',str(A/'tak-map-user-settings-i045.js')))
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
        page=b.new_page(viewport={'width':1440,'height':900}); page.set_default_timeout(4000)
        try:
            page.set_content('<html><head></head><body><div><button id="logoutV512">Logout</button></div></body></html>')
            page.add_style_tag(path=str(A/'tak-map-theme-i011.css'))
            page.evaluate('''prefs=>{window.store={revision:0,preferences:prefs};window.fetch=async(path,opt)=>{if(opt?.method==='POST'){const data=JSON.parse(opt.body);store={revision:store.revision+1,preferences:data.preferences}}return {ok:true,json:async()=>({ok:true,user_key:'a'.repeat(64),...store})}};window.selectClicks=[];document.addEventListener('click',e=>{if(e.target.matches('#takUserSettingsI045 select'))selectClicks.push(e.target.id)},true)}''',DEFAULTS)
            page.add_script_tag(path=str(source));page.wait_for_function('TakMapUserSettingsI045.loaded')
            page.locator('#userSettingsI045').click(); d=page.locator('#takUserSettingsI045'); d.locator('.us-row select').first.wait_for()
            for w,h,z in [(1440,900,1),(420,700,1),(1024,700,1.25)]:
                page.set_viewport_size({'width':w,'height':h});page.evaluate('(z)=>document.documentElement.style.zoom=String(z)',z)
                for tab in ['Units','Map','Drawing','Chat','Display']:
                    d.get_by_role('tab',name=tab).click()
                    rows=d.locator('.us-row').filter(has=page.locator('select'))
                    for i in range(rows.count()):
                        row=rows.nth(i); field=row.locator('select'); text=row.locator(':scope > :first-child'); name=text.inner_text(); old=field.input_value()
                        assert d.get_by_role('combobox',name=name,exact=True).count()==1,(tab,name,'accessible name')
                        for target in ['label','gap','padding']:
                            d.get_by_role('tab',name=tab).focus()
                            page.evaluate('selectClicks=[]')
                            if target=='label': text.click()
                            else:
                                row.scroll_into_view_if_needed(); rr=row.bounding_box(); tr=text.bounding_box(); sr=field.bounding_box()
                                if target=='gap': x=(tr['x']+tr['width']+sr['x'])/2; y=sr['y']+sr['height']/2
                                else: x=rr['x']+rr['width']/2;y=rr['y']+2*z
                                page.mouse.click(x,y)
                            state=field.evaluate('(e)=>({focused:document.activeElement===e,open:CSS.supports("selector(:open)")&&e.matches(":open"),clicks:[...selectClicks]})')
                            assert not state['focused'] and not state['open'] and not state['clicks'],(w,h,z,tab,name,target,state)
                            assert field.input_value()==old
                        # Click the body and arrow as actual pointer targets; native popup can
                        # be platform-dependent in headless Chromium, so assert focus + trusted click.
                        for arrow in (False,True):
                            d.get_by_role('tab',name=tab).focus();page.evaluate('selectClicks=[]');field.scroll_into_view_if_needed();r=field.bounding_box()
                            page.mouse.click(r['x']+r['width']-(8*z) if arrow else r['x']+r['width']/2,r['y']+r['height']/2)
                            assert field.evaluate('(e)=>document.activeElement===e && selectClicks.includes(e.id)'),(tab,name,arrow)
                            page.keyboard.press('Escape');assert field.input_value()==old
                    print(f'PASS {w}x{h} CSS zoom {z}: {tab}, {rows.count()} dropdowns',flush=True)
            # Real keyboard navigation from tabs into the native settings controls.
            page.set_viewport_size({'width':1440,'height':900});page.evaluate("document.documentElement.style.zoom='1'")
            d.get_by_role('tab',name='Display').click();d.get_by_role('tab',name='Display').focus();page.keyboard.press('Tab')
            field=d.get_by_role('combobox',name='Time format');assert field.evaluate('(e)=>document.activeElement===e')
            page.keyboard.press('ArrowDown');assert field.input_value()=='"24"'
            d.get_by_role('button',name='Save Changes').click();page.wait_for_function('!document.querySelector("#takUserSettingsI045")')
            assert page.evaluate('store.preferences.timeFormat')=='24' and page.evaluate('store.revision')==1
            print('PASS keyboard focus, native selection, persistence',flush=True)
        except Exception:
            page.screenshot(path=os.environ.get('TAK_SETTINGS_FAILURE_SCREENSHOT','/tmp/tak-settings-i053-failure.png'));raise
        finally:b.close()
