"""Bounded in-memory remote Chat authorization grants, never stored passwords."""
import threading,time
class Grants:
    def __init__(self,clock=time.monotonic):self.clock=clock;self.lock=threading.RLock();self.rows={}
    def issue(self,account,realm,headers,uid,username):
        if not headers:return
        now=self.clock()
        with self.lock:
            if len(self.rows)>=256 and account not in self.rows:self.rows.pop(min(self.rows,key=lambda k:self.rows[k]['expires']))
            self.rows[account]=dict(realm=realm,headers=dict(headers),uid=uid,username=username,expires=now+180,next=now+30)
    def allowed(self,account,realm):
        with self.lock:
            row=self.rows.get(account);return bool(row and row['realm']==realm and row['expires']>self.clock())
    def tick(self,probe):
        now=self.clock()
        with self.lock:work=[(a,r) for a,r in self.rows.items() if r['next']<=now][:16]
        for account,row in work:
            try:result=probe(row)
            except Exception:result=None
            with self.lock:
                if self.rows.get(account) is not row:continue
                if result is False:self.rows.pop(account,None)
                else:
                    if result is True:row['expires']=self.clock()+180
                    row['next']=self.clock()+30
                    if row['expires']<=self.clock():self.rows.pop(account,None)
