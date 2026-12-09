"""TMS-FINAL 6.0 bounded inventory and streamed payload wire primitives.
Adapted to the existing XTP3 JSON framing. No change to operation identity.
"""
import base64
import hashlib
import json
import re
import uuid
from token_mesh_wire_i660 import MAX_FRAME

PAGE_TARGET=80*1024
MAX_CHUNK=48*1024
LEGACY_PAYLOAD=32*1024*1024
MAX_PAYLOAD=512*1024*1024
# Explicit TAK Map-local staging quotas, NOT protocol object-count limits.
SUMMARY_BYTES=16*1024*1024
SUMMARY_ENTRIES=40000
SUMMARY_PAGES=4096
CAPABILITIES={'summaryPaging':1,'maxPayloadBytes':MAX_PAYLOAD}

def encoded(value):
    return json.dumps(value,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf-8')

def valid_caps(value):
    if not isinstance(value,dict):return {}
    return {k:v for k,v in CAPABILITIES.items() if type(value.get(k)) is int and value[k]==v}

def accept_caps(offer):
    if offer is None:return {}
    if not isinstance(offer,dict):raise ValueError('Malformed objectSync offer')
    if any(k in CAPABILITIES and (type(v) is not int or v<0) for k,v in offer.items()):raise ValueError('Malformed objectSync value')
    return valid_caps(offer)

def negotiated(offer,reply):
    if reply is None:return {}
    if not isinstance(reply,dict) or any(k not in offer or type(v) is not int or offer[k]!=v for k,v in reply.items()):raise ValueError('Unnegotiated objectSync response')
    return valid_caps(reply)

def legacy_limit(caps):
    return MAX_PAYLOAD if caps.get('maxPayloadBytes')==MAX_PAYLOAD else LEGACY_PAYLOAD

def pages(summary,paging=True):
    if not paging:
        if len(encoded(summary))>MAX_FRAME:raise ValueError('Legacy peer cannot receive this SUMMARY; upgrade to v6')
        yield summary;return
    sid=str(uuid.uuid4());idx=0
    def new():return dict(type='SUMMARY',snapshotId=sid,pageIndex=idx,final=False,headCount=len(summary['heads']),originCount=len(summary['highWater']),highWater={},heads=[])
    page=new();size=len(encoded(page));used=0;total=0
    def fits(which,entry):
        if which=='highWater':return len(encoded({entry[0]:entry[1]}))-2+int(bool(page[which]))
        return len(encoded(entry))+int(bool(page[which]))
    for which,items in [('highWater',summary['highWater'].items()),('heads',summary['heads'])]:
        for entry in items:
            cost=fits(which,entry)
            if used and size+cost>PAGE_TARGET:
                raw=len(encoded(page));total+=raw
                if total>SUMMARY_BYTES or idx>=SUMMARY_PAGES-1:raise ValueError('Local SUMMARY staging quota exceeded')
                yield page;idx+=1;page=new();size=len(encoded(page));used=0;cost=fits(which,entry)
            if size+cost>MAX_FRAME:raise ValueError('SUMMARY record exceeds frame limit')
            if which=='highWater':page[which][entry[0]]=entry[1]
            else:page[which].append(entry)
            size+=cost;used+=1
    page['final']=True;total+=len(encoded(page))
    if total>SUMMARY_BYTES:raise ValueError('Local SUMMARY staging quota exceeded')
    yield page

def send_summary(ch,summary,caps):
    if len(summary['heads'])+len(summary['highWater'])>SUMMARY_ENTRIES:raise ValueError('Local SUMMARY entry quota exceeded')
    for page in pages(summary,caps.get('summaryPaging')==1):ch.send(page)

def validate_entries(page,mission):
    if page.get('type')!='SUMMARY' or not isinstance(page.get('highWater'),dict) or not isinstance(page.get('heads'),list):raise ValueError('Malformed SUMMARY')
    for k,v in page['highWater'].items():
        if not isinstance(k,str) or not 1<=len(k)<=256 or type(v) is not int or not 0<=v<=9223372036854775807:raise ValueError('Invalid SUMMARY origin sequence')
    for h in page['heads']:
        if not isinstance(h,dict) or h.get('missionId')!=mission or h.get('kind') not in ('POINT','AREA','ROUTE','FILE'):raise ValueError('Foreign or invalid SUMMARY head')
        for k,n in [('uid',512),('origin',256),('opId',36),('hash',64)]:
            if not isinstance(h.get(k),str) or not 1<=len(h[k])<=n:raise ValueError('Invalid SUMMARY head identity')
        if str(uuid.UUID(h['opId']))!=h['opId'] or not re.fullmatch('[a-f0-9]{64}',h['hash']):raise ValueError('Invalid SUMMARY head ID/hash')
        if type(h.get('rev')) is not int or not 0<=h['rev']<=9223372036854775807 or type(h.get('tombstone')) is not bool:raise ValueError('Invalid SUMMARY head revision')
        for k in ('baseline','repair'):
            if k in h and type(h[k]) is not bool:raise ValueError('Invalid SUMMARY head flags')

def receive_summary(ch,mission,caps,guard=lambda:None):
    paging=caps.get('summaryPaging')==1;result={'type':'SUMMARY','highWater':{},'heads':[]};keys=set();ids=set();sid=None;total=0;counts=None
    for idx in range(SUMMARY_PAGES if paging else 1):
        guard();p=ch.recv();guard()
        total+=len(encoded(p))
        if total>SUMMARY_BYTES:raise ValueError('Local SUMMARY byte quota exceeded')
        validate_entries(p,mission)
        if paging:
            candidate=p.get('snapshotId')
            if not isinstance(candidate,str) or str(uuid.UUID(candidate))!=candidate or (idx and candidate!=sid) or type(p.get('pageIndex')) is not int or p['pageIndex']!=idx or type(p.get('final')) is not bool:raise ValueError('Invalid SUMMARY page sequence')
            sid=candidate
            declared=(p.get('headCount'),p.get('originCount'))
            if any(type(v) is not int or v<0 for v in declared) or sum(declared)>SUMMARY_ENTRIES or (counts is not None and declared!=counts):raise ValueError('Invalid SUMMARY declared counts')
            counts=declared
            if not p['final'] and not (p['highWater'] or p['heads']):raise ValueError('Empty nonfinal SUMMARY page')
        elif any(k in p for k in ('snapshotId','pageIndex','final','headCount','originCount')):raise ValueError('Unnegotiated SUMMARY pagination')
        if len(result['heads'])+len(result['highWater'])+len(p['heads'])+len(p['highWater'])>SUMMARY_ENTRIES:raise ValueError('Local SUMMARY entry quota exceeded')
        for k,v in p['highWater'].items():
            if k in result['highWater']:raise ValueError('Duplicate SUMMARY origin')
            result['highWater'][k]=v
        for h in p['heads']:
            k=h['kind'],h['uid']
            if k in keys or h['opId'] in ids:raise ValueError('Duplicate SUMMARY head')
            keys.add(k);ids.add(h['opId']);result['heads'].append(h)
        if paging:
            actual=(len(result['heads']),len(result['highWater']))
            if any(a>b for a,b in zip(actual,counts)) or p['final']!=(actual==counts):raise ValueError('Incomplete or inconsistent SUMMARY counts')
        if not paging or p['final']:return result
    raise ValueError('SUMMARY page quota exceeded or incomplete')

def payload_size(meta,limit):
    size=meta.get('payloadSize')
    if type(size) is not int or not 0<=size<=limit:raise ValueError('Payload exceeds negotiated limit')
    if not isinstance(meta.get('payloadHash'),str) or not re.fullmatch('[0-9a-f]{64}',meta['payloadHash']):raise ValueError('Invalid payload hash')
    return size

def send_payload(ch,meta,stream,limit,guard=lambda:None):
    size=payload_size(meta,limit);digest=hashlib.sha256();sent=0;idx=0
    ch.send({'type':'OP_META','operation':dict(meta,payload='')})
    while sent<size:
        guard();raw=stream.read(min(MAX_CHUNK,size-sent))
        if not raw or len(raw)>min(MAX_CHUNK,size-sent):raise ValueError('Payload read failed')
        digest.update(raw);ch.send({'type':'OP_CHUNK','index':idx,'data':base64.b64encode(raw).decode('ascii')});sent+=len(raw);idx+=1
    if stream.read(1) or digest.hexdigest()!=meta['payloadHash']:raise ValueError('Local payload changed')
    guard();ch.send({'type':'OP_END','id':meta['opId'],'hash':meta['payloadHash'],'size':size})

class PayloadReader:
    """Verify sequential chunks with bounded RAM; sink may be a private file or None (discard).
    Caller MUST NOT treat successful byte verification as operation admission.
    """
    def __init__(self,meta,limit,sink=None):
        self.meta=meta;self.expected=payload_size(meta,limit);self.sink=sink;self.size=0;self.index=0;self.hash=hashlib.sha256()
    def chunk(self,frame):
        if type(frame.get('index')) is not int or frame['index']!=self.index or not isinstance(frame.get('data'),str):raise ValueError('Invalid OP_CHUNK order')
        if len(frame['data'])>MAX_CHUNK*4//3:raise ValueError('Oversized OP_CHUNK')
        raw=base64.b64decode(frame['data'],validate=True)
        if not raw or len(raw)>MAX_CHUNK or self.size+len(raw)>self.expected:raise ValueError('Invalid OP_CHUNK size')
        self.hash.update(raw)
        if self.sink is not None and self.sink.write(raw)!=len(raw):raise OSError('Incomplete staging write')
        self.size+=len(raw);self.index+=1
    def end(self,frame):
        if frame.get('id')!=self.meta['opId'] or type(frame.get('size')) is not int or frame['size']!=self.expected or frame.get('hash')!=self.meta['payloadHash'] or self.size!=self.expected or self.hash.hexdigest()!=self.meta['payloadHash']:raise ValueError('OP_END verification failed')
