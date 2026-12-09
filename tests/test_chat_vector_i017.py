import shutil,subprocess,tempfile,unittest,uuid
from pathlib import Path
from token_mesh_chat_codec_i014 import canonical,keygen,key_record,public,fingerprint,direct_id,encrypt_direct,verify,b64,unb64

class IndependentJavaCanonical(unittest.TestCase):
 @unittest.skipUnless(shutil.which('javac') and shutil.which('java'),'JDK unavailable')
 def test_independent_dm_canonical_signature_and_decryption(self):
  mid=str(uuid.uuid4());a,ae,b,be=[keygen() for _ in range(4)];ak=key_record(mid,'originA','A',a,ae)['body'];bk=key_record(mid,'originB','B',b,be)['body'];aid=ak['endpointId'];bid=bk['endpointId'];header=dict(v=1,kind='msg',meshId=mid,endpointId=aid,seq=9007199254740991,createdAtMs=2,callsign='Café 🗺️ "\\\n',audience='direct',conversationId=direct_id(mid,aid,bid),recipient=bid);message='Unicode: café 🗺️\nhello';r=encrypt_direct(header,message,a,bk,fingerprint(mid,public(b),public(be)));p=r['body']['payload']
  with tempfile.TemporaryDirectory() as d:
   subprocess.run(['javac','-d',d,str(Path(__file__).with_name('ChatVectorI017.java'))],check=True,capture_output=True)
   result=subprocess.check_output(['java','-cp',d,'ChatVectorI017',mid,aid,str(header['seq']),str(header['createdAtMs']),b64(header['callsign'].encode()),bid,p['epk'],p['iv'],p['ct'],r['sig'],b64(public(a)),b64(public(be)),format(be.private_numbers().private_value,'x'),format(a.private_numbers().private_value,'x')],text=True).splitlines()
  self.assertEqual(unb64(result[0]),canonical(header));self.assertEqual(unb64(result[1]),canonical(r['body']));self.assertEqual(unb64(result[2]).decode(),message);self.assertEqual(verify(dict(r,sig=result[3]),mid,ak),r['body'])
if __name__=='__main__':unittest.main()
