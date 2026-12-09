#!/usr/bin/env python3
"""Test the exact i005 assembled first-paint account-header CSS and JS."""
import re
from playwright.sync_api import sync_playwright
import tak_dashboard as app

html=app.TAK_MAP_HTML
style=re.search(r'<style id="takMapStableAccountStyle">.*?</style>',html,re.S)
script=re.search(r'<script id="takMapStableAccountIdentity">.*?</script>',html,re.S)
assert style and script and html.count('<script id="takMapStableAccountIdentity">')==1
assert html.count('<style id="takMapStableAccountStyle">')==1

def markup(mode):
    setup = '''<script>window.__fetchCount=0;window.__complete=null;
window.fetch=()=>{window.__fetchCount++;return new Promise(resolve=>window.__complete=resolve)};
window.__resolve=(status,username)=>window.__complete({ok:status===200,json:async()=>({ok:status===200,username})});
</script>'''
    return (f'<!doctype html><html><head>{style.group(0)}</head><body>'
            '<div id="takAccountV511"><button id="takMapAccountBtnV511">ACCOUNT ▾</button>'
            '<div id="takMapAccountMenuV511"><span class="tak-account-name-v511">LOCAL ADMIN</span>'
            '<input id="callsign" value="UNCHANGED"><button id="logout" onclick="window.didLogout=true">Log Out</button>'
            '</div></div>'+setup+script.group(0)+'</body></html>')

with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    for status,name in [(200,'operator1'),(200,'administrator'),(401,'administrator'),(200,'')]:
        page=browser.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.set_content(markup('local'),wait_until='domcontentloaded')
        page.wait_for_function('window.__fetchCount===1')
        assert page.locator('#takAccountV511').evaluate('(x)=>getComputedStyle(x).visibility')=='hidden'
        page.evaluate('([s,u])=>window.__resolve(s,u)',[status,name])
        page.wait_for_timeout(100)
        visible=(status==200 and bool(name))
        assert page.locator('#takAccountV511').evaluate('(x)=>getComputedStyle(x).visibility')==('visible' if visible else 'hidden')
        if visible:
            assert page.locator('#takMapAccountBtnV511').inner_text()==name+' ▾'
            page.evaluate('''()=>{document.querySelector('#takMapAccountBtnV511').textContent='LOCAL ADMIN ▾';document.querySelector('.tak-account-name-v511').textContent='ANOTHER USER';}''')
            page.wait_for_timeout(100)
            assert page.locator('#takMapAccountBtnV511').inner_text()==name+' ▾'
            assert page.locator('.tak-account-name-v511').inner_text()==name
            assert page.locator('#callsign').input_value()=='UNCHANGED'
            page.locator('#logout').click();assert page.evaluate('window.didLogout')==True
        assert not errors,errors
        page.close()
    browser.close()
print('PASS: actual i005 account first-paint code, delayed auth, 401/empty identity, legacy rewrites, intact menu controls')
