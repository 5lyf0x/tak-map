#!/usr/bin/env python3
"""i008 identity and projection regressions; isolated temporary data."""
import base64,json,tempfile,time,unittest,uuid
from pathlib import Path
from token_mesh_i660 import MeshStore
from token_mesh_v3_i006 import Hub,Membership,metadata
from token_mesh_api_i006 import projection
from token_mesh_wire_i660 import datagram_encrypt

class Test(unittest.TestCase):
 def test_identity_and_projection(self):
  with tempfile.TemporaryDirectory() as root:
   p=Path(root);a=Hub(p/'a',MeshStore(p/'la'));b=Hub(p/'b',MeshStore(p/'lb'))
   try:
    info=a.create('Test');mid=info['meshId'];b.join(info['invite']);ta=a.get(mid);tb=b.get(mid);sa=ta.store;sb=tb.store
    uid=str(uuid.uuid4());raw=f'<event uid="{uid}" type="a-f-G-U-C-I"><point lat="34" lon="-118"/><detail><contact callsign="Object name"/><__milsym sidc="SFGPUCI--------"/><meshAuthor app="Incorrect" callsign="Other creator" origin="other"/></detail></event>'.encode()
    op=sb.local('POINT',uid,raw)['operation'];sa.receive(op,raw)
    self.assertEqual(sa.journal()['entries'][0]['symbol']['callsign'],'')
    now=int(time.time()*1000);g=sa.group();peer=sb.device_uid();hello=dict(type='TOKEN_HELLO',v=3,groupId=mid,origin=peer,callsign='EUD-01',directPeerPort=42421,sentAt=now)
    packet=datagram_encrypt(mid,base64.b64decode(g['key']),json.dumps(hello).encode());ta.accept_hello(packet,('127.0.0.1',42420));sa.remember_peer(peer,'Stale',seen=now-1000)
    reopened=Membership(sa.root,sa.device);row=reopened.journal(search='EUD-01')['entries'][0];self.assertEqual(row['symbol']['callsign'],'EUD-01');self.assertEqual(row['symbol']['app'],'');self.assertEqual(row['symbol']['sidc'],'SFGPUCI--------');self.assertEqual(row['symbol']['identitySource'],'last-known-peer');self.assertEqual(row['origin'],peer)
    diag=[];objects=projection(ta,diag);self.assertEqual(objects[0]['coords'],[[34.,-118.]]);self.assertEqual(diag[0]['projected'],1)
    sa.hide('POINT',uid);diag=[];self.assertEqual(projection(ta,diag),[]);self.assertEqual(diag[0]['hidden'],1)
    uid2=str(uuid.uuid4());bad=f'<event uid="{uid2}" type="u-d-p"><point lat="34" lon="-118"/><detail/></event>'.encode();sa.local('AREA',uid2,bad);diag=[];self.assertEqual(projection(ta,diag),[]);self.assertEqual(diag[0]['projectionErrors'],1);self.assertEqual(diag[0]['errors'][0]['uid'],uid2)
    self.assertEqual(sa.journal(search='EUD-01')['total'],1);self.assertEqual(sa.journal()['entries'][0]['symbol']['app'],'TAK Map')
    self.assertEqual(metadata(b'<event type="a-f-G"><detail><usericon iconsetPath="abc/def.png"/></detail></event>')['iconsetpath'],'abc/def.png')
   finally:a.stop();b.stop()
if __name__=='__main__':unittest.main()
