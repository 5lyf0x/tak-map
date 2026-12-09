import base64,copy,hashlib,io,os,socket,tempfile,threading,time,unittest,uuid
from pathlib import Path
from token_mesh_v6_i013 import *
from token_mesh_i660 import MeshStore
from token_mesh_v3_i006 import Hub, MODEL, invitation
from token_mesh_api_i006 import projection,handle,PREFIX
from token_mesh_wire_i660 import datagram_encrypt
class Frames:
 def __init__(self,frames=()):self.frames=list(frames)
 def send(self,f):self.frames.append(f)
 def recv(self):
  if not self.frames:raise EOFError('missing frame')
  return self.frames.pop(0)
class V6Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);root=Path(self.tmp.name)
  self.a=Hub(root/'a',MeshStore(root/'la'));self.b=Hub(root/'b',MeshStore(root/'lb'));self.addCleanup(self.a.stop);self.addCleanup(self.b.stop)
  self.mid=self.a.create('Fixture')['meshId'];self.at=self.a.get(self.mid);self.b.join(invitation(self.at.store.group()));self.bt=self.b.get(self.mid)
 def summary(self,n):
  return dict(type='SUMMARY',highWater={'fixture':n},heads=[dict(missionId=self.mid,kind='POINT',uid='测试-'+str(i),origin='fixture',opId=str(uuid.uuid4()),hash='0'*64,rev=i,tombstone=False,baseline=False,repair=False) for i in range(n)])
 def test_inventory(self):
  for n in (0,1,670,5000,10000):
   summary=self.summary(n);ch=Frames();send_summary(ch,summary,CAPABILITIES);self.assertTrue(all(len(encoded(x))<=PAGE_TARGET for x in ch.frames));self.assertEqual(receive_summary(ch,self.mid,CAPABILITIES),summary)
  with self.assertRaises(ValueError):send_summary(Frames(),self.summary(5000),{})
 def test_bad_pages(self):
  ps=list(pages(self.summary(670)))
  for change in ('duplicate','missing','order','count','foreign','final'):
   p=copy.deepcopy(ps)
   if change=='duplicate':p[1]['heads'][0]=p[0]['heads'][0]
   elif change=='missing':p=p[:-1]
   elif change=='order':p[1]['pageIndex']=9
   elif change=='count':p[1]['headCount']+=1
   elif change=='foreign':p[0]['heads'][0]['missionId']=str(uuid.uuid4())
   else:p[0]['final']=True
   with self.assertRaises((ValueError,EOFError)):receive_summary(Frames(p),self.mid,CAPABILITIES)
 def test_caps_and_chunks(self):
  self.assertEqual(negotiated({'summaryPaging':1},{'summaryPaging':1}),{'summaryPaging':1});self.assertEqual(legacy_limit({'summaryPaging':1}),LEGACY_PAYLOAD);self.assertEqual(legacy_limit({'maxPayloadBytes':MAX_PAYLOAD}),MAX_PAYLOAD)
  with self.assertRaises(ValueError):negotiated({},CAPABILITIES)
  for n in (0,1,49151,49152,49153):
   data=b'x'*n;m=dict(opId=str(uuid.uuid4()),payloadSize=n,payloadHash=hashlib.sha256(data).hexdigest());c=Frames();send_payload(c,m,io.BytesIO(data),MAX_PAYLOAD);r=PayloadReader(m,MAX_PAYLOAD,io.BytesIO());self.assertEqual(c.recv()['type'],'OP_META')
   while len(c.frames)>1:r.chunk(c.recv())
   r.end(c.recv())
  for n in (LEGACY_PAYLOAD,LEGACY_PAYLOAD+1,128*1024**2,256*1024**2,MAX_PAYLOAD,MAX_PAYLOAD+1):
   meta={'payloadSize':n,'payloadHash':'0'*64}
   for lim in (LEGACY_PAYLOAD,MAX_PAYLOAD):
    if n<=lim:self.assertEqual(payload_size(meta,lim),n)
    else:
     with self.assertRaises(ValueError):payload_size(meta,lim)
  m=dict(opId=str(uuid.uuid4()),payloadSize=1,payloadHash=hashlib.sha256(b'x').hexdigest());r=PayloadReader(m,MAX_PAYLOAD)
  for frame in ({'index':True,'data':'eA=='},{'index':0,'data':''},{'index':0,'data':'eHg='}):
   with self.assertRaises(ValueError):r.chunk(frame)
 def test_snapshot_cutoff(self):
  s=self.at.store
  def point(uid):return f'<event uid="{uid}" type="a-f-G"><point lat="0" lon="0"/><detail/></event>'.encode()
  s.local('POINT','first',point('first'));snap=s.summary(self.mid);s.local('POINT','later',point('later'));self.assertEqual([r['uid'] for r in s.operations_for_peer(self.mid,dict(type='SUMMARY',heads=[],highWater={}))],['first']);self.assertEqual(len(snap['heads']),1);self.assertEqual(len(s.summary(self.mid)['heads']),2)
 def connect(self,peer_caps=CAPABILITIES):
  listen=socket.socket();listen.bind(('127.0.0.1',0));listen.listen(1);listen.settimeout(10)
  def server():
   with listen:
    conn,addr=listen.accept();conn.settimeout(20);self.bt._server_session(conn,addr,self.mid)
  t=threading.Thread(target=server,daemon=True);t.start();p=dict(uid=self.bt.store.device_uid(),address='127.0.0.1',port=listen.getsockname()[1],objectSync=peer_caps);self.at._client_session(p,self.at.store.group(),self.mid,(p['uid'],self.mid));t.join(20);self.assertFalse(t.is_alive());self.assertIsNotNone(self.at.last_success,(self.at.last_error,self.bt.last_error))
 @__import__('contextlib').contextmanager
 def explicit_download(self,op):
  listen=socket.socket();listen.bind(('127.0.0.1',0));listen.listen(1);listen.settimeout(10)
  def server():
   with listen:
    conn,addr=listen.accept();conn.settimeout(30);self.at._server_session(conn,addr,self.mid)
  t=threading.Thread(target=server,daemon=True);t.start();uid=self.at.store.device_uid();self.bt.peers[uid]=dict(uid=uid,address='127.0.0.1',port=listen.getsockname()[1])
  try:
   with self.bt.open_selected_file(op) as f:yield f
  finally:
   listen.close();t.join(30);self.assertFalse(t.is_alive())
 def test_stream_transfer(self):
  size=int(os.environ.get('TAK_MESH_TEST_BYTES',str(33*1024**2+1)));chunk=bytes(range(256))*4096;digest=hashlib.sha256();s=self.at.store
  with tempfile.TemporaryFile(dir=s.root) as f:
   left=size
   while left:
    data=chunk[:min(left,len(chunk))];f.write(data);digest.update(data);left-=len(data)
   op=dict(missionId=self.mid,missionName='Fixture',serverIdentity='token-mesh:'+self.mid,origin=s.device_uid(),kind='FILE',uid='example.bin',opId=str(uuid.uuid4()),type='ADD',seq=1,rev=1,created=int(time.time()*1000),payloadSize=size,payloadHash=digest.hexdigest(),baseline=False,repair=False,baseFp='',resultFp='');self.assertTrue(s.receive_stream(op,f)['winner'])
  self.connect();self.assertEqual(self.bt.store.catalog_heads(self.mid)[op['uid']]['payloadSize'],size);self.assertEqual(self.bt.store.heads(self.mid),[])
  with self.explicit_download(op) as f:
   d=hashlib.sha256();n=0
   while data:=f.read(1024*1024):d.update(data);n+=len(data)
  self.assertEqual((d.hexdigest(),n),(digest.hexdigest(),size));self.assertIsNone(self.bt.store.payload_for_operation(op['opId']));self.assertEqual(projection(self.bt),[]);self.assertEqual(self.bt.store.water(self.mid).get(s.device_uid(),0),0)
  class H:
   headers={}
   def _send_json(self,data,code=200,headers=None):return data,code
  self.assertEqual(handle(H(),{'_i005_mesh_authorized':lambda *a,**k:True},self.b,'GET',PREFIX+'files',{'meshId':[self.mid]})[0]['files'][0]['size'],size)
  print(f'ACTUAL ENCRYPTED LOOPBACK FILE {size} bytes, sha256 {digest.hexdigest()}',flush=True)
 def test_weather_and_pli(self):
  s=self.at.store;s.set_weather_only(True)
  with self.assertRaises(ValueError):s.local('POINT','p',b'')
  self.assertEqual(self.at.pli_snapshot('a')['positions'],[])
  h=dict(type='TOKEN_HELLO',v=3,groupId=self.mid,origin='peer',callsign='peer',team='Cyan',directPeerPort=42421,instanceId='x',sentAt=int(time.time()*1000),meshModel=MODEL,objectSync=CAPABILITIES,pli={'v':1,'seq':'1','state':'valid','fixTime':int(time.time()*1000),'lat':1,'lon':2});self.at.accept_hello(datagram_encrypt(self.mid,base64.b64decode(s.group()['key']),encoded(h)),('127.0.0.1',42421));self.assertEqual(self.at.peers['peer']['objectSync'],CAPABILITIES);self.assertEqual(self.at.pli_snapshot('a')['positions'],[]);self.assertTrue(self.a.status()['memberships'][0]['weatherOnly']);self.assertTrue(type(s)(s.root,s.device_uid()).weather_only())
if __name__=='__main__':unittest.main()
