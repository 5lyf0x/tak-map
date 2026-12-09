"""TMS Chat Profile 1 record/crypto primitives, NOT a runtime chat capability.
No network advertisement, key persistence, authorization, receipts or delivery state.
Callers must implement account-scoped trust, lifecycle and durable sequences before use.
"""
import base64,hashlib,json,re,os,uuid
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import ec,utils
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
N=0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
MAX_INT=9007199254740991
COMMON={'v','kind','meshId','endpointId'}
FIELDS={'key':COMMON|{'origin','callsign','signPub','encPub'},'msg':COMMON|{'seq','createdAtMs','callsign','audience','conversationId','recipient','payload'},'callsign':COMMON|{'seq','createdAtMs','callsign'},'receipt':COMMON|{'seq','createdAtMs','messageId','to','status'}}

def require(ok):
    if not ok:raise ValueError('Invalid Chat Profile 1 record')

def canonical(value):
    """RFC8785 subset: only safe nonnegative integers, Unicode scalar strings, JSON values."""
    def encode(x):
        if x is None:return 'null'
        if type(x) is bool:return 'true' if x else 'false'
        if type(x) is int:
            require(0<=x<=MAX_INT);return str(x)
        if type(x) is str:
            x.encode('utf-8',errors='strict');return json.dumps(x,ensure_ascii=False,separators=(',',':'))
        if type(x) is list:return '['+','.join(encode(y) for y in x)+']'
        if type(x) is dict:
            require(all(type(k) is str for k in x));return '{'+','.join(encode(k)+':'+encode(x[k]) for k in sorted(x,key=lambda k:k.encode('utf-16-be')))+'}'
        raise ValueError('Unsupported Chat JSON value')
    return encode(value).encode('utf-8')

def loads(raw):
    require(isinstance(raw,bytes) and len(raw)<=16384)
    def unique(pairs):
        result={}
        for k,v in pairs:
            require(k not in result);result[k]=v
        return result
    value=json.loads(raw.decode('utf-8'),object_pairs_hook=unique,parse_constant=lambda _:require(False));canonical(value);return value

