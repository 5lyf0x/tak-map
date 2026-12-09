import json, tempfile, unittest, subprocess
from pathlib import Path
from token_mesh_v3_i006 import Hub
from token_mesh_i660 import MeshStore
from token_mesh_api_i006 import handle,PREFIX
ROOT=Path(__file__).resolve().parents[1]
class Publication(unittest.TestCase):
 def test_shared_publication_scope(self):
  with tempfile.TemporaryDirectory() as t:
   hub=Hub(Path(t)/'members',MeshStore(Path(t)/'legacy'));self.addCleanup(hub.stop)
   a,b,c=[hub.create(n)['meshId'] for n in ['A','B','Weather']];hub.get(c).store.set_weather_only(True)
   uid='point-a';raw=b'<event uid="point-a" type="a-f-G" time="2026-01-01T00:00:00Z" start="2026-01-01T00:00:00Z" stale="2026-01-02T00:00:00Z" how="m-g"><point lat="1" lon="2" hae="0" ce="1" le="1"/><detail/></event>'
   op=hub.get(a).store.local('POINT',uid,raw)['operation'];req={'source':dict(meshId=a,kind='POINT',uid=uid,opId=op['opId']),'meshIds':[b,c]}
   class Handler:
    headers={'Content-Length':'100'}
    def _send_json(self,obj,*args,**kwargs):return obj
   ns={'_i005_mesh_authorized':lambda *args,**kw:True,'_read_json_body':lambda h:req}
   def call():return handle(Handler(),ns,hub,'POST',PREFIX+'publish-shared',{})
   result=call();self.assertTrue(result['ok'],result);self.assertTrue(result['results'][0]['ok']);self.assertFalse(result['results'][1]['ok']);self.assertTrue(call()['results'][0]['duplicate']);self.assertEqual(len(hub.get(b).store.heads(b)),1)
   req['source']['opId']='old';self.assertFalse(call()['ok'])
 def test_geometry_style_pli_runtime(self):
  src=(ROOT/'assets/tak-map-core-i553.js').read_text().splitlines();helpers='\n'.join(x for x in src[:10] if x.startswith('function i020'))
  js=helpers+r'''
const assert=require('assert');for(const lat of [0,34,65]){const c={lat,lng:20},e={lat:lat+.03,lng:20+.05},r=i020Distance(c,e),pts=i020CirclePoly(c,e,false);assert.strictEqual(pts.length,97);for(const [lng,lat] of pts)assert(Math.abs(i020Distance(c,{lat,lng})-r)<.001);}
const s=i020LocalShapeStyle({properties:{fill_color:'#286bdc',stroke_color:'#ff6f2e',fill_opacity:'0',weight:'5'}});assert.strictEqual(s.fillColor,'#286bdc');assert.strictEqual(s.color,'#ff6f2e');assert.strictEqual(s.fillOpacity,0);assert.strictEqual(s.weight,5);assert.strictEqual(i020LocalShapeStyle({properties:{fill:'False'}}).fill,false);
const pli=require('./assets/tak-map-mesh-pli-i010.js');const p={status:'stale',sourceState:'valid',reachable:true,ageSeconds:3,show:true};assert.strictEqual(pli.agePosition(p,0).status,'current');assert.strictEqual(pli.agePosition({...p,sourceState:'unavailable'},0).status,'stale');assert.strictEqual(pli.agePosition(p,117).status,'stale');assert.strictEqual(pli.agePosition(p,297).status,'invalid');assert.strictEqual(pli.agePosition(p,1197).status,'removed');
'''
  subprocess.run(['node','-e',js],cwd=ROOT,check=True)
  m=json.loads((ROOT/'assets/tak-map-deferred-i553.json').read_text());by={x['id']:x['code'] for x in m['scripts']};self.assertIn('return i020CirclePoly',by['v344ShapeWorkflowScrollAndRouteMarkerPatch']);self.assertNotIn('patchColorInputs();patchImportFetch();',by['v347ShapeUiColorPublishPatch'])
if __name__=='__main__':unittest.main()
