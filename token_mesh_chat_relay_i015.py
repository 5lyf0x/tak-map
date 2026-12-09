"""Experimental Profile 1 durable relay; not an account endpoint or Chat UI.
No private keys, private plaintext or end-user receipts are created here.
"""
import os, sqlite3, shutil, threading, time
from pathlib import Path
from cryptography.exceptions import InvalidSignature
from token_mesh_chat_codec_i014 import canonical, loads, validate, verify, hexid, meshbytes, require

PROFILE={'v':1}
PAGE=128
TEXT_TTL_MS=30*86400000
FOREVER=9007199254740991
QUOTA=128*1024**2
RESERVE=64*1024**2
WIRE_QUOTA=5*1024**2//2
RESULTS={'stored','duplicate','deferred','rejected','missing'}

def supported(value):
    return type(value) is dict and set(value)=={'v'} and type(value['v']) is int and value['v']==1

class Relay:
    def __init__(self,root,mid,joined_ms=None):
        meshbytes(mid);self.mid=mid;self.path=Path(root)/'chat-relay-i015.sqlite3';self.lock=threading.RLock()
        fd=os.open(self.path,os.O_CREAT|os.O_NOFOLLOW|os.O_RDWR,0o600);os.fchmod(fd,0o600);os.close(fd)
        with self._db() as db:
            db.executescript('''CREATE TABLE IF NOT EXISTS records(id TEXT PRIMARY KEY, endpoint TEXT NOT NULL, kind TEXT NOT NULL, seq INTEGER, raw BLOB NOT NULL);
            CREATE UNIQUE INDEX IF NOT EXISTS endpoint_seq ON records(endpoint,seq) WHERE seq IS NOT NULL;
            CREATE UNIQUE INDEX IF NOT EXISTS endpoint_key ON records(endpoint) WHERE kind='key';
            CREATE TABLE IF NOT EXISTS conflicts(endpoint TEXT PRIMARY KEY, reason TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS peer_cursor(peer TEXT PRIMARY KEY, after_id TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS relay_scope(mid TEXT PRIMARY KEY); CREATE TABLE IF NOT EXISTS peer_ack(id TEXT PRIMARY KEY);''')
            if 'message_id' not in [row[1] for row in db.execute('PRAGMA table_info(records)')]:
                db.execute('ALTER TABLE records ADD COLUMN message_id TEXT')
            for rid,raw in db.execute("SELECT id,raw FROM records WHERE kind='receipt' AND message_id IS NULL").fetchall():
                db.execute('UPDATE records SET message_id=? WHERE id=?',(loads(raw)['body']['messageId'],rid))
            db.execute("CREATE INDEX IF NOT EXISTS receipt_message_i017 ON records(message_id,endpoint) WHERE kind='receipt'")
            db.execute('CREATE TABLE IF NOT EXISTS chat_replay_i028(peer TEXT, after_id TEXT, offset INTEGER NOT NULL, PRIMARY KEY(peer,after_id))')
            db.execute('CREATE TABLE IF NOT EXISTS chat_peer_ack_i032(peer TEXT,id TEXT,PRIMARY KEY(peer,id))')
            db.execute('CREATE TABLE IF NOT EXISTS chat_offer_i035(peer TEXT,id TEXT,at INTEGER,PRIMARY KEY(peer,id))')
            db.execute('CREATE TABLE IF NOT EXISTS relay_usage_i019 (id INTEGER PRIMARY KEY CHECK(id=1), bytes INTEGER NOT NULL, quota INTEGER NOT NULL, reserve INTEGER NOT NULL)')
            db.execute('INSERT OR IGNORE INTO relay_usage_i019 SELECT 1,coalesce(sum(length(raw)),0),?,? FROM records',(QUOTA,RESERVE))
            db.executescript("""CREATE TRIGGER IF NOT EXISTS relay_size_insert_i019 AFTER INSERT ON records BEGIN UPDATE relay_usage_i019 SET bytes=bytes+length(NEW.raw) WHERE id=1; END;
                CREATE TRIGGER IF NOT EXISTS relay_size_delete_i019 AFTER DELETE ON records BEGIN UPDATE relay_usage_i019 SET bytes=bytes-length(OLD.raw) WHERE id=1; END;""")
            db.execute("CREATE TABLE IF NOT EXISTS chat_retention_i035(id INTEGER PRIMARY KEY CHECK(id=1), joined INTEGER NOT NULL, clock INTEGER NOT NULL)")
            now=int(time.time()*1000)
            db.execute('INSERT OR IGNORE INTO chat_retention_i035 VALUES(1,?,?)',(int(joined_ms if joined_ms is not None else now),now))
            if 'expires' not in [row[1] for row in db.execute('PRAGMA table_info(records)')]:
                db.execute('ALTER TABLE records ADD COLUMN expires INTEGER NOT NULL DEFAULT 0')
                for rid,raw in db.execute("SELECT id,raw FROM records WHERE kind!='receipt'").fetchall():
                    h=loads(raw)['body'];db.execute('UPDATE records SET expires=? WHERE id=?',(h['createdAtMs']+TEXT_TTL_MS if h['kind']=='msg' else FOREVER,rid))
                db.execute("UPDATE records SET expires=COALESCE((SELECT p.expires FROM records p WHERE p.id=records.message_id AND p.kind='msg'),0) WHERE kind='receipt'")
            db.execute('CREATE INDEX IF NOT EXISTS chat_expiry_i035 ON records(expires)')
            # Keep compact replay and receipt facts outside the expiring payload inventory.
            db.executescript("""CREATE TABLE IF NOT EXISTS expired_chat_i036(id TEXT PRIMARY KEY, endpoint TEXT NOT NULL, seq INTEGER NOT NULL, kind TEXT NOT NULL, UNIQUE(endpoint,seq));
                CREATE TABLE IF NOT EXISTS archived_receipt_i036(message_id TEXT, endpoint TEXT, level INTEGER NOT NULL, PRIMARY KEY(message_id,endpoint));
                CREATE TABLE IF NOT EXISTS archived_name_i036(endpoint TEXT PRIMARY KEY, seq INTEGER NOT NULL, name TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS chat_rowid_i036(id INTEGER PRIMARY KEY CHECK(id=1), last INTEGER NOT NULL);""")
            db.execute('INSERT OR IGNORE INTO chat_rowid_i036 SELECT 1,coalesce(max(rowid),0) FROM records')
            db.execute('UPDATE chat_rowid_i036 SET last=max(last,(SELECT coalesce(max(rowid),0) FROM records)) WHERE id=1')
            rows=db.execute('SELECT mid FROM relay_scope').fetchall()
            if rows and rows!=[(mid,)]:raise ValueError('Chat relay scope mismatch')
            if not rows:db.execute('INSERT INTO relay_scope VALUES(?)',(mid,))
    def _db(self):
        # sqlite context manager commits but does not close; use explicit closing wrapper.
        return _Connection(self.path)
    @staticmethod
    def clock(db):
        db.execute('UPDATE chat_retention_i035 SET clock=max(clock,?) WHERE id=1',(int(time.time()*1000),))
        return db.execute('SELECT clock FROM chat_retention_i035 WHERE id=1').fetchone()[0]
    def joined(self):
        with self.lock,self._db() as db:return db.execute('SELECT joined FROM chat_retention_i035 WHERE id=1').fetchone()[0]
    @staticmethod
    def cutoff(value):
        # A negotiated recipient preference, not proof of membership or an authorization grant.
        return value if type(value) is int and 0<=value<=FOREVER-TEXT_TTL_MS else None
    def cleanup_expired(self,limit=256):
        # Transactionally preserve facts before deleting payloads; never recycle account ingestion rowids.
        with self.lock,self._db() as db:
            db.execute('PRAGMA secure_delete=ON');db.execute('BEGIN IMMEDIATE');now=self.clock(db)
            rows=db.execute("SELECT id,endpoint,seq,kind,raw FROM records WHERE expires<=? AND kind IN ('msg','receipt') ORDER BY expires,rowid LIMIT ?",(now,max(1,min(int(limit),1024)))).fetchall()
            for rid,eid,seq,kind,raw in rows:
                h=loads(raw)['body']
                db.execute('INSERT INTO expired_chat_i036 VALUES(?,?,?,?)',(rid,eid,seq,kind))
                if kind=='receipt':
                    db.execute('INSERT INTO archived_receipt_i036 VALUES(?,?,?) ON CONFLICT(message_id,endpoint) DO UPDATE SET level=max(level,excluded.level)',(h['messageId'],eid,2 if h['status']=='read' else 1))
                else:
                    db.execute('INSERT INTO archived_name_i036 VALUES(?,?,?) ON CONFLICT(endpoint) DO UPDATE SET seq=excluded.seq,name=excluded.name WHERE excluded.seq>seq',(eid,seq,h['callsign']))
                db.execute('DELETE FROM chat_peer_ack_i032 WHERE id=?',(rid,))
                db.execute('DELETE FROM chat_offer_i035 WHERE id=?',(rid,))
                db.execute('DELETE FROM records WHERE id=?',(rid,))
            return len(rows)
    @staticmethod
    def sequence_watermark(db,eid):
        return db.execute('SELECT max(coalesce((SELECT max(seq) FROM records WHERE endpoint=?),0),coalesce((SELECT max(seq) FROM expired_chat_i036 WHERE endpoint=?),0))',(eid,eid)).fetchone()[0]
    @classmethod
    def cutoff_expiry(cls,cutoff):
        cutoff=cls.cutoff(cutoff)
        return 0 if cutoff is None else cutoff+TEXT_TTL_MS
    def eligible(self,rid):
        with self.lock,self._db() as db:
            now=self.clock(db)
            return bool(db.execute('SELECT 1 FROM records WHERE id=? AND expires>? AND endpoint NOT IN (SELECT endpoint FROM conflicts)',(rid,now)).fetchone())
    def wire_get(self,rid,cutoff=None):
        with self.lock,self._db() as db:
            now=self.clock(db)
            row=db.execute("SELECT raw FROM records WHERE id=? AND expires>? AND (kind NOT IN ('msg','receipt') OR expires>=?) AND endpoint NOT IN (SELECT endpoint FROM conflicts)",(rid,now,self.cutoff_expiry(cutoff))).fetchone()
            return loads(row[0]) if row else None
    @staticmethod
    def _body(db,query,args):
        row=db.execute(query,args).fetchone();return loads(row[0])['body'] if row else None
    def admit(self,record,remote=False):
        try:
            raw=canonical(record);require(len(raw)<=16384);require(type(record) is dict and set(record)=={'body','id','sig'})
            body=record['body'];validate(body);require(body['meshId']==self.mid and hexid(record['id']))
            kind=body['kind'];eid=body['endpointId'];seq=body.get('seq')
            with self.lock,self._db() as db:
                db.execute('BEGIN IMMEDIATE')
                pinned=self._body(db,"SELECT raw FROM records WHERE endpoint=? AND kind='key'",(eid,))
                if kind!='key' and not pinned:return 'deferred'
                verify(record,self.mid,pinned if kind!='key' else None)
                if db.execute('SELECT 1 FROM conflicts WHERE endpoint=?',(eid,)).fetchone():return 'rejected'
                existing=db.execute('SELECT raw FROM records WHERE id=?',(record['id'],)).fetchone()
                now=self.clock(db)
                joined=db.execute('SELECT joined FROM chat_retention_i035 WHERE id=1').fetchone()[0]
                expiry=FOREVER
                if kind=='msg':
                    stamp=body['createdAtMs'];expiry=stamp+TEXT_TTL_MS
                    if expiry<=now or stamp>now+300000 or (remote and not existing and stamp<joined):return 'rejected'
                if db.execute('SELECT 1 FROM expired_chat_i036 WHERE id=?',(record['id'],)).fetchone():return 'rejected'
                if existing:
                    return 'duplicate' if db.execute('SELECT expires FROM records WHERE id=?',(record['id'],)).fetchone()[0]>now else 'rejected' 
                if (kind=='key' and pinned) or (seq is not None and (db.execute('SELECT 1 FROM records WHERE endpoint=? AND seq=?',(eid,seq)).fetchone() or db.execute('SELECT 1 FROM expired_chat_i036 WHERE endpoint=? AND seq=?',(eid,seq)).fetchone())):
                    db.execute('INSERT OR IGNORE INTO conflicts VALUES(?,?)',(eid,'key conflict' if kind=='key' else 'sequence fork'));return 'rejected'
                if kind=='receipt':
                    msg=self._body(db,'SELECT raw FROM records WHERE id=?',(body['messageId'],))
                    if not msg:return 'rejected' if db.execute("SELECT 1 FROM expired_chat_i036 WHERE id=? AND kind='msg'",(body['messageId'],)).fetchone() else 'deferred'
                    expiry=msg['createdAtMs']+TEXT_TTL_MS
                    if expiry<=now:return 'rejected' 
                    require(msg['kind']=='msg' and msg['endpointId']==body['to'] and eid!=body['to'])
                    require(msg['audience']=='group' or msg['recipient']==eid)
                    if db.execute('SELECT 1 FROM conflicts WHERE endpoint=?',(msg['endpointId'],)).fetchone():return 'rejected'
                if kind=='key' and db.execute("SELECT count(*) FROM records WHERE kind='key'").fetchone()[0]>=1024:return 'rejected'
                used,quota,reserve=db.execute('SELECT bytes,quota,reserve FROM relay_usage_i019 WHERE id=1').fetchone()
                if used+len(raw)>quota:return 'deferred'
                if shutil.disk_usage(self.path.parent).free<reserve+len(raw)*4:return 'deferred'
                db.execute('UPDATE chat_rowid_i036 SET last=last+1 WHERE id=1');rowid=db.execute('SELECT last FROM chat_rowid_i036 WHERE id=1').fetchone()[0]
                db.execute('INSERT INTO records(rowid,id,endpoint,kind,seq,raw,message_id,expires) VALUES(?,?,?,?,?,?,?,?)',(rowid,record['id'],eid,kind,seq,raw,body.get('messageId'),expiry))
            if kind=='receipt':
                import logging
                logging.getLogger('tak-map.token-mesh.chat').debug('Signed receipt stored id=%s message=%s signer=%s level=%s',record['id'],body['messageId'],eid,body['status'])
            return 'stored'
        except (ValueError,TypeError,KeyError,UnicodeError,OverflowError,InvalidSignature):return 'rejected'
    def limits(self,quota=None,reserve=None):
        with self.lock,self._db() as db:
            if quota is not None or reserve is not None:
                require(type(quota) is int and 16*1024**2<=quota<=2*1024**3 and type(reserve) is int and 64*1024**2<=reserve<=4*1024**3)
                db.execute('UPDATE relay_usage_i019 SET quota=?,reserve=? WHERE id=1',(quota,reserve))
            used,quota,reserve=db.execute('SELECT bytes,quota,reserve FROM relay_usage_i019 WHERE id=1').fetchone()
            return dict(used=used,quota=quota,reserve=reserve,full=used>=quota)
    def get(self,rid):
        with self.lock,self._db() as db:
            r=db.execute('SELECT raw FROM records WHERE id=? AND endpoint NOT IN (SELECT endpoint FROM conflicts)',(rid,)).fetchone()
            return loads(r[0]) if r else None
    def acked(self,rid):
        with self.lock,self._db() as db:return bool(db.execute("SELECT 1 FROM peer_ack WHERE id=?",(rid,)).fetchone())
    def acknowledge(self,ids):
        with self.lock,self._db() as db:db.executemany("INSERT OR IGNORE INTO peer_ack SELECT id FROM records WHERE id=?",[(i,) for i in ids])
    def priority_page(self,peer,cutoff=None):
        # Bounded categories; old work cannot be displaced by newly generated records.
        # Prefer receipts whose dependencies this peer already positively acknowledged.
        with self.lock,self._db() as db:
            ids=[]
            now=self.clock(db)
            base=f"SELECT r.id FROM records r LEFT JOIN chat_offer_i035 o ON o.id=r.id AND o.peer=? WHERE r.expires>{now} AND (r.kind NOT IN ('msg','receipt') OR r.expires>={self.cutoff_expiry(cutoff)}) AND r.endpoint NOT IN (SELECT endpoint FROM conflicts) AND NOT EXISTS(SELECT 1 FROM chat_peer_ack_i032 a WHERE a.peer=? AND a.id=r.id) AND "
            for predicate,limit in (("r.kind='key'",8),("r.kind IN ('msg','callsign')",12)):
                ids.extend(r[0] for r in db.execute(base+predicate+" ORDER BY COALESCE(o.at,0),r.rowid LIMIT ?",(peer,peer,limit)))
            dep="EXISTS(SELECT 1 FROM chat_peer_ack_i032 a WHERE a.peer=? AND a.id=r.message_id) AND EXISTS(SELECT 1 FROM records k JOIN chat_peer_ack_i032 a ON a.id=k.id WHERE k.endpoint=r.endpoint AND k.kind='key' AND a.peer=?)"
            ready=[r[0] for r in db.execute(base+"r.kind='receipt' AND "+dep+" ORDER BY COALESCE(o.at,0),r.rowid LIMIT 12",(peer,peer,peer,peer))]
            fallback=[r[0] for r in db.execute(base+"r.kind='receipt' AND NOT ("+dep+") ORDER BY COALESCE(o.at,0),r.rowid LIMIT 12",(peer,peer,peer,peer))]
            preferred=min(len(ready),11 if fallback else 12)
            receipts=ready[:preferred]+fallback[:12-preferred]
            receipts+=ready[preferred:preferred+12-len(receipts)]
            offered=ids+receipts
            db.execute('DELETE FROM chat_offer_i035 WHERE at<?',(now-86400000,))
            if db.execute('SELECT count(*) FROM chat_offer_i035').fetchone()[0]>262144:db.execute('DELETE FROM chat_offer_i035 WHERE rowid IN (SELECT rowid FROM chat_offer_i035 ORDER BY at LIMIT 4096)')
            db.executemany('INSERT OR REPLACE INTO chat_offer_i035 VALUES(?,?,?)',[(peer,rid,now) for rid in offered])
            return '',sorted(offered),True
    def priority_ack(self,peer,ids):
        with self.lock,self._db() as db:
            if db.execute('SELECT count(*) FROM chat_peer_ack_i032').fetchone()[0]>=262144:
                db.execute('DELETE FROM chat_peer_ack_i032 WHERE rowid IN (SELECT rowid FROM chat_peer_ack_i032 ORDER BY rowid LIMIT 4096)')
            db.executemany('INSERT OR IGNORE INTO chat_peer_ack_i032 SELECT ?,id FROM records WHERE id=?',[(peer,i) for i in ids])
    def page(self,peer,callsign_v1=False,cutoff=None):
        with self.lock,self._db() as db:
            r=db.execute('SELECT after_id FROM peer_cursor WHERE peer=?',(peer,)).fetchone();after=r[0] if r else ''
            now=self.clock(db)
            ids=[r[0] for r in db.execute('SELECT id FROM records WHERE id>? AND expires>? AND (kind NOT IN (\'msg\',\'receipt\') OR expires>=?) AND endpoint NOT IN (SELECT endpoint FROM conflicts) AND (kind!=\'callsign\' OR ?) ORDER BY id LIMIT 129',(after,now,self.cutoff_expiry(cutoff),int(callsign_v1)))]
            return after,ids[:PAGE],len(ids)<=PAGE
    def replay_offset(self,peer,after):
        with self.lock,self._db() as db:
            row=db.execute('SELECT offset FROM chat_replay_i028 WHERE peer=? AND after_id=?',(peer,after)).fetchone()
            return row[0] if row else 0
    def replay_acked(self,peer,after,offset):
        with self.lock,self._db() as db:
            if db.execute('SELECT count(*) FROM chat_replay_i028').fetchone()[0]>=4096:
                db.execute('DELETE FROM chat_replay_i028 WHERE rowid IN (SELECT rowid FROM chat_replay_i028 ORDER BY rowid LIMIT 256)')
            db.execute('INSERT OR REPLACE INTO chat_replay_i028 VALUES(?,?,?)',(peer,after,(offset+8)%128))
    def advance(self,peer,ids,end):
        with self.lock,self._db() as db:
            # Bounded cursor hints; loss simply restarts a scan.
            if db.execute('SELECT count(*) FROM peer_cursor').fetchone()[0]>=1024 and not db.execute('SELECT 1 FROM peer_cursor WHERE peer=?',(peer,)).fetchone():db.execute('DELETE FROM peer_cursor')
            db.execute('INSERT OR REPLACE INTO peer_cursor VALUES(?,?)',(peer,'' if end else ids[-1]))

