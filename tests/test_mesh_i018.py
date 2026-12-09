import hashlib, io, tempfile, unittest, uuid, time
from pathlib import Path
from unittest.mock import patch
from token_mesh_i660 import MeshStore
from token_mesh_v3_i006 import Hub
from token_mesh_chat_account_i016 import Accounts
from token_mesh_chat_relay_i015 import Relay
from token_mesh_v6_i013 import send_payload
from token_mesh_transport_i660 import MeshTransport

class I018Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
 def test_receipt_preference_persistent(self):
  mid=str(uuid.uuid4());r=Relay(self.root,mid);a=Accounts(r,'origin');a.view('a','Alice');a.view('b','Bob');a.read_receipts('b',False);rid=a.send('a','Alice','hi',None,str(uuid.uuid4()));a.view('b','Bob');a.read('b',rid);self.assertEqual(a.view('a','Alice')['messages'][0]['status'],'Delivered');self.assertTrue(a.view('b','Bob')['messages'][0]['read']);a=Accounts(Relay(self.root,mid),'origin');self.assertFalse(a.read_receipts('b'));a.read_receipts('b',True);rid=a.send('a','Alice','next',None,str(uuid.uuid4()));a.view('b','Bob');a.read('b',rid);self.assertEqual(a.view('a','Alice')['messages'][-1]['status'],'Read')
 def test_source_admission_and_release(self):
  h=Hub(self.root/'v3',MeshStore(self.root/'state'));self.addCleanup(h.stop)
  for i in range(4):self.assertTrue(h.admit_source('source-a'))
  self.assertFalse(h.admit_source('source-a'));self.assertTrue(h.admit_source('source-b'));h.release_source('source-a');self.assertTrue(h.admit_source('source-a'))
  with patch('token_mesh_v3_i006.time.monotonic',return_value=100):
   for i in range(32):self.assertTrue(h.admit_source('source-a',True))
   self.assertFalse(h.admit_source('source-a',True));self.assertTrue(h.admit_source('source-b',True))
  with patch('token_mesh_v3_i006.time.monotonic',return_value=101):self.assertTrue(h.admit_source('source-a',True))
 def test_snapshot_pin_and_exception(self):
  s=MeshStore(self.root/'state');folder=s.root/'payloads-i013';folder.mkdir();f=folder/('a'*64);f.write_bytes(b'orphan');import os;os.utime(f,(1,1))
  with self.assertRaises(RuntimeError):
   with s.protect_snapshot():
    self.assertEqual(s.reclaim_orphan_payloads(),0);self.assertTrue(f.exists());raise RuntimeError('interrupted')
  self.assertEqual(s.reclaim_orphan_payloads(),1);self.assertFalse(f.exists())
 def test_interrupted_receive_retry_same_operation(self):
  h=Hub(self.root/'v3',MeshStore(self.root/'state'));self.addCleanup(h.stop);mid=h.create('test')['meshId'];t=h.get(mid);s=t.store
  data=b'abcd'*20000;rid=str(uuid.uuid4());meta=dict(missionId=mid,origin='peer',seq=1,rev=1,opId=rid,kind='FILE',uid='file:test:sample.bin',type='ADD',payloadHash=hashlib.sha256(data).hexdigest(),payloadSize=len(data),baseline=False,repair=False,created=1,serverIdentity='token-mesh:'+mid,missionName='test',baseFp='',resultFp='')
  frames=[]
  class Sender:
   def send(self,f):frames.append(f)
  send_payload(Sender(),meta,io.BytesIO(data),512*1024**2)
  class Receiver:
   def __init__(self,rows):self.rows=iter(rows)
   def recv(self):
    try:return next(self.rows)
    except StopIteration:raise ConnectionError('interrupted')
  remote={'type':'SUMMARY','highWater':{},'heads':[]}
  with self.assertRaises(ConnectionError):t._receive_ops(Receiver(frames[:2]),mid,remote,'CLIENT_DONE')
  self.assertEqual(s.heads(mid),[])
  end=[{'type':'CHECKPOINT','highWater':{}},{'type':'CLIENT_DONE'}]
  self.assertEqual(t._receive_ops(Receiver(frames+end),mid,remote,'CLIENT_DONE'),1)
  self.assertEqual(t._receive_ops(Receiver(frames+end),mid,remote,'CLIENT_DONE'),0)
  with s.open_payload(rid) as f:self.assertEqual(f.read(),data)
 def test_no_retired_migration_surface(self):
  root=Path(__file__).resolve().parents[1]
  self.assertFalse((root/'token_mesh_migration_i016.py').exists())
  for p in ['token_mesh_api_i006.py','assets/tak-map-chat-i016.js','assets/tak-map-token-mesh-i006.html']:
   s=(root/p).read_text();self.assertNotIn('migrate-legacy',s);self.assertNotIn('legacy-leave',s);self.assertNotIn('migration-preview',s)
if __name__=='__main__':unittest.main()
