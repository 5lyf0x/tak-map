import hashlib, io, json, sqlite3, time, shutil
from pathlib import Path
from types import SimpleNamespace
import pytest
from tak_map_usb_maps_i051 import USBMaps, discover, validate
PNG=b'\x89PNG\r\n\x1a\n'

def create_db(path,scheme='tms',fmt='png'):
    data=PNG if fmt=='png' else b'\xff\xd8\xff' if fmt=='jpg' else b'RIFF\x00\x00\x00\x00WEBP'
    with sqlite3.connect(path) as c:
        c.execute('CREATE TABLE metadata (name TEXT,value TEXT)')
        c.executemany('INSERT INTO metadata VALUES (?,?)',[('name','Test map'),('scheme',scheme),('format',fmt)])
        c.execute('CREATE TABLE tiles(zoom_level INTEGER,tile_column INTEGER,tile_row INTEGER,tile_data BLOB)')
        c.execute('CREATE UNIQUE INDEX tile_index ON tiles(zoom_level,tile_column,tile_row)')
        c.executemany('INSERT INTO tiles VALUES (?,?,?,?)',[(1,0,int(scheme=='tms'),data+b'North'),(1,0,int(scheme=='xyz'),data+b'South')])
    return data

def package(root):
    pack=root/'XTAK-VEIL-MAPS';region=pack/'California-South';region.mkdir(parents=True)
    db=region/'Satellite.mbtiles';create_db(db,'xyz')
    md=dict(id='map1',name='Satellite',file=db.name,scheme='xyz',format='png',bounds='-180,0,0,85',min_zoom=1,max_zoom=1,tile_count=2,status='complete',size=db.stat().st_size,sha256=hashlib.sha256(db.read_bytes()).hexdigest())
    reg=dict(id='r1',name='California South',maps=[md]);(region/'manifest.json').write_text(json.dumps(reg));(pack/'manifest.json').write_text(json.dumps(dict(version=1,type='XTAK-VEIL-MAPS',regions=[reg])))
    return db,md,pack

def wait(check,scan=lambda:None):
    for _ in range(300):
        scan();v=check()
        if v:return v
        time.sleep(.02)
    raise AssertionError('timed out')

def test_usb_discovery_copy_reconnect(tmp_path):
    source=tmp_path/'usb';source.mkdir();dest=tmp_path/'internal';dest.mkdir();db,md,pack=package(source)
    tms=source/'loose.mbtiles';create_db(tms,'tms','jpg');webp=source/'webp.mbtiles';create_db(webp,'xyz','webp')
    dup=source/'dup.mbtiles';shutil.copyfile(tms,dup)
    outside=tmp_path/'outside.mbtiles';create_db(outside);(source/'badlink.mbtiles').symlink_to(outside)
    (source/'invalid.mbtiles').write_bytes(b'not sqlite')
    volumes=[('volume1',source)];u=USBMaps(lambda:list(volumes));internal=[]
    try:
        rows=wait(lambda: (r if len(r:=u.available(internal))==3 else None),u.scan)
        assert {r['format'] for r in rows}=={'png','jpg','webp'}
        r=next(r for r in rows if r['region']);mid=r['id'];assert r['name']=='California South — Satellite'
        assert u.tile(mid,1,0,0).data==PNG+b'North'
        t=next(r for r in rows if r['format']=='jpg');assert u.tile(t['id'],1,0,0).data.endswith(b'North')
        assert u.tile(mid,2,0,0).data is None
        assert u.pool.diagnostic_summary()['connections_open']>0
        volumes.clear();u.scan();assert not u.available(internal) and u.tile(mid,1,0,0).data is None and u.pool.diagnostic_summary()['connections_open']==0
        volumes.append(('volume1',source));wait(lambda:len(u.available(internal))==3,u.scan)
        jid=u.begin([mid],dest,lambda:internal,internal.append,'a');j=wait(lambda:next((x for x in u.status('a') if x['id']==jid and x['state'] not in ('queued','copying')),None));assert j['state']=='complete',j
        assert u.status('b')==[] and len(internal)==1 and Path(internal[0]['path']).read_bytes()==db.read_bytes()
        assert not any(x['id']==mid for x in u.available(internal))
        assert db.exists();volumes.clear();u.scan();assert not u.available(internal) and Path(internal[0]['path']).exists()
        assert not list(dest.glob('*.part'))
    finally:
        u.verify.shutdown();u.copy.shutdown();u.internal_verify.shutdown();u.pool.invalidate();u.tmp.cleanup()

