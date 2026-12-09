"""TAK Map TMS-FINAL 2.0 Token Mesh persistent journal and enrollment.

Local synthetic protocol testing is not Android interoperability certification.
Never bridges to TAK Gateway/OTS automatically.
"""
import base64
import contextlib
import hashlib
import json
import os
import secrets
import sqlite3
import threading
import time
import uuid
from pathlib import Path

MAX_PAYLOAD = 32 * 1024 * 1024  # legacy/native XML bound
from token_mesh_v6_i013 import MAX_PAYLOAD as MAX_STREAM_PAYLOAD, SUMMARY_ENTRIES
import shutil
import tempfile
import re
import io
KIND = {'POINT', 'ROUTE', 'AREA', 'FILE'}
ACTION = {'ADD', 'UPDATE', 'REMOVE'}


def _b64url(data):
    return base64.urlsafe_b64encode(data).decode('ascii').rstrip('=')


def _unb64url(data):
    if not isinstance(data, str) or len(data) > 4096 or not data or any(c not in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_' for c in data):
        raise ValueError('Invalid token encoding')
    return base64.urlsafe_b64decode(data + '=' * (-len(data) % 4))


def decode_invite(text, prefix='XTM1:'):
    if not isinstance(text, str) or not text.startswith(prefix) or len(text) > 4096:
        raise ValueError('Expected ' + prefix + ' invitation')
    try:
        obj = json.loads(_unb64url(text[len(prefix):]))
        if not isinstance(obj, dict) or obj.get('v') != 1:
            raise ValueError('Unsupported invitation version')
        if prefix == 'XTM1:':
            group = str(uuid.UUID(obj['groupId']))
            if group != obj['groupId']:
                raise ValueError('Group UUID must be canonical')
            name = obj['name']
            if not isinstance(name, str) or not 1 <= len(name.strip()) <= 80:
                raise ValueError('Invalid group name')
            key = base64.b64decode(obj['key'], validate=True)
            if len(key) != 32:
                raise ValueError('Invalid 256-bit group key')
            return {'groupId': group, 'name': name.strip(), 'key': obj['key']}
        mission = str(uuid.UUID(obj['missionId']))
        if mission != obj['missionId'] or not isinstance(obj.get('missionName'), str):
            raise ValueError('Invalid Mission identity')
        if len(base64.b64decode(obj['key'], validate=True)) != 32:
            raise ValueError('Invalid Mission key')
        return obj
    except (KeyError, TypeError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        raise ValueError('Invalid invitation: ' + str(exc)) from None


def encode_invite(group):
    obj = {'v': 1, 'groupId': group['groupId'], 'name': group['name'], 'key': group['key']}
    if group.get('meshModel'):obj['meshModel']=group['meshModel']
    return 'XTM1:' + _b64url(json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))


def _utf16_sort(value):
    return str(value).encode('utf-16-be', 'surrogatepass')


def head_rank(op):
    # Baseline seeds cannot override ordinary user edits, even with higher rev.
    baseline = bool(op.get('baseline')) and not bool(op.get('repair'))
    return (0 if baseline else 1, int(op['rev']), _utf16_sort(op['origin']), _utf16_sort(op.get('opId', op.get('op_id', ''))))


class MeshStore:
    def __init__(self, folder):
        self.root = Path(folder)
        self.root.mkdir(parents=True, exist_ok=True)
        self.dbfile = self.root / 'journal.sqlite3'
        self.secretfile = self.root / 'group-secret.json'
        self.lock = threading.RLock()
        self._snapshot_i013=threading.local()
        self._active_snapshot_count=0
        self._init()

    @contextlib.contextmanager
    def _db(self):
        connection = sqlite3.connect(self.dbfile, timeout=10)
        try:
            connection.row_factory = sqlite3.Row
            connection.execute('PRAGMA foreign_keys=ON')
            connection.execute('PRAGMA journal_mode=WAL')
            connection.execute('PRAGMA synchronous=FULL')
            with connection:
                yield connection
        finally:
            connection.close()

    def _init(self):
        with self._db() as db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS settings (k TEXT PRIMARY KEY, v TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS missions (mission TEXT PRIMARY KEY, name TEXT NOT NULL, server_identity TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 0, key TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS clocks (mission TEXT PRIMARY KEY, rev INTEGER NOT NULL DEFAULT 0);
                CREATE TABLE IF NOT EXISTS ops (op_id TEXT PRIMARY KEY, mission TEXT NOT NULL, origin TEXT NOT NULL, seq INTEGER NOT NULL, rev INTEGER NOT NULL, kind TEXT NOT NULL, uid TEXT NOT NULL, type TEXT NOT NULL, payload_hash TEXT NOT NULL, payload BLOB NOT NULL, base_fp TEXT NOT NULL, result_fp TEXT NOT NULL, baseline INTEGER NOT NULL, repair INTEGER NOT NULL, created INTEGER NOT NULL, metadata TEXT NOT NULL, UNIQUE(mission,origin,seq));
                CREATE INDEX IF NOT EXISTS ops_origin ON ops(mission,origin,seq);
                CREATE TABLE IF NOT EXISTS heads (mission TEXT NOT NULL, kind TEXT NOT NULL, uid TEXT NOT NULL, op_id TEXT NOT NULL, tombstone INTEGER NOT NULL, PRIMARY KEY(mission,kind,uid));
                CREATE TABLE IF NOT EXISTS checkpoints (mission TEXT NOT NULL, origin TEXT NOT NULL, seq INTEGER NOT NULL, PRIMARY KEY(mission,origin));
                CREATE TABLE IF NOT EXISTS compacted_ids_i019 (op_id TEXT PRIMARY KEY);
                CREATE TABLE IF NOT EXISTS payload_files_i013 (op_id TEXT PRIMARY KEY REFERENCES ops(op_id), sha256 TEXT NOT NULL, size INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS file_catalog_i024 (op_id TEXT PRIMARY KEY, mission TEXT NOT NULL, origin TEXT NOT NULL, seq INTEGER NOT NULL, uid TEXT NOT NULL, metadata TEXT NOT NULL, UNIQUE(mission,origin,seq));
                CREATE INDEX IF NOT EXISTS file_catalog_scope_i024 ON file_catalog_i024(mission,uid);
            ''')
            row = db.execute("SELECT v FROM settings WHERE k='deviceUid'").fetchone()
            if not row:
                db.execute("INSERT INTO settings(k,v) VALUES ('deviceUid',?)", ('takmap-' + str(uuid.uuid4()),))
        os.chmod(self.dbfile, 0o600)

    def device_uid(self):
        with self._db() as db:
            return db.execute("SELECT v FROM settings WHERE k='deviceUid'").fetchone()[0]

    def group(self):
        with self.lock:
            if not self.secretfile.exists():
                return None
            return json.loads(self.secretfile.read_text(encoding='utf-8'))

    def _save_group(self, group):
        temp = self.secretfile.with_suffix('.tmp')
        fd = os.open(str(temp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                json.dump(group, f)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temp, self.secretfile)
            os.chmod(self.secretfile, 0o600)
        finally:
            if temp.exists():
                temp.unlink()

    def create(self, name):
        if not isinstance(name, str) or not 1 <= len(name.strip()) <= 80:
            raise ValueError('Mesh name must be 1–80 characters')
        with self.lock:
            if self.group():
                raise ValueError('Leave the current Mesh before creating another')
            group = {'groupId': str(uuid.uuid4()), 'name': name.strip(), 'key': base64.b64encode(secrets.token_bytes(32)).decode('ascii')}
            self._save_group(group)
            return {'ok': True, 'invite': encode_invite(group), 'groupId': group['groupId'], 'name': group['name']}

    def join(self, invite):
        group = decode_invite(invite)
        with self.lock:
            if self.group():
                raise ValueError('Leave the current Mesh before joining another')
            self._save_group(group)
        return {'ok': True, 'name': group['name'], 'groupId': group['groupId']}

    def leave(self):
        with self.lock:
            if self.secretfile.exists():
                self.secretfile.unlink()
        return {'ok': True, 'note': 'Membership secret removed; journal and Mission bindings retained, but inactive. Other peers remain enrolled.'}

    def mesh_enabled(self):
        """Persisted network switch; never deletes credentials or Mission journals."""
        with self._db() as db:
            row=db.execute("SELECT v FROM settings WHERE k='meshSyncEnabled'").fetchone()
        return not row or row['v']=='1'

    def set_mesh_enabled(self, enabled):
        if type(enabled) is not bool:
            raise ValueError('Mesh enabled must be a boolean')
        with self.lock, self._db() as db:
            db.execute("INSERT INTO settings(k,v) VALUES('meshSyncEnabled',?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", ('1' if enabled else '0',))
        return {'ok':True,'meshEnabled':enabled}

    def create_mission(self, name):
        if not isinstance(name,str) or not 1<=len(name.strip())<=120:
            raise ValueError('Mission name must be 1–120 characters')
        with self.lock:
            group=self.group()
            if not group:
                raise ValueError('Join or create a Mesh before creating Missions')
            if not self.mesh_enabled():
                raise ValueError('Enable Mesh Sync before creating Missions')
            mission_id=str(uuid.uuid4())
            mission_key=base64.b64encode(secrets.token_bytes(32)).decode('ascii')
            # Local Mesh namespace, never an OTS or Gateway Mission enrollment.
            server_identity='token-mesh:'+group['groupId']
            with self._db() as db:
                db.execute('INSERT INTO missions(mission,name,server_identity,enabled,key) VALUES(?,?,?,?,?)',
                           (mission_id,name.strip(),server_identity,1,mission_key))
            return {'ok':True,'missionId':mission_id,'missionName':name.strip(),
                    'invite':self.mission_invite(mission_id)}

    def mission_invite(self, mission_id):
        if not self.group():
            raise ValueError('Mesh enrollment required')
        try: mission_id=str(uuid.UUID(str(mission_id)))
        except (ValueError,TypeError,AttributeError): raise ValueError('Invalid Mission UUID') from None
        with self._db() as db:
            row=db.execute('SELECT mission,name,server_identity,key FROM missions WHERE mission=?',(mission_id,)).fetchone()
        if not row:raise ValueError('Mission binding not found')
        obj={'v':1,'missionId':row['mission'],'missionName':row['name'],
             'serverIdentity':row['server_identity'],'key':row['key']}
        return 'XMS1:'+_b64url(json.dumps(obj,ensure_ascii=False,separators=(',',':')).encode('utf-8'))

    def mission_join(self, token):
        if not self.group():
            raise ValueError('Mesh enrollment required to join a Mission')
        if not self.mesh_enabled():
            raise ValueError('Enable Mesh Sync before joining Missions')
        mission = decode_invite(token, 'XMS1:')
        with self.lock:
            with self._db() as db:
                db.execute('INSERT INTO missions(mission,name,server_identity,enabled,key) VALUES(?,?,?,?,?) ON CONFLICT(mission) DO UPDATE SET name=excluded.name,server_identity=excluded.server_identity,enabled=1,key=excluded.key',
                           (mission['missionId'], mission['missionName'][:120], str(mission.get('serverIdentity', ''))[:256], 1, mission['key']))
        return {'ok': True, 'missionId': mission['missionId']}

    def mission_list(self):
        with self._db() as db:
            return [dict(mission=r['mission'], name=r['name'], enabled=bool(r['enabled'])) for r in db.execute('SELECT mission,name,enabled FROM missions ORDER BY name')]

    def mission_enabled(self, mission_id, enabled):
        with self._db() as db:
            result = db.execute('UPDATE missions SET enabled=? WHERE mission=?', (int(bool(enabled)), mission_id))
            if not result.rowcount:
                raise ValueError('Mission binding not found')
        return {'ok': True}

    def _validate_operation(self, op, payload):
        if not isinstance(payload, bytes) or len(payload)>MAX_PAYLOAD:raise ValueError('Invalid operation payload')
        self._validate_metadata(op,len(payload),hashlib.sha256(payload).hexdigest())

    def _validate_metadata(self, op, size, digest):
        if not isinstance(op,dict) or size>MAX_STREAM_PAYLOAD:raise ValueError('Invalid operation payload')
        mission = str(uuid.UUID(op['missionId']))
        if op['missionId'] != mission:
            raise ValueError('Invalid Mission UUID')
        if not op.get('origin') or len(str(op['origin'])) > 256 or not op.get('uid') or len(str(op['uid'])) > 512:
            raise ValueError('Invalid immutable identity')
        if op['type'] not in ACTION or op['kind'] not in KIND:
            raise ValueError('Unsupported operation')
        if not (1 <= int(op['seq']) <= 9223372036854775807 and 0 <= int(op['rev']) <= 9223372036854775807):
            raise ValueError('Invalid sequence/revision')
        if str(uuid.UUID(op['opId'])) != op['opId']:
            raise ValueError('Invalid operation ID')
        if op.get('payloadHash', '') != digest or type(op.get('payloadSize')) is not int or op['payloadSize'] != size:
            raise ValueError('Payload size/hash mismatch')

    def _head(self, db, mission, kind, uid):
        row = db.execute('SELECT o.rowid AS blob_rowid,o.op_id,o.mission,o.origin,o.seq,o.rev,o.kind,o.uid,o.type,o.payload_hash,CASE WHEN o.kind="FILE" THEN NULL ELSE o.payload END AS payload,o.base_fp,o.result_fp,o.baseline,o.repair,o.created,o.metadata FROM heads h JOIN ops o ON h.op_id=o.op_id WHERE h.mission=? AND h.kind=? AND h.uid=?', (mission, kind, uid)).fetchone()
        return dict(row) if row else None

    def receive(self, op, payload):
        self._validate_operation(op, payload)
        if op['kind']=='FILE':return self._commit_verified(op,stream=io.BytesIO(payload))
        return self._commit_verified(op,payload=payload)

    def receive_stream(self,op,stream):
        # Hash before admission; stream must be private and stable. Verify again on writing.
        stream.seek(0);digest=hashlib.sha256();size=0
        while chunk:=stream.read(1024*1024):
            size+=len(chunk)
            if size>MAX_STREAM_PAYLOAD:raise ValueError('Payload too large')
            digest.update(chunk)
        self._validate_metadata(op,size,digest.hexdigest())
        if op['kind']!='FILE':
            if size>MAX_PAYLOAD:raise ValueError('Native XML payload exceeds local bound')
            stream.seek(0);return self.receive(op,stream.read(MAX_PAYLOAD+1))
        if op['type']=='REMOVE' and size:raise ValueError('Removal payload must be empty')
        stream.seek(0)
        return self._commit_verified(op,stream=stream)

    def _commit_verified(self,op,payload=None,stream=None):
        mid = op['missionId']
        with self.lock, self._db() as db:
            db.execute('BEGIN IMMEDIATE')
            authorized = db.execute('SELECT enabled FROM missions WHERE mission=?', (mid,)).fetchone()
            if not authorized or not authorized['enabled'] or not self.group():
                raise ValueError('Group enrollment and enabled Mission binding required')
            catalog = db.execute('SELECT metadata FROM file_catalog_i024 WHERE op_id=? OR (mission=? AND origin=? AND seq=?)',(op['opId'],mid,op['origin'],op['seq'])).fetchall()
            if any(_catalog_identity(json.loads(row[0])) != _catalog_identity(op) for row in catalog):raise ValueError('Catalog operation identity collision')
            existing = db.execute('SELECT op_id,mission,origin,seq,rev,kind,uid,type,payload_hash,baseline,repair,metadata FROM ops WHERE op_id=? OR (mission=? AND origin=? AND seq=?)', (op['opId'], mid, op['origin'], int(op['seq']))).fetchone()
            if existing:
                if (existing['op_id'] != op['opId'] or existing['payload_hash'] != op['payloadHash'] or existing['mission'] != mid or existing['origin'] != op['origin'] or existing['seq'] != int(op['seq']) or existing['rev'] != int(op['rev']) or existing['kind'] != op['kind'] or existing['uid'] != op['uid'] or existing['type'] != op['type'] or existing['baseline'] != int(bool(op.get('baseline'))) or existing['repair'] != int(bool(op.get('repair')))):
                    raise ValueError('Operation identity collision')
                return {'ok': True, 'duplicate': True, 'winner': False}
            if db.execute('SELECT 1 FROM compacted_ids_i019 WHERE op_id=?',(op['opId'],)).fetchone():raise ValueError('Operation ID belongs to compacted history')
            cp = db.execute('SELECT seq FROM checkpoints WHERE mission=? AND origin=?', (mid, op['origin'])).fetchone()
            if cp and int(op['seq']) <= cp['seq']:
                raise ValueError('Operation predates verified checkpoint')
            meta = {k:v for k,v in op.items() if k != 'payload'}
            if stream is not None:
                self._publish_payload(db,op,stream)
            db.execute('INSERT INTO ops VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                       (op['opId'],mid,op['origin'],int(op['seq']),int(op['rev']),op['kind'],op['uid'],op['type'],op['payloadHash'],b'' if stream is not None else payload,str(op.get('baseFp','')),str(op.get('resultFp','')),int(bool(op.get('baseline'))),int(bool(op.get('repair'))),int(op.get('created',0)),json.dumps(meta,separators=(',',':')),))
            if stream is not None:db.execute('INSERT INTO payload_files_i013 VALUES(?,?,?)',(op['opId'],op['payloadHash'],op['payloadSize']))
            db.execute('INSERT INTO clocks(mission,rev) VALUES(?,?) ON CONFLICT(mission) DO UPDATE SET rev=MAX(rev,excluded.rev)', (mid,int(op['rev'])))
            head = self._head(db,mid,op['kind'],op['uid'])
            wins = head is None or head_rank(op) > head_rank(head)
            if wins:
                db.execute('INSERT INTO heads(mission,kind,uid,op_id,tombstone) VALUES(?,?,?,?,?) ON CONFLICT(mission,kind,uid) DO UPDATE SET op_id=excluded.op_id,tombstone=excluded.tombstone', (mid,op['kind'],op['uid'],op['opId'],int(op['type']=='REMOVE')))
            return {'ok': True, 'duplicate': False, 'winner': wins}

    def local_op(self, mission, kind, uid, action, payload=b'', baseline=False, repair=False):
        if not self.group():
            raise ValueError('Not enrolled')
        with self.lock, self._db() as db:
            row=db.execute('SELECT enabled FROM missions WHERE mission=?',(mission,)).fetchone()
            if not row or not row['enabled']:
                raise ValueError('Mission not authorized')
            origin=self.device_uid()
            seq=max(db.execute('SELECT COALESCE(MAX(seq),0) FROM ops WHERE mission=? AND origin=?',(mission,origin)).fetchone()[0],(db.execute('SELECT seq FROM checkpoints WHERE mission=? AND origin=?',(mission,origin)).fetchone() or [0])[0])+1
            clock=db.execute('SELECT rev FROM clocks WHERE mission=?',(mission,)).fetchone()
            rev=(clock[0] if clock else 0)+1
            op=dict(missionId=mission,origin=origin,seq=seq,rev=rev,opId=str(uuid.uuid4()),kind=kind,uid=uid,type=action,payloadHash=hashlib.sha256(payload).hexdigest(),payloadSize=len(payload),baseline=baseline,repair=repair,created=int(time.time()*1000))
            # Receive commits atomically, and allocation is serialized under self.lock.
            result=self.receive(op,payload)
            return {'operation':op, **result}

    def water(self, mission, connection=None):
        with (contextlib.nullcontext(connection) if connection is not None else self._db()) as db:
            ret={}
            origins=db.execute('SELECT DISTINCT origin FROM ops WHERE mission=? UNION SELECT origin FROM checkpoints WHERE mission=?',(mission,mission)).fetchall()
            for item in origins:
                origin=item[0]
                checkpoint=db.execute('SELECT seq FROM checkpoints WHERE mission=? AND origin=?',(mission,origin)).fetchone()
                cursor=checkpoint[0] if checkpoint else 0
                for row in db.execute('SELECT seq FROM ops WHERE mission=? AND origin=? AND seq>? ORDER BY seq',(mission,origin,cursor)):
                    if row[0]!=cursor+1:
                        break
                    cursor+=1
                ret[origin]=cursor
            return ret

    def payload_for_operation(self, op_id):
        with self._db() as db:
            row=db.execute("SELECT payload FROM ops WHERE op_id=? AND kind!='FILE'",(op_id,)).fetchone()
            return bytes(row[0]) if row else None

    def _payload_path(self,digest):
        if not isinstance(digest,str) or not re.fullmatch('[0-9a-f]{64}',digest):raise ValueError('Invalid payload digest')
        return self.root/'payloads-i013'/digest

    @staticmethod
    def _sync_dir(path):
        fd=os.open(path,os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)

    def _publish_payload(self,db,op,stream):
        # Publish private immutable content BEFORE committing its reference.
        # A crash before commit may leave an orphan but never a reference to incomplete bytes.
        path=self._payload_path(op['payloadHash']);folder=path.parent
        if not folder.exists():
            folder.mkdir(mode=0o700);self._sync_dir(self.root)
        if folder.is_symlink() or not folder.is_dir():raise ValueError('Unsafe payload directory')
        os.chmod(folder,0o700)
        if path.exists():
            with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW),'rb') as src:
                digest=hashlib.sha256();n=0
                while chunk:=src.read(1024*1024):digest.update(chunk);n+=len(chunk)
            if n!=op['payloadSize'] or digest.hexdigest()!=op['payloadHash']:raise ValueError('Existing content-addressed file is corrupt')
            return
        # Count physical files including crash orphans; fail closed, never silently evict.
        if sum(f.stat().st_size for f in folder.iterdir() if f.is_file())+op['payloadSize']>8*1024**3:raise ValueError('Per-Mesh payload storage quota exceeded (8 GiB)')
        if shutil.disk_usage(folder).free<op['payloadSize']+64*1024*1024:raise ValueError('Insufficient payload storage')
        fd,tmp=tempfile.mkstemp(prefix='.incoming-',dir=folder)
        try:
            digest=hashlib.sha256();n=0
            with os.fdopen(fd,'wb') as out:
                while chunk:=stream.read(1024*1024):
                    n+=len(chunk)
                    if n>op['payloadSize']:raise ValueError('Payload grew during commit')
                    out.write(chunk);digest.update(chunk)
                if n!=op['payloadSize'] or digest.hexdigest()!=op['payloadHash']:raise ValueError('Payload changed during commit')
                out.flush();os.fsync(out.fileno())
            os.link(tmp,path);self._sync_dir(folder)
        finally:
            try:os.unlink(tmp)
            except FileNotFoundError:pass

    @contextlib.contextmanager
    def protect_snapshot(self):
        # Never hold the writer lock across a network transfer. Retain journal and
        # payload history for the entire session; block reclamation while pinned.
        with self.lock:self._active_snapshot_count+=1
        try:yield
        finally:
            with self.lock:self._active_snapshot_count-=1
            for key in ('cutoff','heads','catalog_ops'):
                if hasattr(self._snapshot_i013,key):delattr(self._snapshot_i013,key)

    def compact(self,mission,threshold=5000):
        """Keep every head and tombstone; prune only contiguous verified non-head history.
        FILE request IDs remain durable so a retried publication cannot create a new operation.
        """
        with self.lock,self._db() as db:
            db.execute('BEGIN IMMEDIATE')
            if self._active_snapshot_count:return 0
            if db.execute('SELECT count(*) FROM ops WHERE mission=?',(mission,)).fetchone()[0]<threshold:return 0
            water=self.water(mission,db)
            for row in db.execute('SELECT o.op_id,o.payload_hash FROM heads h JOIN ops o ON o.op_id=h.op_id WHERE h.mission=?',(mission,)):
                digest=hashlib.sha256()
                with self._open_payload_db(db,row[0]) as stream:
                    while chunk:=stream.read(1024*1024):digest.update(chunk)
                if digest.hexdigest()!=row[1]:raise ValueError('Cannot compact corrupted head payload')
            n=0
            for origin,seq in water.items():
                if not seq:continue
                where="mission=? AND origin=? AND seq<=? AND kind!='FILE' AND op_id NOT IN (SELECT op_id FROM heads)"
                args=(mission,origin,seq)
                db.execute('INSERT INTO compacted_ids_i019 SELECT op_id FROM ops WHERE '+where,args)
                n+=db.execute('DELETE FROM ops WHERE '+where,args).rowcount
                db.execute('INSERT INTO checkpoints VALUES(?,?,?) ON CONFLICT(mission,origin) DO UPDATE SET seq=MAX(seq,excluded.seq)',args)
            return n

    def reclaim_orphan_payloads(self, min_age=3600):
        """Remove only old, unreferenced immutable payloads or publication staging files.
        Hold the journal writer lock through enumeration and deletion, including cross-process writers.
        Retain every journal reference, including historical operations and active snapshots.
        """
        import stat
        folder=self.root/'payloads-i013';removed=0
        if not folder.exists():return 0
        if folder.is_symlink() or not folder.is_dir():raise ValueError('Unsafe payload directory')
        with self.lock,self._db() as db:
            db.execute('BEGIN IMMEDIATE')
            if self._active_snapshot_count:return 0
            referenced={r[0] for r in db.execute('SELECT DISTINCT sha256 FROM payload_files_i013')}
            cutoff=time.time()-min_age
            for path in folder.iterdir():
                if not (re.fullmatch('[0-9a-f]{64}',path.name) or path.name.startswith('.incoming-')) or path.name in referenced:continue
                try:
                    info=path.lstat()
                    if stat.S_ISREG(info.st_mode) and info.st_mtime<=cutoff:path.unlink();removed+=1
                except FileNotFoundError:continue
            if removed:self._sync_dir(folder)
        return removed

    @contextlib.contextmanager
    def _open_payload_db(self,db,op_id):
        row=db.execute('SELECT o.rowid,length(o.payload),p.sha256,p.size FROM ops o LEFT JOIN payload_files_i013 p ON p.op_id=o.op_id WHERE o.op_id=?',(op_id,)).fetchone()
        if row is None:raise ValueError('Missing payload')
        if row[2] is not None:
            with os.fdopen(os.open(self._payload_path(row[2]),os.O_RDONLY|os.O_NOFOLLOW),'rb') as stream:
                if os.fstat(stream.fileno()).st_size!=row[3]:raise ValueError('Stored payload size mismatch')
                yield stream
        else:
            with (db.blobopen('ops','payload',row[0],readonly=True) if row[1] else io.BytesIO()) as stream:yield stream

    @contextlib.contextmanager
    def open_payload(self,op_id):
        external=None
        try:
            with self._db() as db:
                row=db.execute('SELECT sha256,size FROM payload_files_i013 WHERE op_id=?',(op_id,)).fetchone()
                if row is None:
                    with self._open_payload_db(db,op_id) as stream:yield stream
                    return
                # Open the immutable content-addressed file before releasing the DB.
                # The file descriptor remains valid if the name is later removed.
                external=os.fdopen(os.open(self._payload_path(row[0]),os.O_RDONLY|os.O_NOFOLLOW),'rb')
                if os.fstat(external.fileno()).st_size!=row[1]:raise ValueError('Stored payload size mismatch')
            yield external
        finally:
            if external is not None:external.close()

    def heads(self, mission):
        with self._db() as db:
            result=[]
            for r in db.execute('SELECT o.metadata,h.tombstone FROM heads h JOIN ops o ON h.op_id=o.op_id WHERE h.mission=? ORDER BY o.kind,o.uid',(mission,)):
                result.append({'operation':json.loads(r['metadata']), 'tombstone':bool(r['tombstone'])})
            return result

    def status(self):
        group=self.group()
        missions=self.mission_list()
        with self._db() as db:
            count=db.execute('SELECT COUNT(*) FROM ops').fetchone()[0]
        return {'ok':True,'status':'Enrolled — discovering/authenticating' if group else 'Not enrolled', 'enrolled':bool(group),'meshEnabled':self.mesh_enabled(),'name':group['name'] if group else '', 'groupId':group['groupId'] if group else '', 'deviceUid':self.device_uid(), 'authenticatedPeers':0,'sharedMissions':0,'pendingSync':0,'lastSuccessfulSync':None,'missionBindings':missions,'journalOperations':count,'transportReady':False,'profile':'TMS-FINAL 2.0 candidate; Android interoperability unverified','note':'XMS2/XTP3 transport is implemented; cross-app Android conformance and native object editing remain unverified. No OTS/Gateway bridge.'}


def invite_png(group):
    """Sensitive PNG with full QR and human-readable unmodified XTM1 invite."""
    try:
        import qrcode
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        raise ValueError('QR image export requires python3-qrcode and python3-pil')
    import io
    invite = encode_invite(group)
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=9, border=4)
    qr.add_data(invite)
    qr.make(fit=True)
    image = qr.make_image(fill_color='black', back_color='white').convert('RGB')
    width = max(920, image.width + 64)
    try:
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', 19)
        title_font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 27)
    except OSError:
        font = ImageFont.load_default()
        title_font = font
    token_lines = [invite[i:i+72] for i in range(0, len(invite), 72)]
    output = Image.new('RGB', (width, image.height+200+len(token_lines)*30), 'white')
    pen = ImageDraw.Draw(output)
    pen.text((32,18), group['name'][:80], fill='black', font=title_font)
    output.paste(image, ((width-image.width)//2, 60))
    pos = image.height+80
    pen.text((32,pos), 'TOKEN MESH — SECRET JOIN CODE (XTM1)', fill='black', font=title_font)
    for i,line in enumerate(token_lines):
        pen.text((32,pos+42+i*30), line, fill='black', font=font)
    pen.text((32,output.height-42), 'Keep private. This token grants group access.', fill='#aa2222', font=font)
    buf=io.BytesIO()
    output.save(buf,format='PNG')
    return buf.getvalue()

def mission_invite_png(mission_name, token):
    """Mission QR with EXACT XMS1 invite; credentials never written to disk."""
    if not isinstance(token,str) or not token.startswith('XMS1:') or len(token)>4096:
        raise ValueError('Invalid XMS1 invitation')
    decode_invite(token,'XMS1:')
    try:
        import qrcode
        from PIL import Image,ImageDraw,ImageFont
    except ImportError:
        raise ValueError('Mission QR export requires python3-qrcode and python3-pil')
    import io
    qr=qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M,box_size=9,border=4)
    qr.add_data(token);qr.make(fit=True)
    image=qr.make_image(fill_color='black',back_color='white').convert('RGB')
    width=max(920,image.width+64)
    try:
        font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',19)
        title_font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',27)
    except OSError:
        font=ImageFont.load_default();title_font=font
    lines=[token[i:i+72] for i in range(0,len(token),72)]
    canvas=Image.new('RGB',(width,image.height+200+len(lines)*30),'white')
    draw=ImageDraw.Draw(canvas)
    draw.text((32,18),str(mission_name)[:120],fill='black',font=title_font)
    canvas.paste(image,((width-image.width)//2,60))
    pos=image.height+80
    draw.text((32,pos),'MISSION — SECRET JOIN CODE (XMS1)',fill='black',font=title_font)
    for i,line in enumerate(lines):draw.text((32,pos+42+i*30),line,fill='black',font=font)
    draw.text((32,canvas.height-42),'Keep private. This token grants Mission access within the Mesh.',fill='#aa2222',font=font)
    result=io.BytesIO();canvas.save(result,format='PNG');return result.getvalue()

# Wire-facing journal accessor functions deliberately use the existing operation
# and SUMMARY field names. Network-facing code never gets group credentials here.
def _mesh_summary(self,mission):
    heads=[]
    with self._db() as db:
        db.execute('BEGIN')
        for row in db.execute('SELECT o.kind,o.uid,o.rev,o.origin,o.op_id,o.payload_hash,o.baseline,o.repair,h.tombstone FROM heads h JOIN ops o ON o.op_id=h.op_id WHERE h.mission=? ORDER BY h.kind,h.uid',(mission,)):
            if len(heads)>=SUMMARY_ENTRIES:raise ValueError('Local SUMMARY entry quota exceeded')
            heads.append({'missionId':mission,'kind':row['kind'],'uid':row['uid'],'rev':row['rev'],'origin':row['origin'],'opId':row['op_id'],'hash':row['payload_hash'],'tombstone':bool(row['tombstone']),'baseline':bool(row['baseline']),'repair':bool(row['repair'])})
        high=self.water(mission,db)
        cutoff=db.execute('SELECT COALESCE(MAX(rowid),0) FROM ops').fetchone()[0]
    self._snapshot_i013 = getattr(self,'_snapshot_i013',threading.local())
    self._snapshot_i013.cutoff=cutoff
    self._snapshot_i013.heads=heads
    return {'type':'SUMMARY','highWater':high,'heads':heads}


def _mesh_wire_operations(self, mission, remote):
    if not isinstance(remote,dict) or remote.get('type')!='SUMMARY':raise ValueError('Invalid mesh summary')
    rh={(h['kind'],h['uid']):h for h in remote['heads']}
    high=remote['highWater'];send={}
    snap=getattr(self,'_snapshot_i013',None);cutoff=getattr(snap,'cutoff',9223372036854775807)
    columns='op_id,kind,uid,rev,origin,seq,payload_hash,baseline,repair,metadata'
    with self._db() as db:
        for op in db.execute(f'SELECT {columns} FROM ops WHERE mission=? AND rowid<=? ORDER BY rev,origin,seq',(mission,cutoff)):
            if op['seq']>int(high.get(op['origin'],0)):
                send[op['op_id']]=dict(op)
                if len(send)>100000:raise ValueError('Local operation inventory quota exceeded')
        heads=getattr(snap,'heads',None)
        if heads is None:heads=self.summary(mission)['heads']
        for h in heads:
            other=rh.get((h['kind'],h['uid']))
            if other is None or head_rank(h)>head_rank(other):
                op=db.execute(f'SELECT {columns} FROM ops WHERE op_id=? AND mission=?',(h['opId'],mission)).fetchone()
                if op is None:raise ValueError('Snapshot operation unavailable')
                send[op['op_id']]=dict(op)
    return list(send.values())


def _mesh_adopt_checkpoint(self,mission,announced,sender):
    """Adopt only after COMPLETE transfer and verified current-head dominance.

    This does not certify malicious peer completeness. Checkpoint adoption only
    covers the sender's advertised prefix, never its claimed max revision.
    """
    announced=announced or {}
    expected=sender.get('highWater') or {}
    heads=sender.get('heads') or []
    if not isinstance(announced,dict) or len(announced)+len(heads)>SUMMARY_ENTRIES:
        raise ValueError('Invalid checkpoint')
    with self.lock,self._db() as db:
        db.execute('BEGIN IMMEDIATE')
        for h in heads:
            if h['missionId']!=mission:raise ValueError('Checkpoint Mission mismatch')
            local=self._head(db,mission,h['kind'],h['uid'])
            if local is None or head_rank(local)<head_rank(h):
                raise ValueError('Cannot adopt incomplete checkpoint; missing current head')
            digest=hashlib.sha256()
            with self._open_payload_db(db,local['op_id']) as blob:
                while chunk:=blob.read(1024*1024):digest.update(chunk)
            if digest.hexdigest()!=local['payload_hash']:
                raise ValueError('Cannot adopt checkpoint: local payload corrupted')
        for origin,seq in announced.items():
            if not isinstance(origin,str) or not 1<=len(origin)<=256 or type(seq) is not int or seq<0 or seq>int(expected.get(origin,0)):
                raise ValueError('Unverified checkpoint origin/boundary')
            current=db.execute('SELECT seq FROM checkpoints WHERE mission=? AND origin=?',(mission,origin)).fetchone()
            if seq>0 and (current is None or seq>current[0]):
                db.execute('INSERT INTO checkpoints(mission,origin,seq) VALUES(?,?,?) ON CONFLICT(mission,origin) DO UPDATE SET seq=MAX(seq,excluded.seq)',(mission,origin,seq))
    return True


def _mesh_binding_enabled(self,mission):
    with self._db() as db:
        row=db.execute('SELECT enabled FROM missions WHERE mission=?',(mission,)).fetchone()
        return bool(row and row[0])


MeshStore.summary=_mesh_summary
MeshStore.operations_for_peer=_mesh_wire_operations
MeshStore.adopt_checkpoint=_mesh_adopt_checkpoint
MeshStore.is_mission_enabled=_mesh_binding_enabled


# i024: metadata-aware reconciliation progress is not a verified journal checkpoint.
# This extension uses the same operation identities and revision ordering, but stores
# deferred FILE records in a separate table until an explicit download is requested.
def _catalog_identity(op):
    return tuple(op.get(k) for k in ('missionId','serverIdentity','origin','seq','rev','opId','kind','uid','type','payloadHash','payloadSize','created')) + (bool(op.get('baseline')),bool(op.get('repair')),op.get('baseFp',''),op.get('resultFp',''))

def _catalog_validate(self,mid,op):
    if not isinstance(op,dict) or op.get('kind')!='FILE' or op.get('missionId')!=mid or op.get('serverIdentity')!='token-mesh:'+mid:raise ValueError('Invalid FILE catalog scope')
    if any(type(op.get(k)) is not int for k in ('seq','rev','created','payloadSize')) or not 0<=op['payloadSize']<=MAX_STREAM_PAYLOAD:raise ValueError('Invalid FILE catalog size/sequence')
    if not isinstance(op.get('payloadHash'),str) or not re.fullmatch('[0-9a-f]{64}',op['payloadHash']):raise ValueError('Invalid FILE catalog digest')
    if op.get('payload') not in (None,''):raise ValueError('FILE catalog contains payload')
    if op.get('type')=='REMOVE' and (op['payloadSize'] or op['payloadHash']!=hashlib.sha256(b'').hexdigest()):raise ValueError('Invalid FILE tombstone')
    for k in ('opId','origin','uid','type'):
        if not isinstance(op.get(k),str) or '\0' in op[k]:raise ValueError('Invalid FILE catalog identity')
    self._validate_metadata(op,op['payloadSize'],op['payloadHash'])
    return {k:v for k,v in op.items() if k!='payload'}

def _catalog_observe(self,mid,op):
    op=_catalog_validate(self,mid,op)
    with self.lock:
        if not self.is_mission_enabled(mid) or getattr(self,'weather_only',lambda:False)():raise ValueError('FILE catalog membership unavailable')
        with self._db() as db:
            db.execute('BEGIN IMMEDIATE')
            for table in ('ops','file_catalog_i024'):
                found=db.execute(f'SELECT metadata FROM {table} WHERE op_id=? OR (mission=? AND origin=? AND seq=?)',(op['opId'],mid,op['origin'],op['seq'])).fetchall()
                if any(_catalog_identity(json.loads(row[0]))!=_catalog_identity(op) for row in found):raise ValueError('FILE catalog identity collision')
            db.execute('INSERT OR IGNORE INTO file_catalog_i024 VALUES(?,?,?,?,?,?)',(op['opId'],mid,op['origin'],op['seq'],op['uid'],json.dumps(op,separators=(',',':'))))
            db.execute('INSERT INTO clocks(mission,rev) VALUES(?,?) ON CONFLICT(mission) DO UPDATE SET rev=MAX(rev,excluded.rev)',(mid,op['rev']))
    return op

def _catalog_records(self,mid,db=None):
    with (contextlib.nullcontext(db) if db is not None else self._db()) as d:
        ops={}
        for row in d.execute("SELECT metadata FROM ops WHERE mission=? AND kind='FILE' UNION ALL SELECT metadata FROM file_catalog_i024 WHERE mission=?",(mid,mid)):
            op=json.loads(row[0]);ops[op['opId']]=op
        return list(ops.values())

def _catalog_heads(self,mid,db=None):
    heads={}
    for op in self.catalog_records(mid,db):
        prior=heads.get(op['uid'])
        if prior is None or head_rank(op)>head_rank(prior):heads[op['uid']]=op
    return heads

def _catalog_summary(self,mid):
    verified=self.summary(mid)
    with self._db() as db:
        records=self.catalog_records(mid,db)
        self._snapshot_i013.catalog_ops=records
        files=self.catalog_heads(mid,db)
        high=dict(verified['highWater'])
        rows=db.execute('SELECT origin,seq FROM ops WHERE mission=? UNION SELECT origin,seq FROM file_catalog_i024 WHERE mission=? ORDER BY origin,seq',(mid,mid))
        for origin,seq in rows:
            cursor=high.get(origin,0)
            if seq==cursor+1:high[origin]=seq
            else:high.setdefault(origin,cursor)
    heads=[h for h in verified['heads'] if h['kind']!='FILE']
    heads.extend(dict(missionId=mid,kind='FILE',uid=o['uid'],rev=o['rev'],origin=o['origin'],opId=o['opId'],hash=o['payloadHash'],tombstone=o['type']=='REMOVE',baseline=bool(o.get('baseline')),repair=bool(o.get('repair'))) for o in files.values())
    return dict(type='SUMMARY',heads=heads,highWater=high)

def _catalog_pending(self,mid,remote):
    rh={h['uid']:h for h in remote['heads'] if h['kind']=='FILE'}
    ops=getattr(self._snapshot_i013,'catalog_ops',None)
    if ops is None:ops=self.catalog_records(mid)
    heads={}
    for op in ops:
        old=heads.get(op['uid'])
        if old is None or head_rank(op)>head_rank(old):heads[op['uid']]=op
    send={op['opId']:op for op in ops if op['seq']>remote['highWater'].get(op['origin'],0)}
    for op in heads.values():
        old=rh.get(op['uid'])
        if old is None or head_rank(op)>head_rank(old):send[op['opId']]=op
    return sorted(send.values(),key=lambda o:(o['rev'],o['origin'],o['seq']))

def _catalog_validate_heads(self,mid,summary):
    local=self.catalog_heads(mid)
    for head in summary['heads']:
        if head['kind']!='FILE':continue
        op=local.get(head['uid'])
        if op is None or head_rank(op)<head_rank(head) or (head_rank(op)==head_rank(head) and (op['payloadHash']!=head['hash'] or (op['type']=='REMOVE')!=head['tombstone'])):raise ValueError('Incomplete or conflicting FILE catalog')

MeshStore.catalog_observe=_catalog_observe
MeshStore.catalog_records=_catalog_records
MeshStore.catalog_heads=_catalog_heads
MeshStore.catalog_summary=_catalog_summary
MeshStore.catalog_pending=_catalog_pending
MeshStore.catalog_validate_heads=_catalog_validate_heads
