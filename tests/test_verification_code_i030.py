"""Compare actual JavaScript display helper against independent RFC 4648 vectors."""
from pathlib import Path
import base64,hashlib,json,re,subprocess

def test_code_vectors():
    js=(Path(__file__).resolve().parents[1]/'assets/tak-map-chat-i016.js').read_text();func=re.search(r'function shortCode\(fp\)\{[^\n]+\}',js).group(0)
    fps=['0'*64,'f'*64,'0123456789'+'a'*54]+[hashlib.sha256(str(i).encode()).hexdigest() for i in range(128)]
    result=json.loads(subprocess.check_output(['node','-e',func+'; console.log(JSON.stringify('+json.dumps(fps+['invalid'])+'.map(shortCode)))'],text=True));expected=[base64.b32encode(bytes.fromhex(fp[:10])).decode() for fp in fps];assert result==[x[:4]+'-'+x[4:] for x in expected]+['']
