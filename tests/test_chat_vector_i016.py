import unittest,subprocess,tempfile,shutil,uuid
from pathlib import Path
from token_mesh_chat_codec_i014 import *
class JavaVectors(unittest.TestCase):
 @unittest.skipUnless(shutil.which('javac') and shutil.which('java'),'JDK unavailable')
 def test_python_java_sign_and_dm(self):
  mid=str(uuid.uuid4());a,ae,b,be=[keygen() for _ in range(4)];ak=key_record(mid,'originA','A',a,ae)['body'];bk=key_record(mid,'originB','B',b,be)['body'];aid=ak['endpointId'];bid=bk['endpointId'];header=dict(v=1,kind='msg',meshId=mid,endpointId=aid,seq=1,createdAtMs=2,callsign='A',audience='direct',conversationId=direct_id(mid,aid,bid),recipient=bid);message='Unicode: café 🗺️\nhello';r=encrypt_direct(header,message,a,bk,fingerprint(mid,public(b),public(be)));p=r['body']['payload']
  with tempfile.TemporaryDirectory() as d:
   subprocess.run(['javac','-d',d,str(Path(__file__).with_name('ChatVectorI016.java'))],check=True,capture_output=True)
   result=subprocess.check_output(['java','-cp',d,'ChatVectorI016',b64(canonical(r['body'])),r['sig'],b64(public(a)),b64(canonical(header)),b64(meshbytes(mid)),p['epk'],b64(public(be)),format(be.private_numbers().private_value,'x'),p['iv'],p['ct'],format(a.private_numbers().private_value,'x')],text=True).splitlines()
  self.assertEqual(unb64(result[0]).decode(),message);self.assertEqual(verify(dict(r,sig=result[1]),mid,ak),r['body'])
if __name__=='__main__':unittest.main()
