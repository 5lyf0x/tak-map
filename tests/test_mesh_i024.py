import io, hashlib, uuid, time
from test_mesh_v6_i013 import V6Tests

class CatalogTests(V6Tests):
 def test_metadata_interleaved(self):
  a,b=self.at.store,self.bt.store
  ops=[]
  for i in range(100):
   raw=('content-%s'%i).encode();op=a.local_file(str(uuid.uuid4()),'file-%03d.bin'%i,io.BytesIO(raw),len(raw),hashlib.sha256(raw).hexdigest(),a.generation)['operation'];ops.append(op)
   if i in (0,50,99):
    uid='point-%d'%i;a.local('POINT',uid,f'<event uid="{uid}" type="a-f-G"><point lat="0" lon="0"/><detail/></event>'.encode())
  self.connect();self.assertEqual(len(b.catalog_heads(self.mid)),100);self.assertEqual(len(b.heads(self.mid)),3);self.assertEqual(b.water(self.mid).get(a.device_uid(),0),0)
  self.assertEqual(b.catalog_summary(self.mid)['highWater'][a.device_uid()],103)
  with b._db() as db:self.assertEqual(db.execute("SELECT COUNT(*) FROM ops WHERE kind='FILE'").fetchone()[0],0)
  with self.explicit_download(ops[50]) as f:self.assertEqual(f.read(),b'content-50')
  self.assertEqual(b.water(self.mid).get(a.device_uid(),0),0)
  self.connect();self.assertEqual(len(b.catalog_heads(self.mid)),100)
  b.local('FILE',ops[50]['uid'],b'',remove=True,expected=ops[50]['opId']);self.connect();self.assertEqual(a.catalog_heads(self.mid)[ops[50]['uid']]['type'],'REMOVE')
  with self.assertRaises(ValueError):b.catalog_observe(self.mid,dict(ops[0],payloadHash='0'*64))
  reopened=type(b)(b.root,b.device_uid());self.assertEqual(len(reopened.catalog_heads(self.mid)),100)
