"""Server-owned one-Mesh-one-Mission candidate, isolated from legacy state.
Uses existing XMS2/XTP3 authenticated transport and independent SQLite journals.
No implicit OTS or Gateway forwarding. Legacy credentials are never used by v3.
"""
import base64, hashlib, json, logging, math, os, secrets, socket, struct, threading, time, uuid, sqlite3
from token_mesh_properties_i007 import parse as parse_properties
from token_mesh_pli_i010 import Registry, UnavailableRegistry, parse as parse_pli
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from xml.etree import ElementTree as ET
from token_mesh_i660 import MeshStore, MAX_PAYLOAD, _b64url, invite_png, head_rank
from token_mesh_transport_i660 import MeshTransport, DATAGRAM_PORT, DIRECT_START, MAX_HELLO, MAX_PEERS
from token_mesh_wire_i660 import datagram_decrypt, _recv_all, read_string, client_handshake

MODEL='ONE_MESH_ONE_MISSION_V3'
MAX_MEMBERSHIPS=16

def canonical(value):
    if not isinstance(value,str) or str(uuid.UUID(value))!=value:raise ValueError('Invalid canonical Mesh UUID')
    return value

def name(value):
    if not isinstance(value,str) or not 1<=len(value.strip())<=80 or len(value.encode())>320 or any(ord(c)<32 or 127<=ord(c)<=159 for c in value):raise ValueError('Invalid Mesh name')
    return value.strip()

