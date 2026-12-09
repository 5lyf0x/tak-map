"""TAK Map Token Mesh server-side XMS2/XTP3 participant.

Protocol compatibility target: Android XTP3 v3. No browser-owned sockets,
no OpenTAKServer or TAK Gateway publication, no peer key disclosure.
"""
import base64
import hashlib
import json
import logging
import os
import socket
import tempfile
import shutil
from token_mesh_v6_i013 import (CAPABILITIES,valid_caps,accept_caps,negotiated,legacy_limit,encoded,send_summary,receive_summary,payload_size,send_payload,PayloadReader,MAX_PAYLOAD as V6_LIMIT)
# Shared server-wide bound: at most two inbound large FILE stages.

from token_mesh_resources_i015 import reserve
from token_mesh_chat_relay_i015 import supported
import subprocess
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from token_mesh_wire_i660 import (DATAGRAM_PORT,DIRECT_START,MAX_FRAME,
    Channel,client_handshake,server_handshake,datagram_encrypt,datagram_decrypt)
from token_mesh_i660 import MAX_PAYLOAD,head_rank

log=logging.getLogger('tak-map.token-mesh')
MAX_HELLO=1200
MAX_CHUNK=48*1024
MAX_PEERS=128
LARGE_RECEIVE=threading.BoundedSemaphore(2)


