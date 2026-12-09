from pathlib import Path
import os,re,json,io,tempfile
from urllib.parse import urlparse
class Handler:
 def do_GET(self):pass
 def do_POST(self):pass
 def _tak_map_session(self):return self.key
 def _send_json(self,result,code=200,headers=None):self.result=result;self.status=code;return result
 def __init__(self,key,body=None):
  self.key=key;raw=json.dumps(body).encode() if body is not None else b'';self.headers={'Content-Length':str(len(raw))};self.rfile=io.BytesIO(raw)
with tempfile.TemporaryDirectory() as d:
 DATA_DIR=Path(d);TAK_MAP_HTML='tak-map-range-rings-i669.js?v=i048 tak-map-terrain-overlook-i037.js?v=i048';_i005_mesh_authorized=lambda h,mutation: bool(h.key);_i016_chat_identity=lambda key:(key,'test');_tak_existing_local_object_id=lambda f:f['uid'];promoted=[];_selected_local_data_features=lambda ids:[f for f in promoted if f['uid'] in ids]
 source=(Path(__file__).resolve().parents[1]/'tak_dashboard.py').read_text();start=source.index('# i048 immediate private temporary Range Rings persistence hotfix.');end=source.index("if __name__=='__main__':\n    import threading as _threading_i655",start);exec(source[start:end])
 def req(k,body=None):
  h=Handler(k,body);_rrhf_handler(h,body is not None);return h.status,h.result
 a='a'*64;b='b'*64;uid='local-'+'c'*32
 ring=dict(id=uid,name='Test',center=dict(lat=34,lon=-118),interval=2,units='km',count=3,style='solid',color='#85cefa',opacity=.85,width=1.7,labels=True,labelPositions=['N'])
 assert req(a)[1]['sets']==[]
 assert req(a,dict(revision=0,sets=[ring]))[0]==200
 assert req(a)[1]['sets'][0]['remember'] is True
 assert req(b)[1]['sets']==[]
 assert req(a,dict(revision=0,sets=[]))[0]==409
 assert req(a,dict(revision=1,sets=[dict(ring,count=21)]))[0]==400
 assert req(a)[1]['sets'][0]['count']==3
 assert req(a,dict(revision=1,sets=[dict(ring,name='Edited')]))[0]==200
 # disk read is not a cache; check fresh namespace from actual stored bytes
 assert json.loads(_rrhf_path(a).read_text())['sets'][0]['name']=='Edited'
 assert _rrhf_path(a).stat().st_mode & 0o777==0o600
 promoted.append(dict(uid=uid,range_rings=True));assert req(a)[1]==dict(ok=True,revision=3,sets=[])
 promoted.clear();assert req(a,dict(revision=3,sets=[ring]))[0]==200
 assert req(a,dict(revision=4,sets=[]))[0]==200 and req(a)[1]['sets']==[]
 print('PASS private store create, reload from disk, account isolation, conflicts, validation, edit, permissions, promotion recovery, deletion')
