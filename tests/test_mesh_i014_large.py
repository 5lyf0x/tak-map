"""Bounded 512 MiB upload path through API + real encrypted transport, no browser-sized buffer."""
import hashlib,io,os,uuid,unittest
from test_mesh_v6_i013 import V6Tests
from token_mesh_api_i006 import handle,PREFIX
from token_mesh_v6_i013 import MAX_PAYLOAD
class LargeUpload(V6Tests):
 def test_max_upload(self):
  size=int(os.environ.get('TAK_MESH_TEST_BYTES',MAX_PAYLOAD));s=self.at.store;rid=str(uuid.uuid4());chunk=bytes(range(256))*4096;digest=hashlib.sha256()
  class Body:
   remaining=size
   def read(self,n):
    data=chunk[:min(self.remaining,n)];self.remaining-=len(data);digest.update(data);return data
  class Conn:
   def gettimeout(self):return None
   def settimeout(self,x):pass
  class H:
   headers={'Content-Length':str(size)};rfile=Body();connection=Conn()
   def _send_json(self,d,code=200,headers=None):return d,code
  q=dict(meshId=[self.mid],requestId=[rid],filename=['large.bin'],generation=[str(s.generation)])
  result,code=handle(H(),{'_i005_mesh_authorized':lambda *a,**k:True},self.a,'POST',PREFIX+'file-upload',q)
  self.assertEqual(code,200,result);self.assertEqual(result['operation']['payloadHash'],digest.hexdigest());self.connect()
  with self.explicit_download(result['operation']) as f:
   n=0;d=hashlib.sha256()
   while block:=f.read(1024*1024):n+=len(block);d.update(block)
  self.assertEqual((n,d.hexdigest()),(size,digest.hexdigest()));print(f'ACTUAL 512 MiB API upload + encrypted peer transfer: {n} bytes, SHA256 {d.hexdigest()}',flush=True)
if __name__=='__main__':unittest.main()
