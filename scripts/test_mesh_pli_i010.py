"""Isolated encrypted fixtures; no actual GPS or deployed peers."""
import base64,json,tempfile,time,unittest,uuid
from pathlib import Path
from unittest.mock import patch
from token_mesh_i660 import MeshStore
from token_mesh_v3_i006 import Hub,MODEL
from token_mesh_wire_i660 import datagram_encrypt,datagram_decrypt
import token_mesh_pli_i010 as pli
from token_mesh_api_i006 import handle,PREFIX

class Test(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);root=Path(self.tmp.name)
        self.hub=Hub(root/'mesh',MeshStore(root/'old'));self.addCleanup(self.hub.stop)
        self.mid=self.hub.create('Fixture')['meshId'];self.t=self.hub.get(self.mid);self.reg=self.t.store.pli
        self.clock=100.;self.now=int(time.time()*1000);p=patch.object(pli,'elapsed_clock',lambda:self.clock);p.start();self.addCleanup(p.stop)
    def hello(self,seq=1,state='valid',**extras):
        p=dict(v=1,seq=str(seq),state=state)
        if state=='valid':p.update(fixTime=self.now-1000,lat=0.0,lon=0.0,hae=123.25,ce=8.1,course=359.9,speed=0.0,role='Team Member')
        p.update(extras)
        return dict(type='TOKEN_HELLO',v=3,groupId=self.mid,origin='fixture-eud',callsign='Fixture EUD',team='Cyan',directPeerPort=42421,instanceId='fixture-instance',sentAt=self.now,meshModel=MODEL,pli=p)
    def send(self,h,t=None,key=None):
        t=t or self.t;g=t.store.group();key=key or base64.b64decode(g['key']);packet=datagram_encrypt(g['groupId'],key,json.dumps(h,separators=(',',':')).encode());t.accept_hello(packet,('127.0.0.1',42421))
    def row(self):return self.t.pli_snapshot('a')['positions'][0]
    def test_boundaries_replay_and_refresh(self):
        h=self.hello();self.send(h);self.assertEqual(self.row()['lat'],0);self.assertEqual(self.row()['status'],'current');self.assertEqual(self.row()['hae'],123.25)
        for age,status,show in [(5,'current',True),(119,'current',True),(120,'stale',True),(299,'stale',True),(300,'invalid',True),(1199,'invalid',True),(1200,'removed',False),(86400,'removed',False)]:
            self.clock=100+age;self.send(h);r=self.row();self.assertEqual((r['status'],r['show'],r['ageSeconds']),(status,show,age));self.assertEqual(r['lat'],0)
        self.send(self.hello(2));self.assertEqual(self.row()['status'],'current');self.assertEqual(self.row()['ageSeconds'],0);self.assertEqual(self.t.store.heads(self.mid),[])
    def test_loss_off_and_replay(self):
        self.send(self.hello());self.clock+=20;self.send(self.hello(2,'unavailable'));r=self.row();self.assertEqual(r['status'],'stale');self.assertEqual(r['lat'],0);self.assertEqual(r['ageSeconds'],20)
        self.send(self.hello(3,'off'));r=self.row();self.assertEqual(r['status'],'no-position');self.assertNotIn('lat',r);self.send(self.hello(2));self.assertNotIn('lat',self.row());self.send(self.hello(4));self.assertEqual(self.row()['status'],'current')
    def test_stationary_and_restart(self):
        for i in range(1,185):self.clock+=10;self.send(self.hello(i));self.assertEqual(self.row()['status'],'current')
        self.clock+=299
        with patch.object(pli,'PROCESS','restarted'):
            self.assertEqual(self.row()['status'],'stale');self.clock+=1;self.assertEqual(self.row()['status'],'invalid');self.clock+=900;self.assertEqual(self.row()['status'],'removed')
        with patch.object(pli,'BOOT','rebooted'):self.assertEqual(self.row()['status'],'removed');self.assertIsNone(self.row()['ageSeconds']);self.assertIn('lat',self.row())
        reopened=pli.Registry(self.t.store.root);self.assertFalse(reopened.accept(self.hello(1),pli.parse(self.hello(1))))
    def test_timestamp_uncertainty(self):
        h=self.hello();h['sentAt']-=200000;self.send(h);self.assertTrue(self.row()['clockUncertain']);self.assertEqual(self.row()['status'],'stale');self.send(self.hello(2));self.assertEqual(self.row()['status'],'current')
    def test_malformed_extension_keeps_discovery(self):
        for extras in [dict(seq='01'),dict(seq='9223372036854775808'),dict(lat=True),dict(lon=181),dict(ce=float('nan')),dict(course=360),dict(fixTime=False),dict(role='bad\n'),dict(v=True)]:self.send(self.hello(**extras)) if 'seq' not in extras else self.send(dict(self.hello(),pli={**self.hello()['pli'],**extras}))
        self.assertEqual(self.row()['sourceState'],'unsupported');self.assertNotIn('lat',self.row());self.assertIn('fixture-eud',self.t.peers)
        h=self.hello();h['meshModel']='wrong';self.send(h);self.assertEqual(self.row()['sourceState'],'unsupported')
        self.send(self.hello());self.send(self.hello(2,'off',lat=1));self.assertEqual(self.row()['seq'],'1')
        with self.assertRaises(Exception):self.send(self.hello(2),key=b'X'*32)
        self.assertEqual(self.row()['seq'],'1')
    def test_scope_prefs_pause_leave(self):
        self.send(self.hello());mid2=self.hub.create('Other')['meshId'];t2=self.hub.get(mid2);h=self.hello();h['groupId']=mid2;self.send(h,t2)
        self.reg.set_visible('a',False);self.assertFalse(self.row()['show']);self.assertTrue(self.t.pli_snapshot('b')['positions'][0]['show']);self.assertTrue(t2.pli_snapshot('a')['positions'][0]['show']);self.reg.set_visible('a',True)
        self.t.store.set_visible(False);self.assertFalse(self.row()['show']);self.t.store.set_visible(True);self.t.store.set_mesh_enabled(False);self.send(self.hello(2));self.assertEqual(self.row()['seq'],'1');self.assertFalse(self.row()['show']);self.t.store.set_mesh_enabled(True);self.hub.leave(self.mid,self.t.store.generation);self.assertTrue(t2.pli_snapshot('a')['positions']);self.assertEqual(self.reg.snapshot(self.mid,'Fixture',set(),False,False),[])
    def test_off_counter_and_wire(self):
        class Sock:
            def sendto(self,packet,addr):self.packet=packet
        sock=Sock();self.t.udp=sock;self.t.port=42421
        with patch.object(self.t,'_broadcast_addresses',return_value={'127.0.0.1'}):self.t._broadcast(self.t.store.group())
        h=json.loads(datagram_decrypt(sock.packet,self.mid,base64.b64decode(self.t.store.group()['key'])));self.assertEqual(h['pli'],dict(v=1,seq='1',state='off'));self.assertLessEqual(len(sock.packet),1200);self.assertEqual(pli.Registry(self.t.store.root).off(self.hub.device)['seq'],'2')
        self.t.udp=None
    def test_capacity(self):
        with patch.object(pli,'LIMIT',1):
            self.send(self.hello());h=self.hello();h['origin']='new';self.send(h);self.assertEqual(len([p for p in self.t.pli_snapshot('a')['positions'] if 'lat' in p]),1);self.assertIn('capacity',self.reg.error)
    def test_background_udp_without_browser(self):
        import socket,threading
        listener=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);listener.bind(('127.0.0.1',0));listener.settimeout(.1)
        self.hub.udp=listener;self.hub.running=True;worker=threading.Thread(target=self.hub._recv);worker.start()
        try:
            h=self.hello();key=base64.b64decode(self.t.store.group()['key']);packet=datagram_encrypt(self.mid,key,json.dumps(h).encode())
            with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as client:client.sendto(packet,listener.getsockname())
            for i in range(40):
                if self.t.pli_snapshot('fixture')['positions']:break
                time.sleep(.025)
            self.assertEqual(self.row()['status'],'current');self.assertEqual(self.t.store.heads(self.mid),[])
        finally:
            self.hub.running=False;worker.join(2);listener.close();self.hub.udp=None
    def test_lost_counter_lineage(self):
        self.reg.off(self.hub.device);self.reg.path.unlink()
        from token_mesh_v3_i006 import Membership
        reopened=Membership(self.t.store.root,self.hub.device)
        self.assertTrue(reopened.pli.counter_lost)
        with self.assertRaises(ValueError):reopened.pli.off(self.hub.device)
    def test_api_auth(self):
        self.send(self.hello())
        class H:
            headers={};def_placeholder=None
            def _tak_map_session(self):return {'username':'a'}
            def _send_json(self,p,code=200,headers=None):return p,code,headers
        h=H();ns={'_i005_mesh_authorized':lambda *a,**k:False,'_i635_user_key':lambda s:s['username']};self.assertIsNone(handle(h,ns,self.hub,'GET',PREFIX+'pli',{}));ns['_i005_mesh_authorized']=lambda *a,**k:True;r=handle(h,ns,self.hub,'GET',PREFIX+'pli',{});self.assertEqual(r[0]['memberships'][0]['positions'][0]['uid'],'fixture-eud');self.assertEqual(r[2]['Cache-Control'],'no-store')
if __name__=='__main__':unittest.main()
