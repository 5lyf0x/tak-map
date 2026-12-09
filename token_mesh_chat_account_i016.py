"""Account-local endpoint storage and messaging on the existing per-Mesh relay.
Server-local AES key protection (not hardware-backed). No private material in APIs.
"""
import os, sqlite3, time, uuid, json, hmac, hashlib, secrets
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from token_mesh_chat_codec_i014 import verify
from pathlib import Path
from contextlib import contextmanager
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.asymmetric import ec
from token_mesh_chat_codec_i014 import (canonical,loads,require,keygen,key_record,sign,sha,public,
    unb64,b64,fingerprint,direct_id,encrypt_direct,decrypt_direct,text,hexid,MAX_INT)

class Accounts:
    def __init__(self,relay,origin,authorize=None):
        self.relay=relay;self.mid=relay.mid;self.origin=origin;self.lock=relay.lock;self.authorize=authorize
        self.path=relay.path.parent/'chat-accounts-i016.sqlite3';p=relay.path.parent/'chat-protection-i016.key'
        with self.lock:
            if self.path.exists() and not p.exists():raise ValueError('Chat protection key missing; identity recovery required')
            if not p.exists():
                fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
                with os.fdopen(fd,'wb') as f:f.write(os.urandom(32));f.flush();os.fsync(f.fileno())
            if p.is_symlink() or p.stat().st_mode&0o077:raise ValueError('Unsafe Chat protection key permissions')
            self.protection=p.read_bytes();self.aes=AESGCM(self.protection)
            fd=os.open(self.path,os.O_CREAT|os.O_NOFOLLOW|os.O_RDWR,0o600);os.fchmod(fd,0o600);os.close(fd)
            with self.db() as d:
                d.executescript('''CREATE TABLE IF NOT EXISTS identity(account TEXT PRIMARY KEY, eid TEXT UNIQUE NOT NULL, secret BLOB NOT NULL, seq INTEGER NOT NULL, cursor INTEGER NOT NULL DEFAULT 0);
                CREATE TABLE IF NOT EXISTS trust(account TEXT, eid TEXT, fp TEXT NOT NULL, blocked INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(account,eid));
                CREATE TABLE IF NOT EXISTS history(account TEXT, id TEXT, body BLOB NOT NULL, stamp INTEGER, eid TEXT, seq INTEGER, incoming INTEGER, read INTEGER DEFAULT 0, hidden INTEGER DEFAULT 0, PRIMARY KEY(account,id));
                CREATE TABLE IF NOT EXISTS outbox(account TEXT,id TEXT,record BLOB NOT NULL, PRIMARY KEY(account,id));
                CREATE TABLE IF NOT EXISTS receipt(account TEXT,id TEXT,status TEXT, PRIMARY KEY(account,id,status));
                CREATE TABLE IF NOT EXISTS pending(account TEXT,id TEXT, PRIMARY KEY(account,id)); CREATE TABLE IF NOT EXISTS preferences(account TEXT PRIMARY KEY, value TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS recipient_snapshot(account TEXT,id TEXT,endpoint TEXT,PRIMARY KEY(account,id,endpoint));
                CREATE TABLE IF NOT EXISTS snapshot_marker(account TEXT,id TEXT,PRIMARY KEY(account,id));
                CREATE TABLE IF NOT EXISTS account_scope(account TEXT PRIMARY KEY, realm TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS receipt_preferences_i018(account TEXT PRIMARY KEY, enabled INTEGER NOT NULL CHECK(enabled IN (0,1)));''')
                if 'conversation' not in [row[1] for row in d.execute('PRAGMA table_info(history)')]:
                    d.execute('ALTER TABLE history ADD COLUMN conversation TEXT')
                for row in d.execute('SELECT account,id,body FROM history WHERE conversation IS NULL').fetchall():
                    d.execute('UPDATE history SET conversation=? WHERE account=? AND id=?',(self.open(row[0],row[1],row[2])['conversationId'],row[0],row[1]))
                d.execute('CREATE INDEX IF NOT EXISTS history_page_i017 ON history(account,conversation,hidden,stamp DESC,eid DESC,seq DESC,id DESC)')
                d.execute('CREATE INDEX IF NOT EXISTS history_sender_i033 ON history(account,conversation,eid,seq,stamp)')
                d.execute('CREATE TABLE IF NOT EXISTS cleared_chat_i029(account TEXT, id TEXT, PRIMARY KEY(account,id))')
                d.execute('CREATE TABLE IF NOT EXISTS read_intent_i030(account TEXT,id TEXT,PRIMARY KEY(account,id))')
                d.execute('CREATE TABLE IF NOT EXISTS requests(account TEXT, request TEXT, id TEXT, digest TEXT, PRIMARY KEY(account,request))')
                d.execute('CREATE INDEX IF NOT EXISTS chat_request_id_i032 ON requests(account,id)')
                d.execute('CREATE TABLE IF NOT EXISTS callsign_intent_i031(account TEXT PRIMARY KEY, name TEXT NOT NULL)')
                d.execute('CREATE TABLE IF NOT EXISTS callsign_local_i031(account TEXT PRIMARY KEY, name TEXT NOT NULL, seq INTEGER NOT NULL)')
                d.execute('CREATE TABLE IF NOT EXISTS failed_chat_i030(account TEXT,id TEXT,record BLOB NOT NULL,PRIMARY KEY(account,id))')
                d.execute('CREATE INDEX IF NOT EXISTS history_unread_i017 ON history(account,hidden,incoming,read)')
                # Pending entries are only hints to durable relay ciphertext. Cap legacy hints too;
                # a trust change replays the durable relay inventory rather than discarding messages.
                d.execute('DELETE FROM pending WHERE rowid NOT IN (SELECT rowid FROM pending ORDER BY rowid LIMIT 256)')
    @contextmanager
    def db(self):
        d=sqlite3.connect(self.path,timeout=5)
        try:
            d.execute('PRAGMA synchronous=FULL');d.row_factory=sqlite3.Row
            with d:yield d
        finally:d.close()
    def seal(self,account,scope,value):
        iv=os.urandom(12);return iv+self.aes.encrypt(iv,canonical(value),canonical([self.mid,account,scope]))
    def open(self,account,scope,value):
        return loads(self.aes.decrypt(value[:12],value[12:],canonical([self.mid,account,scope])))
    def bind_scope(self,account,realm):
        require(type(realm) is str and 0<len(realm)<=2048)
        with self.lock,self.db() as d:
            old=d.execute('SELECT realm FROM account_scope WHERE account=?',(account,)).fetchone()
            require(not old or old[0]==realm)
            require(self.authorize is None or self.authorize(account,realm))
            d.execute('INSERT OR IGNORE INTO account_scope VALUES(?,?)',(account,realm))
    def allowed(self,account):
        if self.authorize is None:return True
        with self.db() as d:
            row=d.execute('SELECT realm FROM account_scope WHERE account=?',(account,)).fetchone()
        return bool(self.authorize(account,row[0] if row else None))
    def identity(self,account,callsign=None):
        require(isinstance(account,str) and 0<len(account)<=1024 and self.allowed(account))
        with self.lock,self.db() as d:
            r=d.execute('SELECT * FROM identity WHERE account=?',(account,)).fetchone()
            if not r:
                require(callsign is not None);text(callsign,96);a,b=keygen(),keygen();k=key_record(self.mid,self.origin,callsign,a,b);eid=k['body']['endpointId']
                secret=self.seal(account,'identity',{'sign':format(a.private_numbers().private_value,'064x'),'enc':format(b.private_numbers().private_value,'064x'),'key':k})
                d.execute('INSERT INTO identity(account,eid,secret,seq) VALUES(?,?,?,0)',(account,eid,secret));d.execute('INSERT INTO outbox VALUES(?,?,?)',(account,k['id'],self.seal(account,k['id'],k)))
                r=d.execute('SELECT * FROM identity WHERE account=?',(account,)).fetchone()
            data=self.open(account,'identity',r['secret']);a,b=[ec.derive_private_key(int(data[k],16),ec.SECP256R1()) for k in ('sign','enc')]
            return r['eid'],data['key'],a,b
    def announce_callsign(self,account,callsign,immediate=True):
        text(callsign,96);require(self.allowed(account))
        with self.lock:
            with self.db() as d:
                if not d.execute('SELECT 1 FROM identity WHERE account=?',(account,)).fetchone():return
                d.execute('INSERT OR REPLACE INTO callsign_intent_i031 VALUES(?,?)',(account,callsign))
            if immediate:self._announce_pending(account)
    def _announce_pending(self,account):
        with self.lock:
            eid,k,a,b=self.identity(account)
            with self.db() as d:
                row=d.execute('SELECT name FROM callsign_intent_i031 WHERE account=?',(account,)).fetchone()
                if not row:return
                name=row[0];old=d.execute('SELECT name,seq FROM callsign_local_i031 WHERE account=?',(account,)).fetchone()
                with self.relay._db() as r: prior,prior_seq=self.latest_name(r,k['body'])
                if name==(old[0] if old and old[1]>prior_seq else prior):
                    d.execute('DELETE FROM callsign_intent_i031 WHERE account=?',(account,));return
                self._outbox_room(d)
            seq=self.reserve(account)
            rec=sign(dict(v=1,kind='callsign',meshId=self.mid,endpointId=eid,seq=seq,createdAtMs=int(time.time()*1000),callsign=name),a)
            with self.db() as d:
                d.execute('INSERT INTO outbox VALUES(?,?,?)',(account,rec['id'],self.seal(account,rec['id'],rec)))
                d.execute('INSERT OR REPLACE INTO callsign_local_i031 VALUES(?,?,?)',(account,name,seq))
                d.execute('DELETE FROM callsign_intent_i031 WHERE account=?',(account,))
            self.flush(account)
    @staticmethod
    def latest_name(r,key):
        row=r.execute("SELECT raw,seq FROM records WHERE endpoint=? AND kind IN ('msg','callsign') ORDER BY seq DESC LIMIT 1",(key['endpointId'],)).fetchone()
        archived=r.execute('SELECT name,seq FROM archived_name_i036 WHERE endpoint=?',(key['endpointId'],)).fetchone()
        if archived and (not row or archived[1]>row[1]):return (archived[0],archived[1])
        return (loads(row[0])['body']['callsign'],row[1]) if row else (key['callsign'],0)
    @staticmethod
    def display_name(r,key):return Accounts.latest_name(r,key)[0]
    def reserve(self,account):
        with self.db() as d:
            d.execute('BEGIN IMMEDIATE');r=d.execute('SELECT seq,eid FROM identity WHERE account=?',(account,)).fetchone();require(r and r[0]<MAX_INT)
            with self.relay._db() as relay:
                watermark=self.relay.sequence_watermark(relay,r[1])
                require(not relay.execute('SELECT 1 FROM conflicts WHERE endpoint=?',(r[1],)).fetchone())
            if watermark>r[0]:raise ValueError('Chat sequence rollback detected; protected identity recovery required')
            n=r[0]+1;d.execute('UPDATE identity SET seq=? WHERE account=?',(n,account));return n
    def key(self,eid):
        require(hexid(eid))
        with self.relay._db() as d:
            r=d.execute("SELECT raw FROM records WHERE endpoint=? AND kind='key' AND endpoint NOT IN (SELECT endpoint FROM conflicts)",(eid,)).fetchone()
        return loads(r[0])['body'] if r else None
    def fp(self,k):return fingerprint(self.mid,unb64(k['signPub'],65),unb64(k['encPub'],65))
    def trust(self,account,eid,fp):
        with self.lock,self.db() as d:
            k=self.key(eid);require(k and fp==self.fp(k) and not self.blocked(d,account,eid));d.execute('INSERT INTO trust VALUES(?,?,?,0) ON CONFLICT(account,eid) DO UPDATE SET fp=excluded.fp,blocked=0',(account,eid,fp))
            # Re-evaluate durable records that could not be queued while unverified.
            d.execute('UPDATE identity SET cursor=0 WHERE account=?',(account,))
    def trusted(self,d,account,eid,k):
        r=d.execute('SELECT fp,blocked FROM trust WHERE account=? AND eid=?',(account,eid)).fetchone();return bool(r and not r[1] and k and r[0]==self.fp(k))
    def blocked(self,d,account,eid):
        r=d.execute('SELECT blocked FROM trust WHERE account=? AND eid=?',(account,eid)).fetchone();return bool(r and r[0])
    def block(self,account,eid,value):
        require(hexid(eid) and type(value) is bool)
        with self.lock,self.db() as d:d.execute('INSERT INTO trust VALUES(?,?,?,?) ON CONFLICT(account,eid) DO UPDATE SET blocked=excluded.blocked',(account,eid,'',int(value)))
    def flush(self,account):
        if not self.allowed(account):return
        with self.lock,self.db() as d:
            rows=d.execute('SELECT id,record FROM outbox WHERE account=? ORDER BY rowid LIMIT 256',(account,)).fetchall()
            for r in rows:
                rec=self.open(account,r['id'],r['record']);result=self.relay.admit(rec)
                if result in ('stored','duplicate'):d.execute('DELETE FROM outbox WHERE account=? AND id=?',(account,r['id']))
                elif result=='rejected' and rec['body']['kind']=='receipt' and not self.relay.eligible(rec['body']['messageId']):
                    d.execute('DELETE FROM outbox WHERE account=? AND id=?',(account,r['id']))
                elif result=='rejected' and rec['body']['kind']=='msg':
                    d.execute('INSERT OR REPLACE INTO failed_chat_i030 VALUES(?,?,?)',(account,r['id'],r['record']))
                    d.execute('DELETE FROM outbox WHERE account=? AND id=?',(account,r['id']))
    def retry_failed(self,account,rid):
        require(hexid(rid) and self.allowed(account))
        with self.lock:
            with self.db() as d:
                row=d.execute('SELECT f.record FROM failed_chat_i030 f JOIN history h ON h.account=f.account AND h.id=f.id WHERE f.account=? AND f.id=? AND h.hidden=0 AND h.incoming=0',(account,rid)).fetchone();require(row is not None)
                rec=self.open(account,rid,row[0]);peer=rec['body'].get('recipient')
                if peer:require(self.trusted(d,account,peer,self.key(peer)))
                self._outbox_room(d);d.execute('INSERT OR IGNORE INTO outbox VALUES(?,?,?)',(account,rid,row[0]));d.execute('DELETE FROM failed_chat_i030 WHERE account=? AND id=?',(account,rid))
            self.flush(account)
    def _outbox_room(self,d):
        count,size=d.execute('SELECT count(*),coalesce(sum(length(record)),0) FROM outbox').fetchone()
        if count>=4096 or size>=32*1024**2:raise ValueError('Chat outbox is full; synchronize before sending additional messages')
    def send(self,account,callsign,message,recipient=None,request_id=None,immediate=True):
        text(message);text(callsign,96);require(isinstance(request_id,str) and str(uuid.UUID(request_id))==request_id)
        with self.lock:
            eid,k,a,b=self.identity(account,callsign)
            self.announce_callsign(account,callsign,immediate)
            with self.db() as d:
                d.execute('CREATE TABLE IF NOT EXISTS requests(account TEXT, request TEXT, id TEXT, digest TEXT, PRIMARY KEY(account,request))')
                digest=hmac.new(self.protection,canonical([account,message,recipient]),hashlib.sha256).hexdigest();old=d.execute('SELECT id,digest FROM requests WHERE account=? AND request=?',(account,request_id)).fetchone()
                if old:require(old['digest']==digest);return old['id']
                self._outbox_room(d)
                rk=self.key(recipient) if recipient is not None else None
                if recipient is not None:require(recipient!=eid and self.trusted(d,account,recipient,rk))
            n=self.reserve(account);h=dict(v=1,kind='msg',meshId=self.mid,endpointId=eid,seq=n,createdAtMs=int(time.time()*1000),callsign=callsign,audience='direct' if recipient else 'group',conversationId=direct_id(self.mid,eid,recipient) if recipient else 'm:'+self.mid,recipient=recipient)
            rec=encrypt_direct(h,message,a,rk,self.fp(rk)) if recipient else sign(dict(h,payload={'text':message}),a);rid=rec['id']
            with self.db() as d:
                self._history(d,account,rec,message,False)
                # Freeze known non-conflicting endpoints at send; no inferred historical roster.
                with self.relay._db() as r:
                    peers=[recipient] if recipient else [x[0] for x in r.execute("SELECT endpoint FROM records WHERE kind='key' AND endpoint!=? AND endpoint NOT IN (SELECT endpoint FROM conflicts)",(eid,)) if not self.blocked(d,account,x[0])]
                d.execute('INSERT INTO snapshot_marker VALUES(?,?)',(account,rid))
                d.executemany('INSERT INTO recipient_snapshot VALUES(?,?,?)',[(account,rid,peer) for peer in peers])
                d.execute('INSERT INTO outbox VALUES(?,?,?)',(account,rid,self.seal(account,rid,rec)));d.execute('INSERT INTO requests VALUES(?,?,?,?)',(account,request_id,rid,digest))
            if immediate:self.flush(account)
            return rid
    def _history(self,d,account,rec,message,incoming):
        h=rec['body'];v={k:x for k,x in h.items() if k!='payload'};v['text']=message
        hidden=bool(d.execute('SELECT 1 FROM cleared_chat_i029 WHERE account=? AND id=?',(account,rec['id'])).fetchone())
        d.execute('INSERT OR IGNORE INTO history(account,id,body,stamp,eid,seq,incoming,read,conversation,hidden) VALUES(?,?,?,?,?,?,?,?,?,?)',(account,rec['id'],self.seal(account,rec['id'],v),h['createdAtMs'],h['endpointId'],h['seq'],int(incoming),int(not incoming),h['conversationId'],int(hidden)))
    def _receipt(self,account,rid,status):
        if not self.relay.eligible(rid):return
        eid,k,a,b=self.identity(account)
        with self.db() as d:
            r=d.execute("SELECT * FROM history WHERE account=? AND id=? AND incoming=1 AND (hidden=0 OR ?='delivered')",(account,rid,status)).fetchone()
            if not r or d.execute('SELECT 1 FROM receipt WHERE account=? AND id=? AND status=?',(account,rid,status)).fetchone():return
            self._outbox_room(d)
            h=self.open(account,rid,r['body']);sender=h['endpointId'];key=self.key(sender)
            if not key or self.blocked(d,account,sender) or (h['audience']=='direct' and not self.trusted(d,account,sender,key)):return
        n=self.reserve(account);rec=sign(dict(v=1,kind='receipt',meshId=self.mid,endpointId=eid,seq=n,createdAtMs=int(time.time()*1000),messageId=rid,to=sender,status=status),a)
        with self.db() as d:
            d.execute('INSERT INTO receipt VALUES(?,?,?)',(account,rid,status));d.execute('INSERT INTO outbox VALUES(?,?,?)',(account,rec['id'],self.seal(account,rec['id'],rec)))
        import logging
        logging.getLogger('tak-map.token-mesh.chat').info('SIGNED_RECEIPT_CREATED id=%s message=%s signer=%s mesh=%s status=%s',rec['id'],rid,eid,self.mid,status)
    def ingest(self,account):
        with self.lock:
            eid,k,a,b=self.identity(account);self.flush(account)
            with self.db() as d,self.relay._db() as r:
                cursor=d.execute('SELECT cursor FROM identity WHERE account=?',(account,)).fetchone()[0]
                rows=r.execute('SELECT rowid,raw FROM records WHERE rowid>? ORDER BY rowid LIMIT 256',(cursor,)).fetchall()
                pending=d.execute('SELECT id FROM pending WHERE account=? LIMIT 256',(account,)).fetchall()
                for hint in pending:
                    if r.execute('SELECT 1 FROM expired_chat_i036 WHERE id=?',(hint[0],)).fetchone():d.execute('DELETE FROM pending WHERE account=? AND id=?',(account,hint[0]))
                records=[(None,x) for p in pending if (x:=self.relay.get(p[0]))]+[(x[0],loads(x[1])) for x in rows]
                last=cursor
                delivered=[]
                for position,rec in records:
                    if position is not None:last=position
                    h=rec['body'];sender=h['endpointId'];rid=rec['id']
                    if h['kind']=='msg' and not self.relay.eligible(rid):continue
                    if h['kind']!='msg' or sender==eid or (h['audience']=='direct' and h['recipient']!=eid):continue
                    key=self.key(sender)
                    if not key or self.blocked(d,account,sender):continue
                    if h['audience']=='direct' and not self.trusted(d,account,sender,key):
                        if not d.execute('SELECT 1 FROM pending WHERE account=? AND id=?',(account,rid)).fetchone():
                            if d.execute('SELECT count(*) FROM pending').fetchone()[0]<256:d.execute('INSERT OR IGNORE INTO pending VALUES(?,?)',(account,rid))
                        continue
                    try:msg=h['payload']['text'] if h['audience']=='group' else decrypt_direct(rec,self.mid,key,self.fp(key),k['body'],b)
                    except Exception:continue
                    self._history(d,account,rec,msg,True);d.execute('DELETE FROM pending WHERE account=? AND id=?',(account,rid));delivered.append(rid)
                if last!=cursor:d.execute('UPDATE identity SET cursor=? WHERE account=?',(last,account))
            # Retry receipt creation after interruption, independently of cursor advancement.
            with self.db() as d:
                missing=d.execute("SELECT id FROM history h WHERE account=? AND incoming=1 AND stamp>? AND NOT EXISTS(SELECT 1 FROM receipt r WHERE r.account=h.account AND r.id=h.id AND r.status='delivered') LIMIT 256",(account,int(time.time()*1000)-30*86400000)).fetchall()
            for row in missing:self._receipt(account,row[0],'delivered')
            self._retry_read_intents(account)
            self.flush(account)
    def _retry_read_intents(self,account):
        if not self.read_receipts(account):return
        with self.db() as d:ids=[r[0] for r in d.execute('SELECT id FROM read_intent_i030 WHERE account=? LIMIT 256',(account,))]
        for rid in ids:
            if not self.relay.eligible(rid):
                with self.db() as d:d.execute('DELETE FROM read_intent_i030 WHERE account=? AND id=?',(account,rid))
                continue
            self._receipt(account,rid,'read')
            with self.db() as d:
                if d.execute("SELECT 1 FROM receipt WHERE account=? AND id=? AND status='read'",(account,rid)).fetchone() or not d.execute('SELECT 1 FROM history WHERE account=? AND id=? AND hidden=0 AND incoming=1',(account,rid)).fetchone():d.execute('DELETE FROM read_intent_i030 WHERE account=? AND id=?',(account,rid))
    def tick(self):
        with self.lock,self.db() as d:accounts=[r[0] for r in d.execute('SELECT account FROM identity')]
        for account in accounts:
            if not self.allowed(account):continue
            try:self.ingest(account);self._announce_pending(account)
            except (ValueError,sqlite3.Error):continue
    def read(self,account,rid):
        self.read_many(account,[rid])
    def read_many(self,account,ids,conversation=None,immediate=True,visibility=None):
        require(type(ids) is list and 0<len(ids)<=200 and all(hexid(rid) for rid in ids) and self.allowed(account))
        with self.lock:
            enabled=self.read_receipts(account)
            with self.db() as d:
                for rid in set(ids):
                    row=d.execute('SELECT read,conversation FROM history WHERE account=? AND id=? AND hidden=0 AND incoming=1',(account,rid)).fetchone()
                    if not row or conversation is not None and row['conversation']!=conversation:continue
                    if not row['read']:
                        d.execute('UPDATE history SET read=1 WHERE account=? AND id=?',(account,rid))
                        import logging
                        logging.getLogger('tak-map.token-mesh.chat').info('VISIBLE_READ_ADMITTED id=%s endpoint=%s mesh=%s conversation=%s view=%s generation=%s receipt_enabled=%s',rid,d.execute('SELECT eid FROM identity WHERE account=?',(account,)).fetchone()[0],self.mid,row['conversation'],visibility.get('viewId') if visibility else 'internal',visibility.get('generation') if visibility else None,enabled)
                        if enabled:d.execute('INSERT OR IGNORE INTO read_intent_i030 VALUES(?,?)',(account,rid))
            if immediate:
                self._retry_read_intents(account)
                self.flush(account)
    @staticmethod
    def _backup_cipher(password,salt):
        if not isinstance(password,str) or not 12<=len(password)<=512:raise ValueError('Use a backup password of 12–512 characters')
        return AESGCM(Scrypt(salt=salt,length=32,n=2**15,r=8,p=1).derive(password.encode()))
    def export_identity(self,account,password):
        """Only explicit password-encrypted export; no plaintext key leaves the server."""
        require(self.allowed(account))
        with self.lock,self.db() as d:
            row=d.execute('SELECT * FROM identity WHERE account=?',(account,)).fetchone();require(row is not None)
            pins=[list(x) for x in d.execute('SELECT eid,fp,blocked FROM trust WHERE account=? ORDER BY eid LIMIT 1024',(account,))]
            payload=dict(format='TMS-CHAT-IDENTITY-1',meshId=self.mid,account=account,endpointId=row['eid'],seq=row['seq'],identity=self.open(account,'identity',row['secret']),pins=pins)
        raw=canonical(payload)
        if len(raw)>131072:raise ValueError('Identity backup exceeds size limit')
        salt=secrets.token_bytes(16);iv=secrets.token_bytes(12)
        return b64(salt+iv+self._backup_cipher(password,salt).encrypt(iv,raw,b'TMS-CHAT-IDENTITY-1'))
    def import_identity(self,account,callsign,password,archive,confirm=False):
        """Restore pinned trust; only retain an identity whose live lineage is intact.
        An archive alone cannot prove its highest-ever reserved sequence. Never
        activate archived keys as a new sender on a reset store.
        """
        require(self.allowed(account) and confirm is True)
        blob=unb64(archive,maxsize=131116);require(len(blob)>44)
        try:
            raw=self._backup_cipher(password,blob[:16]).decrypt(blob[16:28],blob[28:],b'TMS-CHAT-IDENTITY-1')
            data=json.loads(raw);require(canonical(data)==raw)
        except Exception:raise ValueError('Incorrect password or invalid protected identity archive') from None
        require(set(data)=={'format','meshId','account','endpointId','seq','identity','pins'} and data['format']=='TMS-CHAT-IDENTITY-1' and data['meshId']==self.mid and data['account']==account)
        require(type(data['seq']) is int and 0<=data['seq']<=MAX_INT and type(data['pins']) is list and len(data['pins'])<=1024)
        secret=data['identity'];require(set(secret)=={'sign','enc','key'})
        key=verify(secret['key'],self.mid);require(key['kind']=='key' and key['endpointId']==data['endpointId'])
        a,b=[ec.derive_private_key(int(secret[k],16),ec.SECP256R1()) for k in ('sign','enc')]
        require(public(a)==unb64(key['signPub'],65) and public(b)==unb64(key['encPub'],65))
        for pin in data['pins']:
            require(type(pin) is list and len(pin)==3 and hexid(pin[0]) and (hexid(pin[1]) or pin[1]=='') and type(pin[2]) is int and pin[2] in (0,1))
        with self.lock:
            with self.db() as d:
                old=d.execute('SELECT * FROM identity WHERE account=?',(account,)).fetchone()
                if old and old['eid']==data['endpointId']:
                    require(key['origin']==self.origin and old['seq']>=data['seq'] and self.open(account,'identity',old['secret'])==secret)
                    with self.relay._db() as r:
                        require(not r.execute('SELECT 1 FROM conflicts WHERE endpoint=?',(old['eid'],)).fetchone())
                        require(self.relay.sequence_watermark(r,old['eid'])<=old['seq'])
                # Existing local trust (including explicit blocks) always wins.
                for peer,fp,blocked in data['pins']:
                    d.execute('INSERT OR IGNORE INTO trust VALUES(?,?,?,?)',(account,peer,fp,blocked))
                d.execute('UPDATE identity SET cursor=0 WHERE account=?',(account,))
            eid,_,_,_=self.identity(account,callsign)
            self.flush(account)
            return dict(ok=True,endpointId=eid,identityRetained=eid==data['endpointId'],requiresVerification=eid!=data['endpointId'])
    def read_receipts(self,account,enabled=None):
        require(self.allowed(account))
        callback=getattr(self,"user_receipt_preference",None)
        if callback is not None:
            override=callback(account,enabled)
            if override is not None:return override
        with self.lock,self.db() as d:
            if enabled is not None:
                require(type(enabled) is bool)
                d.execute('INSERT OR REPLACE INTO receipt_preferences_i018 VALUES(?,?)',(account,int(enabled)))
            row=d.execute('SELECT enabled FROM receipt_preferences_i018 WHERE account=?',(account,)).fetchone()
            return bool(row[0]) if row else True
    def preferences(self,account,value=None):
        with self.lock,self.db() as d:
            if value is not None:
                require(type(value) is dict and set(value)=={"x","y","width","height","collapsed"} and type(value["collapsed"]) is bool and all(type(value[k]) is int and 0<=value[k]<=10000 for k in ("x","y","width","height")))
                d.execute("INSERT OR REPLACE INTO preferences VALUES(?,?)",(account,json.dumps(value)))
            row=d.execute("SELECT value FROM preferences WHERE account=?",(account,)).fetchone();return json.loads(row[0]) if row else None
    def clear_history(self,account,conversation):
        with self.lock:
            eid,*_=self.identity(account)
            require(type(conversation) is str and (conversation=='m:'+self.mid or (conversation.startswith('d:'+self.mid+':') and len(conversation.split(':'))==4 and all(hexid(x) for x in conversation.split(':')[2:]) and eid in conversation.split(':')[2:] and conversation.split(':')[2]<conversation.split(':')[3])))
            with self.db() as d,self.relay._db() as r:
                # IDs, not sender timestamps: hide known messages, never suppress unseen arrivals.
                for rid,raw in r.execute("SELECT id,raw FROM records WHERE kind='msg'"):
                    h=loads(raw)['body']
                    if h['conversationId']==conversation and (h['audience']=='group' or eid in (h['endpointId'],h['recipient'])):
                        d.execute('INSERT OR IGNORE INTO cleared_chat_i029 VALUES(?,?)',(account,rid))
                d.execute("UPDATE history SET hidden=1 WHERE account=? AND conversation=?",(account,conversation))
    def view(self,account,callsign,conversation=None,before=None,limit=200,ids=None,fast=False):
        with self.lock:
            eid,k,a,b=self.identity(account,callsign)
            if not fast:self.announce_callsign(account,callsign);self.ingest(account)
            else:
                with self.db() as d:
                    existing=d.execute('SELECT name FROM callsign_local_i031 WHERE account=?',(account,)).fetchone()
                    desired=d.execute('SELECT name FROM callsign_intent_i031 WHERE account=?',(account,)).fetchone()
                    if callsign!=(desired[0] if desired else existing[0] if existing else k['body']['callsign']):
                        text(callsign,96);d.execute('INSERT OR REPLACE INTO callsign_intent_i031 VALUES(?,?)',(account,callsign))
            with self.db() as d,self.relay._db() as r:
                endpoints=[]
                for row in r.execute("SELECT raw FROM records WHERE kind='key' AND endpoint NOT IN (SELECT endpoint FROM conflicts) ORDER BY endpoint"):
                    key=loads(row[0])['body'];peer=key['endpointId']
                    if peer!=eid:endpoints.append(dict(endpointId=peer,callsign=key['callsign'] if self.blocked(d,account,peer) else self.display_name(r,key),origin=key['origin'],fingerprint=self.fp(key),verified=self.trusted(d,account,peer,key),blocked=self.blocked(d,account,peer)))
                messages=[]
                require(type(limit) is int and 1<=limit<=200)
                require(conversation is None or (type(conversation) is str and len(conversation)<=256))
                # Keep same-sender signed order even across timestamp ties and clock rollback.
                # Compute order over the entire conversation before selecting a page or status IDs.
                scope='h.account=? AND h.hidden=0';args=[account]
                if conversation is not None:scope+=' AND h.conversation=?';args.append(conversation)
                cte=('WITH ordered AS (SELECT h.*, coalesce((SELECT max(p.stamp) FROM history p '
                     'WHERE p.account=h.account AND p.conversation=h.conversation AND p.eid=h.eid AND p.seq<=h.seq),h.stamp) AS order_stamp '
                     'FROM history h WHERE '+scope+') ')
                where='1';extra=[]
                if ids is not None:
                    require(type(ids) is list and 1<=len(ids)<=200 and all(hexid(x) for x in ids) and before is None)
                    where+=' AND id IN ('+','.join('?' for _ in ids)+')';extra.extend(ids)
                if before is not None:
                    require(hexid(before));anchor=d.execute(cte+'SELECT order_stamp,eid,seq,id FROM ordered WHERE id=?',(*args,before)).fetchone();require(anchor is not None)
                    where+=' AND (order_stamp,eid,seq,id)<(?,?,?,?)';extra.extend(anchor)
                rows=d.execute(cte+'SELECT * FROM ordered WHERE '+where+' ORDER BY order_stamp DESC,eid DESC,seq DESC,id DESC LIMIT ?',(*args,*extra,limit+1)).fetchall()
                next_cursor=rows[limit-1]['id'] if len(rows)>limit else None
                unread=d.execute('SELECT count(*) FROM history WHERE account=? AND hidden=0 AND incoming=1 AND read=0',(account,)).fetchone()[0]
                for row in reversed(rows[:limit]):
                    if row['incoming'] and (self.blocked(d,account,row['eid']) or not self.key(row['eid'])):continue
                    h=self.open(account,row['id'],row['body']);h.update(id=row['id'],orderStamp=row['order_stamp'],incoming=bool(row['incoming']),read=bool(row['read']),verified=(not row['incoming'] or self.trusted(d,account,row['eid'],self.key(row['eid']))))
                    h['status']='Pending' if not row['incoming'] else 'Received';h['delivered']=0;h['readCount']=0
                    if not row['incoming']:
                        req=d.execute('SELECT request FROM requests WHERE account=? AND id=?',(account,row['id'])).fetchone()
                        if req:h['requestId']=req[0]
                        receipts=dict(r.execute('SELECT endpoint,level FROM archived_receipt_i036 WHERE message_id=? AND endpoint NOT IN (SELECT endpoint FROM conflicts)',(row['id'],)).fetchall())
                        for rr in r.execute("SELECT raw FROM records WHERE kind='receipt' AND message_id=? AND endpoint NOT IN (SELECT endpoint FROM conflicts)",(row['id'],)):
                            q=loads(rr[0])['body']
                            if q['messageId']==row['id']:receipts[q['endpointId']]=max(receipts.get(q['endpointId'],0),2 if q['status']=='read' else 1)
                        known={x[0] for x in d.execute('SELECT endpoint FROM recipient_snapshot WHERE account=? AND id=?',(account,row['id']))}
                        has_snapshot=bool(d.execute('SELECT 1 FROM snapshot_marker WHERE account=? AND id=?',(account,row['id'])).fetchone())
                        h['knownRecipients']=len(known) if has_snapshot else None
                        h['delivered']=len(receipts);h['readCount']=sum(v==2 for v in receipts.values())
                        h['knownDelivered']=sum(e in known for e in receipts);h['knownRead']=sum(e in known and v==2 for e,v in receipts.items())
                        h['laterDelivered']=sum(e not in known for e in receipts) if has_snapshot else None
                        h['laterRead']=sum(e not in known and v==2 for e,v in receipts.items()) if has_snapshot else None
                        # Group progress is per endpoint; never claim room-wide delivery/read.
                        h['status']='Read' if h['readCount'] else 'Delivered' if receipts else 'Sent' if self.relay.acked(row['id']) else 'Pending'
                        h['roomStatus']='Sent' if self.relay.acked(row['id']) or receipts else 'Pending'
                        if not receipts and d.execute('SELECT 1 FROM failed_chat_i030 WHERE account=? AND id=?',(account,row['id'])).fetchone():h['status']=h['roomStatus']='Failed' 
                    messages.append(h)
            return dict(ok=True,endpointId=eid,fingerprint=self.fp(k['body']),endpoints=endpoints,messages=messages,nextCursor=next_cursor,unread=unread,preferences=self.preferences(account),readReceipts=self.read_receipts(account),storage=self.relay.limits())
