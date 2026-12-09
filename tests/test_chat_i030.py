"""i030 receipt intent, local trust and failed exact-record retry."""
import tempfile,uuid,unittest
from pathlib import Path
from unittest.mock import patch
from token_mesh_chat_account_i016 import Accounts
from token_mesh_chat_relay_i015 import Relay
from token_mesh_chat_codec_i014 import direct_id
class Chat030(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.mid=str(uuid.uuid4());self.relay=Relay(self.root,self.mid);self.a=Accounts(self.relay,'origin');self.alice=self.a.view('a','Alice');self.bob=self.a.view('b','Bob');self.cid='m:'+self.mid
 def send(self,txt='one'):return self.a.send('a','Alice',txt,None,str(uuid.uuid4()))
 def sender_status(self,rid):return next(m for m in self.a.view('a','Alice',self.cid)['messages'] if m['id']==rid)
 def test_durable_read_intent_and_scope(self):
  rid=self.send();self.a.view('b','Bob',self.cid)
  self.a.read_many('b',[rid],'m:'+str(uuid.uuid4()));self.assertFalse(self.a.view('b','Bob',self.cid)['messages'][0]['read'])
  with patch.object(self.a,'_receipt',side_effect=ValueError('simulated interruption')):
   with self.assertRaises(ValueError):self.a.read_many('b',[rid],self.cid)
  self.a=Accounts(Relay(self.root,self.mid),'origin');self.a.tick();self.assertTrue(self.a.view('b','Bob',self.cid)['messages'][0]['read']);self.assertEqual(self.sender_status(rid)['knownRead'],1)
  self.a.read_many('b',[rid],self.cid);self.a.tick();self.assertEqual(self.sender_status(rid)['knownRead'],1)
 def test_receipts_disabled_not_retroactive(self):
  self.a.read_receipts('b',False);rid=self.send();self.a.view('b','Bob',self.cid);self.a.read_many('b',[rid],self.cid);self.assertEqual(self.sender_status(rid)['knownRead'],0);self.a.read_receipts('b',True);self.a.read_many('b',[rid],self.cid);self.a.tick();self.assertEqual(self.sender_status(rid)['knownRead'],0)
  new=self.send('two');self.a.view('b','Bob',self.cid);self.a.read_many('b',[new],self.cid);self.assertEqual(self.sender_status(new)['knownRead'],1)
 def test_failed_retry_exact_record_and_pending_offline(self):
  original=self.relay.admit
  with patch.object(self.relay,'admit',side_effect=lambda r:'rejected' if r['body']['kind']=='msg' else original(r)):
   rid=self.send();self.assertEqual(self.sender_status(rid)['roomStatus'],'Failed')
  self.a=Accounts(Relay(self.root,self.mid),'origin');self.assertEqual(self.sender_status(rid)['roomStatus'],'Failed')
  self.a.retry_failed('a',rid);self.assertEqual(self.sender_status(rid)['roomStatus'],'Pending');self.assertIsNotNone(self.a.relay.get(rid));self.assertEqual(len(self.a.view('b','Bob',self.cid)['messages']),1)
  with self.assertRaises(ValueError):self.a.retry_failed('a',rid)
  original=self.a.relay.admit
  with patch.object(self.a.relay,'admit',side_effect=lambda r:'deferred' if r['body']['kind']=='msg' else original(r)):
   nxt=self.send('deferred');self.assertEqual(self.sender_status(nxt)['roomStatus'],'Pending')
 def test_full_pin_block_and_stale_key(self):
  eid=self.bob['endpointId'];fp=self.bob['fingerprint'];self.a.trust('a',eid,fp);self.assertTrue(next(p for p in self.a.view('a','Alice')['endpoints'] if p['endpointId']==eid)['verified']);self.a.block('a',eid,True)
  with self.assertRaises(ValueError):self.a.trust('a',eid,fp)
  self.a.block('a',eid,False)
  with self.assertRaises(ValueError):self.a.trust('a',eid,'0'*64)
if __name__=='__main__':unittest.main()
