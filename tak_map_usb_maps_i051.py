"""Read-only removable raster maps and staged server-side imports (i051)."""
from pathlib import Path
from urllib.parse import quote
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import hashlib, json, math, os, secrets, shutil, sqlite3, stat, subprocess, tempfile, threading, time
from tak_map_offline_perf_i003 import OfflineTileStore, TileResult

MAX_FILES=4096
MAX_MANIFEST=16*1024*1024

def usb_volumes():
    """Only mounted filesystems on a USB block-device ancestry, never arbitrary paths."""
    raw=subprocess.run(['lsblk','-J','-p','-o','NAME,TYPE,TRAN,FSTYPE,MOUNTPOINTS,UUID,MAJ:MIN'],capture_output=True,text=True,check=True,timeout=5)
    out=[]
    def walk(node,usb=False):
        usb=usb or node.get('tran')=='usb'
        if usb and node.get('fstype') in ('vfat','exfat','ntfs','ntfs3','ext4','ext3','ext2'):
            for p in node.get('mountpoints') or []:
                if p and p.startswith(('/media/','/run/media/','/mnt/','/run/tak-map-usb/')):
                    root=Path(p)
                    if root.is_mount():out.append((str(node.get('uuid') or node['name']),root))
        for c in node.get('children') or []:walk(c,usb)
    for node in json.loads(raw.stdout).get('blockdevices',[]):walk(node)
    for p in os.environ.get("TAK_MAP_IMPORT_ROOTS", "").split(os.pathsep):
        if p and Path(p).is_dir():
            root=Path(p).resolve()
            if root != Path("/"):out.append(("server:"+str(root),root))
    return out

def stamp(p):
    s=p.stat(follow_symlinks=False)
    if not stat.S_ISREG(s.st_mode):raise ValueError('Not a regular file')
    return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)

def safe_file(root,p):
    root=root.resolve(strict=True);p=Path(p)
    if not p.is_absolute():p=root/p
    rel=p.relative_to(root)
    if any(x in ('..','.') for x in rel.parts):raise ValueError('Unsafe path')
    cur=root
    for x in rel.parts:
        cur=cur/x
        if cur.is_symlink():raise ValueError('Symlinks not supported')
    if cur.resolve(strict=True)!=cur or cur.stat().st_dev!=root.stat().st_dev:raise ValueError('Path outside source filesystem')
    stamp(cur)
    return cur

def digest(p, expected_stamp=None, cancel=lambda:False):
    h=hashlib.sha256();before=stamp(p)
    if expected_stamp and before!=expected_stamp:raise ValueError('Source changed')
    with p.open('rb') as f:
        s=os.fstat(f.fileno())
        if (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)!=before:raise ValueError('Source changed')
        while True:
            if cancel():raise InterruptedError('Cancelled or disconnected')
            chunk=f.read(4*1024*1024)
            if not chunk:break
            h.update(chunk)
    if stamp(p)!=before:raise ValueError('Source changed')
    return h.hexdigest()

def read_manifest(p):
    if p.stat().st_size>MAX_MANIFEST:raise ValueError('Manifest too large')
    return json.loads(p.read_text(encoding='utf-8'))

