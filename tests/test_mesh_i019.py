import tempfile,unittest,uuid,sqlite3,hashlib,io,os
from pathlib import Path
from unittest.mock import patch
import tak_map_backup_i674 as backup
from token_mesh_i660 import MeshStore
from token_mesh_v3_i006 import Hub
from token_mesh_chat_account_i016 import Accounts
from token_mesh_chat_relay_i015 import Relay

PW='protected-test-password-2026'
class Recovery(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.data=self.root/'data';self.data.mkdir();self.etc=self.root/'etc';self.etc.mkdir()
  for k,v in {'DATA':self.data,'ETC':self.etc,'ENV':self.root/'env','BACKUPS':self.data/'backups','EXTRA':{},'_require_stopped':lambda:None}.items():
   p=patch.object(backup,k,v);p.start();self.addCleanup(p.stop)
 def test_restore_atomic_new_origin_and_pli(self):
  hub=Hub(self.data/'token_mesh_v3',MeshStore(self.data/'token_mesh'));mid=hub.create('Field')['meshId'];store=hub.get(mid).store;g=store.group();original=hub.device
  def record(data):
   return store.local_file(str(uuid.uuid4()),'test.bin',io.BytesIO(data),len(data),hashlib.sha256(data).hexdigest(),store.generation)['operation']
  first=record(b'abc');uid='peer-one';h={'origin':uid,'sentAt':1};p={'v':1,'seq':'1','state':'valid','lat':1,'lon':2,'fixTime':1};store.pli.accept(h,p)
  hub.stop();archive=backup.create({'categories':['mesh_sync'],'password':PW});store.pli.accept(h,{'v':1,'seq':'2','state':'off'});later=record(b'new')
  req={'categories':['mesh_sync'],'password':PW,'file':archive['file'],'confirm':'RESTORE','allow_sync_replace':True,'sync_confirmation':'REPLACE SYNC JOURNALS'}
  self.assertTrue(backup.restore(dict(req,preview_only=True))['preview']);result=backup.restore(req);self.assertTrue(result['ok']);self.assertTrue((self.data/result['previous_tree']).is_dir())
  new=Hub(self.data/'token_mesh_v3',MeshStore(self.data/'token_mesh'));self.addCleanup(new.stop);s=new.get(mid).store;self.assertEqual(s.group(),g);self.assertNotEqual(new.device,original);self.assertFalse(s.mesh_enabled())
  with s.open_payload(first['opId']) as f:self.assertEqual(f.read(),b'abc')
  with self.assertRaises(ValueError):
   with s.open_payload(later['opId']):pass
  with s.pli.db() as db:r=db.execute('SELECT seq,fix,state FROM presence WHERE uid=?',(uid,)).fetchone();self.assertEqual(tuple(r),(2,None,'off'))
  s.set_mesh_enabled(True);op=s.local_file(str(uuid.uuid4()),'new.bin',io.BytesIO(b'z'),1,hashlib.sha256(b'z').hexdigest(),s.generation)['operation'];self.assertEqual(op['seq'],1);self.assertEqual(op['origin'],new.device)
 def test_restore_exchange_failure_leaves_state(self):
  h=Hub(self.data/'token_mesh_v3',MeshStore(self.data/'token_mesh'));mid=h.create('field')['meshId'];h.stop();a=backup.create({'categories':['mesh_sync'],'password':PW});g=h.get(mid).store.group()
  with patch.object(backup,'_exchange_directories',side_effect=OSError('fault')):
   with self.assertRaises(OSError):backup.restore({'categories':['mesh_sync'],'file':a['file'],'password':PW,'confirm':'RESTORE','allow_sync_replace':True,'sync_confirmation':'REPLACE SYNC JOURNALS'})
  self.assertEqual(h.get(mid).store.group(),g);self.assertEqual(list(self.data.glob('mesh-restore-archive-i019-*')),[])
 def test_protected_identity(self):
  mid=str(uuid.uuid4());root=self.root/'relay';root.mkdir();r=Relay(root,mid);a=Accounts(r,'origin');x=a.view('account','Name');y=a.view('other','Other');a.trust('account',y['endpointId'],y['fingerprint']);encoded=a.export_identity('account',PW)
  self.assertNotIn(x['endpointId'],encoded);self.assertRaises(ValueError,a.import_identity,'account','Name','wrong-password-value',encoded,True)
  self.assertRaises(ValueError,a.import_identity,'other','Other',PW,encoded,True)
  a.send('account','Name','hi',None,str(uuid.uuid4()));self.assertTrue(a.import_identity('account','Name',PW,encoded,True)['identityRetained'])
  dest=self.root/'restored';dest.mkdir();b=Accounts(Relay(dest,mid),'fresh-origin');out=b.import_identity('account','Name',PW,encoded,True);self.assertFalse(out['identityRetained']);self.assertNotEqual(out['endpointId'],x['endpointId']);self.assertTrue(out['requiresVerification'])

class Journal(unittest.TestCase):
 def test_compact_and_pin(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);hub=Hub(root/'members',MeshStore(root/'legacy'));self.addCleanup(hub.stop);mid=hub.create('Field')['meshId'];s=hub.get(mid).store
   # Native payloads are validated on admission. Use a genuine CoT point.
   def cot(lat):return ('<event uid="point-a" type="a-f-G" time="2026-01-01T00:00:00Z" start="2026-01-01T00:00:00Z" stale="2026-01-02T00:00:00Z" how="m-g"><point lat="%s" lon="1" hae="0" ce="1" le="1"/><detail/></event>'%lat).encode()
   a=s.local('POINT','point-a',cot(1))['operation'];b=s.local('POINT','point-a',cot(2),expected=a['opId'])['operation'];c=s.local('POINT','point-a',b'',remove=True,expected=b['opId'])['operation']
   with s.protect_snapshot():self.assertEqual(s.compact(mid,1),0)
   self.assertEqual(s.compact(mid,1),2);self.assertEqual(s.heads(mid)[0]['operation']['opId'],c['opId']);self.assertTrue(s.heads(mid)[0]['tombstone']);self.assertEqual(s.water(mid)[s.device],3)
   with self.assertRaises(ValueError):s.receive(a,cot(1))
   with s._db() as db:self.assertEqual(db.execute('SELECT count(*) FROM compacted_ids_i019').fetchone()[0],2)
 def test_relay_limits_and_history_status(self):
  with tempfile.TemporaryDirectory() as t:
   mid=str(uuid.uuid4());r=Relay(Path(t),mid);a=Accounts(r,'origin');a.view('a','A');a.view('b','B');rid=a.send('a','A','test',None,str(uuid.uuid4()));a.view('b','B');a.read('b',rid)
   status=a.view('a','A','m:'+mid,ids=[rid]);self.assertEqual(len(status['messages']),1);self.assertGreaterEqual(status['messages'][0]['readCount'],1);self.assertEqual(a.view('b','B','m:'+mid,ids=['0'*64])['messages'],[])
   limits=r.limits(64*1024**2,64*1024**2);self.assertGreater(limits['used'],0);self.assertEqual(r.limits()['quota'],64*1024**2)
   with r._db() as db:self.assertEqual(limits['used'],db.execute('SELECT sum(length(raw)) FROM records').fetchone()[0])
class Integration(unittest.TestCase):
 def test_geochat_scoped_fragmented(self):
  from tak_map_geochat_i019 import Inbox,build,ALL
  x=Inbox('b');uid,raw=build('a','Alpha','<hello>','b','Direct');wire=raw.encode();x.feed(wire[:75]);self.assertEqual(x.view(),[]);x.feed(wire[75:]);x.feed(wire);self.assertEqual(len(x.view()),1);self.assertEqual(x.view()[0]['text'],'<hello>')
  x.feed(build('a','Alpha','not for b','c','Direct')[1].encode());self.assertEqual(len(x.view()),1)
  x.feed(build('a','Alpha','broadcast')[1].encode());self.assertEqual(len(x.view()),2)
  x.accept(build('b','Bravo','outbound','c','Direct')[1],outgoing=True);self.assertEqual(len(x.view()),3)
 def test_remote_authorization_expiry_and_revocation(self):
  from tak_map_chat_auth_i019 import Grants
  now=[0];g=Grants(lambda:now[0]);g.issue('a','realm',{'Authorization':'test'},'uid','user');self.assertTrue(g.allowed('a','realm'));self.assertFalse(g.allowed('a','other'));now[0]=31;g.tick(lambda row:True);now[0]=62;g.tick(lambda row:False);self.assertFalse(g.allowed('a','realm'));g.issue('a','realm',{'Authorization':'test'},'uid','user');now[0]=243;self.assertFalse(g.allowed('a','realm'))
 def test_wind_parse(self):
  from token_mesh_api_i006 import weather_winds
  p=weather_winds('FIS-B RF weather; not for navigation. Winds; effective expiry 2026-01-01T00:00:00Z; fixture. ABC 9900 2312+05 2414-01 2516-10 2618-20 771530 281840 291950 302060');self.assertEqual(len(p),9);self.assertIsNone(p[0]['directionFromDeg']);self.assertEqual(p[1]['temperatureC'],5);self.assertEqual(p[5]['speedKt'],115);self.assertEqual(p[5]['temperatureC'],-30)
 def test_native_point_delta(self):
  from token_mesh_api_i006 import native_editor_delta
  import xml.etree.ElementTree as ET
  def cot(lat,name):return ('<event uid="local-a" type="a-f-G" time="2026-01-01T00:00:00Z" start="2026-01-01T00:00:00Z" stale="2026-01-02T00:00:00Z" how="m-g"><point lat="%s" lon="1" hae="0" ce="1" le="1"/><detail><contact callsign="%s"/></detail></event>'%(lat,name)).encode()
  r=ET.fromstring(native_editor_delta(cot(1,'Local'),cot(2,'Local'),cot(1,'Mesh'),'POINT'));self.assertEqual(float(r.find('point').get('lat')),2);self.assertEqual(r.find('detail/contact').get('callsign'),'Mesh')
if __name__=='__main__':unittest.main()
