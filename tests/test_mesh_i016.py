import tempfile,unittest,uuid,os,sqlite3,hashlib,json
from pathlib import Path
from token_mesh_i660 import MeshStore
from token_mesh_v3_i006 import Hub
from token_mesh_chat_account_i016 import Accounts
from token_mesh_chat_relay_i015 import Relay
from token_mesh_chat_codec_i014 import keygen,key_record,public,fingerprint

class AccountTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.mid=str(uuid.uuid4());self.r=Relay(self.root,self.mid);self.a=Accounts(self.r,'test-origin')
  self.alice=self.a.view('alice','Same');self.bob=self.a.view('bob','Same')
 def test_identity_group_retry_restart(self):
  self.assertNotEqual(self.alice['endpointId'],self.bob['endpointId']);req=str(uuid.uuid4());rid=self.a.send('alice','Same','group',None,req);self.assertEqual(self.a.send('alice','Same','group',None,req),rid)
  self.assertRaises(ValueError,self.a.send,'alice','Same','different',None,req)
  self.a=Accounts(Relay(self.root,self.mid),'test-origin');self.a.tick();view=self.a.view('bob','Same');self.assertEqual(view['messages'][0]['text'],'group');self.a.read('bob',rid);self.assertEqual(self.a.view('alice','Same')['messages'][0]['status'],'Read');self.assertEqual(self.a.view('alice','Same')['endpointId'],self.alice['endpointId'])
 def test_verified_dm_isolation(self):
  bid=self.bob['endpointId'];aid=self.alice['endpointId'];self.assertRaises(ValueError,self.a.send,'alice','Same','secret',bid,str(uuid.uuid4()));self.a.trust('alice',bid,self.bob['fingerprint']);rid=self.a.send('alice','Same','private secret phrase',bid,str(uuid.uuid4()));self.a.tick();self.assertEqual(self.a.view('bob','Same')['messages'],[]);self.assertEqual(self.a.view('alice','Same')['messages'][0]['status'],'Pending');self.a.trust('bob',aid,self.alice['fingerprint']);self.a.tick();self.assertEqual(self.a.view('bob','Same')['messages'][0]['text'],'private secret phrase');self.assertEqual(self.a.view('third','Third')['messages'],[]);self.assertNotIn(b'private secret phrase',self.a.path.read_bytes());self.assertNotIn(b'private secret phrase',self.r.path.read_bytes());self.a.read('third',rid);self.assertEqual(self.a.view('alice','Same')['messages'][0]['status'],'Delivered')
 def test_lost_key_fails_closed(self):
  (self.root/'chat-protection-i016.key').unlink();self.assertRaises(ValueError,Accounts,self.r,'test-origin')
 def test_weather_and_pause(self):
  h=Hub(self.root/'h',MeshStore(self.root/'l'));self.addCleanup(h.stop);t=h.get(h.create('a')['meshId']);self.assertTrue(t.chat_ready());t.store.set_weather_only(True);self.assertRaises(ValueError,t.accounts)


if __name__=='__main__':unittest.main()
