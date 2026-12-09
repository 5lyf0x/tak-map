import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from token_mesh_i660 import MeshStore
from token_mesh_v3_i006 import Hub

class I021PeerTests(unittest.TestCase):
    def test_peer_concurrency_and_rate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); hub=Hub(root/'v3',MeshStore(root/'state'))
            try:
                with patch('token_mesh_v3_i006.time.monotonic',return_value=100):
                    self.assertTrue(hub.admit_authenticated('peer','a'))
                    self.assertFalse(hub.admit_authenticated('peer','a'))
                    for mid in ('b','c','d'): self.assertTrue(hub.admit_authenticated('peer',mid))
                    self.assertFalse(hub.admit_authenticated('peer','e'))
                    self.assertTrue(hub.admit_authenticated('other','a'))
                    for mid in ('a','b','c','d'): hub.release_authenticated('peer',mid)
                    for _ in range(11):
                        self.assertTrue(hub.admit_authenticated('peer','a')); hub.release_authenticated('peer','a')
                    self.assertFalse(hub.admit_authenticated('peer','a'))
                with patch('token_mesh_v3_i006.time.monotonic',return_value=101):
                    self.assertTrue(hub.admit_authenticated('peer','a'))
                    hub.release_authenticated('peer','a'); hub.release_authenticated('other','a')
                    self.assertFalse(hub.auth_sessions)
            finally: hub.stop()
    def test_style_opacity_preserves_alpha(self):
        from token_mesh_properties_i007 import patch as edit, parse
        from token_mesh_api_i006 import native_editor_delta
        raw=b'<event uid="area-a" type="u-d-f"><point lat="1" lon="2" hae="0"/><detail><strokeColor value="1073807104"/><fillColor value="0"/><link point="1,2"/><link point="1.1,2"/><link point="1.1,2.1"/></detail></event>'
        recolor=edit(raw,'AREA',{'stroke':'#0000ff'})
        p=parse(recolor,'AREA')['properties'];self.assertEqual(p['stroke'],'#0000ff');self.assertAlmostEqual(p['strokeOpacity'],64/255)
        new=edit(raw,'AREA',{'strokeOpacity':0})
        p=parse(native_editor_delta(raw,new,raw,'AREA'),'AREA')['properties'];self.assertEqual(p['strokeOpacity'],0)
