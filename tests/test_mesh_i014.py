import io,os,sys,time,tempfile,hashlib,uuid,unittest,types,ast
from pathlib import Path
from unittest.mock import patch
from token_mesh_i660 import MeshStore
from token_mesh_v3_i006 import Hub,invitation
from token_mesh_api_i006 import handle,PREFIX,safe_download_name,projection
from token_mesh_v6_i013 import MAX_PAYLOAD
from test_mesh_v6_i013 import V6Tests
class UploadTests(V6Tests):
 def test_upload_api(self):
  data=b'actual FILE bytes'*1024;rid=str(uuid.uuid4());s=self.at.store
  class Conn:
   def gettimeout(self):return None
   def settimeout(self,t):pass
  class H:
   def __init__(self,body,declared=None):self.rfile=io.BytesIO(body);self.headers={'Content-Length':str(len(body) if declared is None else declared)};self.connection=Conn()
   def _send_json(self,d,code=200,headers=None):return d,code
  ns={'_i005_mesh_authorized':lambda h,**k:k.get('binary') is True}
  q={'meshId':[self.mid],'requestId':[rid],'filename':['sample.bin'],'generation':[str(s.generation)]}
  def post(body,declared=None,query=q):return handle(H(body,declared),ns,self.a,'POST',PREFIX+'file-upload',query)
  a,c=post(data);self.assertEqual(c,200);self.assertTrue(a['winner']);self.assertEqual(a['operation']['opId'],rid)
  b,c=post(data);self.assertEqual(c,200);self.assertTrue(b['duplicate']);self.assertEqual(len(s.heads(self.mid)),1)
  self.assertEqual(post(data+b'bad')[1],400)
  self.assertEqual(post(b'x',4,dict(q,requestId=[str(uuid.uuid4())]))[1],400)
  self.assertEqual(post(b'',MAX_PAYLOAD+1)[1],400)
  self.assertEqual(post(data,query=dict(q,filename=['../x']))[1],400)
  self.assertEqual(post(data,query=dict(q,generation=['999']))[1],400)
  self.connect();self.assertEqual(self.bt.store.catalog_heads(self.mid)[a['operation']['uid']]['opId'],rid);self.assertEqual(self.bt.store.heads(self.mid),[])
  with self.explicit_download(a['operation']) as f:self.assertEqual(f.read(),data)
  self.assertEqual(safe_download_name(a['operation']['uid'],rid),'sample.bin');self.assertEqual(safe_download_name('file:'+rid+':../../etc',rid),'mesh-'+rid+'.bin')
  s.set_mesh_enabled(False);self.assertEqual(post(data)[1],400)
  self.assertEqual(len(s.heads(self.mid)),1)
 def test_upload_restart_and_boundaries(self):
  s=self.at.store;rid=str(uuid.uuid4());digest=hashlib.sha256(b'').hexdigest();r=s.local_file(rid,'empty',io.BytesIO(),0,digest,s.generation);self.assertTrue(r['winner']);other=type(s)(s.root,s.device_uid());self.assertTrue(other.local_file(rid,'empty',io.BytesIO(),0,digest,other.generation)['duplicate']);self.assertEqual(len(other.heads(self.mid)),1)
  other.set_mesh_enabled(False)
  with self.assertRaises(ValueError):other.local_file(str(uuid.uuid4()),'a',io.BytesIO(),0,digest,other.generation)
class BackupTests(unittest.TestCase):
 def test_backup_actual_external_file(self):
  import tak_map_backup_i674 as b
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);data=root/'data';data.mkdir();hub=Hub(data/'token_mesh_v3',MeshStore(data/'token_mesh'));self.addCleanup(hub.stop);mid=hub.create('Backup')['meshId'];s=hub.get(mid).store
   body=b'payload'*1024;dig=hashlib.sha256(body).hexdigest();rid=str(uuid.uuid4());s.local_file(rid,'x.bin',io.BytesIO(body),len(body),dig,s.generation)
   req=dict(categories=['mesh_sync'],password='fixture-password-123')
   with patch.multiple(b,DATA=data,BACKUPS=data/'backups',ETC=root/'etc',ENV=root/'env',EXTRA={}):
    with patch.object(b.subprocess,'run',return_value=types.SimpleNamespace(stdout='active')):
     with self.assertRaises(b.BackupError):b.create(req)
    with patch.object(b.subprocess,'run',return_value=types.SimpleNamespace(stdout='inactive')):
     r=b.create(req);self.assertTrue(b.inspect(dict(file=r['file'],password=req['password']))['ok'])
     with self.assertRaisesRegex(b.BackupError,'Explicit offline Mesh restore confirmation required'):b.restore(dict(req,file=r['file'],confirm='RESTORE',allow_sync_replace=True))
     s._payload_path(dig).unlink()
     with self.assertRaisesRegex(b.BackupError,'missing or corrupt'):b.create(req)
class AuthTests(unittest.TestCase):
 def test_auth_binary(self):
  source=Path('tak_dashboard.py').read_text();start=source.index('def _i005_mesh_authorized(');end=source.index('# --- end i005 mesh authorization',start)
  from urllib.parse import urlparse
  ns={'urlparse':urlparse,'_i512_forced_change':lambda s:False};exec(source[start:end],ns);auth=ns['_i005_mesh_authorized']
  class H:
   def __init__(self,headers,login=True,secure=True):self.headers=headers;self.login=login;self.secure=secure
   def _tak_map_auth_ok(self):return self.login
   def _tak_map_session(self):return {}
   def _is_secure_request(self):return self.secure
   def _send_json(self,*a):pass
  headers={'Content-Type':'application/octet-stream','Origin':'https://test:9444','Host':'test:9444','X-TAK-Mesh-Upload':'1'}
  self.assertTrue(auth(H(headers),True,True))
  for h in (H(headers,False),H(headers,secure=False),H(dict(headers,Origin='https://test:1234')),H(dict(headers,Origin='https://evil')),H(dict(headers,Origin='')),H(dict(headers,**{'X-TAK-Mesh-Upload':''})),H(dict(headers,**{'Sec-Fetch-Site':'cross-site'}))):self.assertFalse(auth(h,True,True))
if __name__=='__main__':unittest.main()
