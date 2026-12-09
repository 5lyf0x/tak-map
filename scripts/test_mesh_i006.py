#!/usr/bin/env python3
"""Isolated i006 candidate tests; no deployed data, no devices."""
import tempfile, unittest, uuid, socket, threading, json, os
from pathlib import Path
from token_mesh_v3_i006 import Hub,parse_invite,semantic_fingerprint
from token_mesh_i660 import MeshStore
from token_mesh_api_i006 import create_point,projection

def event(uid,label='A',time='1'):
    return f'<event uid="{uid}" type="a-f-G" time="{time}"><point lat="35" lon="-118" hae="0"/><detail><contact callsign="{label}"/><usericon iconsetpath="test/a.png"/></detail></event>'.encode()
class Test(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);p=Path(self.tmp.name)
        self.a=Hub(p/'a',MeshStore(p/'old_a'));self.b=Hub(p/'b',MeshStore(p/'old_b'))
        self.addCleanup(self.a.stop);self.addCleanup(self.b.stop)
        self.info=self.a.create('Test A');self.mid=self.info['meshId'];self.b.join(self.info['invite']);self.other=self.a.create('Test B')['meshId']
        self.sa=self.a.get(self.mid).store;self.sb=self.b.get(self.mid).store
    def test_isolation_journal_and_pause(self):
        uid=str(uuid.uuid4());first=self.sa.local('POINT',uid,event(uid))
        self.assertTrue(self.sa.local('POINT',uid,event(uid,time='2'))['duplicate'])
        self.assertEqual(first['operation']['resultFp'],semantic_fingerprint(event(uid)))
        self.assertEqual(self.a.get(self.other).store.heads(self.other),[])
        with self.assertRaises(ValueError):self.a.get(self.other).store.receive(first['operation'],event(uid))
        second=self.sa.local('POINT',uid,event(uid,'Changed'))
        self.sa.set_mesh_enabled(False)
        removed=self.sa.local('POINT',uid,b'',True,second['operation']['opId']);self.assertTrue(removed['winner'])
        journal=self.sa.journal();self.assertEqual(journal['entries'][0]['name'],'Changed');self.assertEqual(journal['entries'][0]['symbol']['iconsetpath'],'test/a.png')
        self.sa.set_mesh_enabled(True)
        for i in range(42):
            u=str(uuid.uuid4());self.sa.local('POINT',u,event(u,f'Entry {i}'))
        page=self.sa.journal();self.assertEqual(len(page['entries']),20);u=str(uuid.uuid4());self.sa.local('POINT',u,event(u,'new arrival'))
        page2=self.sa.journal(page['nextCursor']);self.assertEqual(len(page2['entries']),20)
        self.assertFalse(set(x['opId'] for x in page['entries'])&set(x['opId'] for x in page2['entries']))
        self.assertEqual(self.sa.journal(search='Entry 41')['total'],1)
        self.assertEqual(len(projection(self.a.get(self.mid))),43)
        self.sa.set_visible(False);self.assertEqual(projection(self.a.get(self.mid)),[])
    def test_real_socket_sync(self):
        u=str(uuid.uuid4());self.sa.local('POINT',u,event(u));v=str(uuid.uuid4());self.sb.local('POINT',v,event(v,'B'))
        at=self.a.get(self.mid);bt=self.b.get(self.mid)
        listener=socket.socket();listener.bind(('127.0.0.1',0));listener.listen();listener.settimeout(5)
        def serve():
            s,addr=listener.accept();s.settimeout(5);bt._server_session(s,addr,self.mid)
        th=threading.Thread(target=serve);th.start()
        peer={'uid':self.sb.device_uid(),'address':'127.0.0.1','port':listener.getsockname()[1]}
        at._client_session(peer,self.sa.group(),self.mid,(peer['uid'],self.mid));th.join(10);listener.close()
        self.assertFalse(th.is_alive());self.assertIsNotNone(at.last_success,at.last_error);self.assertIsNotNone(bt.last_success,bt.last_error)
        self.assertEqual(at.status()['authenticatedPeers'],1);self.assertEqual(bt.status()['authenticatedPeers'],1)
        self.assertEqual({h['operation']['uid'] for h in self.sb.heads(self.mid)},{u,v});self.assertEqual({h['operation']['uid'] for h in self.sa.heads(self.mid)},{u,v})
    def test_legacy_rejected_and_retire(self):
        import base64
        token=self.info['invite'];g=parse_invite(token);g['v']=1;g.pop('meshModel');old='XTM1:'+base64.urlsafe_b64encode(json.dumps(g).encode()).decode().rstrip('=')
        with self.assertRaises(ValueError):self.b.join(old)
        self.a.leave(self.mid,self.sa.generation)
        with self.assertRaises(ValueError):self.a.join(token)
        self.assertEqual(len(self.a.status()['memberships']),1)
if __name__=='__main__':unittest.main()
