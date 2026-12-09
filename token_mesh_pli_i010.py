"""TMS-FINAL 4.0 PLI20: receive-only server presence, separate from object journals."""
import contextlib, hashlib, json, logging, math, os, re, sqlite3, time, uuid
from pathlib import Path

MAX_SEQ=9223372036854775807
STALE,INVALID,REMOVE=120,300,1200
LIMIT=128
MODEL='ONE_MESH_ONE_MISSION_V3'
LOG=logging.getLogger('tak-map.mesh-pli')
BOOT=Path('/proc/sys/kernel/random/boot_id').read_text().strip() if Path('/proc/sys/kernel/random/boot_id').exists() else str(uuid.uuid4())
PROCESS=str(uuid.uuid4())
FIELDS={'fixTime','lat','lon','hae','ce','course','speed'}

def elapsed_clock():
    return time.clock_gettime(time.CLOCK_BOOTTIME) if hasattr(time,'CLOCK_BOOTTIME') else time.monotonic()

def text(value,limit):
    return isinstance(value,str) and len(value)<=limit and len(value.encode())<=limit*4 and all(c.isprintable() for c in value)

def number(x,lo,hi):
    return type(x) in (int,float) and lo<=x<=hi and math.isfinite(x)

def parse(h):
    p=h.get('pli')
    if not isinstance(p,dict) or type(p.get('v')) is not int or p['v']!=1:return None
    if h.get('meshModel')!=MODEL or not text(h.get('origin'),256) or not h['origin'] or not text(h.get('instanceId'),80) or not h['instanceId']:raise ValueError('PLI identity')
    s=p.get('seq');state=p.get('state')
    if not isinstance(s,str) or not re.fullmatch(r'[1-9][0-9]{0,18}',s) or int(s)>MAX_SEQ or state not in ('valid','off','unavailable'):raise ValueError('PLI sequence/state')
    if 'role' in p and not text(p['role'],80):raise ValueError('PLI role')
    if any(k in p for k in ('uid','origin','groupId','meshId','latitude','longitude','altitude','coordinates','position','point','heading')):raise ValueError('PLI alternate identity/position')
    if state!='valid' and FIELDS.intersection(p):raise ValueError('PLI unexpected fix')
    if state=='valid':
        if type(p.get('fixTime')) is not int or not 1<=p['fixTime']<=253402300799999:raise ValueError('PLI fix time')
        for k,lo,hi in [('lat',-90,90),('lon',-180,180),('hae',-12000,1000000),('ce',0,1000000),('course',0,360),('speed',0,10000)]:
            if (k in ('lat','lon') or k in p) and not number(p.get(k),lo,hi):raise ValueError('PLI numeric field')
        if p.get('course')==360:raise ValueError('PLI course')
    return {k:p[k] for k in FIELDS|{'v','seq','state','role'} if k in p}

