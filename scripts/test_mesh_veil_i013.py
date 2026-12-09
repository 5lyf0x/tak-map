"""Interoperability against an independently extracted VEIL r93 reference.
Run with PYTHONPATH=.:/path/to/extracted/veil-r93 python scripts/test_mesh_veil_i013.py.
No physical radio/Android device needed; real encrypted TCP and actual weather publisher.
"""
import base64,hashlib,socket,tempfile,threading,time,uuid,unittest
from pathlib import Path
from types import SimpleNamespace
from app.fisb_mesh_publisher import WeatherMesh
from app.fisb_mesh_geometry import cot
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
    now=time.time();uid='veil-fisb-'+mid+'-'+('1'*32);data=cot(uid,'AREA','Regional NEXRAD level 2',[[0,0],[1,0],[1,1],[0,1],[0,0]],now-20,now+600,'FIS-B RF weather; not for navigation. fixture',closed=True)
    uid2='veil-fisb-'+mid+'-'+('2'*32);p=cot(uid2,'POINT','METAR FIXTURE',[[1,2]],now-20,now+600,'FIS-B RF weather; not for navigation. fixture')
    desired={uid:('AREA','radar',data,now+600),uid2:('POINT','metar',p,now+600)}
    self.assertEqual(w.store.publish(desired,['radar','metar'],now),2)
    def sync():
     listen=socket.socket();listen.bind(('127.0.0.1',0));listen.listen(1);listen.settimeout(10);port=listen.getsockname()[1]
     def server():
      with listen:
       conn,_=listen.accept();conn.settimeout(20);assert w.slots.acquire(False);w.session(conn,None,w.generation)
     thr=threading.Thread(target=server,daemon=True);thr.start();peer=dict(uid=g['origin'],address='127.0.0.1',port=port,objectSync=CAPABILITIES);t._client_session(peer,t.store.group(),mid,(peer['uid'],mid));thr.join(20);self.assertFalse(thr.is_alive());self.assertIsNone(w.error,w.error);self.assertIsNotNone(w.last_success);self.assertIsNotNone(t.last_success,t.last_error)
    sync();self.assertEqual(len(projection(t)),2);self.assertEqual(t.store.water(mid)[g['origin']],2);sync()
    w.store.publish({},['radar','metar'],now+601);sync();self.assertEqual(projection(t),[]);self.assertEqual(t.store.water(mid)[g['origin']],4)
    print('ACTUAL VEIL r93 weather native AREA/POINT, repeat, tombstones and encrypted reconciliation PASS',flush=True)
   finally:hub.stop();w.running=False
if __name__=='__main__':unittest.main()
