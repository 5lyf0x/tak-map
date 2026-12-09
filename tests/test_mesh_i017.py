import hashlib,json,os,socket,tempfile,time,unittest,uuid
from pathlib import Path
from unittest.mock import patch
from token_mesh_chat_account_i016 import Accounts
from token_mesh_chat_relay_i015 import Relay
from token_mesh_i660 import MeshStore
from token_mesh_v3_i006 import Hub
from token_mesh_wire_i660 import Channel

class AccountChanges(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.mid=str(uuid.uuid4());self.relay=Relay(self.root,self.mid);self.a=Accounts(self.relay,'origin')
  self.alice=self.a.view('alice','Alice');self.bob=self.a.view('bob','Bob')
 def send(self,text):return self.a.send('alice','Alice',text,None,str(uuid.uuid4()))
 def test_paging_scope_and_restart(self):
  ids=[self.send('message '+str(i)) for i in range(12)]
  self.a=Accounts(Relay(self.root,self.mid),'origin');cid='m:'+self.mid;seen=[];cursor=None
  while True:
   v=self.a.view('alice','Alice',cid,cursor,5);seen.extend(x['id'] for x in v['messages']);cursor=v['nextCursor']
   if not cursor:break
  self.assertEqual(len(seen),12);self.assertEqual(set(seen),set(ids));self.assertEqual(self.a.view('alice','Alice','other')['messages'],[])
  with self.assertRaises(ValueError):self.a.view('bob','Bob','other',ids[0],5)
 def test_frozen_roster(self):
  rid=self.send('group');self.a.view('bob','Bob');self.a.read('bob',rid);self.a.view('later','Later');self.a.tick();self.a.read('later',rid)
  v=self.a.view('alice','Alice')['messages'][0];self.assertEqual(v['knownRecipients'],1);self.assertEqual(v['knownDelivered'],1);self.assertEqual(v['knownRead'],1);self.assertEqual(v['laterDelivered'],1);self.assertEqual(v['laterRead'],1);self.assertEqual(v['roomStatus'],'Sent')
 def test_local_revocation_and_sequence_rollback(self):
  active={'alice','bob'};self.a.authorize=lambda account,realm:account in active
  self.a.bind_scope('alice','local');rid=self.send('first');active.remove('bob');self.a.tick()
  with self.assertRaises(ValueError):self.a.view('bob','Bob')
  with self.a.db() as db:db.execute("UPDATE identity SET seq=0 WHERE account='alice'")
  with self.assertRaisesRegex(ValueError,'sequence rollback'):self.send('second')
 def test_pending_bound_and_trust_replay(self):
  # Saturated hint table must not block subsequent group messages. Unverified DM remains in relay.
  with self.a.db() as db:db.executemany('INSERT INTO pending VALUES(?,?)',[('alice',f'{i:064x}') for i in range(256)])
  self.a.trust('alice',self.bob['endpointId'],self.bob['fingerprint'])
  rid=self.a.send('alice','Alice','private',self.bob['endpointId'],str(uuid.uuid4()));g=self.send('group');self.a.tick()
  self.assertEqual([m['id'] for m in self.a.view('bob','Bob')['messages']],[g]);self.a.trust('bob',self.alice['endpointId'],self.alice['fingerprint']);self.a.tick();self.assertIn(rid,[m['id'] for m in self.a.view('bob','Bob')['messages']])
  with self.a.db() as db:self.assertLessEqual(db.execute('SELECT count(*) FROM pending').fetchone()[0],256)

class ReliabilityChanges(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
 def test_orphan_reclaim(self):
  s=MeshStore(self.root/'store');s.create('old');mid=s.create_mission('m')['missionId'];s.local_op(mid,'FILE','file:old:live.bin','ADD',b'live');folder=s.root/'payloads-i013';folder.mkdir(exist_ok=True)
  live=folder/hashlib.sha256(b'live').hexdigest();live.write_bytes(b'live')
  # Test reference independently of storage backend chosen for this small file.
  with s._db() as db:oid=db.execute('SELECT op_id FROM ops').fetchone()[0];db.execute('INSERT OR IGNORE INTO payload_files_i013 VALUES(?,?,?)',(oid,live.name,4))
  orphan=folder/('a'*64);orphan.write_bytes(b'orphan');stale=folder/'.incoming-stale';stale.write_bytes(b'stale');fresh=folder/'.incoming-fresh';fresh.write_bytes(b'fresh');other=folder/'notes';other.write_bytes(b'keep')
  for f in (live,orphan,stale):os.utime(f,(1,1))
  self.assertEqual(s.reclaim_orphan_payloads(),2);self.assertTrue(live.exists());self.assertTrue(fresh.exists());self.assertTrue(other.exists());self.assertFalse(orphan.exists());self.assertFalse(stale.exists())
 def test_frame_progress(self):
  a,b=socket.socketpair();self.addCleanup(a.close);self.addCleanup(b.close);key=b'k'*32;prefix=b'1234';x=Channel(a,key,key,prefix,'sid','A','B');y=Channel(b,key,key,prefix,'sid','B','A');seen=[];x.on_progress=lambda:seen.append('send');y.on_progress=lambda:seen.append('recv');x.send({'type':'fixture'});self.assertEqual(y.recv(),{'type':'fixture'});self.assertEqual(seen,['send','recv'])

if __name__=='__main__':unittest.main()