class _Connection:
    def __init__(self,path):
        self.db=sqlite3.connect(path,timeout=3)
        try:self.db.execute('PRAGMA synchronous=FULL')
        except BaseException:
            self.db.close();raise
    def __enter__(self):return self.db
    def __exit__(self,typ,value,tb):
        try:return self.db.__exit__(typ,value,tb)
        finally:self.db.close()

class Exchange:
    def __init__(self,ch,relay,peer,guard,admit=None,callsign_v1=False,priority=False,peer_cutoff=None):
        self.priority=priority;self.peer_cutoff=relay.cutoff(peer_cutoff);self.raw_peer=peer;self.callsign_v1=callsign_v1;self.ch=ch;self.relay=relay;self.peer=peer+(':callsign-v1' if callsign_v1 else '');self.guard=guard;self.admit=admit or relay.admit
        self.deadline=time.monotonic()+15;self.sent=0;self.received=0;self.stage="start"
    def check(self):
        self.guard();left=self.deadline-time.monotonic()
        if left<=0:raise TimeoutError('Chat phase deadline')
        return left
    def send(self,typ,**fields):
        self.stage='send '+typ;self.check();f=dict(type=typ,v=1,meshId=self.relay.mid,**fields);self.sent+=len(canonical(f));require(self.sent<=WIRE_QUOTA);getattr(self.ch,'send_chat',self.ch.send)(f);self.check()
    def recv(self,types,fields):
        self.stage='receive '+ '/'.join(sorted(types));self.check();f=self.ch.recv();self.check();require(type(f) is dict and f.get('type') in types and type(f.get('v')) is int and f['v']==1 and f.get('meshId')==self.relay.mid and set(f)=={'type','v','meshId'}|set(fields[f['type']]));self.received+=len(canonical(f));require(self.received<=WIRE_QUOTA);return f
    @staticmethod
    def ids(ids):
        require(type(ids) is list and len(ids)<=PAGE and all(hexid(x) for x in ids) and ids==sorted(set(ids)));return ids
    def offer(self):
        after,ids,end=self.relay.priority_page(self.raw_peer,self.peer_cutoff) if self.priority else self.relay.page(self.peer,self.callsign_v1,self.peer_cutoff);self.send('CHAT_INV',after=after,ids=ids,end=end)
        wanted=self.ids(self.recv({'CHAT_WANT'},{'CHAT_WANT':{'ids'}})['ids']);require(set(wanted)<=set(ids))
        missing=set()
        for rid in wanted:
            r=self.relay.wire_get(rid,self.peer_cutoff)
            if r:self.send('CHAT_RECORD',record=r)
            else:missing.add(rid);self.send('CHAT_MISSING',id=rid)
        results=self.recv({'CHAT_ACK'},{'CHAT_ACK':{'results'}})['results'];require(type(results) is list and len(results)==len(wanted))
        for rid,r in zip(wanted,results):require(type(r) is dict and set(r)=={'id','result'} and r['id']==rid and r['result'] in RESULTS and (rid not in missing or r['result']=='missing'))
        self.relay.acknowledge([r["id"] for r in results if r["result"] in ("stored","duplicate")])
        self.relay.priority_ack(self.raw_peer,[r["id"] for r in results if r["result"] in ("stored","duplicate")])
        if not self.priority:self.relay.advance(self.peer,ids,end)
    def accept(self):
        inv=self.recv({'CHAT_INV'},{'CHAT_INV':{'after','ids','end'}});ids=self.ids(inv['ids']);after=inv['after'];end=inv['end']
        require((after=='' or hexid(after)) and type(end) is bool and (ids or end) and all(x>after for x in ids))
        offset=self.relay.replay_offset(self.peer,after);wanted=[rid for i,rid in enumerate(ids) if self.priority or not self.relay.get(rid) or (i-offset)%128<8];self.send('CHAT_WANT',ids=wanted);results=[]
        for rid in wanted:
            f=self.recv({'CHAT_RECORD','CHAT_MISSING'},{'CHAT_RECORD':{'record'},'CHAT_MISSING':{'id'}})
            if f['type']=='CHAT_MISSING':require(f['id']==rid);result='missing'
            else:
                r=f['record'];require(type(r) is dict and r.get('id')==rid);self.check();result='rejected' if not self.callsign_v1 and r.get('body',{}).get('kind')=='callsign' else self.admit(r)
            results.append(dict(id=rid,result=result))
        self.send('CHAT_ACK',results=results)
        if not self.priority:self.relay.replay_acked(self.peer,after,offset)
    def run(self,client):
        # Channel enforces deadline at every encrypted frame and underlying read.
        old=getattr(self.ch,'deadline',None);self.ch.deadline=self.deadline
        try:
            if client:self.offer();self.accept();self.send('CHAT_DONE');self.recv({'CHAT_DONE'},{'CHAT_DONE':set()})
            else:self.accept();self.offer();self.recv({'CHAT_DONE'},{'CHAT_DONE':set()});self.send('CHAT_DONE')
        finally:self.ch.deadline=old