class MeshTransport:
    def __init__(self,store):
        self.store=store
        self.running=False
        self.thread=None
        self.udp=None
        self.tcp=None
        self.port=0
        self.instance=str(uuid.uuid4())
        self.peers={}
        self.sessions={}
        self.lock=threading.RLock()
        self.last_error=''
        self.last_success=None
        self.executor=ThreadPoolExecutor(max_workers=8,thread_name_prefix='takmesh')
        self._next_retry={}
        self._group_id=None
        self._known_addresses=set()
        self._active_sessions=set()
        self._phase=threading.local()
        targets=os.environ.get('TAK_MAP_MESH_PEER_TARGETS','')
        for token in targets.split(','):
            token=token.strip()
            try:
                ip=socket.inet_aton(token)
                if not token.startswith('127.') and not token.startswith('0.'):
                    self._known_addresses.add(token)
            except OSError:
                pass

    def start(self):
        if self.running:return
        self.running=True
        self.thread=threading.Thread(target=self._loop,name='tak-map-token-mesh-i660',daemon=True)
        self.thread.start()

    def stop(self):
        self.running=False
        self._close()
        self.executor.shutdown(wait=False,cancel_futures=True)

    def _close(self):
        with self.lock:
            sock=self.udp;self.udp=None
            srv=self.tcp;self.tcp=None;self.port=0;self._group_id=None
            self.peers.clear();self.sessions.clear();self._active_sessions.clear()
        for x in (sock,srv):
            if x:
                try:x.close()
                except OSError:pass

    def _bind(self,group):
        if not group:return
        with self.lock:
            if self._group_id==group['groupId'] and self.udp and self.tcp:return
        self._close()
        udp=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
        tcp=None
        try:
            udp.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
            udp.setsockopt(socket.SOL_SOCKET,socket.SO_BROADCAST,1)
            udp.bind(('',DATAGRAM_PORT));udp.settimeout(1.0)
            for port in range(DIRECT_START,DIRECT_START+32):
                trial=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
                trial.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
                try:
                    trial.bind(('',port));trial.listen(16);trial.settimeout(1.0)
                    tcp=trial;break
                except OSError:
                    trial.close()
            if not tcp:raise OSError('No available direct TCP listener port in 42421–42452')
            with self.lock:
                self.udp=udp;self.tcp=tcp;self.port=tcp.getsockname()[1];self._group_id=group['groupId'];self.last_error=''
            threading.Thread(target=self._receive_loop,args=(udp,group['groupId']),daemon=True,name='takmesh-udp').start()
            threading.Thread(target=self._accept_loop,args=(tcp,group['groupId']),daemon=True,name='takmesh-tcp').start()
        except Exception as exc:
            self.last_error='Listener bind failed: '+str(exc)[:180]
            udp.close()
            if tcp:tcp.close()

    def _loop(self):
        while self.running:
            try:
                group=self.store.group() if self.store.mesh_enabled() else None
                if not group:
                    if self.udp or self.tcp:self._close()
                else:
                    self._bind(group)
                    if self.udp and self.tcp:
                        self._broadcast(group)
                        self._try_sync(group)
            except Exception as exc:
                self.last_error='Mesh control: '+type(exc).__name__+' '+str(exc)[:140]
            for _ in range(35):
                if not self.running:break
                time.sleep(.2)

    @staticmethod
    def _broadcast_addresses():
        result=set()
        try:
            output=subprocess.check_output(['ip','-j','-4','address','show'],timeout=2)
            for iface in json.loads(output):
                if iface.get('operstate')=='DOWN':continue
                for addr in iface.get('addr_info',[]):
                    broad=addr.get('broadcast')
                    if broad:result.add(broad)
        except (OSError,ValueError,subprocess.SubprocessError):
            pass
        if not result:result.add('255.255.255.255')
        return result

    def _broadcast(self,group):
        key=base64.b64decode(group['key'],validate=True)
        hello={'type':'TOKEN_HELLO','v':3,'groupId':group['groupId'],
               'origin':self.store.device_uid(),'callsign':os.environ.get('TAK_MAP_MESH_CALLSIGN','TAK Map')[:80],
               'team':'','directPeerPort':self.port,'instanceId':self.instance,'sentAt':int(time.time()*1000)}
        if getattr(self,'model',None):hello['meshModel']=self.model
        if getattr(self.store,'pli',None) is not None and not (hasattr(self.store,'weather_only') and self.store.weather_only()):
            try:
                hello['pli']=self.store.pli.off(self.store.device_uid())
                if len(json.dumps(hello,separators=(',',':')).encode())>1151:
                    hello.pop('pli');self.store.pli.error='PLI HELLO exceeds datagram budget'
            except Exception:self.store.pli.error='PLI counter unavailable'
        if getattr(self,'model',None):
            hello['objectSync']=CAPABILITIES
            if len(json.dumps(hello,separators=(',',':')).encode())>1151:hello.pop('objectSync')
        if getattr(self,'chat_ready',lambda:False)():
            hello['chat']={'v':1}
            if len(json.dumps(hello,separators=(',',':')).encode())>1151:hello.pop('chat')
            elif hasattr(self,'priority_session'):
                hello['chatPriority']=1
                if len(json.dumps(hello,separators=(',',':')).encode())>1151:hello.pop('chatPriority')
        packet=datagram_encrypt(group['groupId'],key,json.dumps(hello,separators=(',',':')).encode())
        if len(packet)>1200:raise ValueError('Hello exceeds XMS2 safe datagram')
        targets=self._broadcast_addresses() | set(self._known_addresses)
        with self.lock:
            targets.update(p['address'] for p in self.peers.values() if p.get('address'))
            sock=self.udp
        if not sock:return
        # Add a bounded rotating set of on-link unicast destinations for v3 only.
        if getattr(self,'model',None):
            import ipaddress
            try:
                if time.monotonic()-getattr(self,'_probe_at',-100)>25:
                    self._probe_at=time.monotonic();networks=[];own_ips=set()
                    for iface in json.loads(subprocess.check_output(['ip','-j','-4','address','show'],timeout=2)):
                        if iface.get('ifname')=='lo' or iface.get('operstate')=='DOWN':continue
                        for addr in iface.get('addr_info',[]):
                            ip=ipaddress.IPv4Address(addr['local']);own_ips.add(str(ip));prefix=int(addr['prefixlen'])
                            if 16<=prefix<=30 and not ip.is_loopback and not ip.is_link_local:
                                networks.append(ipaddress.IPv4Network((ip,max(24,prefix)),strict=False))
                    self._probe_hosts=list(dict.fromkeys(str(x) for n in networks for x in n.hosts() if str(x) not in own_ips))[:2048]
                hosts=getattr(self,'_probe_hosts',[]);offset=getattr(self,'_probe_offset',0)
                if hosts:
                    targets.update(hosts[(offset+i)%len(hosts)] for i in range(min(32,len(hosts))));self._probe_offset=(offset+32)%len(hosts)
            except (OSError,ValueError,KeyError,subprocess.SubprocessError):pass
        failures=0
        for address in list(targets)[:128]:
            try:sock.sendto(packet,(address,DATAGRAM_PORT))
            except OSError:failures+=1
        if failures and failures==min(len(targets),128):self.last_error='All discovery sends failed'


    def _receive_loop(self,sock,gid):
        while self.running and sock==self.udp and self._group_id==gid:
            try:
                packet,source=sock.recvfrom(MAX_HELLO+1)
                group=self.store.group() if self.store.mesh_enabled() else None
                if not group or group['groupId']!=gid:break
                data=datagram_decrypt(packet,gid,base64.b64decode(group['key'],validate=True))
                if len(data)>4096:continue
                hello=json.loads(data.decode('utf-8'))
                if hello.get('type')!='TOKEN_HELLO' or hello.get('v')!=3 or hello.get('groupId')!=gid:continue
                uid=hello.get('origin')
                if not isinstance(uid,str) or not 1<=len(uid)<=256 or uid==self.store.device_uid():continue
                port=hello.get('directPeerPort')
                if type(port) is not int or not 1<=port<=65535:continue
                with self.lock:
                    if len(self.peers)>=MAX_PEERS and uid not in self.peers:continue
                    self.peers[uid]={'uid':uid,'callsign':str(hello.get('callsign',''))[:80],
                        'address':source[0],'port':port,'instance':str(hello.get('instanceId',''))[:80],
                        'last_seen':time.monotonic(),'authenticated_until':self.peers.get(uid,{}).get('authenticated_until',0)}
            except socket.timeout:pass
            except (ValueError,UnicodeError,KeyError,OSError):pass

    def _accept_loop(self,server,gid):
        while self.running and server==self.tcp and self._group_id==gid:
            try:
                conn,addr=server.accept()
                conn.settimeout(20)
                self.executor.submit(self._server_session,conn,addr,gid)
            except socket.timeout:pass
            except (OSError,RuntimeError):break

    def _try_sync(self,group):
        now=time.monotonic()
        with self.lock:
            for uid,peer in list(self.peers.items()):
                if now-peer['last_seen']>30:self.peers.pop(uid,None)
            targets=list(self.peers.values())
        own=self.store.device_uid()
        for peer in targets:
            if not self.store.mesh_enabled():return
            if own>=peer['uid'] or not peer.get('port'):continue
            for binding in self.store.mission_list():
                if not binding['enabled']:continue
                key=(peer['uid'],binding['mission'])
                with self.lock:
                    if key in self._active_sessions or now<self._next_retry.get(key,0):continue
                    self._active_sessions.add(key)
                    self._next_retry[key]=now+7
                self.executor.submit(self._client_session,peer,group,binding['mission'],key)

    def _auth(self,uid):
        with self.lock:
            if uid in self.peers:
                self.peers[uid]['authenticated_until']=time.monotonic()+45

    def _client_session(self,peer,group,mission,key):
        auth_claim=False;owned=False
        try:
            if not self.store.mesh_enabled():return
            self._phase.name="connect"
            with socket.create_connection((peer['address'],peer['port']),timeout=5) as sock:
                sock.settimeout(10)
                if hasattr(self,"track"):self.track(sock)
                self._phase.name="handshake"
                ch=client_handshake(sock,base64.b64decode(group['key']),group['groupId'],self.store.device_uid(),peer['uid'])
                if hasattr(self,'progress'):ch.on_progress=lambda:self.progress(sock)
                self._phase.name='ping'
                ch.send({'type':'TOKEN_PING','groupId':group['groupId'],'uid':self.store.device_uid()})
                pong=ch.recv()
                if pong.get('type')!='TOKEN_PONG' or pong.get('uid')!=peer['uid'] or pong.get('groupId')!=group['groupId']:
                    raise ValueError('Invalid authenticated TOKEN_PONG')
                self._auth(peer['uid'])
                getattr(self.store,'recognize_weather_publisher',lambda uid:False)(peer['uid'])
                # Reserve only after secure PING/PONG. A busy local lease does not fail authentication.
                with self.lock:
                    if hasattr(self,"_dialing") and key in self._active_sessions:
                        self._next_retry[key]=time.monotonic()+__import__('random').uniform(.5,1.5);return
                    self._active_sessions.add(key);owned=True
                if hasattr(self,'hub'):
                    auth_claim=self.hub.admit_authenticated(peer['uid'],mission)
                    if not auth_claim:return
                self._phase.name='mission-open'
                offer=valid_caps(peer.get('objectSync')) if getattr(self,'model',None) else {}
                chat_offer=bool(supported(peer.get('chat')) and getattr(self,'chat_ready',lambda:False)() and not peer['uid'].startswith('veil-weather-'))
                catalog_offer=bool(getattr(self,'model',None) and offer and not peer['uid'].startswith('veil-weather-') and not getattr(self.store,'weather_only',lambda:False)())
                ch.send(dict(type='MISSION_OPEN',missionId=mission,**({'fileCatalog':1} if catalog_offer else {}),**({'meshModel':self.model} if getattr(self,'model',None) else {}),**({'objectSync':offer} if offer else {}),**({'chat':{'v':1},'chatCallsign':1,'chatJoinedMs':self.chat_relay.joined()} if chat_offer else {})))
                response=ch.recv()
                if response.get('type')=='MISSION_REJECT':
                    with self.lock:self._next_retry[key]=time.monotonic()+(60 if response.get('reason')=='unavailable' else __import__('random').uniform(.5,1.5))
                    return
                if response.get('type')!='MISSION_ACCEPT' or response.get('missionId')!=mission or (getattr(self,'model',None) and response.get('meshModel')!=self.model):
                    raise ValueError('MISSION_ACCEPT invalid')
                sock.settimeout(120)
                self._phase.name="summary"
                caps=negotiated(offer,response.get('objectSync'));self._phase.caps=caps
                self._phase.file_catalog=bool(catalog_offer and type(response.get('fileCatalog')) is int and response['fileCatalog']==1 and caps)
                local=self._publisher_summary(self.store.catalog_summary(mission) if self._phase.file_catalog else self.store.summary(mission),peer['uid'])
                if len(encoded({'type':'CHECKPOINT','highWater':local['highWater']}))>MAX_FRAME:raise ValueError('CHECKPOINT exceeds single-frame limit')
                send_summary(ch,local,caps)
                remote=receive_summary(ch,mission,caps,self._guard)
                self._phase.name="send"
                count_sent=self._send_ops(ch,mission,remote,local['highWater'],peer['uid'])
                ch.send({'type':'CLIENT_DONE'})
                self._phase.name="receive"
                count_recv=self._receive_ops(ch,mission,remote,'SERVER_DONE')
                self._phase.name='ack'
                ch.send({'type':'CLIENT_ACK_DONE'})
                if hasattr(self,'record_summary') and not self._phase.file_catalog:self.record_summary(peer['uid'],mission,remote)
                self._success(peer['uid'],mission,count_sent,count_recv)
                if chat_offer and supported(response.get('chat')):self.run_chat(ch,peer['uid'],True,type(response.get('chatCallsign')) is int and response['chatCallsign']==1,peer_cutoff=self.chat_relay.cutoff(response.get('chatJoinedMs')))
        except Exception as exc:
            self._failure(key,exc)
        finally:
            if auth_claim:self.hub.release_authenticated(peer['uid'],mission)
            if hasattr(self,"untrack") and "sock" in locals():self.untrack(sock)
            with self.lock:
                if owned:self._active_sessions.discard(key)
                if hasattr(self,"_dialing"):self._dialing.discard(key)
                elif not owned:self._active_sessions.discard(key)

    def _server_session(self,sock,addr,gid,pre_read=False):
        uid=None;mission=None;key=None;owned=False;auth_claim=False
        try:
            with sock:
                if hasattr(self,"track"):self.track(sock)
                group=self.store.group() if self.store.mesh_enabled() else None
                if not group or group['groupId']!=gid:return
                self._phase.name="handshake"
                uid,ch=server_handshake(sock,base64.b64decode(group['key']),gid,self.store.device_uid(),pre_read)
                if hasattr(self,"progress"):ch.on_progress=lambda:self.progress(sock)
                self._phase.name="ping"
                ping=ch.recv()
                if ping.get('type')!='TOKEN_PING' or ping.get('groupId')!=gid or ping.get('uid')!=uid:
                    raise ValueError('Authenticated ping mismatch')
                getattr(self.store,'recognize_weather_publisher',lambda uid:False)(uid)
                file_offer=not getattr(self.store,'weather_only',lambda:False)() and type(ping.get('fileGet')) is int and ping['fileGet']==1 and getattr(self,'model',None) is not None
                priority_offer=bool(hasattr(self,'priority_session') and type(ping.get('chatPriority')) is int and ping['chatPriority']==1 and self.chat_ready() and not uid.startswith('veil-weather-'))
                ch.send(dict(type='TOKEN_PONG',groupId=gid,uid=self.store.device_uid(),**({'fileGet':1} if file_offer else {}),**({'chatPriority':1} if priority_offer else {}),**({'chatJoinCutoff':1} if priority_offer and type(ping.get('chatJoinCutoff')) is int and ping['chatJoinCutoff']==1 else {})))
                self._auth(uid)
                self._phase.name="mission-open"
                hello=ch.recv()
                if hello.get('type')=='CHAT_PRIORITY_OPEN':
                    if not priority_offer or hello.get('meshId')!=gid or type(hello.get('v')) is not int or hello['v']!=1:return
                    if not self.hub.promote_inbound('chat'):ch.send({'type':'CHAT_PRIORITY_BUSY','meshId':gid,'v':1});return
                    peer_cutoff=self.chat_relay.cutoff(hello.get('joinedMs')) if type(ping.get('chatJoinCutoff')) is int and ping['chatJoinCutoff']==1 else None
                    ch.send(dict(type='CHAT_PRIORITY_ACCEPT',meshId=gid,v=1,**({'joinedMs':self.chat_relay.joined()} if peer_cutoff is not None else {})))
                    self.run_chat(ch,uid,False,True,priority=True,peer_cutoff=peer_cutoff);return
                if hello.get('type')=='FILE_GET':
                    if not file_offer:raise ValueError('FILE_GET not negotiated')
                    if hasattr(self,'hub') and not self.hub.promote_inbound('file'):ch.send({'type':'FILE_UNAVAILABLE'});return
                    sock.settimeout(120)
                    self._serve_file(ch,gid,hello);return
                if hello.get('type')!='MISSION_OPEN':return
                mission=hello.get('missionId')
                if not self.store.is_mission_enabled(mission) or (getattr(self,'model',None) and (mission!=gid or hello.get('meshModel')!=self.model)):
                    ch.send({'type':'MISSION_REJECT','missionId':mission,'reason':'unavailable'});return
                key=(uid,mission)
                with self.lock:
                    if key not in self._active_sessions:self._active_sessions.add(key);owned=True
                if not owned or (hasattr(self,'hub') and not self.hub.promote_inbound('mission')):
                    ch.send({'type':'MISSION_REJECT','missionId':mission,'reason':'busy','retryAfterMs':1500});return
                if hasattr(self,'hub'):
                    auth_claim=self.hub.admit_authenticated(uid,mission)
                    if not auth_claim:
                        ch.send({'type':'MISSION_REJECT','missionId':mission,'reason':'busy','retryAfterMs':1500});return
                caps=accept_caps(hello.get('objectSync')) if getattr(self,'model',None) else {}
                self._phase.caps=caps
                self._phase.file_catalog=bool(type(hello.get('fileCatalog')) is int and hello['fileCatalog']==1 and caps and not uid.startswith('veil-weather-') and not getattr(self.store,'weather_only',lambda:False)())
                chat_accept=bool(supported(hello.get('chat')) and getattr(self,'chat_ready',lambda:False)() and not uid.startswith('veil-weather-'))
                ch.send(dict(type='MISSION_ACCEPT',missionId=mission,**({'fileCatalog':1} if self._phase.file_catalog else {}),**({'meshModel':self.model} if getattr(self,'model',None) else {}),**({'objectSync':caps} if caps else {}),**(dict({'chat':{'v':1}},**({'chatCallsign':1} if type(hello.get('chatCallsign')) is int and hello['chatCallsign']==1 else {}),**({'chatJoinedMs':self.chat_relay.joined()} if self.chat_relay.cutoff(hello.get('chatJoinedMs')) is not None else {})) if chat_accept else {})))
                sock.settimeout(120)
                self._phase.name='summary'
                remote=receive_summary(ch,mission,caps,self._guard)
                local=self._publisher_summary(self.store.catalog_summary(mission) if self._phase.file_catalog else self.store.summary(mission),uid)
                if len(encoded({'type':'CHECKPOINT','highWater':local['highWater']}))>MAX_FRAME:raise ValueError('CHECKPOINT exceeds single-frame limit')
                send_summary(ch,local,caps)
                self._phase.name='receive'
                nrecv=self._receive_ops(ch,mission,remote,'CLIENT_DONE')
                self._phase.name='send'
                nsent=self._send_ops(ch,mission,remote,local['highWater'],uid)
                ch.send({'type':'SERVER_DONE'})
                self._phase.name='ack'
                ack=ch.recv()
                if ack.get('type')!='CLIENT_ACK_DONE':raise ValueError('Missing CLIENT_ACK_DONE')
                if hasattr(self,'record_summary') and not self._phase.file_catalog:self.record_summary(uid,mission,remote)
                self._success(uid,mission,nsent,nrecv)
                if chat_accept:self.run_chat(ch,uid,False,type(hello.get('chatCallsign')) is int and hello['chatCallsign']==1,peer_cutoff=self.chat_relay.cutoff(hello.get('chatJoinedMs')))
        except Exception as exc:
            if key and owned:self._failure(key,exc)
            else:log.debug('Inbound Mesh session failed in %s: %s',getattr(self._phase,'name','handshake'),type(exc).__name__)
        finally:
            if auth_claim:self.hub.release_authenticated(uid,mission)
            if hasattr(self,"untrack"):self.untrack(sock)
            if owned:
                with self.lock:self._active_sessions.discard(key)

    @__import__('contextlib').contextmanager
    def open_selected_file(self,op):
        mission=op['missionId'];oid=op['opId'];generation=getattr(self.store,'generation',None)
        if not self.store.is_mission_enabled(mission) or getattr(self.store,'weather_only',lambda:False)():raise ValueError('Mesh unavailable for FILE download')
        from contextlib import ExitStack
        with ExitStack() as stack:
            try:local=stack.enter_context(self.store.open_payload(oid))
            except (ValueError,OSError):local=None
            if local is not None:
                yield local;return
        group=self.store.group();uid=self.store.device_uid()
        with self.lock:peers=[dict(p) for p in self.peers.values() if p.get('port')]
        with tempfile.TemporaryFile(dir=self.store.root) as stage:
            for peer in peers:
                try:
                    stage.seek(0);stage.truncate()
                    with reserve(self.store.root,op['payloadSize']),socket.create_connection((peer['address'],peer['port']),timeout=8) as sock:
                        sock.settimeout(30)
                        ch=client_handshake(sock,base64.b64decode(group['key']),mission,uid,peer['uid'])
                        ch.send(dict(type='TOKEN_PING',groupId=mission,uid=uid,fileGet=1));pong=ch.recv()
                        if pong.get('type')!='TOKEN_PONG' or pong.get('uid')!=peer['uid'] or pong.get('groupId')!=mission or pong.get('fileGet')!=1:continue
                        ch.send(dict(type='FILE_GET',missionId=mission,opId=oid,hash=op['payloadHash'],size=op['payloadSize']))
                        frame=ch.recv();meta=frame.get('operation')
                        from token_mesh_i660 import _catalog_identity
                        if frame.get('type')!='OP_META' or not isinstance(meta,dict) or _catalog_identity(meta)!=_catalog_identity(op):continue
                        reader=PayloadReader(meta,V6_LIMIT,stage)
                        while True:
                            if not self.store.is_mission_enabled(mission) or generation!=getattr(self.store,'generation',None):raise ValueError('Mesh changed during download')
                            f=ch.recv()
                            if f.get('type')=='OP_END':reader.end(f);break
                            reader.chunk(f)
                    stage.seek(0)
                except (OSError,ValueError,EOFError):continue
                current=self.store.catalog_heads(mission).get(op['uid'])
                if not current or current['opId']!=oid or current['type']=='REMOVE':raise ValueError('FILE withdrawn during download')
                yield stage;return
        raise ValueError('No authorized peer currently retains the selected FILE')

    def _serve_file(self,ch,mission,request):
        if getattr(self.store,"weather_only",lambda:False)():ch.send({"type":"FILE_UNAVAILABLE"});return
        self._guard()
        if request.get('missionId')!=mission or not isinstance(request.get('opId'),str) or len(request['opId'])!=36:
            raise ValueError('Invalid FILE request scope')
        if not self.store.is_mission_enabled(mission) or getattr(self.store,'weather_only',lambda:False)():raise ValueError('Mesh unavailable for FILE retrieval')
        # Release the query connection before streaming the retained payload.
        with self.store._db() as db:
            row=db.execute("SELECT metadata FROM ops WHERE mission=? AND op_id=? AND kind='FILE' AND type!='REMOVE'",(mission,request['opId'])).fetchone()
        meta=json.loads(row[0]) if row else None
        if not meta or request.get('hash')!=meta.get('payloadHash') or type(request.get('size')) is not int or request['size']!=meta.get('payloadSize'):
            ch.send({'type':'FILE_UNAVAILABLE'});return
        payload_size(meta,V6_LIMIT)
        for key in ('missionName','serverIdentity','baseFp','resultFp'):meta.setdefault(key,'')
        with self.store.open_payload(request['opId']) as stream:
            send_payload(ch,meta,stream,V6_LIMIT,self._guard)

    def _publisher_summary(self,summary,uid):
        # VEIL weather publishers must never be offered foreign journal state.
        weather=getattr(self.store,'weather_only',lambda:False)()
        if not weather and not uid.startswith('veil-weather-'):return summary
        valid=lambda origin: origin==uid and uid.startswith('veil-weather-')
        return dict(summary,heads=[h for h in summary['heads'] if valid(h['origin']) and h['kind'] in ('POINT','AREA')],highWater={k:v for k,v in summary['highWater'].items() if valid(k)})

    def _validate_summary(self,summary,mission):
        if summary.get('type')!='SUMMARY' or not isinstance(summary.get('highWater'),dict) or not isinstance(summary.get('heads'),list):
            raise ValueError('Malformed SUMMARY')
        if len(summary['highWater'])>2000 or len(summary['heads'])>5000:
            raise ValueError('Oversize SUMMARY')
        if any(not isinstance(k,str) or not 1<=len(k)<=256 or type(v) is not int or not 0<=v<=9223372036854775807 for k,v in summary['highWater'].items()):raise ValueError('Malformed high-water sequence')
        for h in summary['heads']:
            if not isinstance(h,dict) or h.get('missionId')!=mission:
                raise ValueError('Foreign Mission head')
            if h.get('kind') not in ('POINT','ROUTE','AREA','FILE') or any(not isinstance(h.get(k),str) or not 1<=len(h[k])<=512 for k in ('uid','origin','opId','hash')) or type(h.get('rev')) is not int or h['rev']<0:
                raise ValueError('Malformed summary head')

    def _guard(self):
        if not self.store.mesh_enabled():raise ValueError('Mesh disabled during session')
        if hasattr(self.store,'generation') and getattr(self.store.session,'generation',self.store.generation)!=self.store.generation:raise ValueError('Retired session')

    def _send_ops(self,ch,mission,summary,checkpoint_high,peer_uid=None):
        limit=legacy_limit(getattr(self._phase,'caps',{}))
        catalog=bool(getattr(self._phase,'file_catalog',False))
        operations=self.store.operations_for_peer(mission,summary)
        if catalog:operations=[op for op in operations if op['kind']!='FILE']
        if getattr(self.store,'weather_only',lambda:False)() or (peer_uid and peer_uid.startswith('veil-weather-')):
            operations=[]
            checkpoint_high={k:v for k,v in checkpoint_high.items() if k==peer_uid and k.startswith('veil-weather-')}
            catalog=False
        checkpoint={'type':'CHECKPOINT','highWater':{} if catalog else checkpoint_high}
        if len(encoded(checkpoint))>MAX_FRAME:raise ValueError('CHECKPOINT exceeds single-frame limit')
        if getattr(self,'model',None) and not catalog and any(op['kind']=='FILE' for op in operations):raise ValueError('Peer requires metadata-only FILE catalog update')
        for op in operations:
            payload_size(json.loads(op['metadata']),limit)
        sent=0
        for op in operations:
            self._guard()
            meta=json.loads(op['metadata'])
            for key in ('missionName','serverIdentity','baseFp','resultFp'):meta.setdefault(key,'')
            with self.store.open_payload(op['op_id']) as stream:
                send_payload(ch,meta,stream,limit,self._guard)
            sent+=1
        if catalog:
            for meta in self.store.catalog_pending(mission,summary):
                self._guard();ch.send(dict(type='FILE_META',operation=meta));sent+=1
        ch.send(checkpoint)
        return sent

    def _receive_ops(self,ch,mission,summary,done):
        received=0;pending=None;reader=None;stage=None;reserved=False;reservation=None;checkpoint=None
        limit=legacy_limit(getattr(self._phase,'caps',{}))
        try:
            while True:
                self._guard();frame=ch.recv();typ=frame.get('type')
                if typ==done:
                    if pending is not None or checkpoint is None:raise ValueError('Premature mission phase completion')
                    if getattr(self._phase,'file_catalog',False):
                        if checkpoint:raise ValueError('Catalog session cannot advance verified checkpoint')
                        self.store.catalog_validate_heads(mission,summary)
                        self.store.adopt_checkpoint(mission,{},dict(summary,heads=[h for h in summary['heads'] if h['kind']!='FILE']))
                    else:self.store.adopt_checkpoint(mission,checkpoint,summary)
                    return received
                if typ=='CHECKPOINT':
                    if pending is not None or checkpoint is not None:raise ValueError('Invalid checkpoint placement')
                    checkpoint=frame.get('highWater')
                    if not isinstance(checkpoint,dict):raise ValueError('Malformed checkpoint')
                    continue
                if checkpoint is not None:raise ValueError('Unexpected record after checkpoint')
                if typ=='FILE_META':
                    if not getattr(self._phase,'file_catalog',False) or pending is not None:raise ValueError('Unexpected FILE metadata')
                    self.store.catalog_observe(mission,frame.get('operation'));received+=1
                    continue
                if typ=='OP_META':
                    if pending is not None:raise ValueError('Truncated operation')
                    pending=frame.get('operation')
                    if not isinstance(pending,dict) or pending.get('missionId')!=mission:raise ValueError('Foreign Mission operation')
                    if hasattr(self.store,'_weather_guard'):self.store._weather_guard(pending)
                    if getattr(self,'model',None) and pending.get('kind')=='FILE':raise ValueError('FILE payload forbidden in catalog reconciliation')
                    size=payload_size(pending,limit)
                    if pending.get('kind')!='FILE' and size>MAX_PAYLOAD:raise ValueError('Native XML payload exceeds local bound')
                    if size>MAX_PAYLOAD:
                        reserved=LARGE_RECEIVE.acquire(False)
                        if not reserved:raise ValueError('Large payload receive slots busy; retry')
                    ticket=reserve(self.store.root,size);ticket.__enter__();reservation=ticket
                    stage=tempfile.TemporaryFile(dir=self.store.root)
                    reader=PayloadReader(pending,limit,stage)
                elif typ=='OP_CHUNK':
                    if reader is None:raise ValueError('Unexpected OP_CHUNK')
                    reader.chunk(frame)
                elif typ=='OP_END':
                    if reader is None:raise ValueError('Unexpected OP_END')
                    reader.end(frame);self._guard();stage.seek(0)
                    result=self.store.receive_stream(pending,stage)
                    if not result['duplicate']:received+=1
                    stage.close();stage=None;pending=None;reader=None
                    if reservation:reservation.__exit__(None,None,None);reservation=None
                    if reserved:LARGE_RECEIVE.release();reserved=False
                else:raise ValueError('Unexpected Token Mesh record '+str(typ)[:60])
        finally:
            if stage is not None:stage.close()
            if reservation:reservation.__exit__(None,None,None)
            if reserved:LARGE_RECEIVE.release()

    def _success(self,uid,mission,sent,received):
        self.last_success={'peer':uid,'mission':mission,'sent':sent,'received':received,'time':int(time.time())}
        self.last_error=''
        self._auth(uid)

    def _failure(self,key,exc):
        with self.lock:self._next_retry[key]=time.monotonic()+15
        self.last_error='Mesh '+type(exc).__name__+': '+str(exc)[:160]

    def status(self):
        now=time.monotonic()
        with self.lock:
            peers=[{'uid':p['uid'],'callsign':p['callsign'],'address':p['address'],'port':p['port'],
                'authenticated':p['authenticated_until']>now,'seenSecondsAgo':max(0,round(now-p['last_seen']))}
                for p in self.peers.values() if now-p['last_seen']<30]
        return {'transportReady':bool(self.tcp and self.udp and self.store.group() and self.store.mesh_enabled()),'listenerPort':self.port,
            'visiblePeers':len(peers),'authenticatedPeers':sum(p['authenticated'] for p in peers),
            'peers':peers,'lastSuccessfulSync':self.last_success,'transportError':self.last_error}
