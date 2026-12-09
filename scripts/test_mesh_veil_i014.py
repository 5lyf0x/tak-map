"""Interoperability against an independently extracted VEIL r93 reference.
Run with PYTHONPATH=.:/path/to/extracted/veil-r93 python scripts/test_mesh_veil_i013.py.
No physical radio/Android device needed; real encrypted TCP and actual weather publisher.
"""
import base64,hashlib,socket,tempfile,threading,time,uuid,unittest
from pathlib import Path
from types import SimpleNamespace
from app.fisb_mesh_publisher import WeatherMesh
from app.fisb_mesh_geometry import cot,objects,LABELS
from token_mesh_i660 import MeshStore
from token_mesh_v3_i006 import Hub
from token_mesh_v6_i013 import CAPABILITIES
from token_mesh_api_i006 import projection
class WeatherTest(unittest.TestCase):
 def test_real_publisher(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);w=WeatherMesh(root/'veil',None,SimpleNamespace());w.store.init();w.store.update({'rateKbps':0});w.running=True
   hub=Hub(root/'map',MeshStore(root/'legacy'));mid=hub.join(w.store.token())['meshId'];t=hub.get(mid);t.store.set_weather_only(True);g=w.store.group
   try:
    now=time.time();base={'issuedAt':now-10,'expiresAt':now+600,'geometry':[],'contents':'weather'};grid=dict(south=34,north=34.1,west=-118,east=-117.2,scale=0,bins=[2]*128)
    ps=[]
    for name,cat in [('NEXRAD_REGIONAL','radar'),('NEXRAD_CONUS','radar'),('LIGHTNING','lightning'),('CLOUD_TOPS','cloud')]:ps.append(dict(base,type='IMAGE',name=name,category=cat,grid=grid))
    ps.extend([dict(base,type='METAR',name='KTEST',category='metar',station='KTEST',metar={'temperatureC':18}),dict(base,type='WINDS_06_HR',name='TST',category='wind',station='TST',winds=[{'altitudeFt':3000}]),dict(base,type='SIGMET',name='S1',category='severe',geometry=[dict(type='POLYGON',coordinates=[[-118,34],[-117,34],[-117,35]])]),dict(base,type='NOTAM',name='N1',category='notam',geometry=[dict(type='CIRCLE',coordinates=[-118,34],radius_nm=3)])])
    class Ground:
     def ground(self):return {'ref:1':dict(lat=34,lon=-118,name='Test station',lastAt=now-5)}
    class Products:
     station_db=Ground()
     def snapshot(self,_):return ps
     def stations(self):return {'KTEST':dict(lat=34,lon=-118),'TST':dict(lat=34,lon=-117)}
    desired=objects(Products(),mid,LABELS,now);self.assertEqual(len(desired),9);self.assertEqual(w.store.publish(desired,list(LABELS),now),9)
    def sync():
     listen=socket.socket();listen.bind(('127.0.0.1',0));listen.listen(1);listen.settimeout(10);port=listen.getsockname()[1]
     def server():
      with listen:
       conn,_=listen.accept();conn.settimeout(20);assert w.slots.acquire(False);w.session(conn,None,w.generation)
     thr=threading.Thread(target=server,daemon=True);thr.start();peer=dict(uid=g['origin'],address='127.0.0.1',port=port,objectSync=CAPABILITIES);t._client_session(peer,t.store.group(),mid,(peer['uid'],mid));thr.join(20);self.assertFalse(thr.is_alive());self.assertIsNone(w.error,w.error);self.assertIsNotNone(w.last_success);self.assertIsNotNone(t.last_success,t.last_error)
    sync();rows=projection(t);self.assertEqual(len(rows),9);self.assertEqual({r['weatherCategory'] for r in rows},set(LABELS));self.assertTrue(all(r['readOnly'] for r in rows));self.assertEqual(t.store.water(mid)[g['origin']],9);sync();self.assertEqual(len(projection(t)),9)
    w.store.publish({},list(LABELS),now+601);sync();self.assertEqual(projection(t),[]);self.assertEqual(t.store.water(mid)[g['origin']],18)
    print('ACTUAL VEIL r93 all nine native weather product categories, repeat, tombstones and encrypted reconciliation PASS',flush=True)
   finally:hub.stop();w.running=False
if __name__=='__main__':unittest.main()
