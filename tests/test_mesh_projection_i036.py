from pathlib import Path
import re,shutil
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]

def test_live_projection_reconciles_local_and_mesh_identity():
    html=(ROOT/'assets/tak-map-token-mesh-i006.html').read_text();script=re.search(r'<script id="meshV3ScriptI006">(.*?)</script>',html,re.S).group(1)
    core=(ROOT/'assets/tak-map-core-i553.js').read_text();start=core.index('function localMeshIdentityI036(');end=core.index('function renderImportRows()',start)
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=b.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.set_content(re.sub(r'<script[^>]*>.*?</script>','',html,flags=re.S),wait_until='domcontentloaded')
        page.evaluate('''()=>{
          window.groups=[];window.local=[];window.terrain3DActive=false;window.state={imported:true};window.importedLayer={clearLayers(){this.rows=[]},rows:[]};window.clearSearchSource=()=>{};window.handleMapSearch=()=>{};window.refreshTerrain3DObjects=()=>{};window.importedFeatures=()=>local;window.addObjectLayer=(g,o)=>{g.rows.push(o);return o};
          window.map={layers:new Set(),panes:{},hasLayer(g){return this.layers.has(g)},getPane(n){return this.panes[n]},createPane(n){return this.panes[n]={style:{}}}};
          function layer(kind,coords,opt){return {kind,coords,opt,addTo(g){g.rows.push(this);return this},on(){return this},bindTooltip(){return this}}}
          window.L={layerGroup(){const g={rows:[],addTo(m){this._map=m;m.layers.add(this);return this},clearLayers(){this.rows=[]},remove(){this._map.layers.delete(this)}};groups.push(g);return g},marker:(...a)=>layer('POINT',...a),polygon:(...a)=>layer('AREA',...a),polyline:(...a)=>layer('ROUTE',...a),divIcon:o=>o,DomEvent:{stopPropagation(){}}};
          window.members=[{meshId:'m1',name:'One',enabled:true,mapVisible:true},{meshId:'m2',name:'Two',enabled:true,mapVisible:true}];window.objects=[];
          window.fetch=async path=>({ok:true,json:async()=>path.endsWith('/objects')?{ok:true,objects:objects,diagnostics:[]}:{ok:true,memberships:members}});
          window.make=(uid,kind,mid,coords)=>({uid,kind,meshId:mid,mission:mid,name:uid,coords,geometry:kind==='AREA'?'polygon':kind==='ROUTE'?'route':'point',properties:{},symbol:{}});
          window.count=()=>groups[0]?.rows.length||0;
        }''')
        page.add_script_tag(content=core[start:core.index('function importedFeatures()',start)]+core[core.index('function drawImportedObjects()',start):end]);page.add_script_tag(content=script)
        page.wait_for_function('groups.length===1')
        # Mesh arrives first, before the local hydration completes.
        page.evaluate('''async()=>{const a='local-aaaaaaaaaaaaaaaa',b='local-bbbbbbbbbbbbbbbb',s='local-ssssssssssssssss',r='local-rrrrrrrrrrrrrrrr';window.objects=[make(a,'POINT','m1',[[34,-118]]),make(a,'POINT','m2',[[34,-118]]),make(b,'POINT','m2',[[34,-118]]),make(s,'AREA','m1',[[34,-118],[35,-118],[35,-117]]),make(r,'ROUTE','m1',[[34,-118],[35,-117]])];await refreshTokenMeshMapI660()}''');assert page.evaluate('count()')==4
        page.evaluate('''()=>{local=[{object_id:'local-aaaaaaaaaaaaaaaa',kind:'point'},{object_id:'local-ssssssssssssssss',kind:'shape'},{object_id:'local-rrrrrrrrrrrrrrrr',kind:'route'}];drawImportedObjects()}''');assert page.evaluate('count()')==1;assert page.evaluate('importedLayer.rows.length')==3
        # Independent same-coordinate marker still shown; toggling local layer restores one representative per identity.
        page.evaluate('state.imported=false;drawImportedObjects()');assert page.evaluate('count()')==4
        page.evaluate('state.imported=true;drawImportedObjects()');assert page.evaluate('count()')==1
        # Mesh refresh cannot re-add a duplicate.
        page.evaluate('async()=>{await refreshTokenMeshMapI660()}');assert page.evaluate('count()')==1
        page.evaluate('local=local.slice(1);drawImportedObjects()');assert page.evaluate('count()')==2
        # Simulate the Cesium API with independent object source, verifying the same identity reconciliation path.
        page.evaluate('''()=>{class Col{constructor(){this.values=[]}add(x){this.values.push(x);return x}remove(x){this.values=this.values.filter(y=>x!==y)}};const color={withAlpha(){return this}};window.Cesium={CustomDataSource:class{constructor(){this.entities=new Col()}},Color:{fromCssColorString:()=>color,WHITE:color,BLACK:color},HeightReference:{CLAMP_TO_GROUND:1,NONE:0},Cartesian3:{fromDegrees:(...a)=>a,fromDegreesArray:a=>a},Cartesian2:class{},PolygonHierarchy:class{},LabelStyle:{FILL_AND_OUTLINE:1},ScreenSpaceEventType:{LEFT_CLICK:1}};window.terrain3DViewer={dataSources:new Col(),scene:{requestRender(){}},isDestroyed:()=>false};window.terrain3DActive=true;publishLocalMeshVisibilityI036('terrain',new Set([JSON.stringify(['POINT','local-aaaaaaaaaaaaaaaa']),JSON.stringify(['AREA','local-ssssssssssssssss']),JSON.stringify(['ROUTE','local-rrrrrrrrrrrrrrrr'])]));window.TakMapMeshReconcileI036() }''')
        assert page.evaluate('terrain3DViewer.dataSources.values[0].entities.values.length')==1
        page.evaluate("publishLocalMeshVisibilityI036('terrain',new Set())");assert page.evaluate('terrain3DViewer.dataSources.values[0].entities.values.length')>=4
        assert not errors,errors
        b.close()
