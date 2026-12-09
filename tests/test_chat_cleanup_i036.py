import time,uuid,tempfile,socket,threading
from pathlib import Path
from unittest.mock import patch
from token_mesh_chat_account_i016 import Accounts
from token_mesh_chat_relay_i015 import Relay,TEXT_TTL_MS
from token_mesh_chat_codec_i014 import sign
from token_mesh_i660 import MeshStore
from token_mesh_v3_i006 import Hub

def test_cleanup_preserves_local_history_receipts_callsign_and_sequence():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);mid=str(uuid.uuid4());r=Relay(root,mid);a=Accounts(r,'origin');a.view('a','A');a.view('b','B');a.announce_callsign('a','Alpha');rid=a.send('a','Alpha','hello',None,str(uuid.uuid4()));a.tick();a.read('b',rid);a.tick();r.acknowledge([rid]);before=a.view('a','Alpha',fast=True)['messages'][0];assert before['readCount']==1
        with r._db() as d:
            used=r.limits()['used'];high=d.execute('SELECT max(rowid) FROM records').fetchone()[0];raw=r.get(rid);eid=raw['body']['endpointId']
        future=time.time()+31*86400
        with patch('token_mesh_chat_relay_i015.time.time',return_value=future):
            assert r.cleanup_expired()>0
            assert r.get(rid) is None and not r.eligible(rid) and r.admit(raw)=='rejected';assert r.limits()['used']<used
            r=Relay(root,mid);a=Accounts(r,'origin');v=a.view('a','Alpha',fast=True)['messages'][0];assert v['text']=='hello' and v['status']=='Read' and v['readCount']==1
            assert a.view('b','B',fast=True)['messages'][0]['text']=='hello'
            new=a.send('a','Alpha','next',None,str(uuid.uuid4()));a.tick();assert any(x['id']==new for x in a.view('b','B',fast=True)['messages'])
            with r._db() as d:assert d.execute('SELECT rowid FROM records WHERE id=?',(new,)).fetchone()[0]>high
            # Same sequence with a fresh timestamp and different content is still a fork.
            _,_,sk,_=a.identity('a');fork=sign(dict(raw['body'],createdAtMs=int(future*1000),payload={'text':'fork'}),sk);assert r.admit(fork)=='rejected'
        assert not r.eligible(rid)

def test_cutoff_filters_normal_priority_and_serving():
    with tempfile.TemporaryDirectory() as tmp:
        r=Relay(Path(tmp),str(uuid.uuid4()));a=Accounts(r,'o');a.view('a','A');a.view('b','B');old=a.send('a','A','old',None,str(uuid.uuid4()));a.tick();a.read('b',old);a.tick();cut=r.get(old)['body']['createdAtMs']+1
        time.sleep(.01);new=a.send('a','A','new',None,str(uuid.uuid4()));assert new in r.page('new',True,cut)[1] and old not in r.page('new',True,cut)[1]
        ids=r.priority_page('peer',cut)[1];assert new in ids and old not in ids;assert all(r.get(i)['body'].get('messageId')!=old for i in ids);assert r.wire_get(old,cut) is None;assert r.wire_get(old) is not None;assert old in r.page('legacy',True)[1]

def test_negotiated_priority_cutoff_actual_tcp():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);a=Hub(root/'a',MeshStore(root/'al'));b=Hub(root/'b',MeshStore(root/'bl'))
        try:
            mid=a.create('Field')['meshId'];ta=a.get(mid);group=ta.store.group();aa=ta.accounts();aa.view('a','A');old=aa.send('a','A','historical',None,str(uuid.uuid4()));time.sleep(.02);b.enroll(group);tb=b.get(mid);bb=tb.accounts();bb.view('b','B');new=aa.send('a','A','new',None,str(uuid.uuid4()));assert ta.chat_relay.get(old)['body']['createdAtMs']<tb.chat_relay.joined()
            with socket.socket() as server:
                server.bind(('127.0.0.1',0));server.listen(4);server.settimeout(5);peer={'uid':tb.store.device_uid(),'address':'127.0.0.1','port':server.getsockname()[1]}
                for _ in range(3):
                    errors=[]
                    def worker():
                        try:
                            s,addr=server.accept();s.settimeout(5);tb._server_session(s,addr,mid)
                        except Exception as e:errors.append(e)
                    thread=threading.Thread(target=worker);thread.start();ta.priority_session(peer,group);thread.join(7);assert not errors and not thread.is_alive(),errors
                assert tb.chat_relay.get(new) is not None and tb.chat_relay.get(old) is None
                with ta.chat_relay._db() as db:assert not db.execute('SELECT 1 FROM chat_offer_i035 WHERE peer=? AND id=?',(peer['uid'],old)).fetchone()
        finally:a.stop();b.stop()

def test_negotiated_regular_cutoff_actual_tcp():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);a=Hub(root/'a',MeshStore(root/'al'));b=Hub(root/'b',MeshStore(root/'bl'))
        try:
            mid=a.create('Field')['meshId'];ta=a.get(mid);group=ta.store.group();aa=ta.accounts();aa.view('a','A');old=aa.send('a','A','historical',None,str(uuid.uuid4()));time.sleep(.02);b.enroll(group);tb=b.get(mid);bb=tb.accounts();bb.view('b','B');new=aa.send('a','A','new',None,str(uuid.uuid4()))
            with socket.socket() as server:
                server.bind(('127.0.0.1',0));server.listen(4);server.settimeout(5);peer={'uid':tb.store.device_uid(),'address':'127.0.0.1','port':server.getsockname()[1],'chat':{'v':1}}
                errors=[]
                def worker():
                    try:
                        s,addr=server.accept();s.settimeout(5);tb._server_session(s,addr,mid)
                    except Exception as e:errors.append(e)
                with patch.object(ta.chat_relay,'page',wraps=ta.chat_relay.page) as offered:
                    thread=threading.Thread(target=worker);thread.start();ta._client_session(peer,group,mid,(peer['uid'],mid));thread.join(7);assert not errors and not thread.is_alive(),errors
                    assert offered.call_args.args[2]==tb.chat_relay.joined()
                assert tb.chat_relay.get(new) is not None and tb.chat_relay.get(old) is None
        finally:a.stop();b.stop()