def unique_json(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError('Duplicate JSON key')
        out[k]=v
    return out

def parse_invite(token):
    if not isinstance(token,str):raise ValueError('Invitation required')
    token=token.strip();encoded=token[5:]
    if not token.startswith('XTM1:') or len(token)>16384 or not encoded or any(c not in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_' for c in encoded):raise ValueError('Expected XTM1 v3 invitation')
    data=base64.b64decode(encoded+'='*(-len(encoded)%4),altchars=b'-_',validate=True)
    if len(data)>8192:raise ValueError('Invitation too large')
    g=json.loads(data,object_pairs_hook=unique_json)
    if not isinstance(g,dict) or type(g.get('v')) is not int or g['v']!=1:raise ValueError('Unsupported invitation')
    if g.get('meshModel')!=MODEL:raise ValueError('Unsupported Mesh invitation')
    key=g.get('key')
    if not isinstance(key,str) or len(base64.b64decode(key,validate=True))!=32:raise ValueError('Invalid Mesh key')
    return dict(groupId=canonical(g.get('groupId')),name=name(g.get('name')),key=key,meshModel=MODEL)

def invitation(g):
    return 'XTM1:'+_b64url(json.dumps(dict(v=1,groupId=g['groupId'],name=g['name'],key=g['key'],meshModel=MODEL),ensure_ascii=False,separators=(',',':')).encode())

def semantic_fingerprint(raw):
    root=ET.fromstring(raw);d=root.find('detail');d=d if d is not None else ET.Element('detail')
    def norm(v):return ' '.join((v or '').split())
    def txt(e):return ''.join(e.itertext()) if e is not None else ''
    def get(e,k):return e.get(k,'') if e is not None else ''
    def q(v,eps,alt=False):
        try:
            x=float(v)
            return str(math.floor(x/eps+.5)) if math.isfinite(x) and not (alt and abs(x)>=9000000) else ''
        except (ValueError,TypeError,OverflowError):return ''
    def coords(values):return ','.join(q(v,eps,alt) for v,eps,alt in zip((values+['','',''])[:3],(1e-6,1e-6,.1),(False,False,True)))
    c=d.find('contact');label=c.get('callsign') if c is not None and 'callsign' in c.attrib else txt(d.find('title'))
    style=[]
    for n in ('strokeColor','fillColor','strokeWeight','strokeStyle','color','labels_on','label'):
        e=d.find(n);v=next((v for v in [get(e,k) for k in ('value','argb','color','weight')]+[txt(e)] if v.strip()),'')
        if v:style.append(n+'='+norm((q(v,.001) or v) if n=='strokeWeight' else v))
    for k in ('color','stroke','style'):
        v=norm(get(d.find('link_attr'),k))
        if v:style.append('link_attr.'+k+'='+v)
    typ=root.get('type','');icon=d.find('usericon')
    key='|'.join(['uid='+norm(root.get('uid')),'type='+norm(typ),'name='+norm(label),'remarks='+norm(txt(d.find('remarks'))),'icon='+norm(get(icon,'iconsetpath') or get(icon,'iconsetPath')),'style='+';'.join(style)])
    if typ.lower().startswith(('b-m-r','u-rb')) or (typ.lower().startswith('u-d-') and not typ.lower().startswith('u-d-p')):
        points=[]
        for e in d.findall('link'):
            if 'point' in e.attrib:
                a=e.get('point').split(',')
                if len(a)>=2 and q(a[0],1e-6) and q(a[1],1e-6):points.append(coords(a))
        for e in d.iter('vertex'):
            if q(get(e,'lat'),1e-6) and q(get(e,'lon'),1e-6):points.append(coords([get(e,k) for k in ('lat','lon','hae')]))
        def tree(e):
            attrs=''
            for k,v in sorted(e.attrib.items()):
                attrs+='|'+k+'='+(q(v,1e-6) if k.lower() in ('lat','lon','lng','longitude','latitude') else q(v,.1,True) if k.lower() in ('hae','alt','altitude') else norm(v))
            return '<'+e.tag+attrs+'>'+norm(e.text)+''.join(tree(ch)+norm(ch.tail) for ch in e)+'</'+e.tag+'>'
        key+='|geometry='+(';'.join(points) if points else ''.join(tree(e) for e in d if e.tag in ('shape','polyline','__routeinfo','route')))
    else:
        pt=root.find('point');key+='|location='+(coords([get(pt,k) for k in ('lat','lon','hae')]) if pt is not None else '')
    return 'sem1:'+hashlib.sha256(key.encode()).hexdigest()

def same_payload(a,b):
    if a==b:return True
    try:
        def normalized(raw):
            e=ET.fromstring(raw)
            for k in ('time','start','stale'):e.attrib.pop(k,None)
            return ET.canonicalize(ET.tostring(e,encoding='unicode'))
        return normalized(a)==normalized(b)
    except (ET.ParseError,TypeError,ValueError):return False

def metadata(payload):
    if not payload:return {}
    try:
        root=ET.fromstring(payload)
        detail=root.find('detail')
        if root.tag!='event' or detail is None:return {}
        contact=detail.find('contact');usericon=detail.find('usericon');mil=detail.find('__milicon');ms=detail.find('__milsym');tm=detail.find('takmap_point');author=detail.find('meshAuthor')
        def attr(e,*keys):
            return next((e.get(k) for k in keys if e.get(k)), '') if e is not None else ''
        ctype=root.get('type','');ellipse=detail.find('shape/ellipse');geometry='rectangle' if ctype=='u-d-r' else 'polyline' if ctype in ('u-d-f','u-d-f-m') else 'polygon'
        if ellipse is not None:geometry='circle' if ellipse.get('major')==ellipse.get('minor') else 'ellipse'
        return dict(geometry=geometry,name=attr(contact,'callsign'),cot_type=ctype,sidc=attr(mil,'id','sidc') or attr(ms,'id','sidc') or attr(tm,'displaySidcI580','sidc'),iconsetpath=attr(usericon,'iconsetpath','iconsetPath'),app=attr(author,'app'),callsign=attr(author,'callsign'),authorOrigin=attr(author,'origin'))
    except (ET.ParseError,TypeError,ValueError):return {}

class Membership(MeshStore):
    def __init__(self,path,device):
        super().__init__(path)
        self.device=device
        self.generation=0
        self.retired=False
        self.session=threading.local()
        self.local_changed_at=0.0
        # Presence state is additive and independent of the object journal.
        with self._db() as db:
            known=db.execute("SELECT v FROM settings WHERE k='pliInitializedI010'").fetchone()
        lost=bool(known and not (Path(path)/'pli-i010.sqlite3').exists())
        try:
            self.pli=Registry(path)
            self.pli.counter_lost=lost or bool(known and known[0]=='lost')
            with self._db() as db:
                db.execute("INSERT OR REPLACE INTO settings(k,v) VALUES('pliInitializedI010',?)",('lost' if self.pli.counter_lost else '1',))
        except (OSError, ValueError, __import__('sqlite3').Error):
            self.pli=UnavailableRegistry()
        with self._db() as db:
            db.execute('CREATE TABLE IF NOT EXISTS local_hidden(kind TEXT NOT NULL,uid TEXT NOT NULL,PRIMARY KEY(kind,uid))')
            db.execute('CREATE TABLE IF NOT EXISTS peer_identity_i008(uid TEXT PRIMARY KEY,callsign TEXT NOT NULL,app TEXT NOT NULL,seen INTEGER NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS peer_summary_i009(uid TEXT PRIMARY KEY,summary TEXT NOT NULL,seen INTEGER NOT NULL)')
            db.execute('CREATE INDEX IF NOT EXISTS ops_history_i009 ON ops(mission,kind,uid,rev,result_fp)')
    def record_peer_summary(self,uid,summary):
        # A completed exchange proves transport progress, NOT that the receiver applied every sent op.
        # Retain only the actual authenticated remote SUMMARY, never an invented acknowledgement.
        with self.lock,self._db() as db:
            db.execute('INSERT INTO peer_summary_i009 VALUES(?,?,?) ON CONFLICT(uid) DO UPDATE SET summary=excluded.summary,seen=excluded.seen',(uid,json.dumps(summary,separators=(',',':')),int(time.time())))
    def delivery_state(self,mid,peer_uids=()):
        with self.lock,self._db() as db:
            receipts={r[0] for r in db.execute('SELECT uid FROM peer_summary_i009')}
            known=set(receipts)|set(peer_uids)|{r[0] for r in db.execute('SELECT uid FROM peer_identity_i008')}
            known.discard(self.device)
            local=[dict(r) for r in db.execute('SELECT op_id,origin,seq,kind,uid,rev,payload_hash,type,baseline,repair FROM ops WHERE mission=? AND origin=?',(mid,self.device))]
            heads={r['op_id'] for r in db.execute('SELECT op_id FROM heads WHERE mission=?',(mid,))}
        pending=set();per={}
        for uid in sorted(known):
            with self._db() as db:
                row=db.execute('SELECT summary FROM peer_summary_i009 WHERE uid=?',(uid,)).fetchone()
            summary=json.loads(row[0]) if row else {}
            high=summary.get('highWater',{}).get(self.device,0)
            rh={(h['kind'],h['uid']):h for h in summary.get('heads',[])}
            missing=set()
            for op in local:
                if op['seq']>high:missing.add(op['op_id']);continue
                if op['op_id'] in heads:
                    h=rh.get((op['kind'],op['uid']))
                    if not h or head_rank(h)<head_rank(op) or (head_rank(h)==head_rank(op) and (h.get('hash')!=op['payload_hash'] or bool(h.get('tombstone'))!=(op['type']=='REMOVE'))):missing.add(op['op_id'])
            per[uid]=len(missing);pending.update(missing)
        if not known:pending={op['op_id'] for op in local}
        return dict(pendingOperations=len(pending),knownDeliveryPeers=len(known),pendingByPeer=per,receiptPeers=len(receipts))

    def remember_peer(self,uid,callsign,app='',seen=None):
        if not isinstance(uid,str) or not 1<=len(uid)<=256 or uid==self.device:return
        def clean(v):return ''.join(c for c in v.strip() if c.isprintable())[:80] if isinstance(v,str) else ''
        callsign,app=clean(callsign),clean(app)
        if not callsign and not app:return
        now=int(time.time()*1000)
        # Use announcement timestamp for ordering, not replay arrival time.
        if type(seen) is not int or seen<=0 or seen>now+300000:seen=now
        with self.lock,self._db() as db:
            db.execute('''INSERT INTO peer_identity_i008 VALUES(?,?,?,?) ON CONFLICT(uid) DO UPDATE SET callsign=CASE WHEN excluded.callsign!='' THEN excluded.callsign ELSE peer_identity_i008.callsign END,app=CASE WHEN excluded.app!='' THEN excluded.app ELSE peer_identity_i008.app END,seen=excluded.seen WHERE excluded.seen>=peer_identity_i008.seen''',(uid,callsign,app,seen))

    def device_uid(self):return self.device
    def install(self,g):
        with self.lock:
            if self.group():raise ValueError('Already enrolled')
            mid=g['groupId']
            with self._db() as db:
                db.execute('INSERT INTO missions(mission,name,server_identity,enabled,key) VALUES(?,?,?,?,?) ON CONFLICT(mission) DO UPDATE SET name=excluded.name,server_identity=excluded.server_identity,enabled=1,key=excluded.key',(mid,g['name'],'token-mesh:'+mid,1,g['key']))
            with self._db() as db:
                db.execute("INSERT OR IGNORE INTO settings(k,v) VALUES('chatJoinedMs',?)",(str(int(time.time()*1000)),))
            self._save_group(g)
            self.set_mesh_enabled(True)
            self.set_visible(True)
    def mesh_enabled(self):return not self.retired and bool(self.group()) and super().mesh_enabled()
    def set_mesh_enabled(self,enabled):
        with self.lock:
            self.generation+=1
            return super().set_mesh_enabled(enabled)
    def weather_only(self):
        if (self.group() or {}).get('name','').strip().casefold()=='fis-b weather':return True
        with self._db() as db:
            row=db.execute("SELECT v FROM settings WHERE k='weatherOnlyI013'").fetchone()
            return bool(row and row[0]=='1')
    def set_weather_only(self,value):
        if type(value) is not bool:raise ValueError('Weather mode must be boolean')
        with self.lock,self._db() as db:
            db.execute("INSERT INTO settings(k,v) VALUES('weatherOnlyI013',?) ON CONFLICT(k) DO UPDATE SET v=excluded.v",('1' if value else '0',))
            self.generation+=1
    def recognize_weather_publisher(self,uid):
        # Only invoke after the encrypted handshake and peer PING/PONG match.
        # VEIL r93 uses a reserved UUID-suffixed publisher identity. A Mesh
        # member can impersonate another member with its shared secret; this
        # is role recognition, not a separate publisher certificate.
        if not isinstance(uid,str) or not uid.startswith('veil-weather-'):return False
        try:uuid.UUID(uid[len('veil-weather-'):])
        except (ValueError,AttributeError):return False
        with self.lock:
            if self.weather_only():return True
            self.set_weather_only(True)
            self.session.generation=self.generation
            return True
    def _weather_guard(self,op):
        if self.weather_only() and (not str(op.get('origin','')).startswith('veil-weather-') or not str(op.get('uid','')).startswith('veil-fisb-'+self.group()['groupId']+'-') or op.get('kind') not in ('POINT','AREA')):raise ValueError('Receive-only weather Mesh: non-weather operation refused')
    def visible(self):
        with self._db() as db:
            r=db.execute("SELECT v FROM settings WHERE k='mapVisible'").fetchone()
            return not r or r[0]=='1'
    def set_visible(self,visible):
        if type(visible) is not bool:raise ValueError('Visible must be boolean')
        with self.lock,self._db() as db:db.execute("INSERT INTO settings(k,v) VALUES('mapVisible',?) ON CONFLICT(k) DO UPDATE SET v=excluded.v",('1' if visible else '0',))
    def is_mission_enabled(self,mid):
        g=self.group();return bool(g and g['groupId']==mid and self.mesh_enabled() and super().is_mission_enabled(mid))
    def receive(self,op,payload):
        with self.lock:
            g=self.group()
            if not g or self.retired or op.get('missionId')!=g['groupId'] or op.get('serverIdentity')!='token-mesh:'+g['groupId']:raise ValueError('Foreign Mesh operation')
            # Remote receives are only permitted while enabled. Local offline removal has an explicit path.
            if not self.mesh_enabled() or getattr(self.session,'generation',self.generation)!=self.generation:raise ValueError('Mesh paused or session retired')
            self._weather_guard(op)
            return self._commit(op,payload)
    def receive_stream(self,op,stream):
        with self.lock:
            g=self.group()
            if not g or self.retired or op.get('missionId')!=g['groupId'] or op.get('serverIdentity')!='token-mesh:'+g['groupId'] or not self.mesh_enabled() or getattr(self.session,'generation',self.generation)!=self.generation:raise ValueError('Foreign Mesh or retired session')
            if any(type(op.get(k)) is not int for k in ('seq','rev','created','payloadSize')) or any(not isinstance(op.get(k),str) for k in ('uid','origin','kind','opId','type')):raise ValueError('Invalid operation fields')
            self._weather_guard(op)
            return super().receive_stream(op,stream)
    def _commit(self,op,payload):
        if any(type(op.get(k)) is not int for k in ('seq','rev','created','payloadSize')) or any(not isinstance(op.get(k),str) for k in ('uid','origin','kind','opId','type')):raise ValueError('Invalid operation fields')
        if op.get('type')=='REMOVE' and payload:raise ValueError('Removal payload must be empty')
        if op.get('kind') in ('POINT','AREA','ROUTE') and op.get('type')!='REMOVE':
            if b'<!DOCTYPE' in payload.upper() or b'<!ENTITY' in payload.upper():raise ValueError('DTD not permitted')
            root=ET.fromstring(payload)
            if root.tag!='event' or root.get('uid')!=op.get('uid'):raise ValueError('CoT identity mismatch')
            pt=root.find('point')
            if pt is None or not (-90<=float(pt.get('lat'))<=90 and -180<=float(pt.get('lon'))<=180):raise ValueError('Invalid CoT coordinates')
        return super().receive(op,payload)
    def local(self,kind,uid,payload,remove=False,expected=None):
        with self.lock:
            if self.weather_only():raise ValueError('Receive-only weather Mesh: publication and shared edits disabled')
            g=self.group()
            if not g or self.retired or (not remove and not self.mesh_enabled() and expected is None):raise ValueError('Mesh unavailable')
            mid=g['groupId']
            with self._db() as db:
                prior=self._head(db,mid,kind,uid)
                if kind=='FILE' and remove:
                    known=self.catalog_heads(mid,db).get(uid)
                    if known and (not prior or head_rank(known)>head_rank(prior)):
                        prior=dict(op_id=known['opId'],type=known['type'],origin=known['origin'],result_fp=known.get('resultFp',''),rev=known['rev'],baseline=known.get('baseline'),repair=known.get('repair'))
                if prior and uid.startswith('veil-fisb-'+mid+'-') and prior['origin'].startswith('veil-weather-'):raise ValueError('VEIL weather objects are read-only')
                if remove and (not prior or prior['type']=='REMOVE' or prior['op_id']!=expected):raise ValueError('Object changed; reopen deletion')
                if not remove and expected is not None and (not prior or prior['op_id']!=expected):raise ValueError('Object changed; reopen properties')
                if not remove and prior and prior['type']=='REMOVE':raise ValueError('Removed object requires explicit restore')
                if not remove and prior and same_payload(bytes(prior['payload']),payload):return {'ok':True,'duplicate':True,'operation':json.loads(prior['metadata'])}
                seq=db.execute('SELECT COALESCE(MAX(seq),0) FROM (SELECT seq FROM ops WHERE mission=? AND origin=? UNION ALL SELECT seq FROM file_catalog_i024 WHERE mission=? AND origin=?)',(mid,self.device,mid,self.device)).fetchone()[0]
                cp=db.execute('SELECT seq FROM checkpoints WHERE mission=? AND origin=?',(mid,self.device)).fetchone()
                rev=db.execute('SELECT rev FROM clocks WHERE mission=?',(mid,)).fetchone()
            op=dict(missionId=mid,missionName=g['name'],serverIdentity='token-mesh:'+mid,origin=self.device,seq=max(seq,cp[0] if cp else 0)+1,rev=(rev[0] if rev else 0)+1,opId=str(uuid.uuid4()),kind=kind,uid=uid,type='REMOVE' if remove else 'UPDATE' if prior else 'ADD',baseFp=prior['result_fp'] if prior else '',resultFp='' if remove else semantic_fingerprint(payload) if kind in ('POINT','ROUTE','AREA') else hashlib.sha256(payload).hexdigest(),payloadHash=hashlib.sha256(payload).hexdigest(),payloadSize=len(payload),baseline=False,repair=False,created=int(time.time()*1000))
            result=dict(operation=op,**self._commit(op,payload))
            if not result.get("duplicate"):self.local_changed_at=time.monotonic()
            return result
    def local_file(self,request_id,filename,stream,size,digest,generation):
        """Publish a staged, bounded FILE. Retry the same request ID without another operation."""
        import re
        from token_mesh_i660 import MAX_STREAM_PAYLOAD
        canonical(request_id)
        if not isinstance(filename,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._ -]{0,119}',filename) or filename in ('.','..'):
            raise ValueError('Invalid safe filename')
        if type(size) is not int or not 0<=size<=MAX_STREAM_PAYLOAD or not re.fullmatch(r'[0-9a-f]{64}',digest):raise ValueError('Invalid FILE size or digest')
        uid='file:'+request_id+':'+filename
        with self.lock:
            g=self.group()
            if not g or self.retired or not self.mesh_enabled() or self.weather_only() or self.generation!=generation:raise ValueError('Mesh unavailable or changed during upload')
            mid=g['groupId']
            with self._db() as db:
                old=db.execute('SELECT metadata FROM ops WHERE op_id=?',(request_id,)).fetchone()
                if old:
                    op=json.loads(old[0])
                    if (op['origin'],op['kind'],op['uid'],op['payloadSize'],op['payloadHash'],op['type'])!=(self.device,'FILE',uid,size,digest,'ADD'):raise ValueError('Upload request ID conflict')
                    return dict(ok=True,duplicate=True,operation=op)
                seq=db.execute('SELECT COALESCE(MAX(seq),0) FROM (SELECT seq FROM ops WHERE mission=? AND origin=? UNION ALL SELECT seq FROM file_catalog_i024 WHERE mission=? AND origin=?)',(mid,self.device,mid,self.device)).fetchone()[0]
                cp=db.execute('SELECT seq FROM checkpoints WHERE mission=? AND origin=?',(mid,self.device)).fetchone()
                rev=db.execute('SELECT rev FROM clocks WHERE mission=?',(mid,)).fetchone()
            op=dict(missionId=mid,missionName=g['name'],serverIdentity='token-mesh:'+mid,origin=self.device,seq=max(seq,cp[0] if cp else 0)+1,rev=(rev[0] if rev else 0)+1,opId=request_id,kind='FILE',uid=uid,type='ADD',baseFp='',resultFp=digest,payloadHash=digest,payloadSize=size,baseline=False,repair=False,created=int(time.time()*1000))
            result=self.receive_stream(op,stream)
            if not result.get('duplicate'):self.local_changed_at=time.monotonic()
            return dict(operation=op,**result)

    def is_hidden(self,kind,uid):
        with self._db() as db:
            return db.execute('SELECT 1 FROM local_hidden WHERE kind=? AND uid=?',(kind,uid)).fetchone() is not None
    def hide(self,kind,uid):
        with self.lock,self._db() as db:
            db.execute('INSERT OR IGNORE INTO local_hidden VALUES(?,?)',(kind,uid))
    def adopt_checkpoint(self,mid,announced,sender):
        with self.lock:
            if not self.is_mission_enabled(mid) or getattr(self.session,'generation',self.generation)!=self.generation:raise ValueError('Session retired')
            if self.weather_only():
                if any(not k.startswith('veil-weather-') for k in announced):raise ValueError('Foreign Weather Mesh checkpoint')
                for h in sender.get('heads',[]):self._weather_guard(h)
            with self._db() as db:
                for h in sender.get('heads',[]):
                    r=self._head(db,mid,h['kind'],h['uid'])
                    if r is not None and head_rank(r)==head_rank(h):
                        if r['payload_hash']!=h.get('hash') or (r['type']=='REMOVE')!=bool(h.get('tombstone')):raise ValueError('Conflicting checkpoint head')
            return super().adopt_checkpoint(mid,announced,sender)
    def leave(self):
        with self.lock:
            self.generation+=1;self.retired=True
            try:self.pli.clear()
            except Exception:logging.getLogger("tak-map.mesh-pli").warning("Retired Mesh PLI cache could not be erased; membership remains withdrawn")
            with self._db() as db:db.execute("UPDATE missions SET key='',enabled=0")
            return super().leave()
    def journal(self,cursor=None,search='',uid_filter='',kind_filter=''):
        # Local ingestion rowid provides snapshot isolation even if a late peer supplies an old timestamp.
        with self.lock,self._db() as db:
            if cursor:
                try: snapshot,created,oid=json.loads(base64.urlsafe_b64decode(cursor+'='*(-len(cursor)%4)));snapshot=int(snapshot);created=int(created)
                except Exception:raise ValueError('Invalid journal cursor') from None
            else:snapshot=db.execute('SELECT COALESCE(MAX(rowid),0) FROM ops').fetchone()[0];created=9223372036854775807;oid='\uffff'
            rows=[];total=0;term=search.casefold()[:160]
            identities={r['uid']:dict(r) for r in db.execute('SELECT * FROM peer_identity_i008')}
            if uid_filter and (len(uid_filter)>512 or kind_filter not in ('POINT','ROUTE','AREA','FILE')):raise ValueError('Invalid object history filter')
            sql='SELECT rowid,op_id,origin,kind,uid,type,created,base_fp,result_fp,CASE WHEN kind=CHAR(70,73,76,69) THEN NULL ELSE payload END AS payload,mission,rev FROM ops WHERE rowid<=?'
            args=[snapshot]
            if uid_filter:sql+=' AND uid=? AND kind=?';args.extend([uid_filter,kind_filter])
            for r in db.execute(sql+' ORDER BY created DESC,op_id DESC',args):
                raw=r['payload'];m=metadata(raw)
                if r['type']=='REMOVE':
                    p=db.execute('SELECT CASE WHEN kind=CHAR(70,73,76,69) THEN NULL ELSE payload END FROM ops WHERE mission=? AND kind=? AND uid=? AND result_fp=? AND type!=\'REMOVE\' ORDER BY rev DESC LIMIT 1',(r['mission'],r['kind'],r['uid'],r['base_fp'])).fetchone()
                    if p:m=metadata(p[0])
                    # Previous payload identifies artwork, not author of removal.
                    m.pop('callsign',None);m.pop('app',None);m.pop('authorOrigin',None)
                # Payload can be inherited from an earlier author. Only explicit matching origin is usable.
                peer=identities.get(r['origin'],{})
                bound=m.get('authorOrigin')==r['origin']
                m['callsign']=(m.get('callsign') if bound else '') or peer.get('callsign','') or (os.environ.get('TAK_MAP_MESH_CALLSIGN','TAK Map')[:80] if r['origin']==self.device else '')
                m['app']='TAK Map' if r['origin']==self.device else (m.get('app') if bound else '') or peer.get('app','')
                m['identitySource']='local' if r['origin']==self.device else 'operation' if bound else 'last-known-peer' if peer else 'unknown'
                label=m.get('name') or r['uid'];action={'ADD':'Added','UPDATE':'Updated','REMOVE':'Removed'}[r['type']]
                prior=None;previous_name=''
                if r['base_fp'] and r['type']!='ADD':
                    # Base fingerprint, same object scope, and a lower logical revision; not timestamp adjacency.
                    prior=db.execute("SELECT op_id,CASE WHEN kind=CHAR(70,73,76,69) THEN NULL ELSE payload END AS payload FROM ops WHERE mission=? AND kind=? AND uid=? AND result_fp=? AND type!='REMOVE' AND rev<? AND rowid<=? ORDER BY rev DESC,op_id DESC LIMIT 1",(r['mission'],r['kind'],r['uid'],r['base_fp'],r['rev'],snapshot)).fetchone()
                    if prior:previous_name=metadata(prior['payload']).get('name','')
                if term and term not in ' '.join([label,previous_name,action,r['uid'],r['origin'],m.get('callsign',''),m.get('app','')]).casefold():continue
                total+=1
                if (r['created'],r['op_id'])>=(created,oid) or len(rows)>=21:continue
                changes=[];before_symbol=None;comparison='not-applicable'
                if prior and r['type']=='UPDATE' and r['kind']!='FILE':
                    try:
                        a=parse_properties(bytes(prior['payload']),r['kind']);b=parse_properties(bytes(raw),r['kind']);before_symbol=metadata(prior['payload'])
                        ap,bp=a['properties'],b['properties']
                        for k,title in [('name','Name'),('center','GPS coordinates'),('height','Height'),('speedMph','Speed (MPH)'),('heading','Heading'),('remarks','Remarks'),('status','Status'),('stroke','Stroke color'),('strokeOpacity','Stroke opacity'),('fill','Fill color'),('fillOpacity','Fill opacity'),('weight','Line thickness'),('lineStyle','Line style'),('method','Transit type'),('direction','Route function'),('priority','Priority')]:
                            if ap.get(k)!=bp.get(k):changes.append(dict(field=title,before=ap.get(k),after=bp.get(k)))
                        if any(before_symbol.get(k)!=m.get(k) for k in ('sidc','cot_type','iconsetpath')):changes.append(dict(field='Icon',before=before_symbol,after={k:m.get(k,'') for k in ('sidc','cot_type','iconsetpath')}))
                        if r['kind']!='POINT' and (a['coords']!=b['coords'] or a['geometry']!=b['geometry']):changes.append(dict(field='Geometry',before=f"{a['geometry']} · {len(a['coords'])} points",after=f"{b['geometry']} · {len(b['coords'])} points"))
                        comparison='available'
                    except (ValueError,TypeError,ET.ParseError,KeyError,OverflowError):comparison='unavailable'
                elif r['type']=='UPDATE':comparison='unavailable'
                revisions=db.execute('SELECT COUNT(*) FROM ops WHERE mission=? AND kind=? AND uid=? AND rowid<=?',(r['mission'],r['kind'],r['uid'],snapshot)).fetchone()[0]
                rows.append(dict(opId=r['op_id'],uid=r['uid'],kind=r['kind'],name=label,action=action,origin=r['origin'],created=r['created'],symbol=m,previousName=previous_name if comparison=='available' and previous_name!=label else '',previousOpId=prior['op_id'] if prior else None,revision=r['rev'],revisionCount=revisions,comparison=comparison,changes=changes))
            next_cursor=None
            if len(rows)>20:
                rows=rows[:20];last=rows[-1];next_cursor=_b64url(json.dumps([snapshot,last['created'],last['opId']],separators=(',',':')).encode())
            return dict(ok=True,entries=rows,total=total,nextCursor=next_cursor)

from token_mesh_chat_relay_i015 import Relay, Exchange, supported

class V3Transport(MeshTransport):
    model=MODEL
    def __init__(self,store,hub):
        super().__init__(store);self.executor.shutdown(wait=False);self.executor=hub.executor;self.hub=hub;self.running=True;self.session_sockets=set();self.socket_started={};self.socket_progress={};self.first_seen={};self.last_completed={};self.failures={};self.force_until=0;self._dialing=set();self._last_broadcast=0;self.priority_attempt={};self.priority_active=set();self.account_busy=False
    def chat_ready(self):
        if not self.store.mesh_enabled() or self.store.weather_only():return False
        try:
            with self.store.lock:
                if not hasattr(self,"chat_relay"):
                    with self.store._db() as db:
                        db.execute("INSERT OR IGNORE INTO settings(k,v) VALUES('chatJoinedMs',?)",(str(int(time.time()*1000)),))
                        joined=int(db.execute("SELECT v FROM settings WHERE k='chatJoinedMs'").fetchone()[0])
                    self.chat_relay=Relay(self.store.root,self.store.group()["groupId"],joined)
            return True
        except Exception:return False
    def accounts(self):
        from token_mesh_chat_account_i016 import Accounts
        with self.store.lock:
            if not self.chat_ready():raise ValueError("Chat unavailable for this membership")
            if not hasattr(self,"chat_accounts"):self.chat_accounts=Accounts(self.chat_relay,self.store.device_uid(),getattr(self.hub,"chat_authorize",None))
            self.chat_accounts.user_receipt_preference=getattr(self.hub,"user_receipt_preference",None)
            return self.chat_accounts
    def run_chat(self,ch,uid,client,callsign_v1=False,priority=False,peer_cutoff=None):
        def guard():
            self._guard()
            if not self.chat_ready():raise ValueError("Chat membership no longer available")
        def admit(record):
            with self.store.lock:guard();return self.chat_relay.admit(record,remote=True)
        exchange=None
        try:
            guard();exchange=Exchange(ch,self.chat_relay,uid,guard,admit,callsign_v1,priority,peer_cutoff);started=time.monotonic();exchange.run(client);self.chat_error=""
            logging.getLogger("tak-map.token-mesh.chat").debug("exchange priority=%s ms=%d",priority,int((time.monotonic()-started)*1000))
            if priority:self.queue_accounts();return
            with self.store.lock:
                guard()
                if (self.store.root/"chat-accounts-i016.sqlite3").exists():self.accounts().tick()
        except Exception as exc:
            # Object sync has already completed. Do not invalidate its success.
            self.chat_error=type(exc).__name__+" at "+(exchange.stage if exchange else "initialization")
            logging.getLogger("tak-map.token-mesh.chat").warning("Chat phase incomplete: peer=%r role=%s stage=%s error=%s",uid,"client" if client else "server",exchange.stage if exchange else "initialization",type(exc).__name__)
    def queue_accounts(self):
        if self.store.weather_only() or not (self.store.root/'chat-accounts-i016.sqlite3').exists():return
        with self.lock:
            if self.account_busy:return
            self.account_busy=True
        def work():
            try:
                with self.store.lock:
                    if self.store.mesh_enabled() and not self.store.weather_only():self.accounts().tick()
            except Exception:self.chat_error='Account synchronization unavailable'
            finally:
                with self.lock:self.account_busy=False
        try:self.hub.chat_accounts_executor.submit(work)
        except RuntimeError:
            with self.lock:self.account_busy=False
    def priority_session(self,peer,group):
        uid=peer['uid'];mid=group['groupId'];generation=self.store.generation
        try:
            with socket.create_connection((peer['address'],peer['port']),timeout=3) as sock:
                sock.settimeout(5);self.track(sock)
                try:
                    self.store.session.generation=generation
                    self._guard();ch=client_handshake(sock,base64.b64decode(group['key']),mid,self.store.device_uid(),uid)
                    ch.on_progress=lambda:self.progress(sock)
                    ch.send(dict(type='TOKEN_PING',groupId=mid,uid=self.store.device_uid(),chatPriority=1,chatJoinCutoff=1));pong=ch.recv()
                    if pong.get('type')!='TOKEN_PONG' or pong.get('uid')!=uid or pong.get('groupId')!=mid or type(pong.get('chatPriority')) is not int or pong['chatPriority']!=1:return
                    self._auth(uid);cutoff_cap=type(pong.get('chatJoinCutoff')) is int and pong['chatJoinCutoff']==1
                    ch.send(dict(type='CHAT_PRIORITY_OPEN',meshId=mid,v=1,**({'joinedMs':self.chat_relay.joined()} if cutoff_cap else {})));response=ch.recv()
                    peer_cutoff=Relay.cutoff(response.get('joinedMs')) if cutoff_cap else None
                    if response!=dict(type='CHAT_PRIORITY_ACCEPT',meshId=mid,v=1,**({'joinedMs':peer_cutoff} if peer_cutoff is not None else {})):return
                    self.run_chat(ch,uid,True,True,priority=True,peer_cutoff=peer_cutoff)
                finally:self.untrack(sock);self.store.session.generation=self.store.generation
        except Exception as exc:logging.getLogger("tak-map.token-mesh.chat").debug("Priority exchange retry: %s",type(exc).__name__)
        finally:
            with self.lock:self.priority_active.discard(uid)
    def try_priority(self,group):
        # Deterministic initiator, independent worker pool, bounded per-peer attempts.
        if not self.chat_ready():return
        now=time.monotonic();own=self.store.device_uid()
        with self.lock:
            self.priority_attempt={uid:t for uid,t in self.priority_attempt.items() if uid in self.peers}
            peers=sorted(self.peers.values(),key=lambda p:self.priority_attempt.get(p['uid'],0))
            for peer in peers:
                uid=peer['uid']
                if own>=uid or not peer.get('chatPriority') or not peer.get('port') or now-peer['last_seen']>45 or uid in self.priority_active or now-self.priority_attempt.get(uid,0)<1.5:continue
                if not self.hub.priority_out.acquire(False):break
                self.priority_active.add(uid);self.priority_attempt[uid]=now
                try:
                    future=self.hub.priority_executor.submit(self.priority_session,dict(peer),group)
                    future.add_done_callback(lambda f:self.hub.priority_out.release())
                except RuntimeError:self.priority_active.discard(uid);self.hub.priority_out.release()
    def record_summary(self,uid,mission,remote):
        if self.store.mesh_enabled() and getattr(self.store.session,'generation',self.store.generation)==self.store.generation:
            self.store.record_peer_summary(uid,remote)
    def request_sync(self):
        with self.lock:self.force_until=time.monotonic()+30
        self.queue_accounts();self.hub.wakeup.set()
    def _try_sync(self,group):
        now=time.monotonic();mid=group['groupId'];own=self.store.device_uid()
        with self.lock:
            for sock,started in list(self.socket_started.items()):
                if now-started>24*3600 or now-self.socket_progress.get(sock,started)>180:
                    # Do not release the reservation until the owning worker exits.
                    try:sock.shutdown(socket.SHUT_RDWR)
                    except OSError:pass
            for uid,p in list(self.peers.items()):
                if now-p['last_seen']>120:
                    self.peers.pop(uid,None);self.first_seen.pop(uid,None);self.last_completed.pop(uid,None);self.failures.pop((uid,mid),None);self._next_retry.pop((uid,mid),None)
            targets=[dict(p) for p in self.peers.values() if now-p['last_seen']<45]
        delivery=self.store.delivery_state(mid,[p['uid'] for p in targets])
        for peer in targets:
            uid=peer['uid'];key=(uid,mid)
            if not peer.get('port') or not self.store.mesh_enabled():continue
            with self.lock:
                first=self.first_seen.setdefault(uid,now);last=self.last_completed.get(uid,first)
                pending=delivery['pendingByPeer'].get(uid,0)>0
                forced=now<self.force_until
                if not (pending or forced or now-last>=5 or uid not in self.last_completed):continue
                if key in self._dialing or now<self._next_retry.get(key,0):continue
                self._dialing.add(key);self._next_retry[key]=now+3
            if not self.hub.outgoing.acquire(False):
                with self.lock:self._dialing.discard(key)
                continue
            try:
                future=self.executor.submit(self._client_session,peer,group,mid,key)
                future.add_done_callback(lambda _f:self.hub.outgoing.release())
            except RuntimeError:
                self.hub.outgoing.release()
                with self.lock:self._dialing.discard(key)
    def _failure(self,key,exc):
        import random
        with self.lock:
            n=self.failures.get(key,0)+1;self.failures[key]=n
            delay=min(15,1.5*2**min(n-1,4))+random.uniform(0,.75)
            self._next_retry[key]=time.monotonic()+delay
            self.last_error='Mesh '+getattr(self._phase,'name','session')+' failed ('+type(exc).__name__+'): '+str(exc)[:120]
        logging.getLogger('tak-map.token-mesh').warning('%s; retry %.1fs',self.last_error,delay)
    def status(self):
        now=time.monotonic();mid=self.store.group()['groupId'];enabled=self.store.mesh_enabled()
        with self.lock:
            peers=[dict(uid=p['uid'],callsign=p['callsign'],address=p['address'],port=p['port'],authenticated=p['authenticated_until']>now,seenSecondsAgo=max(0,round(now-p['last_seen']))) for p in self.peers.values() if now-p['last_seen']<120]
            active=len(self._active_sessions);last=self.last_success;error=self.last_error
        visible=sum(p['seenSecondsAgo']<45 for p in peers);auth=sum(p['authenticated'] for p in peers)
        conn='PAUSED' if not enabled else 'RECONNECTING' if error and not auth and (visible or (last and time.time()-last['time']<120)) else 'CONNECTED' if auth else 'RECONNECTING' if visible or (last and time.time()-last['time']<120) else 'OFFLINE'
        delivery=self.store.delivery_state(mid,[p['uid'] for p in peers])
        return dict(transportReady=bool(self.tcp and self.udp and enabled),listenerPort=self.port,visiblePeers=visible,authenticatedPeers=auth,peers=peers,lastSuccessfulSync=last,transportError=error,connectionState=conn,activeSessions=active,chatError=getattr(self,"chat_error",""),**delivery)
    def _auth(self,uid):
        # Authentication is independent of successful journal reconciliation.
        MeshTransport._auth(self,uid)
        with self.lock:
            p=self.peers.get(uid)
            if p:p['authenticated_until']=time.monotonic()+45
    def _success(self,uid,mission,sent,received):
        # Only authenticated completed sessions can create inbound-only peer entries.
        address=getattr(self.store.session,'address',None)
        with self.lock:
            now=time.monotonic();p=self.peers.get(uid)
            if p is None and address and len(self.peers)<MAX_PEERS:
                p=self.peers[uid]=dict(uid=uid,callsign='',address=address,port=0,instance='',last_seen=now,authenticated_until=now+45)
            if p is not None:p['last_seen']=now;p['authenticated_until']=now+45
            self.last_completed[uid]=now;self.failures.pop((uid,mission),None);self._next_retry[(uid,mission)]=now+(1.5 if sent else 5)
        super()._success(uid,mission,sent,received);MeshTransport._auth(self,uid)
        if sent:self.hub.wakeup.set()
    def _server_session(self,sock,addr,gid,pre_read=False):
        self.store.session.address=addr[0]
        try:
            with self.store.protect_snapshot():return super()._server_session(sock,addr,gid,pre_read)
        finally:self.store.session.address=None
    def _client_session(self,peer,group,mission,key):
        self.store.session.address=peer.get('address')
        try:
            with self.store.protect_snapshot():return super()._client_session(peer,group,mission,key)
        finally:self.store.session.address=None
    def accept_hello(self,packet,source):
        group=self.store.group();generation=self.store.generation
        if not group or not self.store.mesh_enabled():return
        gid=group['groupId'];data=datagram_decrypt(packet,gid,base64.b64decode(group['key'],validate=True));h=json.loads(data,object_pairs_hook=unique_json)
        if not isinstance(h,dict) or h.get('type')!='TOKEN_HELLO' or type(h.get('v')) is not int or h['v']!=3 or h.get('groupId')!=gid:return
        uid=h.get('origin');port=h.get('directPeerPort')
        if not isinstance(uid,str) or not 1<=len(uid)<=256 or uid==self.store.device_uid() or type(port) is not int or not 1<=port<=65535:return
        with self.store.lock:
            if generation!=self.store.generation or not self.store.mesh_enabled():return
            with self.lock:
                if len(self.peers)>=MAX_PEERS and uid not in self.peers:return
            try:p=None if self.store.weather_only() else parse_pli(h)
            except (ValueError,TypeError,UnicodeError,OverflowError):p=None
            if p is not None:
                try:
                    if self.store.pli.accept(h,p) is False:return
                except Exception:
                    self.store.pli.error='PLI storage unavailable'
            with self.lock:
                self.peers[uid]={'chatPriority':(type(h.get('chatPriority')) is int and h['chatPriority']==1) or ('pli' in h and self.peers.get(uid,{}).get('instance')==str(h.get('instanceId',''))[:80] and self.peers.get(uid,{}).get('chatPriority',False)),'chat':{'v':1} if supported(h.get('chat')) else (self.peers.get(uid,{}).get('chat') if 'pli' in h and self.peers.get(uid,{}).get('instance')==str(h.get('instanceId',''))[:80] else None),'objectSync':__import__('token_mesh_v6_i013').valid_caps(h.get('objectSync')),'uid':uid,'callsign':str(h.get('callsign',''))[:80],'address':source[0],'port':port,'instance':str(h.get('instanceId',''))[:80],'last_seen':time.monotonic(),'authenticated_until':self.peers.get(uid,{}).get('authenticated_until',0)}
            self.store.remember_peer(uid,h.get('callsign',''),h.get('app',''),h.get('sentAt'))
    def pli_snapshot(self,account):
        with self.store.lock:
            g=self.store.group()
            if not g:return None
            if self.store.weather_only():return dict(meshId=g['groupId'],name=g['name'],visible=False,mapVisible=self.store.visible(),enabled=self.store.mesh_enabled(),error='',positions=[])
            with self.lock:peers={uid for uid,p in self.peers.items() if time.monotonic()-p['last_seen']<120}
            visible=self.store.pli.visible(account)
            rows=self.store.pli.snapshot(g['groupId'],g['name'],peers,self.store.mesh_enabled(),visible and self.store.visible())
            known={r['uid'] for r in rows}
            with self.lock:
                for uid in sorted(peers-known):
                    if uid not in self.peers:continue
                    rows.append(dict(meshId=g['groupId'],meshName=g['name'],uid=uid,callsign=self.peers[uid]['callsign'],sourceState='unsupported',status='no-position',reachable=True,show=False,ageSeconds=None))
            return dict(meshId=g['groupId'],name=g['name'],visible=visible,mapVisible=self.store.visible(),enabled=self.store.mesh_enabled(),error=self.store.pli.error,positions=rows)
    def cancel(self):
        with self.lock:
            for s in list(self.session_sockets):
                try:s.shutdown(socket.SHUT_RDWR)
                except OSError:pass
            self.peers.clear();self.last_success=None;self.last_error="";self.first_seen.clear();self.last_completed.clear();self.failures.clear();self._next_retry.clear();self.force_until=0
    def track(self,s):
        self.store.session.generation=self.store.generation
        with self.lock:self.session_sockets.add(s);self.socket_started[s]=self.socket_progress[s]=time.monotonic()
    def progress(self,s):
        with self.lock:
            if s in self.socket_started:self.socket_progress[s]=time.monotonic()
    def untrack(self,s):
        with self.lock:self.session_sockets.discard(s);self.socket_started.pop(s,None);self.socket_progress.pop(s,None)

class Hub:
    def __init__(self,root,legacy):
        self.root=Path(root);self.root.mkdir(parents=True,exist_ok=True);os.chmod(self.root,0o700)
        self.legacy=legacy;self.device=legacy.device_uid();
        restored=self.root/'restore-origin-i019'
        if restored.exists():
            value=restored.read_text().strip()
            if not value.startswith('takmap-'):raise ValueError('Invalid restored Mesh origin')
            canonical(value[7:]);self.device=value
        self.lock=threading.RLock();self.members={};self.running=False;self.udp=None;self.tcp=None;self.port=0;self.executor=ThreadPoolExecutor(max_workers=8,thread_name_prefix='mesh-v3');self.incoming=threading.BoundedSemaphore(12);self.inbound_mission=threading.BoundedSemaphore(8);self.inbound_file=threading.BoundedSemaphore(4);self.inbound_chat=threading.BoundedSemaphore(2);self.priority_out=threading.BoundedSemaphore(2);self.priority_executor=ThreadPoolExecutor(max_workers=2,thread_name_prefix="mesh-priority");self.chat_accounts_executor=ThreadPoolExecutor(max_workers=2,thread_name_prefix="mesh-chat-account");self.inbound_phase=threading.local();self.outgoing=threading.BoundedSemaphore(8);self.wakeup=threading.Event();self.error='';self.inbound_sources={};self.discovery_sources={};self.auth_sessions={};self.auth_rate={}
        for d in self.root.iterdir():
            if d.is_dir() and (d/'group-secret.json').exists():
                try:
                    gid=canonical(d.name);s=Membership(d,self.device);g=s.group()
                    if g.get('meshModel')==MODEL and g['groupId']==gid:self.members[gid]=V3Transport(s,self)
                except Exception:self.error='One or more memberships could not be loaded; inspect stored state'
    def get(self,mid):
        mid=canonical(mid)
        with self.lock:
            t=self.members.get(mid)
            if not t:raise ValueError('Mesh not enrolled')
            return t
    def enroll(self,g):
        gid=g['groupId']
        with self.lock:
            if gid in self.members:
                existing=self.members[gid].store.group()
                if not secrets.compare_digest(existing['key'],g['key']):raise ValueError('Mesh key conflict')
                return dict(ok=True,meshId=gid,name=existing['name'])
            if len(self.members)>=MAX_MEMBERSHIPS:raise ValueError('Membership limit reached')
            old=self.legacy.group()
            if old and old['groupId']==gid:raise ValueError('Mesh identity unavailable')
            path=self.root/gid
            if path.exists():raise ValueError('Retired Mesh history exists; do not silently re-enroll')
            s=Membership(path,self.device);s.install(g);self.members[gid]=V3Transport(s,self);self.wakeup.set()
            return dict(ok=True,meshId=gid,name=g['name'],invite=invitation(g))
    def create(self,label):return self.enroll(dict(groupId=str(uuid.uuid4()),name=name(label),key=base64.b64encode(secrets.token_bytes(32)).decode(),meshModel=MODEL))
    def join(self,token):return self.enroll(parse_invite(token))
    def status(self):
        with self.lock:members=list(self.members.items())
        out=[]
        for mid,t in members:
            s=t.store;g=s.group()
            if not g:continue
            n=t.status();heads=s.heads(mid)
            out.append(dict(meshId=mid,name=g['name'],enabled=s.mesh_enabled(),mapVisible=s.visible(),weatherOnly=s.weather_only(),generation=s.generation,objects=sum(not h['tombstone'] for h in heads),**n))
        return dict(ok=True,objectSyncCandidate=True,chatSupported=True,memberships=out,transportError=self.error)
    def leave(self,mid,generation):
        with self.lock:
            t=self.get(mid)
            with t.store.lock:
                if generation!=t.store.generation:raise ValueError('Membership changed; refresh')
                t.store.leave();t.cancel();del self.members[mid]
        return dict(ok=True)
    def start(self):
        if self.running:return
        self.running=True;threading.Thread(target=self._loop,daemon=True,name='mesh-v3-hub').start()
    def _bind(self):
        u=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);t=None
        try:
            u.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);u.setsockopt(socket.SOL_SOCKET,socket.SO_BROADCAST,1);u.bind(('',DATAGRAM_PORT));u.settimeout(1)
            for p in range(DIRECT_START,DIRECT_START+32):
                trial=socket.socket();trial.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
                try:trial.bind(('',p));trial.listen(16);trial.settimeout(1);t=trial;break
                except OSError:trial.close()
            if t is None:raise OSError('No direct listener port')
            self.udp=u;self.tcp=t;self.port=t.getsockname()[1]
            threading.Thread(target=self._recv,daemon=True).start();threading.Thread(target=self._accept,daemon=True).start()
        except Exception:
            u.close()
            if t:t.close()
            raise
    def _loop(self):
        while self.running:
            try:
                with self.lock:ts=list(self.members.values())
                active=[t for t in ts if t.store.mesh_enabled()]
                if active and not self.udp:self._bind()
                if not active and self.udp:
                    self.udp.close();self.tcp.close();self.udp=self.tcp=None;self.port=0
                # Rotate membership dispatch order to avoid systematic first-Mesh priority.
                if ts:
                    offset=getattr(self,"_dispatch_offset",0)%len(ts);ts=ts[offset:]+ts[:offset];self._dispatch_offset=offset+1
                for t in ts:
                    try:
                        if t in active:
                            t.udp=self.udp;t.tcp=self.tcp;t.port=self.port
                            g=t.store.group();now=time.monotonic()
                            if now-t._last_broadcast>=7:
                                t._last_broadcast=now;t._broadcast(g)
                            t.try_priority(g);t._try_sync(g)
                            if now-getattr(t,'_last_orphan_cleanup',0)>3600:
                                t._last_orphan_cleanup=now
                                try:
                                    t.store.compact(g['groupId']);t.store.reclaim_orphan_payloads()
                                except (OSError,ValueError,sqlite3.Error):pass
                            if not t.store.weather_only() and now-getattr(t,'_chat_cleanup_i036',0)>60:
                                t._chat_cleanup_i036=now
                                try:
                                    if t.chat_ready():t.chat_relay.cleanup_expired()
                                except (OSError,ValueError,sqlite3.Error):pass
                            if not t.store.weather_only() and (t.store.root/"chat-accounts-i016.sqlite3").exists() and now-getattr(t,"_chat_tick",0)>.5:
                                t._chat_tick=now
                                t.queue_accounts()
                        else:t.udp=t.tcp=None;t.port=0
                    except Exception as e:
                        with t.lock:t.last_error='Membership scheduler: '+type(e).__name__
                self.error=''
            except Exception as e:self.error=type(e).__name__+': Mesh network unavailable'
            self.wakeup.wait(.5);self.wakeup.clear()
    def admit_source(self,address,discovery=False):
        """Limit unauthenticated input without retaining an unbounded source table."""
        now=time.monotonic()
        with self.lock:
            if discovery:
                # Up to 32 messages burst per source, replenished at 8/sec. Evict idle entries.
                for ip,(_,stamp) in list(self.discovery_sources.items()):
                    if now-stamp>120:self.discovery_sources.pop(ip,None)
                if address not in self.discovery_sources and len(self.discovery_sources)>=256:return False
                tokens,stamp=self.discovery_sources.get(address,(32,now));tokens=min(32,tokens+max(0,now-stamp)*8)
                if tokens<1:self.discovery_sources[address]=(tokens,now);return False
                self.discovery_sources[address]=(tokens-1,now);return True
            count=self.inbound_sources.get(address,0)
            if count>=4:return False
            self.inbound_sources[address]=count+1;return True
    def admit_authenticated(self,uid,mid):
        # UID is group-key authenticated, not a hardware identity; source/global caps remain authoritative.
        now=time.monotonic();key=(uid,mid)
        with self.lock:
            for k,(_,stamp) in list(self.auth_rate.items()):
                if now-stamp>120 and k not in self.auth_sessions:self.auth_rate.pop(k,None)
            if key in self.auth_sessions or sum(k[0]==uid for k in self.auth_sessions)>=4:return False
            if key not in self.auth_rate and len(self.auth_rate)>=2048:return False
            tokens,stamp=self.auth_rate.get(key,(12,now));tokens=min(12,tokens+max(0,now-stamp)*2)
            if tokens<1:self.auth_rate[key]=(tokens,now);return False
            self.auth_rate[key]=(tokens-1,now);self.auth_sessions[key]=now;return True
    def release_authenticated(self,uid,mid):
        with self.lock:self.auth_sessions.pop((uid,mid),None)
    def release_source(self,address):
        with self.lock:
            count=self.inbound_sources.get(address,0)
            if count<=1:self.inbound_sources.pop(address,None)
            else:self.inbound_sources[address]=count-1
    def _recv(self):
        sock=self.udp
        while self.running and sock is self.udp:
            try:
                packet,source=sock.recvfrom(MAX_HELLO+1)
                if len(packet)<49 or packet[:5]!=b'XMS2\x02':continue
                if not self.admit_source(source[0],discovery=True):continue
                gid=str(uuid.UUID(bytes=packet[5:21]));t=self.get(gid);t.accept_hello(packet,source)
            except socket.timeout:pass
            except (ValueError,KeyError,TypeError,UnicodeError):pass # malformed or foreign discovery
            except OSError as e:
                if sock is self.udp:self.error='Mesh discovery receive failed: '+type(e).__name__
                break
            except Exception:pass
    def _accept(self):
        server=self.tcp
        while self.running and server is self.tcp:
            try:
                s,addr=server.accept();s.settimeout(8)
                if not self.incoming.acquire(False):s.close();continue
                # Bounded independent inbound handshakes avoid outbound-pool deadlock.
                if not self.admit_source(addr[0]):self.incoming.release();s.close();continue
                try:threading.Thread(target=self._route,args=(s,addr),daemon=True).start()
                except Exception:self.release_source(addr[0]);self.incoming.release();s.close()
            except socket.timeout:pass
            except OSError:break
    def promote_inbound(self,purpose):
        # Transfer the current dedicated thread's admission slot after authentication.
        # No reconciliation/FILE worker holds the reserved handshake capacity.
        previous=getattr(self.inbound_phase,'slot',None)
        if previous is None:return True # direct test/embedded invocation
        target=self.inbound_file if purpose=='file' else self.inbound_chat if purpose=='chat' else self.inbound_mission
        if not target.acquire(False):return False
        self.inbound_phase.slot=target;previous.release();
        self.release_source(self.inbound_phase.address);self.inbound_phase.source_released=True;return True
    def _route(self,s,addr):
        self.inbound_phase.slot=self.incoming;self.inbound_phase.address=addr[0];self.inbound_phase.source_released=False
        try:
            with s:
                if _recv_all(s,5)!=b'XTP3\x03':return
                gid=read_string(s);t=self.get(gid)
                if not t.store.mesh_enabled():return
                s.settimeout(10);t._server_session(s,addr,gid,True)
        except Exception:pass
        finally:
            if not self.inbound_phase.source_released:self.release_source(addr[0])
            self.inbound_phase.slot.release();del self.inbound_phase.slot
    def stop(self):
        self.running=False;self.wakeup.set()
        for t in list(self.members.values()):t.cancel()
        for s in (self.udp,self.tcp):
            if s:s.close()
        self.executor.shutdown(wait=False,cancel_futures=True);self.priority_executor.shutdown(wait=False,cancel_futures=True);self.chat_accounts_executor.shutdown(wait=False,cancel_futures=True)
