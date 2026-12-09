"""Independent i012 source peer, not a simulated capabilities flag. Supply extracted i012 directory."""
import tempfile,subprocess,sys,os,json,uuid
from pathlib import Path
from token_mesh_i660 import MeshStore
from token_mesh_v3_i006 import Hub,invitation
old=str(Path(sys.argv[1]).resolve())
server='''import sys,socket,json
from pathlib import Path
from token_mesh_i660 import MeshStore
from token_mesh_v3_i006 import Hub
r=Path(sys.argv[1]);h=Hub(r/'old',MeshStore(r/'old-legacy'));mid=h.join(sys.argv[2])['meshId'];t=h.get(mid);t.store.local('POINT','old-point',b'<event uid="old-point" type="a-f-G"><point lat="1" lon="2"/><detail/></event>');s=socket.socket();s.bind(('127.0.0.1',0));s.listen(1);s.settimeout(10);print(json.dumps(dict(uid=t.store.device_uid(),port=s.getsockname()[1])),flush=True);c,a=s.accept();t._server_session(c,a,mid);print(json.dumps(dict(success=bool(t.last_success),heads=[x['operation']['uid'] for x in t.store.heads(mid)])),flush=True);s.close();h.stop()
'''
with tempfile.TemporaryDirectory() as d:
 root=Path(d);h=Hub(root/'new',MeshStore(root/'new-legacy'));mid=h.create('compat')['meshId'];t=h.get(mid);t.store.local('POINT','new-point',b'<event uid="new-point" type="a-f-G"><point lat="1" lon="2"/><detail/></event>');p=subprocess.Popen([sys.executable,'-c',server,d,invitation(t.store.group())],cwd=old,env=dict(os.environ,PYTHONPATH=old,PYTHONDONTWRITEBYTECODE='1'),stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
 try:
  peer=json.loads(p.stdout.readline());peer['address']='127.0.0.1';t._client_session(peer,t.store.group(),mid,(peer['uid'],mid));out,err=p.communicate(timeout=30);assert p.returncode==0,err;result=json.loads(out);assert result['success'] and set(result['heads'])=={'old-point','new-point'},result;assert t.last_success,t.last_error;assert {x['operation']['uid'] for x in t.store.heads(mid)}=={'old-point','new-point'};print('PASS independent i012 peer: real encrypted bidirectional native point exchange, no Chat/v6 capability offer')
 finally:
  if p.poll() is None:p.kill();p.wait()
  h.stop()
