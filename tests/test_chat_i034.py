import tempfile,uuid,threading
from pathlib import Path
from types import SimpleNamespace
from token_mesh_api_i006 import handle,PREFIX
from token_mesh_chat_account_i016 import Accounts
from token_mesh_chat_relay_i015 import Relay
from token_mesh_chat_codec_i014 import direct_id

def test_read_api_requires_current_scope_and_visible_confirmation():
    with tempfile.TemporaryDirectory() as tmp:
        mid=str(uuid.uuid4()); a=Accounts(Relay(Path(tmp),mid),'origin'); alice=a.view('a','Alice');bob=a.view('b','Bob')
        a.trust('a',bob['endpointId'],bob['fingerprint']);a.trust('b',alice['endpointId'],alice['fingerprint'])
        private=a.send('a','Alice','Private',bob['endpointId'],str(uuid.uuid4()));group=a.send('a','Alice','Group',None,str(uuid.uuid4()));a.tick()
        cid=direct_id(mid,alice['endpointId'],bob['endpointId']); room='m:'+mid
        t=SimpleNamespace(store=SimpleNamespace(lock=threading.RLock()),accounts=lambda:a,request_sync=lambda:None)
        hub=SimpleNamespace(get=lambda m:t,wakeup=threading.Event())
        class H:
            headers={'Content-Length':'100'}
            def _tak_map_session(self):return {'user':'b'}
            def _send_json(self,d,status=200,**kw):return status,d
        h=H();ns={'_i005_mesh_authorized':lambda *a,**k:True,'_i016_chat_identity':lambda s:('b','Bob'),'_read_json_body':lambda h:h.payload}
        def post(p):
            h.payload={'meshId':mid,**p};return handle(h,ns,hub,'POST',PREFIX+'chat-read',{})[0]
        def status(rid):
            a.tick();return next(x for x in a.view('a','Alice')['messages'] if x['id']==rid)
        assert status(private)['status']=='Delivered' and status(group)['readCount']==0
        base={'ids':[private],'conversationId':cid,'ownFingerprint':bob['fingerprint']}; ev={'version':1,'viewId':'b'*32,'generation':1,'dwellMs':300}
        assert post({'id':private})==400
        assert post(base)==400
        assert post({**base,'visibility':{**ev,'dwellMs':299}})==400
        assert post({**base,'ownFingerprint':'0'*64,'visibility':ev})==400
        assert post({**base,'conversationId':room,'visibility':ev})==200
        assert status(private)['status']=='Delivered'
        assert post({**base,'visibility':ev})==200
        assert status(private)['status']=='Read' and status(group)['readCount']==0
        assert post({**base,'ids':[group],'conversationId':room,'visibility':ev})==200
        assert status(group)['knownRead']==1 and status(group)['roomStatus']=='Sent'
