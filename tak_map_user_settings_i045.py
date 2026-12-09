"""Personal settings, keyed exclusively by authenticated realm/account identity."""
import json, os, re, tempfile, threading
from pathlib import Path

CHOICES = {
    'altitude': ('ft','m'), 'distance': ('imperial','metric','nautical'),
    'area': ('imperial','metric','acres','hectares'), 'speed': ('mph','km/h','kt'),
    'coordinates': ('DD','DDM','DMS','MGRS','UTM'), 'bearing': ('deg','mil'),
    'altitudeReference': ('GROUND','HAE','MSL','AGL'), 'mapMode': ('last','2d','3d'),
    'scrollWheelZoom': ('single','variable'), 'mapLocation': ('last','default'), 'basemap': ('last','default'),
    'eudSize': (50,75,100,125,150), 'pointSize': (50,75,100,125,150), 'labelSize': (75,100,125,150),
    'strokeWidth': (1,2,3,4,5), 'fillOpacity': (0,10,20,30,50,75,100),
    'strokeOpacity': (25,50,75,100), 'lineStyle': ('solid','dashed','dotted'),
    'readReceipts': (True,False), 'notifications': (True,False), 'sound': (False,True),
    'timeFormat': ('12','24'), 'timeZone': ('local','UTC'),
    'dateFormat': ('MDY','DMY','YMD'), 'rememberWindows': (True,False),
}
DEFAULTS = {k:v[0] for k,v in CHOICES.items()}
DEFAULTS.update(eudSize=100,pointSize=100,labelSize=100,strokeWidth=3,fillOpacity=20,strokeOpacity=100,
                strokeColor='#ff6f2e',fillColor='#ff6f2e')


def validate(raw, partial=False):
    if not isinstance(raw,dict) or set(raw)-set(DEFAULTS):raise ValueError('Unknown personal setting')
    out={} if partial else DEFAULTS.copy()
    for k,v in raw.items():
        if k in ('strokeColor','fillColor'):
            if not isinstance(v,str) or not re.fullmatch(r'#[0-9a-fA-F]{6}',v):raise ValueError('Invalid color')
            out[k]=v.lower();continue
        if not any(type(v) is type(q) and v==q for q in CHOICES[k]):raise ValueError('Invalid setting: '+k)
        out[k]=v
    return out


class Settings:
    def __init__(self, data_dir):
        self.root=Path(data_dir)/'user_settings_i045';self.lock=threading.RLock()
    def _path(self, key):
        if not isinstance(key,str) or not re.fullmatch('[0-9a-f]{64}',key):raise PermissionError('Invalid account identity')
        return self.root/(key+'.json')
    def _load(self,key):
        path=self._path(key)
        if not path.exists():return 0,{}
        raw=json.loads(path.read_text(encoding='utf8'))
        if raw.get('schema')!=1 or type(raw.get('revision')) is not int or raw['revision']<1:raise ValueError('Invalid settings file')
        return raw['revision'],validate(raw['preferences'],partial=True)
    def read(self,key,legacy_receipts=None):
        with self.lock:
            rev,raw=self._load(key);prefs=dict(DEFAULTS,**raw)
            if 'readReceipts' not in raw and type(legacy_receipts) is bool:prefs['readReceipts']=legacy_receipts
            return dict(ok=True,user_key=key,revision=rev,preferences=prefs,defaults=DEFAULTS.copy())
    def _save(self,key,rev,raw):
        self.root.mkdir(mode=0o700,parents=True,exist_ok=True);path=self._path(key)
        fd,tmp=tempfile.mkstemp(prefix='.settings-',dir=self.root)
        try:
            with os.fdopen(fd,'w',encoding='utf8') as out:
                json.dump(dict(schema=1,revision=rev,preferences=raw),out,sort_keys=True,separators=(',',':'));out.write('\n');out.flush();os.fsync(out.fileno())
            os.replace(tmp,path)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
    def write(self,key,revision,prefs):
        if type(revision) is not int or revision<0:raise ValueError('Expected settings revision')
        prefs=validate(prefs)
        with self.lock:
            rev,raw=self._load(key)
            if revision!=rev:return dict(ok=False,conflict=True,error='Settings changed in another session. Reopen settings to load the latest values.',revision=rev)
            self._save(key,rev+1,prefs);return self.read(key)
    def receipt(self,key,enabled=None):
        # Legacy Mesh preference remains authoritative until explicitly replaced.
        with self.lock:
            rev,raw=self._load(key)
            if enabled is not None:
                if type(enabled) is not bool:raise ValueError('Expected boolean receipt preference')
                if raw.get('readReceipts') is not enabled:
                    raw['readReceipts']=enabled;self._save(key,rev+1,raw)
            return raw.get('readReceipts')
