"""Regression: actual encrypted Channel bytes, strict peer parser, account-local clear."""
import json,socket,struct,tempfile,threading,uuid,unittest,time
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from token_mesh_wire_i660 import Channel,_recv_all
from token_mesh_chat_codec_i014 import canonical,keygen,key_record,sign,direct_id
from token_mesh_chat_relay_i015 import Relay,Exchange
from token_mesh_chat_account_i016 import Accounts

class StrictChatPeer(Channel):
    # Model the actual Android MeshChatRecord.parse canonical-byte condition,
    # *after* AES-GCM decryption, not just Python dict-to-dict fixtures.
    def recv(self):
        deadline=time.monotonic()+5
        size=struct.unpack('>I',_recv_all(self.sock,4,deadline))[0]
        packet=_recv_all(self.sock,size,deadline)
        self.rc+=1
        raw=AESGCM(self.read_key).decrypt(self.prefix+struct.pack('>Q',self.rc),packet,self._aad(self.rd,self.rc))
        obj=json.loads(raw)
        if raw!=canonical(obj):raise ValueError('Android canonical-byte check failed')
        return obj

class Chat029(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.mid=str(uuid.uuid4())
    def channels(self):
        a,b=socket.socketpair();self.addCleanup(a.close);self.addCleanup(b.close)
        return Channel(a,b'r'*32,b'w'*32,b'1234','test','B','A'),StrictChatPeer(b,b'w'*32,b'r'*32,b'1234','test','A','B')
    def test_old_serialization_rejected_and_new_accepted(self):
        a,b=self.channels();f=dict(type='CHAT_INV',v=1,meshId=self.mid,after='',ids=[],end=True)
        a.send(f)
        with self.assertRaisesRegex(ValueError,'canonical-byte'):b.recv()
        a.send_chat(f);self.assertEqual(b.recv(),f)
    def test_both_roles_encrypted_phase_with_strict_peer(self):
        for client in (True,False):
            roots=[self.root/f'{client}-{i}' for i in range(2)]
            for p in roots:p.mkdir()
            r,s=[Relay(p,self.mid) for p in roots];a,b=self.channels();keys=[keygen() for _ in range(4)];records=[]
            for i,relay in enumerate((r,s)):
                k=key_record(self.mid,'origin'+str(i),'Peer'+str(i),keys[2*i],keys[2*i+1]);m=sign(dict(v=1,kind='msg',meshId=self.mid,endpointId=k['body']['endpointId'],seq=1,createdAtMs=1,callsign='Peer'+str(i),audience='group',conversationId='m:'+self.mid,recipient=None,payload={'text':'Unicode café 🗺️\n"quoted"'}),keys[2*i]);self.assertEqual(relay.admit(k),'stored');self.assertEqual(relay.admit(m),'stored');records.extend((k,m))
            for _ in range(3):
                failures=[]
                def peer():
                    try:Exchange(b,s,'map',lambda:None).run(not client)
                    except Exception as e:failures.append(e)
                t=threading.Thread(target=peer);t.start();Exchange(a,r,'xtak',lambda:None).run(client);t.join(10);self.assertFalse(t.is_alive());self.assertEqual(failures,[])
            for item in records:self.assertEqual(r.get(item['id']),item);self.assertEqual(s.get(item['id']),item)
    def test_clear_group_restart_and_pending_dm(self):
        r=Relay(self.root,self.mid);a=Accounts(r,'origin');alice=a.view('alice','Alice');bob=a.view('bob','Bob');cid='m:'+self.mid;dm=direct_id(self.mid,alice['endpointId'],bob['endpointId']);a.trust('alice',bob['endpointId'],bob['fingerprint'])
        private=a.send('alice','Alice','pending private',bob['endpointId'],str(uuid.uuid4()));g=a.send('alice','Alice','old group',None,str(uuid.uuid4()));a.view('bob','Bob',cid)
        a.clear_history('bob',cid);a.clear_history('bob',dm)
        a=Accounts(Relay(self.root,self.mid),'origin');a.trust('bob',alice['endpointId'],alice['fingerprint']);a.tick();self.assertEqual(a.view('bob','Bob',cid)['messages'],[]);self.assertEqual(a.view('bob','Bob',dm)['messages'],[])
        self.assertEqual(a.view('alice','Alice',cid)['messages'][0]['id'],g);self.assertEqual(a.view('alice','Alice',dm)['messages'][0]['id'],private)
        fresh=a.send('alice','Alice','new group',None,str(uuid.uuid4()));self.assertEqual([m['id'] for m in a.view('bob','Bob',cid)['messages']],[fresh]);self.assertIsNotNone(r.get(g));self.assertIsNotNone(r.get(private))
        with self.assertRaises(ValueError):a.clear_history('bob','m:'+str(uuid.uuid4()))
        with self.assertRaises(ValueError):a.clear_history('bob',direct_id(self.mid,'a'*64,'b'*64))
if __name__=='__main__':unittest.main()
