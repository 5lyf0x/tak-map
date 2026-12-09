"""Shared process-local transfer reservations; not a filesystem quota."""
import os, shutil, threading
from contextlib import contextmanager
_LOCK=threading.Lock()
_RESERVED={}
_SLOTS=threading.BoundedSemaphore(4)
RESERVE=64*1024**2

@contextmanager
def reserve(root,size):
    if type(size) is not int or size<0:raise ValueError('Invalid reservation size')
    if not _SLOTS.acquire(False):raise ValueError('Transfer slots busy; retry')
    dev=None;held=False;cost=3*size
    try:
        dev=os.stat(root).st_dev
        with _LOCK:
            prior=_RESERVED.get(dev,0)
            if shutil.disk_usage(root).free<prior+cost+RESERVE:raise ValueError('Insufficient reserved FILE storage; retry')
            _RESERVED[dev]=prior+cost;held=True
        yield
    finally:
        if held:
            with _LOCK:
                _RESERVED[dev]-=cost
                if not _RESERVED[dev]:_RESERVED.pop(dev)
        _SLOTS.release()