def test_corrupt_manifest_and_paths(tmp_path):
    db,md,pack=package(tmp_path);assert validate(db,md)[0]['tile_row_scheme']=='xyz'
    with pytest.raises(ValueError,match='Checksum'):validate(db,{**md,'sha256':'0'*64})
    with pytest.raises(ValueError,match='scheme'):validate(db,{**md,'scheme':'invalid'})
    root=json.loads((pack/'manifest.json').read_text());root['regions'][0]['maps'][0]['file']='../Satellite.mbtiles';(pack/'manifest.json').write_text(json.dumps(root));assert list(discover(tmp_path))==[]

def test_existing_internal_duplicate(tmp_path):
    usb=tmp_path/'usb';usb.mkdir();f=usb/'map.mbtiles';create_db(f);old=tmp_path/'old.mbtiles';shutil.copyfile(f,old)
    u=USBMaps(lambda:[('usb',usb)])
    try:
        wait(lambda:u.available(),u.scan)
        internal=[dict(path=str(old),tile_row_scheme='tms')]
        wait(lambda:len(u.known_hashes(internal))==1)
        assert u.available(internal)==[]
    finally:u.verify.shutdown();u.copy.shutdown();u.internal_verify.shutdown();u.pool.invalidate();u.tmp.cleanup()

def test_mount_allowlist():
    from tak_map_usb_mount_i051 import devices,FS
    nodes=[dict(name='/dev/sda',type='disk',tran='sata',fstype='ext4'),dict(name='/dev/sdb',type='disk',tran='usb',children=[dict(name='/dev/sdb1',type='part',fstype='exfat'),dict(name='/dev/sdb2',type='part',fstype='swap')])]
    assert [r['name'] for r in devices(nodes)]==['/dev/sdb1']
    assert all(all(x in opts.split(',') for x in ('ro','nodev','nosuid','noexec')) for opts in FS.values())

def test_cancellation_and_disconnect(tmp_path,monkeypatch):
    import threading
    import tak_map_usb_maps_i051 as module
    src=tmp_path/'usb';src.mkdir();dest=tmp_path/'dest';dest.mkdir();f=src/'map.mbtiles';create_db(f)
    volumes=[('usb',src)];u=USBMaps(lambda:list(volumes));internal=[]
    try:
        mid=wait(lambda:u.available(),u.scan)[0]['id'];original=module.digest
        entered=threading.Event();go=threading.Event()
        def pause(p,*args,**kwargs):
            if p.name.endswith('.part'):
                entered.set();assert go.wait(5)
            return original(p,*args,**kwargs)
        monkeypatch.setattr(module,'digest',pause)
        jid=u.begin([mid],dest,lambda:internal,internal.append,'a');assert entered.wait(5)
        with pytest.raises(ValueError):u.cancel(jid,'b')
        u.cancel(jid,'a');go.set()
        j=wait(lambda:next((x for x in u.status('a') if x['id']==jid and x['state']=='cancelled'),None));assert not internal and not list(dest.iterdir())
        entered.clear();go.clear();jid=u.begin([mid],dest,lambda:internal,internal.append,'a');assert entered.wait(5)
        volumes.clear();u.scan();go.set()
        j=wait(lambda:next((x for x in u.status('a') if x['id']==jid and x['state']=='failed'),None));assert not internal and not list(dest.iterdir()) and f.exists()
    finally:
        go.set();u.verify.shutdown();u.copy.shutdown();u.internal_verify.shutdown();u.pool.invalidate();u.tmp.cleanup()

def test_server_directory_copy_only(tmp_path):
    source=tmp_path/'directory';source.mkdir();dest=tmp_path/'dest';dest.mkdir();f=source/'map.mbtiles';create_db(f)
    u=USBMaps(lambda:[('server:'+str(source),source)]);internal=[]
    try:
        row=wait(lambda:u.available(),u.scan)[0];assert row['source']=='server' and u.tile(row['id'],1,0,0).data is None
        jid=u.begin([row['id']],dest,lambda:internal,internal.append,'a');j=wait(lambda:next((x for x in u.status('a') if x['id']==jid and x['state']=='complete'),None));assert len(internal)==1
        assert f.read_bytes()==Path(internal[0]['path']).read_bytes()
    finally:u.verify.shutdown();u.copy.shutdown();u.internal_verify.shutdown();u.pool.invalidate();u.tmp.cleanup()

