"""Browser DOM click routing over non-bubbling local/mesh layers. Leaflet/Cesium API doubles."""
from pathlib import Path
import shutil
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]

def test_map_tool_priority_over_shape_hits():
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox']);page=b.new_page();page.set_content('<button id="tool3d">Terrain</button><div id="map"><button id="local">Local</button><button id="mesh">Mesh</button><button id="overlap">Overlap</button><button id="blank">Map</button></div>')
        page.evaluate('''()=>{window.activeMapTool='move';window.setActiveMapTool=t=>activeMapTool=t;window.actions=[];const local={uid:'local1',name:'Local area',kind:'shape',geometry:'polygon',coords:[[34,-118],[34,-117.999],[34.001,-117.999],[34.001,-118]]},mesh={...local,uid:'mesh1',name:'Mesh area',kind:'AREA'};window.localShape=local;window.meshShape=mesh;window.importedFeatures=()=>[local];window.dataSyncCategory=()=> 'Shapes / Areas';window.TakMapOverlookMeshShapesI037=()=>[mesh];let layers={local:{__takMapObjectI037:{object:local,source:'local'}},mesh:{__takMapObjectI037:{object:mesh,source:'mesh'}}};window.map={_findEventTargets(e){return e.target.id==='overlap'?[layers.mesh,layers.local]:[layers[e.target.id]||this]},_fireDOMEvent(e,type,targets){let hit=(targets||this._findEventTargets(e))[0];if(hit.__takMapObjectI037){actions.push(['select',hit.__takMapObjectI037.source]);return}this.fire(type,{latlng:this.mouseEventToLatLng(e),originalEvent:e})},mouseEventToLatLng(){return {lat:34.0005,lng:-117.9995}},latLngToContainerPoint:()=>({x:2,y:2}),latLngToLayerPoint:()=>({x:2,y:2}),fire(type,e){actions.push([type,activeMapTool,e.latlng.lat,e.latlng.lng])}};window.L={latLng:(lat,lng)=>({lat,lng}),DomEvent:{stopPropagation(){}}};document.querySelector('#map').addEventListener('click',e=>map._fireDOMEvent(e,'click'));window.terrain3DViewer={camera:{getPickRay:p=>p},scene:{pick:()=>({id:{__takMeshObjectI037:mesh}}),globe:{pick:()=>({})}}};window.Cesium={Cartographic:{fromCartesian:()=>({latitude:34.0005,longitude:-117.9995})},Math:{toDegrees:x=>x}}}''')
        page.add_script_tag(content=(ROOT/'assets/tak-map-terrain-overlook-i037.js').read_text())
        for tool in ['pointdropper','draw','route','measure','coords','selection','offline-area']:
            page.evaluate('(t)=>{activeMapTool=t;actions=[]}',tool)
            for key in ['local','mesh','overlap','blank']:page.locator('#'+key).click()
            a=page.evaluate('actions');assert len(a)==4 and all(row[:2]==['click',tool] for row in a),(tool,a)
            assert page.evaluate('TakMapToolPriorityI037.terrainClick({x:1,y:2})')
            assert page.evaluate('actions.at(-1)[:2]'.replace('[:2]','.slice(0,2)'))==['click',tool]
        page.evaluate("activeMapTool='move';actions=[]");page.locator('#local').click();page.locator('#mesh').click();assert page.evaluate('actions')==[['select','local'],['select','mesh']]
        page.locator('#toolOverlookI037').click();page.locator('[data-action=pick]').click();page.locator('#local').click();assert page.locator('[data-action=pick]').inner_text()=='Select Shape';assert 'Local area' in page.locator('#terrainOverlookI037 .ov-caption').all_inner_texts();assert page.evaluate('activeMapTool')=='move'
        page.locator('[data-action=pick]').click();page.locator('#mesh').click();assert page.locator('[data-action=pick]').inner_text()=='Select Shape';assert 'Mesh area' in page.locator('#terrainOverlookI037 .ov-caption').all_inner_texts()
        page.locator('[data-action=pick]').click();assert page.evaluate('TakMapToolPriorityI037.terrainClick({x:1,y:2})');assert page.locator('[data-action=pick]').inner_text()=='Select Shape';assert 'Mesh area' in page.locator('#terrainOverlookI037 .ov-caption').all_inner_texts()
        page.locator('[data-action=close]').click();assert page.locator('#terrainOverlookI037').is_hidden();b.close()