def discover(root):
    """Manifest packages plus loose MBTiles; reject invalid packages, no symlink traversal."""
    root=root.resolve(strict=True);count=0;dirs=0
    for parent,subdirs,files in os.walk(root,followlinks=False):
        dirs+=1
        if dirs>MAX_FILES:break
        p=Path(parent)
        if len(p.relative_to(root).parts)>8:subdirs[:]=[];continue
        subdirs[:]=sorted(d for d in subdirs if not d.startswith('.') and not (p/d).is_symlink())
        if p.name=='XTAK-VEIL-MAPS':
            subdirs[:]=[]
            try:
                manifest=read_manifest(safe_file(root,p/'manifest.json'))
                if manifest.get('type')!='XTAK-VEIL-MAPS' or manifest.get('version')!=1:raise ValueError('Unsupported package')
                # Region folder names are sanitized by the exporter; resolve by region manifest identity.
                regions={}
                for folder in sorted(p.iterdir()):
                    if folder.is_symlink() or not folder.is_dir():continue
                    try:
                        rm=read_manifest(safe_file(root,folder/'manifest.json'))
                        rid=str(rm['id'])
                        if rid in regions:raise ValueError('Duplicate region identity')
                        regions[rid]=folder
                    except (OSError,KeyError,ValueError,TypeError):continue
                for region in manifest['regions']:
                    folder=regions.get(str(region['id']))
                    if folder is None:continue
                    for rec in region['maps']:
                        count+=1
                        if count>MAX_FILES:return
                        try:
                            filename=rec['file'];sha=rec['sha256']
                            if not isinstance(filename,str) or Path(filename).name!=filename or '\\' in filename or not filename.lower().endswith('.mbtiles'):raise ValueError('Invalid filename')
                            if not isinstance(sha,str) or len(sha)!=64 or any(c not in '0123456789abcdef' for c in sha.lower()):raise ValueError('Missing checksum')
                            if rec.get('status') not in ('complete','partial'):raise ValueError('Invalid status')
                            yield safe_file(root,folder/filename),dict(rec,region=str(region['name'])[:160])
                        except (OSError,KeyError,ValueError,TypeError):continue
            except (OSError,KeyError,ValueError,TypeError,AttributeError):continue
            continue
        for name in sorted(files):
            if not name.lower().endswith('.mbtiles'):continue
            count+=1
            if count>MAX_FILES:return
            try:yield safe_file(root,p/name),None
            except (OSError,ValueError):continue

def validate(p, manifest=None):
    before=stamp(p)
    # Immutable read-only input; WAL sidecars mean the export is not a stable standalone database.
    if any(Path(str(p)+s).exists() for s in ('-wal','-journal')):raise ValueError('Database has pending transaction sidecars')
    with closing(sqlite3.connect('file:'+quote(str(p),safe='/')+'?mode=ro&immutable=1',uri=True,timeout=1)) as c:
        c.execute('PRAGMA query_only=ON');c.execute('PRAGMA trusted_schema=OFF')
        if c.execute('PRAGMA quick_check(1)').fetchone()!=('ok',):raise ValueError('Invalid SQLite database')
        md={str(k).lower():str(v) for k,v in c.execute('SELECT name,value FROM metadata')}
        fmt=md.get('format',md.get('tile_format','')).lower();fmt='jpg' if fmt=='jpeg' else fmt
        if fmt not in ('png','jpg','webp'):raise ValueError('Unsupported raster format')
        scheme=str((manifest or {}).get('scheme') or md.get('scheme') or md.get('tile_row_scheme') or 'tms').lower()
        if scheme not in ('tms','xyz'):raise ValueError('Unsupported tile scheme')
        count,mn,mx=c.execute('SELECT count(*),min(zoom_level),max(zoom_level) FROM tiles').fetchone()
        if not count or type(mn)!=int or type(mx)!=int or not 0<=mn<=mx<=22:raise ValueError('Invalid zoom range')
        tile=c.execute('SELECT tile_data FROM tiles LIMIT 1').fetchone()[0]
        if not ((fmt=='png' and tile.startswith(b'\x89PNG\r\n\x1a\n')) or (fmt=='jpg' and tile.startswith(b'\xff\xd8\xff')) or (fmt=='webp' and tile[:4]==b'RIFF' and tile[8:12]==b'WEBP')):raise ValueError('Raster metadata mismatch')
    bounds=str((manifest or {}).get('bounds') or md.get('bounds') or '')
    if bounds:
        w,s,e,n=map(float,bounds.split(','))
        if not all(map(math.isfinite,(w,s,e,n))) or not -180<=w<e<=180 or not -90<=s<n<=90:raise ValueError('Invalid bounds')
    if manifest:
        mf=str(manifest.get('format','')).lower().replace('jpeg','jpg')
        if mf!=fmt or int(manifest['size'])!=before[2] or int(manifest['min_zoom'])!=mn or int(manifest['max_zoom'])!=mx or int(manifest['tile_count'])!=count:raise ValueError('Manifest metadata mismatch')
    sha=digest(p,before)
    if manifest and sha!=manifest['sha256'].lower():raise ValueError('Checksum mismatch')
    region=(manifest or {}).get('region','');name=str((manifest or {}).get('name') or md.get('name') or p.stem)[:160]
    if region and region.casefold() not in name.casefold():name=region+' — '+name
    partial=(manifest or {}).get('status')=='partial'
    return dict(name=name,region=region,filename=p.name,path=str(p),size_bytes=before[2],sha256=sha,format=fmt,tile_row_scheme=scheme,bounds=bounds,attribution=str((manifest or {}).get('attribution') or md.get('attribution') or '')[:1000],tile_count=count,min_zoom=mn,max_zoom=mx,partial=partial,download_status='partial' if partial else 'complete',created_by='usb-import'),before

