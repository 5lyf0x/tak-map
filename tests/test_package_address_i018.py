"""Portable source package audit, includes historical assets and binary bytes."""
import re,sys,json,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class PackageAddressTests(unittest.TestCase):
 def test_private_literals(self):
  pattern=re.compile(rb'(?<![\d.])(?:10\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}|192\.168\.[0-9]{1,3}\.[0-9]{1,3}|172\.(?:1[6-9]|2[0-9]|3[01])\.[0-9]{1,3}\.[0-9]{1,3})(?![\d.])')
  bad=[]
  for p in ROOT.rglob('*'):
   if p.is_file() and p.name!='SHA256SUMS' and '__pycache__' not in p.parts and pattern.search(p.read_bytes()):bad.append(str(p.relative_to(ROOT)))
  self.assertEqual(bad,[])
 def test_installer_no_default_and_preserve_explicit_state(self):
  s=(ROOT/'install.sh').read_text();self.assertNotIn('DEFAULT_OTS_IP=',s);self.assertNotIn('Bootstrapping OpenTAKServer hostname/TLS mapping',s)
  self.assertIn("_I630_DEFAULT_OTS_SERVER = ''",(ROOT/'tak_dashboard.py').read_text())
  code=s.split("<<'PYOTSSTATE'\n",1)[1].split('\nPYOTSSTATE',1)[0]
  with tempfile.TemporaryDirectory() as work:
   p=Path(work)/'ots_connection.json'
   def run():return subprocess.run([sys.executable,'-c',code,str(p)]).returncode
   self.assertEqual(run(),0)
   for value,expected in [({},0),({'base_url':'https://example.invalid'},1),({'tls_server_name':'example.invalid'},1),([],1)]:
    p.write_text(json.dumps(value));self.assertEqual(run(),expected)
   p.write_text('{bad');self.assertEqual(run(),1)
if __name__=='__main__':unittest.main()
