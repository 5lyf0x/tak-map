import base64, socket, threading, unittest, uuid
from test_mesh_v6_i013 import V6Tests
from token_mesh_wire_i660 import client_handshake

class WeatherAutoTests(V6Tests):
 def test_auto_role(self):
  s=self.at.store
  self.assertFalse(s.recognize_weather_publisher('veil-weather-fake'))
  self.assertFalse(s.recognize_weather_publisher('ordinary'))
  uid='veil-weather-'+str(uuid.uuid4())
  self.assertTrue(s.recognize_weather_publisher(uid));self.assertTrue(s.weather_only())
  self.assertTrue(type(s)(s.root,s.device_uid()).weather_only())
  with self.assertRaises(ValueError):s.local('POINT','p',b'<event uid="p"/>')
 def test_mixed_no_conversion(self):
  s=self.at.store;s.local('POINT','p',b'<event uid="p" type="a-f-G"><point lat="0" lon="0"/><detail/></event>')
  uid='veil-weather-'+str(uuid.uuid4());self.assertTrue(s.recognize_weather_publisher(uid));self.assertTrue(s.weather_only());self.assertEqual(len(s.heads(self.mid)),1)
  filtered=self.at._publisher_summary(s.summary(self.mid),uid);self.assertEqual(filtered['heads'],[]);self.assertEqual(filtered['highWater'],{})
 def test_authenticated_weather_ping(self):
  s=self.at.store;uid='veil-weather-'+str(uuid.uuid4());a,b=socket.socketpair();a.settimeout(5);b.settimeout(5)
  t=threading.Thread(target=self.at._server_session,args=(b,('127.0.0.1',0),self.mid),daemon=True);t.start()
  try:
   with a:
    ch=client_handshake(a,base64.b64decode(s.group()['key']),self.mid,uid,s.device_uid());ch.send(dict(type='TOKEN_PING',groupId=self.mid,uid=uid));self.assertEqual(ch.recv()['type'],'TOKEN_PONG');self.assertTrue(s.weather_only())
  finally:t.join(7);self.assertFalse(t.is_alive())
