"""Real registry DOM and shipped icon assets with offline API fixture."""
from pathlib import Path
import json, shutil, os, base64, mimetypes
from urllib.parse import urlsplit, parse_qs, unquote
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]; ASSET=ROOT/'assets'

def test_registry_geometry_and_selection():
    registry=json.loads((ASSET/'icon-registry/icon-registry.json').read_text()); icons=registry['icons']; mil=json.loads((ASSET/'mil2525/icons.json').read_text())
    manifest=json.loads((ASSET/'tak-map-deferred-i553.json').read_text()); legacy=[s for s in manifest['scripts'] if s['id'].startswith(('v384','v385','v386','v387'))]
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage']);page=b.new_page(viewport={'width':1440,'height':850}); errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        # Chromium sandbox blocks even intercepted HTTP navigation. Supply actual
        # package bytes through in-memory transport; all DOM/CSS/registry code is unchanged.
        def dataurl(f):
            return 'data:'+ (mimetypes.guess_type(str(f))[0] or 'application/octet-stream')+';base64,'+base64.b64encode(f.read_bytes()).decode()
        for row in icons:
            row['asset_url']=dataurl(ASSET/'icon-registry'/row['internal_path'])
        mil_urls={i['name']:dataurl(ASSET/'mil2525/svg'/(i['name']+'.svg')) for i in mil if (ASSET/'mil2525/svg'/(i['name']+'.svg')).is_file()}
        aliases=json.loads((ASSET/'mil2525/atak-compatibility-aliases-i553.json').read_text())
        page.set_content('<html data-tak-map-runtime="ready"><body><div id="milPicker" class="mil-picker"></div></body></html>')
        page.evaluate("""({mil,registry,mil_urls,aliases})=>{window.v233PointState={};window.v233MilIcons=mil;window.renderMilPicker=()=>{};window.openMilPicker=()=>{};window.closeMilPicker=()=>{};window.milAssetUrls=mil_urls;const orig=window.fetch;window.fetch=async (url,opts)=>{url=String(url);if(url.startsWith('data:'))return orig(url,opts);let v={ok:true};if(url==='/api/tak-map/icon-registry')v={ok:true,...registry};else if(url.startsWith('/api/tak-map/icon-registry/icons?')){let uid=new URLSearchParams(url.split('?')[1]).get('set_uid');v={ok:true,icons:registry.icons.filter(i=>i.iconset_uid===uid)}}else if(url.includes('atak-compatibility-aliases'))v=aliases;return new Response(JSON.stringify(v),{status:200,headers:{'Content-Type':'application/json'}})}}""",{'mil':mil,'registry':registry,'mil_urls':mil_urls,'aliases':aliases})
        for s in legacy:page.add_script_tag(content=s['code'])
        source=(ASSET/'tak-map-icon-registry-i572.js').read_text();source=source.replace('return `/mil2525/svg/${encodeURIComponent(text(icon.name))}.svg?v=i590-civilian-pink-v1`;','return window.milAssetUrls[text(icon.name)] || \"\";');page.add_script_tag(content=source)
        page.wait_for_function('window.TakMapIconRegistryI572?.summary()?.sets?.length===10',timeout=10000)
        page.evaluate('window.TakMapIconRegistryI572.chooseForMesh(null, i=>window.picked=i, ()=>window.pickerClosed=true)')
        page.wait_for_selector('.icon-card-i556')
        def check(label):
            page.wait_for_timeout(100)
            result=page.evaluate('''()=>{const g=document.getElementById('milGrid'),w=g.parentElement,rr=[...g.querySelectorAll('.icon-card-i556')].map(e=>e.getBoundingClientRect());let overlap=false,clip=false;for(let i=0;i<rr.length;i++){let a=rr[i];for(const c of g.children[i].querySelectorAll('img,.icon-stage-i556')){let s=c.getBoundingClientRect();if(s.bottom>a.bottom+.6||s.left<a.left-.6||s.right>a.right+.6)clip=true}for(let j=i+1;j<rr.length;j++){let z=rr[j];if(z.top>=a.bottom-.5)break;if(a.right>z.left+.5&&z.right>a.left+.5&&a.bottom>z.top+.5&&z.bottom>a.top+.5)overlap=true;}}return {count:rr.length,overlap,clip,rows:getComputedStyle(g).gridAutoRows,gridOverflow:getComputedStyle(g).overflowY,wrapOverflow:getComputedStyle(w).overflowY,innerScroll:g.scrollHeight>g.clientHeight+2,gridInline:g.style.getPropertyValue('grid-auto-rows'),oldClass:document.getElementById('milPicker').classList.contains('v384-flex-layout')};}''')
            assert result['count']>0 and not result['overlap'] and not result['clip'],(label,result)
            assert result['rows']=='128px' and result['gridOverflow']=='visible' and result['wrapOverflow']=='auto' and not result['innerScroll'] and not result['oldClass'] and not result['gridInline'],(label,result)
            print('PASS',label,result['count'],'tiles',flush=True)
        try:
            check('MIL-STD-2525C')
            page.wait_for_function("document.querySelector('.icon-card-i556 img')?.naturalWidth>0")
            for row in registry['sets']:
                page.locator('[data-set-uid="'+row['uid']+'"]').click();page.wait_for_selector('.icon-card-i556');check(row['name'])
                page.wait_for_function("document.querySelector('.icon-card-i556 img')?.naturalWidth>0",timeout=10000)
            page.locator('[data-set-uid="milstd2525c"]').click();page.wait_for_selector('.icon-card-i556')
            for width,height,zoom in [(1440,850,1),(1280,720,.8),(1024,700,1.25),(900,650,1.5),(600,620,1)]:
                page.set_viewport_size({'width':width,'height':height});page.evaluate('(z)=>document.documentElement.style.zoom=String(z)',zoom);check(f'{width}x{height} CSS zoom {zoom}')
            page.set_viewport_size({'width':1440,'height':850});page.evaluate("document.documentElement.style.zoom='1'")
            page.locator('#milSearch').fill('no-matching-symbol-i037');page.wait_for_selector('.registry-empty-i556');assert page.locator('.icon-card-i556').count()==0
            page.locator('#milSearch').fill('');page.wait_for_selector('.icon-card-i556');check('search clear')
            page.locator('[data-affiliation="hostile"]').click();check('affiliation filter')
            if page.locator('#registryGroupI556 option').count()>1:page.locator('#registryGroupI556').select_option(index=1);check('group filter');page.locator('#registryGroupI556').select_option(index=0)
            page.locator('[data-set-uid="'+registry['sets'][0]['uid']+'"]').click();page.wait_for_selector('.icon-card-i556');check('large set restored')
            page.evaluate("document.querySelector('.registry-grid-wrap-i556').scrollTop=1000000")
            page.wait_for_function("document.querySelector('.registry-grid-wrap-i556').scrollTop>0")
            page.wait_for_function("[...document.querySelectorAll('.icon-card-i556 img')].at(-1)?.naturalWidth>0",timeout=15000)
            check('scroll end');page.locator('.icon-card-i556').last.click();page.locator('#registryApplyI556').click();assert page.evaluate('!!picked && pickerClosed');print('PASS select/apply exact icon',flush=True)
            assert not errors,errors
        except Exception:
            page.screenshot(path=os.environ.get('TAK_ICON_FAILURE_SCREENSHOT','/tmp/tak-icon-i037-failure.png'));raise
        finally:b.close()