class Registry:
    def __init__(self,root):
        self.path=Path(root)/'pli-i010.sqlite3';self.error=''
        fd=os.open(self.path,os.O_CREAT|os.O_RDWR,0o600);os.close(fd);os.chmod(self.path,0o600)
        with self.db() as db:
            db.executescript('''CREATE TABLE IF NOT EXISTS presence(uid TEXT PRIMARY KEY, seq INTEGER NOT NULL, digest TEXT NOT NULL, state TEXT NOT NULL, identity TEXT NOT NULL, fix TEXT, tick REAL, boot TEXT, process TEXT, uncertain INTEGER NOT NULL, sent INTEGER);
            CREATE TABLE IF NOT EXISTS counters(uid TEXT PRIMARY KEY,seq INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS prefs(account TEXT PRIMARY KEY,visible INTEGER NOT NULL);''')
    @contextlib.contextmanager
    def db(self):
        db=sqlite3.connect(self.path,timeout=3)
        try:
            db.row_factory=sqlite3.Row
            db.execute('PRAGMA secure_delete=ON');db.execute('PRAGMA synchronous=FULL')
            with db:yield db
        finally:db.close()
    def off(self,uid):
        if getattr(self,'counter_lost',False):raise ValueError('PLI counter lineage unavailable')
        with self.db() as db:
            db.execute('BEGIN IMMEDIATE');r=db.execute('SELECT seq FROM counters WHERE uid=?',(uid,)).fetchone();n=(r[0] if r else 0)+1
            if n>MAX_SEQ:raise ValueError('PLI counter exhausted')
            db.execute('INSERT OR REPLACE INTO counters VALUES(?,?)',(uid,n))
        return {'v':1,'seq':str(n),'state':'off'}
    def accept(self,h,p):
        uid=h['origin'];seq=int(p['seq']);state=p['state'];tick=elapsed_clock();now=int(time.time()*1000)
        sent=h.get('sentAt');sent=sent if type(sent) is int and 1<=sent<=253402300799999 else None
        digest=hashlib.sha256(json.dumps({'pli':p,'callsign':h.get('callsign'),'team':h.get('team'),'instanceId':h.get('instanceId'),'sentAt':sent},sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
        identity={k:h[k] for k in ('callsign','team') if text(h.get(k),80)}
        if 'role' in p:identity['role']=p['role']
        with self.db() as db:
            db.execute('BEGIN IMMEDIATE');old=db.execute('SELECT * FROM presence WHERE uid=?',(uid,)).fetchone()
            if old and seq<=old['seq']:
                if seq==old['seq'] and digest!=old['digest']:LOG.warning('PLI equal-sequence content collision')
                return False
            if not old and db.execute('SELECT count(*) FROM presence').fetchone()[0]>=LIMIT:
                self.error='PLI identity capacity reached';return None
            fix=old['fix'] if old else None;last=old['tick'] if old else None;boot=old['boot'] if old else None;process=old['process'] if old else None;uncertain=old['uncertain'] if old else 0
            if state=='valid':
                uncertain=int(sent is None or abs(now-sent)>120000 or p['fixTime']>sent+1000 or bool(old and old['sent'] and sent<old['sent']-120000) or bool(fix and p['fixTime']<json.loads(fix)['fixTime']-120000))
                fix=json.dumps({k:p[k] for k in FIELDS if k in p},separators=(',',':'));last=tick;boot=BOOT;process=PROCESS
            elif state=='off':fix=last=boot=process=None;uncertain=0
            db.execute('INSERT OR REPLACE INTO presence VALUES(?,?,?,?,?,?,?,?,?,?,?)',(uid,seq,digest,state,json.dumps(identity),fix,last,boot,process,uncertain,sent))
        return True
    def clear(self):
        with self.db() as db:db.execute('DELETE FROM presence');db.execute('DELETE FROM prefs')
    def visible(self,account):
        with self.db() as db:r=db.execute('SELECT visible FROM prefs WHERE account=?',(account,)).fetchone()
        return not r or bool(r[0])
    def set_visible(self,account,value):
        if not account or type(value) is not bool:raise ValueError('Invalid PLI preference')
        with self.db() as db:db.execute('INSERT OR REPLACE INTO prefs VALUES(?,?)',(account,int(value)))
    def snapshot(self,mid,label,peers,enabled,visible):
        now=elapsed_clock();out=[]
        with self.db() as db:rows=db.execute('SELECT * FROM presence ORDER BY uid').fetchall()
        for r in rows:
            age=max(0,now-r['tick']) if r['tick'] is not None and r['boot']==BOOT and now>=r['tick'] else None
            reachable=r['uid'] in peers and enabled
            confirmed=r['process']==PROCESS and not r['uncertain'] and r['state']=='valid'
            status='no-position';show=False
            if r['fix']:
                if age is None or age>=REMOVE:status='removed'
                elif age>=INVALID:status='invalid';show=True
                elif age>=STALE or not confirmed or not reachable:status='stale';show=True
                else:status='current';show=True
            item=dict(meshId=mid,meshName=label,uid=r['uid'],seq=str(r['seq']),sourceState=r['state'],ageSeconds=age,status=status,reachable=reachable,unconfirmed=not confirmed,clockUncertain=bool(r['uncertain']),show=show and enabled and visible,**json.loads(r['identity']))
            if r['fix']:item.update(json.loads(r['fix']))
            out.append(item)
        return out


class UnavailableRegistry:
    """Keep v3 object service available if independent PLI storage is inaccessible."""
    error='PLI storage unavailable; position reception disabled'
    def off(self,uid):raise ValueError(self.error)
    def accept(self,h,p):raise ValueError(self.error)
    def visible(self,account):return False
    def set_visible(self,account,value):raise ValueError(self.error)
    def snapshot(self,*args):return []
    def clear(self):raise ValueError(self.error)
