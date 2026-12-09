"""Standing i044 browser layout and canonical import provenance regression."""
import io,json,re,shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]

def test_point_measurements_row():
    html=(ROOT/'assets/tak-map-token-mesh-i006.html').read_text();script=re.search(r'<script id="meshV3ScriptI006">(.*?)</script>',html,re.S)[1]
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=b.new_page(viewport={'width':1050,'height':850});page.set_default_timeout(5000)
        page.set_content(re.sub(r'<script[^>]*>.*?</script>','',html,flags=re.S)+'<style>'+(ROOT/'assets/tak-map-theme-i011.css').read_text()+'</style>',wait_until='domcontentloaded')
        page.evaluate('''()=>{window.calls=[];window.refreshLocalData=async()=>{};window.fetch=async(path,opt)=>{if(opt?.body)calls.push(JSON.parse(opt.body));return {ok:true,json:async()=>({ok:true,memberships:[{meshId:'m',name:'Test',enabled:true,generation:1}],objects:[],results:[]})}};window.obj={local:true,uid:'local-test',meshId:'m',mission:'Test',opId:'1',revision:'1',scopes:[],kind:'POINT',geometry:'point',name:'Point',symbol:{},properties:{center:[34,-118],altitudeSpec:{reference:'HAE',meters:100},status:'F',remarks:'Keep these notes'}}}''')
        page.add_script_tag(content=script);page.wait_for_function('TakMapMeshV3I006.memberships().length===1')
        for local in [True,False]:
            for width in [1050,507,460,360]:
                page.set_viewport_size({'width':width,'height':850});page.evaluate('(local)=>{obj.local=local;TakMapMeshV3I006.properties(obj)}',local);d=page.locator('dialog[open]');row=d.locator('.point-measurements-i044');assert row.count()==1
                result=row.evaluate('''e=>{const [a,u,s]=[...e.querySelectorAll('input,select')],r=x=>x.getBoundingClientRect().toJSON(),cs=getComputedStyle(s),c=document.createElement('canvas').getContext('2d');c.font=cs.font;const need=Math.max(...[...s.options].map(o=>c.measureText(o.text).width))+parseFloat(cs.paddingLeft)+parseFloat(cs.paddingRight)+26;return {a:r(a),u:r(u),s:r(s),row:r(e),need,selected:s.selectedOptions[0].text}}''')
                a,u,s,r=(result[k] for k in ('a','u','s','row'));assert a['width']>=80 and u['width']>=45,(width,result);assert result['selected']=='Present / Full to Capacity';assert s['width']>=result['need'],(width,result);assert a['right']<=u['left']+.5 and s['right']<=r['right']+.5,(width,result)
                if width>430:assert abs(a['y']-u['y'])<1 and abs(a['y']-s['y'])<1 and u['right']<=s['left']+.5,(width,result)
                else:assert s['y']>a['y']
                assert d.get_by_label('Altitude',exact=True).input_value()=='100';d.get_by_label('Altitude unit').select_option('ft');assert abs(float(d.get_by_label('Altitude',exact=True).input_value())-100/.3048)<1e-8
                for option in ['P','C','D','X','F']:d.get_by_label('Status',exact=True).select_option(option)
                d.get_by_label('Altitude',exact=True).fill('1250');d.get_by_label('Status',exact=True).select_option('C');before=page.evaluate('calls.length');d.get_by_role('button',name='Save Changes',exact=True).click();page.wait_for_function('(n)=>calls.length>n',arg=before);assert page.evaluate('calls.at(-1).changes.status')=='C';assert page.evaluate('calls.at(-1).changes.altitudeSpec.meters')==381;page.wait_for_function("!document.querySelector('dialog[open]')")
        b.close()

def test_import_path_and_remarks_round_trip(tmp_path,monkeypatch):
    import tak_dashboard as t
    from token_mesh_api_i006 import local_feature,local_update,feature_revision,serialize_feature,parse_properties
    from token_mesh_v3_i006 import Hub
    from token_mesh_i660 import MeshStore
    monkeypatch.setattr(t,'TAK_MAP_IMPORT_FILE',tmp_path/'imports.json');monkeypatch.setattr(t,'TAK_MAP_IMPORT_DIR',tmp_path);monkeypatch.setattr(t,'_load_popup_edits',lambda:{'items':{}})
    class Handler:
        def __init__(self,path,props):
            body=json.dumps({'type':'FeatureCollection','features':[{'type':'Feature','geometry':{'type':'Point','coordinates':[-118,34]},'properties':dict(name='Point',**props)}]}).encode()
            raw=(f'--BOUND\r\nContent-Disposition: form-data; name="files"; filename="{path}"\r\nContent-Type: application/geo+json\r\n\r\n').encode()+body+b'\r\n--BOUND--\r\n';self.headers={'Content-Type':'multipart/form-data; boundary=BOUND','Content-Length':str(len(raw))};self.rfile=io.BytesIO(raw)
        def _send_json(self,data,code=200,headers=None):return code,data
    hub=Hub(tmp_path/'members',MeshStore(tmp_path/'legacy'));ns=vars(t)
    try:
        for path,source in [('Survey/West/Point.geojson',None),(r'C:\Survey\North\Point.geojson','/archive/original/Point.geojson'),('Point.geojson',None)]:
            props={'notes':'Operator note'}
            if source:props['source_path']=source
            code,out=t.handle_tak_map_import_upload(Handler(path,props));assert code==200,out;imp=out['added'][0];assert imp['name']=='Point.geojson' and imp['import_path']==path;uid=imp['features'][0]['object_id'];f=local_feature(ns,uid);assert f['import_path']==path and f['source_path']==(source or path)
            def remarks(f):return parse_properties(serialize_feature(ns,f,'POINT',uid,hub.device),'POINT')['properties']['remarks']
            expected=f'Operator note\nSource: {source or path}\nImport: {path}';assert remarks(f)==expected,remarks(f)
            for n in range(2):
                f=local_feature(ns,uid);text=remarks(f)+'\nAdditional '+str(n);res=local_update(ns,hub,dict(uid=uid,revision=feature_revision(ns,f),scopes=[],changes={'remarks':text,'center':[34+n/10,-118]}));assert res['ok'],res
                f=local_feature(ns,uid);actual=remarks(f);assert actual.count('Source: ')==actual.count('Import: ')==1,actual;assert 'Operator note' in actual and 'Additional '+str(n) in actual;assert f['import_path']==path
            catalog=json.loads((tmp_path/'imports.json').read_text());row=next(i for i in catalog['imports'] if i['id']==imp['id'])['features'][0];assert row['source_path']==(source or path) and row['import_path']==path
        assert t._i044_local_remarks({'source':'x.geojson','import_name':'x.geojson'},'Keep\nSource: x.geojson\nImport: x.geojson')=='Keep\nSource: x.geojson\nImport: x.geojson'
        assert t._i044_local_remarks({'source':'x.geojson','import_name':'x.geojson','import_path':'a/b/x.geojson'},'Keep\nSource: x.geojson\nImport: x.geojson')=='Keep\nSource: a/b/x.geojson\nImport: a/b/x.geojson'
    finally:hub.stop()
