import tempfile,uuid,socket,threading
from pathlib import Path
from unittest.mock import patch
from token_mesh_chat_codec_i014 import keygen,key_record,sign,public,fingerprint,sha
from token_mesh_chat_account_i016 import Accounts
from token_mesh_chat_relay_i015 import Relay,Exchange

class Channel:
    def __init__(self,s):self.s=s;self.f=s.makefile('rwb');self.deadline=None
    def send(self,x):
        from token_mesh_chat_codec_i014 import canonical
        self.f.write(canonical(x)+b'\n');self.f.flush()
    def recv(self):
        import json
        return json.loads(self.f.readline())

def test_rename_without_message_and_history():
    with tempfile.TemporaryDirectory() as t:
        root=Path(t);mid=str(uuid.uuid4());relay=Relay(root,mid);a=Accounts(relay,'origin');alice=a.view('a','Old');bob=a.view('b','Bob');eid=alice['endpointId'];fp=alice['fingerprint'];a.trust('b',eid,fp)
        rid=a.send('a','Old','historic',None,str(uuid.uuid4()));a.announce_callsign('a','New');v=a.view('b','Bob');p=next(p for p in v['endpoints'] if p['endpointId']==eid)
        assert p['callsign']=='New' and p['verified'] and p['fingerprint']==fp and len(v['messages'])==1 and v['messages'][0]['callsign']=='Old'
        a.clear_history('b','m:'+mid);a=Accounts(Relay(root,mid),'origin');v=a.view('b','Bob');assert not v['messages'] and next(p for p in v['endpoints'] if p['endpointId']==eid)['callsign']=='New'
        a.announce_callsign('a','Old');assert next(p for p in a.view('b','Bob')['endpoints'] if p['endpointId']==eid)['callsign']=='Old'
        assert a.view('a','Old')['fingerprint']==fp

def test_signed_order_filter_and_forgery():
    with tempfile.TemporaryDirectory() as t:
        root=Path(t);mid=str(uuid.uuid4());relay=Relay(root,mid);a=Accounts(relay,'origin');a.view('b','Bob');k=keygen();e=keygen();key=key_record(mid,'peer','Initial',k,e);eid=key['body']['endpointId'];assert relay.admit(key)=='stored'
        def name(n,s):return sign(dict(v=1,kind='callsign',meshId=mid,endpointId=eid,seq=n,createdAtMs=200-n,callsign=s),k)
        latest=name(3,'Newest');older=name(1,'Old');assert relay.admit(latest)=='stored';assert relay.admit(older)=='stored';assert relay.admit(latest)=='duplicate'
        bad=name(4,'Forged');bad['sig']=latest['sig'];assert relay.admit(bad)=='rejected'
        msg=sign(dict(v=1,kind='msg',meshId=mid,endpointId=eid,seq=2,createdAtMs=999,callsign='Late message',audience='group',conversationId='m:'+mid,recipient=None,payload={'text':'late'}),k);assert relay.admit(msg)=='stored';v=a.view('b','Bob');assert next(p for p in v['endpoints'] if p['endpointId']==eid)['callsign']=='Newest';assert len(v['messages'])==1
        assert latest['id'] not in relay.page('legacy')[1] and msg['id'] in relay.page('legacy')[1];assert latest['id'] in relay.page('new',True)[1]

def test_deferred_announcement_and_legacy_session():
    with tempfile.TemporaryDirectory() as t:
        root=Path(t);mid=str(uuid.uuid4());(root/'a').mkdir();(root/'b').mkdir();r=Relay(root/'a',mid);s=Relay(root/'b',mid);a=Accounts(r,'a');a.view('a','Initial');orig=r.admit
        with patch.object(r,'admit',side_effect=lambda rec:'deferred' if rec['body']['kind']=='callsign' else orig(rec)):a.announce_callsign('a','Offline')
        a=Accounts(Relay(root/'a',mid),'a');a.tick();r=a.relay
        def run(enabled):
            errors=[];x,y=socket.socketpair();x.settimeout(5);y.settimeout(5)
            def half(sock,relay,client):
                try:Exchange(Channel(sock),relay,'peer',lambda:None,callsign_v1=enabled).run(client)
                except Exception as ex:errors.append(ex)
            th=threading.Thread(target=half,args=(x,r,True));th.start();half(y,s,False);th.join(7);x.close();y.close();assert not errors and not th.is_alive(),errors
        run(False);assert not any(s.get(i)['body']['kind']=='callsign' for i in s.page('inspect',True)[1]);run(True);run(True);ids=s.page('inspect',True)[1];assert any(s.get(i)['body'].get('callsign')=='Offline' for i in ids)