def test_production_routes_and_catalog(tmp_path,monkeypatch):
    import tak_dashboard as app
    source=tmp_path/'usb';source.mkdir();db,md,pack=package(source)
    dest=tmp_path/'offline';dest.mkdir();u=USBMaps(lambda:[('volume',source)])
    monkeypatch.setattr(app,'TAK_MAP_OFFLINE_DIR',dest);monkeypatch.setattr(app,'TAK_MAP_OFFLINE_FILE',dest/'offline_maps.json');monkeypatch.setattr(app,'_USB_I051',u)
    monkeypatch.setattr(app,'_i512_forced_change',lambda _:False)
    class Fake:
        command='GET'
        def __init__(self,path,auth=True,body=None,origin='https://localhost'):
            self.path=path;self.auth=auth;self.status=None;self.headers_out={};self.wfile=io.BytesIO();self.headers={'Host':'localhost','Origin':origin,'Content-Type':'application/json'}
            raw=json.dumps(body or {}).encode();self.headers['Content-Length']=str(len(raw));self.rfile=io.BytesIO(raw)
        def _tak_map_auth_ok(self):return self.auth
        def _require_tak_map_login(self):return 'login-required'
        def _tak_map_session(self):return {'auth_mode':'local-admin','username':'test','profile':{'user_id':'1'}}
        def _is_secure_request(self):return True
        def _send_json(self,obj,status=200,headers=None):self.status=status;return obj,status,headers
        def send_response(self,status):self.status=status
        def send_header(self,k,v):self.headers_out[k]=v
        def end_headers(self):pass
    try:
        row=wait(lambda:u.available(),u.scan)[0];mid=row['id'];entry=next(e for e in app._offline_basemap_entries() if e['id']=='usb_'+mid)
        assert entry['temporary'] and entry['group']=='USB Maps' and entry['maxNativeZoom']==1
        assert not app._load_offline_maps()
        req=Fake('/api/tak-map/usb-maps-i051');data,status,_=app.Handler.do_GET(req);assert status==200 and data['maps'][0]['id']==mid and 'path' not in data['maps'][0]
        unauth=Fake('/api/tak-map/usb-maps-i051',False);app.Handler.do_GET(unauth);assert unauth.status==401
        url=f'/api/tak-map/usb-tile-i051/{mid}/1/0/0.png';r=Fake(url);app.Handler.do_GET(r);assert r.status==200 and r.wfile.getvalue()==PNG+b'North' and r.headers_out['Cache-Control']=='private, no-store'
        assert app.Handler.do_GET(Fake(url,False))=='login-required'
        route='/api/tak-map/usb-import-i051';foreign=Fake(route,body={'ids':[mid]},origin='https://foreign');app.Handler.do_POST(foreign);assert foreign.status==403
        assert app.Handler.do_POST(Fake(route,body={'ids':['/etc/passwd']}))[1]==400
        assert not app.tak_map_offline_delete(mid)['ok'] and db.exists()
        data,status,_=app.Handler.do_POST(Fake(route,body={'ids':[mid]}));assert status==200
        owner=app._usb_owner_i051(req);job=wait(lambda:next((x for x in u.status(owner) if x['state'] not in ('copying','queued')),None));assert job['state']=='complete',job
        saved=app._load_offline_maps();assert len(saved)==1 and saved[0]['source']=='internal' and Path(saved[0]['path']).read_bytes()==db.read_bytes()
        assert app._mbtiles_tile_bytes(saved[0]['id'],1,0,0)[0]==PNG+b'North'
        entries=app._offline_basemap_entries();assert len(entries)==1 and entries[0]['id']=='offline_'+saved[0]['id'];assert app.tak_map_offline_delete(saved[0]['id'])['ok'];assert db.exists()
    finally:u.verify.shutdown();u.copy.shutdown();u.internal_verify.shutdown();u.pool.invalidate();u.tmp.cleanup();app._I003_TILE_STORE.invalidate()
