from pathlib import Path
from unittest.mock import patch
import tempfile,uuid,time
from token_mesh_chat_relay_i015 import Relay,TEXT_TTL_MS
from token_mesh_chat_codec_i014 import keygen,key_record,sign,encrypt_direct,direct_id,fingerprint,public
from token_mesh_chat_account_i016 import Accounts

def test_signed_expiry_and_join_boundary():
    with tempfile.TemporaryDirectory() as t:
        now=int(time.time()*1000);mid=str(uuid.uuid4());root=Path(t)
        a,ae,b,be=[keygen() for _ in range(4)]
        ak=key_record(mid,'a','A',a,ae);bk=key_record(mid,'b','B',b,be)
        aid=ak['body']['endpointId'];bid=bk['body']['endpointId'];join=now-1000
        def message(seq,stamp,direct=False):
            h=dict(v=1,kind='msg',meshId=mid,endpointId=aid,seq=seq,createdAtMs=stamp,callsign='A',audience='direct' if direct else 'group',conversationId=direct_id(mid,aid,bid) if direct else 'm:'+mid,recipient=bid if direct else None)
            return encrypt_direct(h,'private',a,bk['body'],fingerprint(mid,public(b),public(be))) if direct else sign(dict(h,payload={'text':'group'}),a)
        def receipt(msg):return sign(dict(v=1,kind='receipt',meshId=mid,endpointId=bid,seq=1,createdAtMs=now,messageId=msg['id'],to=aid,status='read'),b)
        with patch('token_mesh_chat_relay_i015.time.time',return_value=now/1000):
            r=Relay(root,mid,join);assert r.admit(ak)==r.admit(bk)=='stored'
            assert r.admit(message(1,join-1),remote=True)=='rejected'
            assert r.admit(message(2,join-1,True),remote=True)=='rejected'
            assert r.admit(message(3,now-TEXT_TTL_MS),remote=False)=='rejected'
            active=message(4,now-TEXT_TTL_MS+1000);assert r.admit(active)=='stored'
            rr=receipt(active);assert r.admit(rr)=='stored'
            assert r.admit(message(5,join),remote=True)=='stored'
            dm=message(6,now-TEXT_TTL_MS+1000,True);assert r.admit(dm)=='stored'
            assert active['id'] in r.page('p',True)[1] and rr['id'] in r.priority_page('p2')[1]
        with patch('token_mesh_chat_relay_i015.time.time',return_value=(now+1000)/1000):
            assert r.wire_get(active['id']) is None and r.wire_get(dm['id']) is None and r.wire_get(rr['id']) is None
            assert active['id'] not in r.page('p3',True)[1];assert r.admit(active,remote=True)=='rejected'
            assert r.get(active['id']) is not None
        with patch('token_mesh_chat_relay_i015.time.time',return_value=now/1000):
            r=Relay(root,mid,join);assert r.wire_get(active['id']) is None;assert r.wire_get(ak['id']) is not None

def test_retained_local_history_and_no_starvation():
    with tempfile.TemporaryDirectory() as t:
        now=int(time.time());mid=str(uuid.uuid4());r=Relay(Path(t),mid);a=Accounts(r,'origin');a.view('a','A');a.view('b','B')
        ids=[a.send('a','A',str(i),None,str(uuid.uuid4())) for i in range(20)]
        first=r.priority_page('rejecting')[1];second=r.priority_page('rejecting')[1]
        assert set(ids[:12])<=set(first) and set(ids[12:])<=set(second)
        a.tick();assert len(a.view('b','B')['messages'])==20
        with patch('token_mesh_chat_relay_i015.time.time',return_value=now+31*86400):
            assert all(r.wire_get(i) is None for i in ids)
            assert len(a.view('b','B')['messages'])==20
