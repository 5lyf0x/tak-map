import socket,threading,uuid,tempfile,time
from pathlib import Path
from token_mesh_i660 import MeshStore
from token_mesh_v3_i006 import Hub
from token_mesh_chat_relay_i015 import Relay,Exchange
from token_mesh_chat_account_i016 import Accounts
from token_mesh_chat_codec_i014 import keygen,key_record,sign
from token_mesh_wire_i660 import client_handshake
from unittest.mock import patch

def test_async_admission_and_read_recovery():
    with tempfile.TemporaryDirectory() as t:
        root=Path(t);mid=str(uuid.uuid4());r=Relay(root,mid);a=Accounts(r,'origin');alice=a.view('a','Alice');a.view('b','Bob');req=str(uuid.uuid4())
        with patch.object(a,'flush',side_effect=AssertionError('sync must not occur in admission')):
            rid=a.send('a','Alice','hello',None,req,immediate=False)
            assert a.send('a','Alice','hello',None,req,immediate=False)==rid
            rows=a.view('a','Alice',fast=True)['messages'];assert len(rows)==1 and rows[0]['requestId']==req and rows[0]['status']=='Pending'
            assert not r.get(rid)
        a=Accounts(Relay(root,mid),'origin');a.tick();a.tick();assert a.view('b','Bob',fast=True)['messages'][0]['id']==rid
        with patch.object(a,'flush',side_effect=AssertionError('read admission must not flush')):
            a.read_many('b',[rid],'m:'+mid,immediate=False)
            assert a.view('b','Bob',fast=True)['messages'][0]['read']
        a=Accounts(Relay(root,mid),'origin');a.tick();assert a.view('a','Alice',fast=True)['messages'][0]['readCount']==1

def test_priority_over_existing_authenticated_listener():
    with tempfile.TemporaryDirectory() as t:
        root=Path(t);a=Hub(root/'a',MeshStore(root/'al'));b=Hub(root/'b',MeshStore(root/'bl'))
        try:
            mid=a.create('Priority')['meshId'];ta=a.get(mid);group=ta.store.group();b.enroll(group);tb=b.get(mid)
            aa=ta.accounts();bb=tb.accounts();aa.view('a','Alice');bb.view('b','Bob');rid=aa.send('a','Alice','priority test',None,str(uuid.uuid4()));assert ta.chat_relay.get(rid)
            # Exercise the real server dispatch and client handshake on a local TCP socket.
            with socket.socket() as server:
                server.bind(('127.0.0.1',0));server.listen(4);server.settimeout(5)
                peer={'uid':tb.store.device_uid(),'address':'127.0.0.1','port':server.getsockname()[1]}
                for _ in range(3):
                    errors=[]
                    def worker():
                        try:
                            s,addr=server.accept();s.settimeout(5);tb._server_session(s,addr,mid)
                        except Exception as e:errors.append(e)
                    thread=threading.Thread(target=worker);thread.start();ta.priority_session(peer,group);thread.join(7);assert not errors and not thread.is_alive(),errors
                assert tb.chat_relay.get(rid) and ta.chat_relay.acked(rid)
                assert rid not in ta.chat_relay.priority_page(peer['uid'])[1]
                assert rid in ta.chat_relay.priority_page('another-peer')[1]
                assert rid in ta.chat_relay.page('legacy',False)[1]
                bb.tick();assert bb.view('b','Bob',fast=True)['messages'][0]['id']==rid;bb.read_many('b',[rid],immediate=False);bb.tick()
                for _ in range(2):
                    thread=threading.Thread(target=worker);thread.start();ta.priority_session(peer,group);thread.join(7);assert not errors and not thread.is_alive(),errors
                aa.tick();assert aa.view('a','Alice',fast=True)['messages'][0]['readCount']==1
        finally:a.stop();b.stop()

def test_priority_inventory_budget():
    with tempfile.TemporaryDirectory() as t:
        mid=str(uuid.uuid4());r=Relay(Path(t),mid);a=Accounts(r,'origin');a.view('a','Alice');a.view('b','Bob')
        for i in range(15):a.send('a','Alice',str(i),None,str(uuid.uuid4()))
        a.tick();rows=a.view('b','Bob')['messages'];a.read_many('b',[x['id'] for x in rows]);page=r.priority_page('peer')[1];kinds=[r.get(i)['body']['kind'] for i in page]
        assert len(page)<=32 and 'receipt' in kinds and 'msg' in kinds and 'key' in kinds
        r.priority_ack('peer',page);assert not set(page)&set(r.priority_page('peer')[1])
        assert set(page)<=set(r.priority_page('another-peer')[1])