class USBMaps:
    def __init__(self,volumes=usb_volumes):
        self.volumes=volumes;self.lock=threading.RLock();self.records={};self.cache={};self.pending={};self.roots={};self.jobs={};self.stop=threading.Event();self.started=False;self.error='';self.epoch=0
        self.verify=ThreadPoolExecutor(max_workers=1,thread_name_prefix='usb-verify')
        self.copy=ThreadPoolExecutor(max_workers=1,thread_name_prefix='usb-copy')
        self.internal_verify=ThreadPoolExecutor(max_workers=1,thread_name_prefix='usb-internal-hash');self.internal_hash={};self.internal_pending={}
        self.tmp=tempfile.TemporaryDirectory(prefix='tak-map-usb-')
        self.catalog=Path(self.tmp.name)/'catalog.json';self.pool=OfflineTileStore(max_per_map=2,max_global=6,immutable=True);self.signature=None
    def cleanup_interrupted(self,dest):
        import re
        for p in Path(dest).glob('.i051-import-*.part'):
            if re.fullmatch(r'\.i051-import-[a-f0-9]{32}\.part',p.name) and not p.is_symlink():
                try:p.unlink()
                except OSError:pass
    def start(self):
        with self.lock:
            if self.started:return
            self.started=True;threading.Thread(target=self.loop,daemon=True,name='usb-maps').start()
    def loop(self):
        while not self.stop.is_set():
            try:self.scan();self.error=''
            except Exception as e:
                self.error='Storage discovery failed: '+str(e)[:150]
                with self.lock:self.roots={};self.records={};self._write_catalog()
            self.stop.wait(2)
    def _write_catalog(self):
        signature=tuple(sorted((k,v[1]) for k,v in self.records.items()))
        if signature==self.signature:return
        self.signature=signature;self.epoch+=1
        temp=self.catalog.with_suffix('.tmp');temp.write_text(json.dumps({'maps':[v[0] for v in self.records.values()]}));os.replace(temp,self.catalog);self.pool.invalidate()
    def scan(self):
        roots={str(root.resolve()):str(identity) for identity,root in self.volumes()}
        # Drop absent roots before potentially slow directory traversal.
        with self.lock:
            self.roots=roots
            self.records={k:v for k,v in self.records.items() if v[2] in roots and roots[v[2]]==v[3]}
            self._write_catalog()
        found={};seen=set()
        for root,identity in roots.items():
            for p,md in discover(Path(root)):
                try:
                    st=stamp(p);key=(root,identity,str(p),st,json.dumps(md,sort_keys=True));seen.add(key)
                    with self.lock:
                        if key in self.pending and self.pending[key].done():
                            fut=self.pending.pop(key)
                            try:self.cache[key]=fut.result()
                            except Exception:self.cache[key]=None
                        if key not in self.cache and key not in self.pending and len(self.pending)<16:self.pending[key]=self.verify.submit(validate,p,md)
                        cached=self.cache.get(key)
                    if cached:
                        rec,verified=cached;mid='usb-'+hashlib.sha256((rec['sha256']+':'+rec['tile_row_scheme']).encode()).hexdigest()[:40]
                        if mid in found and found[mid][0].get('source')=='usb':continue
                        found[mid]=(dict(rec,id=mid,source='server' if identity.startswith('server:') else 'usb',updated=rec['sha256']+'-'+str(st[1])+'-'+str(st[3])),verified,root,identity)
                except (OSError,ValueError,TypeError):continue
        with self.lock:
            self.cache={k:v for k,v in self.cache.items() if k in seen}
            for k in list(self.pending):
                if k not in seen and self.pending[k].cancel():self.pending.pop(k)
                elif k not in seen and self.pending[k].done():self.pending.pop(k)
            self.records=found;self._write_catalog()
    def alive(self,v):
        try:return self.roots.get(v[2])==v[3] and stamp(Path(v[0]['path']))==v[1]
        except (OSError,ValueError):return False
    def known_hashes(self,internal):
        # Only hash files matching an external candidate's size. Older catalog
        # entries need not be rewritten to add a digest. No source mutation.
        with self.lock:
            sizes={v[0]['size_bytes'] for v in self.records.values()}
            known=set();keys=set()
            for r in internal:
                if not r.get('path'):continue
                p=Path(r['path'])
                try:st=stamp(p)
                except (OSError,ValueError):continue
                if st[2] not in sizes:continue
                scheme=r.get('tile_row_scheme','tms');key=(str(p),st);keys.add(key)
                if key in self.internal_pending and self.internal_pending[key].done():
                    try:self.internal_hash[key]=self.internal_pending.pop(key).result()
                    except Exception:self.internal_hash[key]=None
                # A copied file is hashed again if changed; cached digest keyed
                # by actual current file identity, not a stale name or metadata.
                if key not in self.internal_hash and key not in self.internal_pending and len(self.internal_pending)<16:self.internal_pending[key]=self.internal_verify.submit(digest,p,st)
                if self.internal_hash.get(key):known.add((self.internal_hash[key],scheme))
            self.internal_hash={k:v for k,v in self.internal_hash.items() if k in keys}
            for k in list(self.internal_pending):
                if k not in keys and (self.internal_pending[k].done() or self.internal_pending[k].cancel()):self.internal_pending.pop(k)
            return known
    def available(self,internal=()):
        hashes=self.known_hashes(internal)
        with self.lock:return [dict(v[0]) for v in self.records.values() if self.alive(v) and (v[0]['sha256'],v[0]['tile_row_scheme']) not in hashes]
    def tile(self,mid,z,x,y):
        with self.lock:
            v=self.records.get(mid)
            if not v or v[0].get('source')!='usb' or not self.alive(v):return TileResult(None,status='missing-file')
        result=self.pool.fetch(self.catalog,mid,z,x,y)
        with self.lock:
            if self.records.get(mid)!=v or not self.alive(v):return TileResult(None,status='missing-file')
        return result
    def begin(self,ids,dest,load,commit,owner):
        if not isinstance(ids,list) or not ids or len(ids)>MAX_FILES or any(not isinstance(x,str) for x in ids):raise ValueError('Select available maps')
        with self.lock:
            if any(j['state'] in ('queued','copying') for j in self.jobs.values()):raise ValueError('An import is already running')
            items=[];known=self.known_hashes(load())
            for mid in dict.fromkeys(ids):
                v=self.records.get(mid)
                if not v or not self.alive(v):raise ValueError('Map is no longer available')
                if (v[0]['sha256'],v[0]['tile_row_scheme']) not in known:items.append(v)
            dest=Path(dest);dest.mkdir(parents=True,exist_ok=True)
            total=sum(v[0]['size_bytes'] for v in items)
            if total>shutil.disk_usage(dest).free:raise ValueError('Insufficient internal storage')
            jid=secrets.token_hex(12);j=dict(id=jid,owner=owner,state='queued',total=total,done=0,completed=0,count=len(items),current='',error='',cancel=False,started=time.monotonic());self.jobs[jid]=j
            # Bound retained job history.
            for old in list(self.jobs)[:-30]:self.jobs.pop(old,None)
            self.copy.submit(self._run,j,items,dest,load,commit);return jid
    def _existing_identical(self,rec,internal,cancel):
        for r in internal:
            if r.get('tile_row_scheme','tms')!=rec['tile_row_scheme'] or not r.get('path'):continue
            p=Path(r['path'])
            try:
                st=stamp(p)
                if st[2]!=rec['size_bytes']:continue
                key=(str(p),st)
                with self.lock:h=self.internal_hash.get(key)
                if not h:
                    h=digest(p,st,cancel)
                    with self.lock:self.internal_hash[key]=h
                if h==rec['sha256']:return True
            except InterruptedError:raise
            except (OSError,ValueError):continue
        return False
    def _run(self,j,items,dest,load,commit):
        with self.lock:j['state']='copying'
        try:
            for v in items:
                rec=v[0];src=Path(rec['path']);mid='import-'+secrets.token_hex(16);final=dest/(mid+'.mbtiles');tmp=dest/('.i051-'+mid+'.part');committed=False
                def cancelled():return j['cancel'] or not self.alive(v)
                try:
                    if cancelled():raise InterruptedError('Cancelled or source removed')
                    with self.lock:j['current']=rec['name']
                    if self._existing_identical(rec,load(),cancelled):
                        with self.lock:j['done']+=rec['size_bytes'];j['completed']+=1
                        continue
                    if rec['size_bytes']>shutil.disk_usage(dest).free:raise ValueError('Insufficient internal storage')
                    h=hashlib.sha256()
                    with src.open('rb') as f,tmp.open('xb') as o:
                        s=os.fstat(f.fileno())
                        if (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)!=v[1]:raise ValueError('Source changed')
                        while True:
                            if cancelled():raise InterruptedError('Cancelled or source removed')
                            b=f.read(4*1024*1024)
                            if not b:break
                            o.write(b);h.update(b)
                            with self.lock:j['done']+=len(b)
                        o.flush();os.fsync(o.fileno())
                    if cancelled() or h.hexdigest()!=rec['sha256'] or digest(tmp,cancel=cancelled)!=rec['sha256']:raise ValueError('Copy checksum mismatch or source removed')
                    if self._existing_identical(rec,load(),cancelled):
                        with self.lock:j['completed']+=1
                        continue
                    os.replace(tmp,final)
                    # fsync directory before the catalog points at this file.
                    fd=os.open(dest,os.O_DIRECTORY);os.fsync(fd);os.close(fd)
                    new=dict(rec,id=mid,source='internal',path=str(final),uploaded=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),eud_package_url='',resume_available=False)
                    commit(new);committed=True
                    with self.lock:
                        self.internal_hash[(str(final),stamp(final))]=rec['sha256'];j['completed']+=1
                finally:
                    tmp.unlink(missing_ok=True)
                    if not committed:
                        # If the catalog commit succeeded just before an error, preserve its file.
                        try:registered=any(r.get('id')==mid for r in load())
                        except Exception:registered=True
                        if not registered:final.unlink(missing_ok=True)
            with self.lock:j['state']='complete'
        except Exception as e:
            with self.lock:j['state']='cancelled' if j['cancel'] else 'failed';j['error']=str(e)[:200]
    def status(self,owner):
        with self.lock:
            return [dict({k:v for k,v in j.items() if k not in ('owner','cancel','started')},speed=j['done']/max(1,time.monotonic()-j['started'])) for j in self.jobs.values() if j['owner']==owner]
    def cancel(self,jid,owner):
        with self.lock:
            j=self.jobs.get(jid)
            if not j or j['owner']!=owner:raise ValueError('Import not found')
            j['cancel']=True
