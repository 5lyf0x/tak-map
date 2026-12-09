import copy,uuid,unittest
from token_mesh_chat_codec_i014 import *
class CodecTests(unittest.TestCase):
 def setUp(self):
  self.mid=str(uuid.uuid4());self.a,self.ae,self.b,self.be=[keygen() for _ in range(4)]
  self.ak=key_record(self.mid,'origin-a','A',self.a,self.ae);self.bk=key_record(self.mid,'origin-b','B',self.b,self.be);self.aa=self.ak['body'];self.bb=self.bk['body'];self.af=fingerprint(self.mid,public(self.a),public(self.ae));self.bf=fingerprint(self.mid,public(self.b),public(self.be))
 def header(self,direct=False):
  a,b=self.aa['endpointId'],self.bb['endpointId'];return dict(v=1,kind='msg',meshId=self.mid,endpointId=a,seq=1,createdAtMs=1760000000000,callsign='A',audience='direct' if direct else 'group',conversationId=direct_id(self.mid,a,b) if direct else 'm:'+self.mid,recipient=b if direct else None)
 def test_jcs(self):
  self.assertEqual(canonical({'\ue000':1,'😀':2,'a':'x\t\n'}),' {"a":"x\\t\\n","😀":2,"\ue000":1}'.strip().encode())
  for raw in (b'{"a":1,"a":2}',b'{"a":1.2}',b'{"a":9007199254740992}',b'{"a":-1}',b'{"a":NaN}'):
   with self.assertRaises(ValueError):loads(raw)
 def test_signed_group(self):
  self.assertEqual(verify(self.ak,self.mid),self.aa);r=sign(dict(self.header(),payload={'text':'hello 😀'}),self.a);self.assertEqual(verify(r,self.mid,self.aa)['payload']['text'],'hello 😀')
  for bad in ('',' \n','a\x00','x'*4097):
   with self.assertRaises(ValueError):sign(dict(self.header(),payload={'text':bad}),self.a)
  with self.assertRaises(ValueError):verify(r,str(uuid.uuid4()),self.aa)
  mod=copy.deepcopy(r);mod['body']['payload']['text']='tampered'
  with self.assertRaises(ValueError):verify(mod,self.mid,self.aa)
  raw=unb64(r['sig'],64);s=int.from_bytes(raw[32:],'big');mod=dict(r,sig=b64(raw[:32]+(N-s).to_bytes(32,'big')))
  with self.assertRaises(ValueError):verify(mod,self.mid,self.aa)
 def test_dm_verified_only(self):
  h=self.header(True);r=encrypt_direct(h,'Private message',self.a,self.bb,self.bf);self.assertNotIn(b'Private message',canonical(r));self.assertEqual(decrypt_direct(r,self.mid,self.aa,self.af,self.bb,self.be),'Private message');other=encrypt_direct(h,'Private message',self.a,self.bb,self.bf);self.assertNotEqual(r['body']['payload']['epk'],other['body']['payload']['epk']);self.assertNotEqual(r['id'],other['id'])
  with self.assertRaises(ValueError):encrypt_direct(h,'private',self.a,self.bb,'bad')
  with self.assertRaises(ValueError):decrypt_direct(r,self.mid,self.aa,'bad',self.bb,self.be)
  with self.assertRaises(ValueError):decrypt_direct(r,self.mid,self.aa,self.af,self.bb,self.ae)
  mod=copy.deepcopy(r);p=mod['body']['payload'];ct=bytearray(unb64(p['ct']));ct[0]^=1;p['ct']=b64(ct);resigned=sign(mod['body'],self.a)
  with self.assertRaises(Exception):decrypt_direct(resigned,self.mid,self.aa,self.af,self.bb,self.be)
 def test_receipt(self):
  msg=sign(dict(self.header(),payload={'text':'test'}),self.a);body=dict(v=1,kind='receipt',meshId=self.mid,endpointId=self.bb['endpointId'],seq=1,createdAtMs=1,messageId=msg['id'],to=self.aa['endpointId'],status='delivered');r=sign(body,self.b);self.assertEqual(verify(r,self.mid,self.bb),body)
if __name__=='__main__':unittest.main()
