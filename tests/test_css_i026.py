import base64, socket, threading, uuid, unittest, tempfile, time
from pathlib import Path
from token_mesh_i660 import MeshStore
from token_mesh_v3_i006 import Hub, invitation
from token_mesh_wire_i660 import client_handshake

class ConnectionStandardTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);p=Path(self.tmp.name)
  self.a=Hub(p/'a',MeshStore(p/'la'));self.b=Hub(p/'b',MeshStore(p/'lb'));self.addCleanup(self.a.stop);self.addCleanup(self.b.stop)
  self.mid=self.a.create('Fixture')['meshId'];self.at=self.a.get(self.mid);self.b.join(invitation(self.at.store.group()));self.bt=self.b.get(self.mid)
 def test_both_authenticated_during_active_lease(self):
  a,b=self.at,self.bt;mid=self.mid;key=base64.b64decode(a.store.group()['key']);results=[];errors=[];threads=[];start=threading.Barrier(2)
  def task(origin,dest):
   x,y=socket.socketpair();x.settimeout(5);y.settimeout(5);uid=origin.store.device_uid();peer=dest.store.device_uid();lease=(uid,mid)
   dest._active_sessions.add(lease)
   t=threading.Thread(target=dest._server_session,args=(y,('127.0.0.1',0),mid));t.start()
   try:
    with x:
     start.wait(5);ch=client_handshake(x,key,mid,uid,peer);ch.send(dict(type='TOKEN_PING',groupId=mid,uid=uid));pong=ch.recv();assert pong['type']=='TOKEN_PONG';ch.send(dict(type='MISSION_OPEN',missionId=mid,meshModel=dest.model));result=ch.recv();assert result['type']=='MISSION_REJECT' and result['reason']=='busy';results.append(peer)
   except BaseException as exc:errors.append(exc)
   finally:t.join(6);dest._active_sessions.discard(lease)
  for x,y in [(a,b),(b,a)]:
   t=threading.Thread(target=task,args=(x,y));t.start();threads.append(t)
  for t in threads:t.join(12);self.assertFalse(t.is_alive())
  self.assertEqual(errors,[]);self.assertEqual(len(results),2)
 def test_named_weather_offline_and_mixed_history(self):
  m=self.a.create('FIS-B Weather')['meshId'];s=self.a.get(m).store;self.assertTrue(s.weather_only());self.assertTrue(type(s)(s.root,s.device_uid()).weather_only())
  with self.assertRaises(ValueError):s.local('POINT','test',b'')
  self.at.store.local('POINT','old',b'<event uid="old" type="a-f-G"><point lat="1" lon="2"/><detail/></event>');uid='veil-weather-'+str(uuid.uuid4());self.assertTrue(self.at.store.recognize_weather_publisher(uid));self.assertTrue(self.at.store.weather_only());self.assertEqual(len(self.at.store.heads(self.mid)),1);self.assertEqual(self.at._publisher_summary(self.at.store.summary(self.mid),uid)['heads'],[])
 def test_independent_inbound_slots(self):
  h=self.a;self.assertTrue(h.incoming.acquire(False));h.inbound_phase.slot=h.incoming;h.inbound_phase.address='fixture';h.inbound_phase.source_released=False;self.assertTrue(h.promote_inbound('file'));self.assertTrue(h.inbound_phase.source_released);self.assertIs(h.inbound_phase.slot,h.inbound_file);h.inbound_phase.slot.release();slots=[h.incoming.acquire(False) for _ in range(12)];self.assertTrue(all(slots));self.assertFalse(h.incoming.acquire(False));[h.incoming.release() for _ in slots]
if __name__=='__main__':unittest.main()
