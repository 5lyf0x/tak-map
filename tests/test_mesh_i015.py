import os, socket, tempfile, threading, uuid, unittest, time, copy
from pathlib import Path
from unittest.mock import patch
from token_mesh_chat_codec_i014 import keygen,key_record,sign,encrypt_direct,fingerprint,public,direct_id
from token_mesh_chat_relay_i015 import Relay,supported,Exchange
from token_mesh_v3_i006 import Hub,invitation
from token_mesh_i660 import MeshStore
from token_mesh_v6_i013 import CAPABILITIES
from token_mesh_resources_i015 import reserve,RESERVE,_RESERVED
from token_mesh_wire_i660 import Channel

class RelayTests(unittest.TestCase):
 def setUp(self):
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name);self.mid=str(uuid.uuid4());self.a,self.ae,self.b,self.be=[keygen() for _ in range(4)];self.ak=key_record(self.mid,'A','A',self.a,self.ae);self.bk=key_record(self.mid,'B','B',self.b,self.be);self.aid=self.ak['body']['endpointId'];self.bid=self.bk['body']['endpointId'];self.r=Relay(self.root,self.mid)
 def message(self,seq=1,text='hello'):
  return sign(dict(v=1,kind='msg',meshId=self.mid,endpointId=self.aid,seq=seq,createdAtMs=1,callsign='A',audience='group',conversationId='m:'+self.mid,recipient=None,payload={'text':text}),self.a)
 def receipt(self,msg,seq=1,to=None):
  return sign(dict(v=1,kind='receipt',meshId=self.mid,endpointId=self.bid,seq=seq,createdAtMs=2,messageId=msg['id'],to=to or self.aid,status='delivered'),self.b)
 def test_durable_admission_and_fork(self):
  msg=self.message();self.assertEqual(self.r.admit(msg),'deferred');self.assertEqual(self.r.admit(self.ak),'stored');self.assertEqual(self.r.admit(msg),'stored');self.assertEqual(self.r.admit(msg),'duplicate');self.r=Relay(self.root,self.mid);self.assertEqual(self.r.get(msg['id']),msg);self.assertEqual(self.r.admit(self.message(text='fork')),'rejected');self.assertIsNone(self.r.get(msg['id']));self.assertEqual(self.r.admit(self.message(2)),'rejected');self.assertEqual(self.r.page('peer')[1],[])
 def test_receipts_and_scope(self):
  msg=self.message();self.r.admit(self.ak);self.r.admit(self.bk);receipt=self.receipt(msg);self.assertEqual(self.r.admit(receipt),'deferred');self.r.admit(msg);self.assertEqual(self.r.admit(receipt),'stored');self.assertEqual(self.r.admit(receipt),'duplicate');self.assertEqual(self.r.admit(self.receipt(msg,2,to='0'*64)),'rejected');other=key_record(str(uuid.uuid4()),'A','A',self.a,self.ae);self.assertEqual(self.r.admit(other),'rejected');self.assertRaises(ValueError,Relay,self.root,str(uuid.uuid4()))
 def test_tampered_and_private_ciphertext(self):
  self.r.admit(self.ak);self.r.admit(self.bk);msg=self.message();bad=copy.deepcopy(msg);bad['body']['payload']['text']='tamper';self.assertEqual(self.r.admit(bad),'rejected');header=dict(v=1,kind='msg',meshId=self.mid,endpointId=self.aid,seq=1,createdAtMs=1,callsign='A',audience='direct',conversationId=direct_id(self.mid,self.aid,self.bid),recipient=self.bid);dm=encrypt_direct(header,'test private plaintext',self.a,self.bk['body'],fingerprint(self.mid,public(self.b),public(self.be)));self.assertEqual(self.r.admit(dm),'stored');self.assertNotIn(b'test private plaintext',self.r.path.read_bytes());self.assertEqual(self.r.admit(self.receipt(dm)),'stored')
 def test_cursor_paging(self):
  self.r.admit(self.ak)
  for n in range(1,132):self.assertEqual(self.r.admit(self.message(n)),'stored')
  after,ids,end=self.r.page('x');self.assertEqual(len(ids),128);self.assertFalse(end);self.r.advance('x',ids,end);after2,ids2,end2=Relay(self.root,self.mid).page('x');self.assertEqual(after2,ids[-1]);self.assertEqual(len(ids2),4);self.assertTrue(end2);self.r.advance('x',ids2,end2);self.assertEqual(self.r.page('x')[0],'')
 def test_relay_negotiated_three_hops(self):
  with patch.dict(os.environ,{'TAK_MAP_CHAT_RELAY_LAB':'YES'}):
   hubs=[Hub(self.root/f'h{i}',MeshStore(self.root/f'l{i}')) for i in range(3)]
   for h in hubs:self.addCleanup(h.stop)
   mid=hubs[0].create('test')['meshId'];a=hubs[0].get(mid)
   for h in hubs[1:]:h.join(invitation(a.store.group()))
   b,c=[h.get(mid) for h in hubs[1:]];self.mid=mid;self.ak=key_record(mid,'A','A',self.a,self.ae);self.aid=self.ak['body']['endpointId'];msg=self.message();self.assertTrue(a.chat_ready());a.chat_relay.admit(self.ak);a.chat_relay.admit(msg)
   def connect(x,y,chat=True):
    listen=socket.socket();listen.bind(('127.0.0.1',0));listen.listen(1);listen.settimeout(5)
    def server():
     with listen:
      conn,addr=listen.accept();conn.settimeout(5);y._server_session(conn,addr,mid)
    th=threading.Thread(target=server,daemon=True);th.start();p=dict(uid=y.store.device_uid(),address='127.0.0.1',port=listen.getsockname()[1],objectSync=CAPABILITIES,chat={'v':1} if chat else None);x._client_session(p,x.store.group(),mid,(p['uid'],mid));th.join(20);self.assertFalse(th.is_alive());self.assertIsNotNone(x.last_success,x.last_error)
   connect(a,b,False);self.assertFalse(hasattr(b,'chat_relay'))
   for _ in range(3):connect(a,b)
   self.assertEqual(b.chat_error,'');self.assertEqual(b.chat_relay.get(msg['id']),msg)
   for _ in range(3):connect(b,c)
   self.assertEqual(c.chat_error,'');self.assertEqual(c.chat_relay.get(msg['id']),msg)
   self.assertTrue(a.chat_ready())
   c.store.set_weather_only(True);self.assertFalse(c.chat_ready())
 def test_capability_types(self):
  self.assertTrue(supported({'v':1}));self.assertFalse(supported({'v':True}));self.assertFalse(supported({'v':1,'extra':1}));self.assertFalse(supported(None))
 def test_deadline(self):
  a,b=socket.socketpair();self.addCleanup(a.close);self.addCleanup(b.close);ch=Channel(a,b'x'*32,b'y'*32,b'1234','fixture','r','w');ch.deadline=time.monotonic()+.05;start=time.monotonic();self.assertRaises(TimeoutError,ch.recv);self.assertLess(time.monotonic()-start,.5)
 def test_reservation(self):
  with patch('token_mesh_resources_i015.shutil.disk_usage',return_value=type('D',(),{'free':RESERVE+300})()):
   with reserve(self.root,100):
    with self.assertRaises(ValueError):
     with reserve(self.root,1):pass
   self.assertEqual(_RESERVED,{})
   with self.assertRaises(RuntimeError):
    with reserve(self.root,100):raise RuntimeError()
   self.assertEqual(_RESERVED,{})
if __name__=='__main__':unittest.main()
