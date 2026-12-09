import base64, hashlib, io, os, socket, threading, time, uuid, unittest
from test_mesh_v6_i013 import V6Tests
from token_mesh_wire_i660 import client_handshake
from token_mesh_v6_i013 import PayloadReader, MAX_PAYLOAD

class I023Tests(V6Tests):
 def _fixture(self,rev=1,uid='file.bin',data=b'x'*200000):
  s=self.at.store
  op=dict(missionId=self.mid,missionName='Fixture',serverIdentity='token-mesh:'+self.mid,origin=s.device_uid(),kind='FILE',uid=uid,opId=str(uuid.uuid4()),type='ADD' if rev==1 else 'UPDATE',seq=rev,rev=rev,created=int(time.time()*1000),payloadSize=len(data),payloadHash=hashlib.sha256(data).hexdigest(),baseline=False,repair=False,baseFp='',resultFp='')
  self.assertTrue(s.receive_stream(op,io.BytesIO(data))['winner']);return op,data
 def _session(self,request,offer=True,abort=False):
  s=self.at.store; a,b=socket.socketpair();a.settimeout(5);b.settimeout(5)
  t=threading.Thread(target=self.at._server_session,args=(b,('127.0.0.1',0),self.mid),daemon=True);t.start()
  try:
   with a:
    uid=self.bt.store.device_uid();ch=client_handshake(a,base64.b64decode(s.group()['key']),self.mid,uid,s.device_uid());ch.send(dict(type='TOKEN_PING',groupId=self.mid,uid=uid,**({'fileGet':1} if offer else {})))
    pong=ch.recv();self.assertEqual(pong.get('fileGet'),1 if offer else None)
    if request is None:return
    ch.send(request);meta=ch.recv()
    if meta['type']=='FILE_UNAVAILABLE':return meta
    self.assertEqual(meta['type'],'OP_META')
    if abort:return
    m=meta['operation'];out=io.BytesIO();r=PayloadReader(m,MAX_PAYLOAD,out)
    while True:
     f=ch.recv()
     if f['type']=='OP_END':r.end(f);break
     r.chunk(f)
    return m,out.getvalue()
  finally:
   t.join(7);self.assertFalse(t.is_alive())
 def test_selective_file(self):
  op,data=self._fixture();self._fixture(2,'file.bin',b'new bytes');before=self.at.store.water(self.mid).copy();req=dict(type='FILE_GET',missionId=self.mid,opId=op['opId'],hash=op['payloadHash'],size=op['payloadSize'])
  m,out=self._session(req);self.assertEqual(out,data);self.assertEqual(m['opId'],op['opId']);self.assertEqual(before,self.at.store.water(self.mid));self.assertEqual(self._session(dict(req,hash='0'*64))['type'],'FILE_UNAVAILABLE');self._session(req,abort=True);self.assertEqual(self._session(req)[1],data);self._session(None,offer=False)
 def test_publisher_filter(self):
  self.at.store.set_weather_only(True);summary=self.summary(3);summary['heads'][0]['origin']='veil-weather-fixture';summary['highWater']['veil-weather-fixture']=1
  view=self.at._publisher_summary(summary,'veil-weather-fixture');self.assertEqual(len(view['heads']),1);self.assertEqual(view['highWater'],{'veil-weather-fixture':1});self.assertEqual(self.at._publisher_summary(summary,'regular-peer'),summary)
 def test_stream_db_cleanup(self):
  op,data=self._fixture();s=self.at.store;before=len(os.listdir('/proc/self/fd'))
  for _ in range(30):
   with s.open_payload(op['opId']) as stream:self.assertEqual(stream.read(10),data[:10])
  self.assertLessEqual(len(os.listdir('/proc/self/fd')),before+1)
