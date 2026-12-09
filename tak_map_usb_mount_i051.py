#!/usr/bin/env python3
"""Root timer: mount only recognized unmounted USB filesystems read-only.
No request path, user-supplied commands or executable media content is consumed.
"""
import json, os, re, subprocess, stat
from pathlib import Path
ROOT=Path('/run/tak-map-usb')
FS={'vfat':'ro,nodev,nosuid,noexec,umask=0222','exfat':'ro,nodev,nosuid,noexec,umask=0222','ntfs':'ro,nodev,nosuid,noexec,umask=0222','ntfs3':'ro,nodev,nosuid,noexec,umask=0222','ext4':'ro,noload,nodev,nosuid,noexec','ext3':'ro,noload,nodev,nosuid,noexec','ext2':'ro,nodev,nosuid,noexec'}

def devices(rows,usb=False):
    for row in rows:
        is_usb=usb or row.get('tran')=='usb'
        if is_usb and row.get('type') in ('disk','part') and row.get('fstype') in FS:
            yield row
        yield from devices(row.get('children') or [],is_usb)

def run():
    if os.geteuid()!=0:raise PermissionError('Root required')
    ROOT.mkdir(mode=0o755,exist_ok=True)
    if ROOT.is_symlink() or ROOT.stat().st_uid!=0 or ROOT.stat().st_mode&0o022:raise PermissionError('Unsafe mount directory')
    rows=json.loads(subprocess.check_output(['lsblk','-J','-p','-o','NAME,TYPE,TRAN,FSTYPE,MOUNTPOINTS,MAJ:MIN'],text=True,timeout=5))['blockdevices']
    present={str(r['maj:min']).replace(':','-'):r for r in devices(rows)}
    for p in ROOT.iterdir():
        if not re.fullmatch(r'usb-[0-9]+-[0-9]+',p.name) or p.is_symlink():continue
        if p.name[4:] not in present:
            if p.is_mount():subprocess.run(['umount','-l',str(p)],timeout=5,check=False)
            try:p.rmdir()
            except OSError:pass
    for key,row in present.items():
        if not re.fullmatch(r'[0-9]+-[0-9]+',key) or any(row.get('mountpoints') or []):continue
        dev=Path(row['name']);p=ROOT/('usb-'+key)
        try:
            s=dev.stat();major,minor=map(int,key.split('-'))
            if not str(dev).startswith('/dev/') or not stat.S_ISBLK(s.st_mode) or (os.major(s.st_rdev),os.minor(s.st_rdev))!=(major,minor):continue
            p.mkdir(mode=0o755,exist_ok=True)
            if p.is_symlink() or p.stat().st_uid!=0 or p.is_mount() or any(p.iterdir()):continue
            result=subprocess.run(['mount','-t',row['fstype'],'-o',FS[row['fstype']],str(dev),str(p)],timeout=10,check=False)
            if result.returncode and row['fstype']=='ntfs':
                result=subprocess.run(['mount','-t','ntfs3','-o',FS['ntfs3'],str(dev),str(p)],timeout=10,check=False)
            if result.returncode:print('USB mount failed:',dev,row['fstype'],flush=True)
        except (OSError,ValueError,subprocess.TimeoutExpired) as exc:print('USB mount error:',str(exc),flush=True)
if __name__=='__main__':run()
