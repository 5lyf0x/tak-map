import uuid,tempfile,time
from pathlib import Path
from unittest.mock import patch
from token_mesh_chat_account_i016 import Accounts
from token_mesh_chat_relay_i015 import Relay

def test_signed_order_clock_rollback_and_cursor():
    with tempfile.TemporaryDirectory() as t:
        a=Accounts(Relay(Path(t),str(uuid.uuid4())),'origin')
        a.view('a','Alice');a.view('b','Bob')
        ids=[]
        # Use real signed messages, including same timestamp and clock rollback.
        now=int(time.time())
        for n,ts in enumerate([now,now,now-10,now+1]):
            with patch('token_mesh_chat_account_i016.time.time',return_value=ts):ids.append(a.send('a','Alice',str(n),None,str(uuid.uuid4())))
        a.tick(); rows=a.view('b','Bob')['messages'];assert [x['id'] for x in rows]==ids
        latest=a.view('b','Bob',limit=2);assert [x['id'] for x in latest['messages']]==ids[2:]
        older=a.view('b','Bob',before=latest['nextCursor'],limit=2);assert [x['id'] for x in older['messages']]==ids[:2]

def test_priority_oldest_text_and_independent_peer():
    with tempfile.TemporaryDirectory() as t:
        r=Relay(Path(t),str(uuid.uuid4()));a=Accounts(r,'origin');a.view('a','Alice');a.view('b','Bob')
        ids=[a.send('a','Alice',str(i),None,str(uuid.uuid4())) for i in range(20)]
        page=r.priority_page('one')[1];assert set(ids[:12])<=set(page);assert not set(ids[12:])&set(page)
        r.priority_ack('one',page);assert set(ids[12:])<=set(r.priority_page('one')[1]);assert set(ids[:12])<=set(r.priority_page('two')[1])
