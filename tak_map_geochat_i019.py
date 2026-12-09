"""Separate conventional CoT GeoChat over the existing per-user TLS socket.
No Mesh bridge. Account socket lifetime is the history lifetime.
"""
import datetime, re, uuid, xml.etree.ElementTree as ET
from collections import OrderedDict
MAX=262144
ALL='All Chat Rooms'
def field(value,limit=256):
    if not isinstance(value,str) or not value.strip() or len(value.encode())>limit or any(ord(c)<32 and c not in '\t\n\r' for c in value):raise ValueError('Invalid GeoChat field')
    return value

def build(sender,callsign,text,recipient=ALL,room=ALL,request_id=None):
    sender=field(sender);callsign=field(callsign);text=field(text,4096);recipient=field(recipient);room=field(room)
    mid=str(uuid.UUID(request_id)) if request_id else str(uuid.uuid4());uid='GeoChat.'+sender+'.'+recipient+'.'+mid
    now=datetime.datetime.now(datetime.timezone.utc);fmt=lambda t:t.isoformat(timespec='milliseconds').replace('+00:00','Z')
    ev=ET.Element('event',version='2.0',uid=uid,type='b-t-f',how='h-g-i-g-o',time=fmt(now),start=fmt(now),stale=fmt(now+datetime.timedelta(minutes=10)))
    ET.SubElement(ev,'point',lat='0',lon='0',hae='9999999',ce='9999999',le='9999999');d=ET.SubElement(ev,'detail')
    ch=ET.SubElement(d,'__chat',id=recipient,chatroom=room,senderCallsign=callsign,groupOwner='false',messageId=mid)
    ET.SubElement(ch,'chatgrp',uid0=sender,uid1=recipient,id=recipient);ET.SubElement(d,'link',uid=sender,type='a-f-G-U-C',relation='p-p')
    ET.SubElement(d,'remarks',source='BAO.F.ATAK.'+sender,to=recipient,time=fmt(now)).text=text
    return uid,ET.tostring(ev,encoding='unicode')

class Inbox:
    def __init__(self,own):self.own=own;self.buffer=b'';self.records=OrderedDict()
    def feed(self,chunk):
        self.buffer+=chunk
        if len(self.buffer)>MAX:self.buffer=b'';return
        while True:
            match=re.search(br'<event(?:\s|>)',self.buffer)
            if not match:self.buffer=self.buffer[-16:];return
            self.buffer=self.buffer[match.start():];end=self.buffer.find(b'</event>')
            if end<0:return
            raw,self.buffer=self.buffer[:end+8],self.buffer[end+8:]
            self.accept(raw)
    def accept(self,raw,outgoing=False):
        try:
            if isinstance(raw,str):raw=raw.encode()
            if len(raw)>MAX or b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():return
            ev=ET.fromstring(raw);d=ev.find('detail');ch=d.find('__chat');remarks=d.find('remarks');grp=ch.find('chatgrp')
            if ev.tag!='event' or ev.get('type')!='b-t-f' or grp is None:return
            source=field(grp.get('uid0'));dest=field(grp.get('uid1'));room=field(ch.get('chatroom'));text=field(remarks.text,4096);uid=field(ev.get('uid'),1024);callsign=field(ch.get('senderCallsign') or source)
            if remarks.get('to') not in (None,dest) or (not outgoing and dest not in (ALL,self.own)):return
            if outgoing and source!=self.own:return
            if uid in self.records:return
            self.records[uid]=dict(id=uid,sender=source,recipient=dest,room=room,callsign=callsign,text=text,time=ev.get('time'),incoming=source!=self.own,transport='conventional-tls')
            while len(self.records)>500:self.records.popitem(last=False)
        except (ValueError,TypeError,AttributeError,ET.ParseError):return
    def view(self):return list(self.records.values())