def sha(raw):return hashlib.sha256(raw).hexdigest()
def b64(raw):return base64.b64encode(raw).decode('ascii')
def unb64(value,n=None,maxsize=16384):
    require(type(value) is str and len(value)<=((maxsize+2)//3)*4)
    data=base64.b64decode(value,validate=True);require(b64(data)==value and (n is None or len(data)==n) and len(data)<=maxsize);return data

def hexid(v):return type(v) is str and bool(re.fullmatch('[0-9a-f]{64}',v))
def meshbytes(mid):
    require(type(mid) is str and str(uuid.UUID(mid))==mid);return uuid.UUID(mid).bytes

def text(v,maximum=4096,nonempty=True):
    require(type(v) is str and (not nonempty or bool(v.strip())) and len(v.encode('utf-8'))<=maximum and all(ord(c)>=32 or c in '\n\t' for c in v));return v

def keygen():return ec.generate_private_key(ec.SECP256R1())
def public(key):
    if isinstance(key,ec.EllipticCurvePrivateKey):key=key.public_key()
    require(isinstance(key,ec.EllipticCurvePublicKey) and isinstance(key.curve,ec.SECP256R1));return key.public_bytes(serialization.Encoding.X962,serialization.PublicFormat.UncompressedPoint)
def point(raw):
    require(type(raw) is bytes and len(raw)==65 and raw[0]==4);return ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(),raw)
def fingerprint(mid,sign,enc):
    point(sign);point(enc);return sha(b'TMS5-FP\0'+meshbytes(mid)+sign+enc)
def direct_id(mid,a,b):
    meshbytes(mid);require(hexid(a) and hexid(b) and a!=b);return 'd:'+mid+':'+':'.join(sorted((a,b)))

def validate(body):
    require(type(body) is dict and type(body.get('v')) is int and body['v']==1 and body.get('kind') in FIELDS and set(body)==FIELDS[body['kind']]);canonical(body)
    mid=body['meshId'];meshbytes(mid);eid=body['endpointId'];require(hexid(eid));kind=body['kind']
    if kind=='key':
        text(body['origin'],128);text(body['callsign'],96)
        sign=unb64(body['signPub'],65);enc=unb64(body['encPub'],65);point(sign);point(enc);require(sha(sign)==eid and sign!=enc)
    else:
        require(type(body['seq']) is int and 1<=body['seq']<=MAX_INT and type(body['createdAtMs']) is int and 0<=body['createdAtMs']<=MAX_INT)
        if kind=='receipt':require(hexid(body['messageId']) and hexid(body['to']) and body['to']!=eid and body['status'] in ('delivered','read'))
        elif kind=='callsign':text(body['callsign'],96)
        else:
            text(body['callsign'],96);p=body['payload'];require(type(p) is dict)
            if body['audience']=='group':
                require(body['recipient'] is None and body['conversationId']=='m:'+mid and set(p)=={'text'});text(p['text'])
            elif body['audience']=='direct':
                require(body['conversationId']==direct_id(mid,eid,body['recipient']) and set(p)=={'epk','iv','ct'});point(unb64(p['epk'],65));unb64(p['iv'],12);ct=unb64(p['ct'],maxsize=4112);require(17<=len(ct)<=4112)
            else:require(False)
    return canonical(body)

def sign(body,key):
    raw=validate(body);require(sha(public(key))==body['endpointId']);r,s=utils.decode_dss_signature(key.sign(b'TMS5-SIGN\0'+raw,ec.ECDSA(hashes.SHA256())));s=min(s,N-s)
    return {'body':body,'id':sha(raw),'sig':b64(r.to_bytes(32,'big')+s.to_bytes(32,'big'))}

def verify(record,mid,pinned=None):
    require(type(record) is dict and set(record)=={'body','id','sig'} and len(canonical(record))<=16384);body=record['body'];raw=validate(body);require(body['meshId']==mid and record['id']==sha(raw));kind=body['kind']
    if kind=='key':
        pub=unb64(body['signPub'],65)
        if pinned is not None:require(pinned==body)
    else:
        require(type(pinned) is dict and pinned.get('kind')=='key' and pinned.get('meshId')==mid and pinned.get('endpointId')==body['endpointId']);validate(pinned);pub=unb64(pinned['signPub'],65)
    sig=unb64(record['sig'],64);r=int.from_bytes(sig[:32],'big');s=int.from_bytes(sig[32:],'big');require(1<=r<N and 1<=s<=N//2)
    point(pub).verify(utils.encode_dss_signature(r,s),b'TMS5-SIGN\0'+raw,ec.ECDSA(hashes.SHA256()));return body

def key_record(mid,origin,callsign,signkey,enckey):
    pub=public(signkey);return sign(dict(v=1,kind='key',meshId=mid,endpointId=sha(pub),origin=origin,callsign=callsign,signPub=b64(pub),encPub=b64(public(enckey))),signkey)

def _dm_key(private,other,mid,header,epk,recipient):
    header_bytes=canonical(header);shared=private.exchange(ec.ECDH(),point(other));require(len(shared)==32)
    suffix=header_bytes+epk+recipient
    key=HKDF(algorithm=hashes.SHA256(),length=32,salt=hashlib.sha256(b'TMS5-DM-SALT\0'+meshbytes(mid)).digest(),info=b'TMS5-DM-KEY\0'+suffix).derive(shared)
    return key,b'TMS5-DM-AAD\0'+suffix

def encrypt_direct(header,plaintext,signkey,recipient_key,verified_fingerprint):
    require(type(header) is dict and set(header)==FIELDS['msg']-{'payload'} and header['kind']=='msg' and header['audience']=='direct')
    text(plaintext);validate(recipient_key);mid=header['meshId'];require(recipient_key['kind']=='key' and recipient_key['meshId']==mid and recipient_key['endpointId']==header['recipient'])
    rpub=unb64(recipient_key['encPub'],65);require(verified_fingerprint==fingerprint(mid,unb64(recipient_key['signPub'],65),rpub));ep=keygen();epk=public(ep);iv=os.urandom(12);key,aad=_dm_key(ep,rpub,mid,header,epk,rpub)
    return sign(dict(header,payload={'epk':b64(epk),'iv':b64(iv),'ct':b64(AESGCM(key).encrypt(iv,plaintext.encode('utf-8'),aad))}),signkey)

def decrypt_direct(record,mid,sender_key,verified_fingerprint,recipient_key,recipient_private):
    body=verify(record,mid,sender_key);require(body['kind']=='msg' and body['audience']=='direct')
    require(verified_fingerprint==fingerprint(mid,unb64(sender_key['signPub'],65),unb64(sender_key['encPub'],65)))
    validate(recipient_key);require(recipient_key['kind']=='key' and recipient_key['meshId']==mid and recipient_key['endpointId']==body['recipient'])
    rpub=unb64(recipient_key['encPub'],65);require(public(recipient_private)==rpub)
    payload=body['payload'];epk=unb64(payload['epk'],65);header={k:v for k,v in body.items() if k!='payload'};key,aad=_dm_key(recipient_private,epk,mid,header,epk,rpub)
    return text(AESGCM(key).decrypt(unb64(payload['iv'],12),unb64(payload['ct'],maxsize=4112),aad).decode('utf-8'))
