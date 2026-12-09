"""Scoped server-side endpoints; native CoT serialization delegated to TAK Map."""
import base64, re, uuid, json, math, hashlib, tempfile, shutil, threading, socket, time
from datetime import datetime,timezone,timedelta
from xml.etree import ElementTree as ET
from token_mesh_resources_i015 import reserve
from token_mesh_v3_i006 import canonical, invitation, invite_png, metadata, MODEL

from token_mesh_properties_i007 import parse as parse_properties, patch as patch_properties, normalize_range_rings, range_rings_vertices, range_rings_patch

PREFIX='/api/tak-map/mesh/'

WEATHER_LABELS={'radar':'Regional NEXRAD','national':'National NEXRAD','lightning':'Lightning','cloud':'Cloud Tops','metar':'METAR','wind':'Winds / Temperatures Aloft','severe':'Severe Weather Advisories','notam':'NOTAM / TFR','ground':'FIS-B Ground Stations'}

def weather_category(root):
    """Interpret the exact r93 native CoT publisher conventions; no inferred geometry."""
    remarks=root.findtext('detail/remarks','')
    if not remarks.startswith('FIS-B RF weather; not for navigation. '):return None
    if remarks.startswith('FIS-B RF weather; not for navigation. Observed 978 MHz ground transmitter;'):return 'ground'
    contact=root.find('detail/contact');title=contact.get('callsign','') if contact is not None else ''
    for cat,label in WEATHER_LABELS.items():
        if cat!='ground' and (title==label or title.startswith(label+' ')):return cat
    return None

def weather_winds(remarks):
    # Exact VEIL r93 standard nine-column wind product; never shift missing columns.
    match=re.match(r'^FIS-B RF weather; not for navigation\. .*?; effective expiry \S+; .*?\. (.*)$',remarks,re.S)
    if not match:return []
    parts=match[1].split()
    if len(parts)==10 and re.fullmatch('[A-Z0-9]{3}',parts[0]):parts=parts[1:]
    if len(parts)!=9:return []
    out=[]
    for altitude,token in zip((3000,6000,9000,12000,18000,24000,30000,34000,39000),parts):
        if not re.fullmatch(r'\d{4}(?:[+-]?\d{2})?',token):continue
        d,v=int(token[:2]),int(token[2:4]);temp=token[4:]
        if (d,v)==(99,0):direction=None
        elif 51<=d<=86:direction=(d-50)*10;v+=100
        elif 1<=d<=36:direction=d*10
        else:continue
        row=dict(altitudeFt=altitude,directionFromDeg=direction,speedKt=v)
        if temp and (temp[0] in '+-' or altitude>=24000):row['temperatureC']=int(temp) if temp[0] in '+-' else -int(temp)
        out.append(row)
    return out

def projection(t, diagnostics=None, inventory=False):
    s=t.store;g=s.group()
    if not g:return []
    info=dict(meshId=g['groupId'],objects=0,hidden=0,unsupported=0,projected=0,projectionErrors=0,errors=[])
    out=[];visible=s.visible()
    for h in s.heads(g['groupId']):
        op=h['operation'];kind=op['kind']
        if h['tombstone']:continue
        info['objects']+=1
        if (not visible and not inventory) or s.is_hidden(kind,op['uid']):info['hidden']+=1;continue
        if kind not in ('POINT','ROUTE','AREA'):info['unsupported']+=1;continue
        try:
            raw=s.payload_for_operation(op['opId'])
            category=None
            weather=op['uid'].startswith('veil-fisb-'+g['groupId']+'-') and op['origin'].startswith('veil-weather-')
            if weather:
                root=ET.fromstring(raw)
                category=weather_category(root)
                expiry=datetime.fromisoformat(root.attrib['stale'].replace('Z','+00:00'))
                start=datetime.fromisoformat(root.attrib['start'].replace('Z','+00:00'))
                if expiry.tzinfo is None or start.tzinfo is None:raise ValueError('Invalid weather validity')
                if not start<=datetime.now(timezone.utc)<expiry:info['hidden']+=1;continue
            prop=parse_properties(raw,kind)
            if kind!='POINT' and len(prop['coords'])<2:raise ValueError('Insufficient geometry')
            m=metadata(raw);pr=prop['properties'];m.update(cot_type=pr['cotType'],sidc=pr['sidc'] or m.get('sidc',''),iconsetpath=pr['iconsetpath'] or m.get('iconsetpath',''))
            out.append(dict(meshId=g['groupId'],mission=g['name'],uid=op['uid'],opId=op['opId'],headRevision=op['rev'],headCreated=op['created'],headOrigin=op['origin'],kind=kind,name=pr['name'],symbol=m,source='Mesh',weather=weather,weatherCategory=category,weatherExpiry=expiry.isoformat() if weather else None,readOnly=s.weather_only() or weather,windProfile=weather_winds(pr['remarks']) if category=='wind' else [],**prop))
            info['projected']+=1
        except Exception as e:
            info['projectionErrors']+=1
            if len(info['errors'])<20:info['errors'].append(dict(uid=op['uid'],kind=kind,error=type(e).__name__))
    if diagnostics is not None:diagnostics.append(info)
    return out

def create_point(ns,p,uid,mid,device):
    lat,lon=float(p['lat']),float(p['lon'])
    if not (-90<=lat<=90 and -180<=lon<=180):raise ValueError('Invalid coordinates')
    sym=p.get('symbol') or {};mode=sym.get('kind');cot=sym.get('cot_type','');sidc=sym.get('sidc','');path=sym.get('iconsetpath','')
    if mode=='custom':
        icon=ns['_i555_registry_load']().get('by_path',{}).get(path)
        if not icon:raise ValueError('Custom icon is not registered')
        cot=ns['_i555_custom_fallback_type'](icon,ns['_i555_affiliation_code'](p.get('affiliation','friendly')))
    elif mode!='milstd2525c' or not isinstance(sidc,str) or not re.fullmatch(r'[A-Za-z0-9*\-]{15}',sidc):raise ValueError('Select a registered marker symbol')
    props=dict(uid=uid,event_uid=uid,cot_uid=uid,preserve_event_uid_i555=True,name=str(p.get('name') or 'Dropped Point')[:120],callsign=str(p.get('name') or 'Dropped Point')[:120],notes=str(p.get('notes') or '')[:3000],kind='point',icon_mode='custom-registry' if path else 'milstd2525c',cot_type=cot,sidc=sidc,iconsetpath=path,mil2525_name=sym.get('name',''),mil2525_label=sym.get('label',''))
    feature=dict(type='Feature',uid=uid,geometry=dict(type='Point',coordinates=[lon,lat]),properties=props)
    return serialize_feature(ns,feature,'POINT',uid,device)

def feature_kind(ns,f):
    props=f.get('properties') or {};k=ns['_local_data_feature_kind'](f)
    geom=str(props.get('shape_type') or f.get('shape_type') or '').lower()
    return 'AREA' if geom in ('polygon','rectangle','square','ellipse','circle','freehand','freeform','polyline','range_rings') or k=='shape' else 'ROUTE' if k=='route' else 'POINT'

def feature_revision(ns,f):
    return ns['_i682_canonical_digest'](f)

def local_feature(ns,uid):
    rows=ns['_selected_local_data_features']([uid]);f=rows[0] if len(rows)==1 else None
    if not f or ns['_tak_existing_local_object_id'](f)!=uid:raise ValueError('Local object not found')
    return f

def live_scopes(hub,kind,uid):
    out=[]
    for mid,t in sorted(hub.members.items()):
        if t.store.weather_only():continue
        with t.store._db() as db:h=t.store._head(db,mid,kind,uid)
        if h and h['type']!='REMOVE':out.append((mid,t,h))
    return out

def validate_symbol(ns,changes,uid,device):
    if 'symbol' not in changes:return changes
    sym=changes['symbol']
    if not isinstance(sym,dict):raise ValueError('Invalid symbol selection')
    affiliation={'F':'friendly','H':'hostile','N':'neutral','U':'unknown'}.get(str(sym.get('sidc',''))[1:2].upper(),sym.get('affiliation','friendly'))
    raw_symbol=create_point(ns,dict(lat=0,lon=0,name='Symbol',symbol=sym,affiliation=affiliation),uid,'',device)
    e=ET.fromstring(raw_symbol);sym=dict(sym,cot_type=e.get('type'))
    # Preserve original registered display SIDC; no unsolicited emergency mapping changes.
    return dict(changes,symbol=sym)

def local_update(ns,hub,p):
    from contextlib import ExitStack
    import copy
    uid=p.get('uid');changes=p.get('changes')
    if not isinstance(uid,str) or not uid.startswith('local-') or not isinstance(changes,dict) or not changes:raise ValueError('Invalid local edit')
    with hub.lock,ExitStack() as stack:
        for _,t in sorted(hub.members.items()):stack.enter_context(t.store.lock)
        stack.enter_context(ns['_TAK_LOCAL_OBJECT_LOCK'])
        f=local_feature(ns,uid);kind=feature_kind(ns,f)
        if p.get('revision')!=feature_revision(ns,f):raise ValueError('Local object changed; reopen properties')
        live=live_scopes(hub,kind,uid)
        requested=p.get('scopes') or []
        if not isinstance(requested,list):raise ValueError('Invalid edit scopes')
        refs={x['meshId']:x for x in requested}
        if set(refs)!=set(mid for mid,_,_ in live):raise ValueError('Mesh associations changed; reopen properties')
        changes=validate_symbol(ns,changes,uid,hub.device)
        raw=serialize_feature(ns,f,kind,uid,hub.device);patched=patch_properties(raw,kind,changes);pr=parse_properties(patched,kind)['properties']
        updates=[]
        for mid,t,h in live:
            if refs[mid]['opId']!=h['op_id'] or refs[mid]['generation']!=t.store.generation:raise ValueError('Shared revision changed; reopen properties')
            updates.append((mid,t.store,h,patch_properties(bytes(h['payload']),kind,changes)))
        # Persist only explicit changes and their compatible local feature equivalents.
        imports=ns['_tak_migrate_local_data_ids'](False)['imports'];found=False
        for imp in imports:
            for i,old in enumerate(imp.get('features',[])):
                if ns['_tak_existing_local_object_id'](old)!=uid:continue
                new=copy.deepcopy(old);props=new.setdefault('properties',{});extra=dict(new.get('native_properties_i007') or {});extra.update(changes);new['native_properties_i007']=extra
                aliases={}
                if 'name' in changes:aliases.update(name=pr['name'],callsign=pr['name'])
                if 'remarks' in changes:aliases.update(notes=pr['remarks'],remarks=pr['remarks'])
                if 'stroke' in changes:aliases.update(color=pr['stroke'],stroke_color=pr['stroke'])
                if 'fill' in changes:aliases.update(fill_color=pr['fill'])
                if 'fillOpacity' in changes:aliases.update(fill_opacity=pr['fillOpacity']/100,fill=pr['fillOpacity']>0)
                if 'weight' in changes:aliases.update(weight=pr['weight'],line_width=pr['weight'])
                if 'lineStyle' in changes:aliases.update(line_style=pr['lineStyle'],lineStyle=pr['lineStyle'])
                if 'method' in changes:aliases.update(route_method=pr['method'],method=pr['method'])
                if 'direction' in changes:aliases.update(route_direction=pr['direction'],direction=pr['direction'])
                if 'priority' in changes:aliases.update(route_type=pr['priority'],routetype=pr['priority'])
                if 'center' in changes:
                    aliases.update(lat=pr['center'][0],lon=pr['center'][1]);new['coords']=[pr['center']]
                    if isinstance(new.get('geometry'),dict) and new['geometry'].get('type')=='Point':new['geometry']['coordinates']=[pr['center'][1],pr['center'][0]]
                if 'radiusM' in changes:
                    radius=pr['measurements']['radius'];center=pr['center'];ring=parse_properties(patched,kind)['coords']
                    new['coords']=ring
                    new['native_radius_overlay_base_i039']=ns['_i039_geometry_overlay_signature'](ns['_i007_popup_before'](old))
                    if isinstance(new.get('geometry'),dict) and new['geometry'].get('type')=='Polygon':
                        new['geometry']['coordinates']=[[[q[1],q[0]] for q in ring+[ring[0]]]]
                    aliases.update(lat=center[0],lon=center[1],center=[center[1],center[0]],circle_radius_m_i020=radius,major_m_i636=radius,minor_m_i636=radius,angle_deg_i636=0)
                    # Native CoT serializers use the stored center/radius only if consistent with vertices.
                    new['raw_cot_i636']=patched.decode('utf-8')
                if 'height' in changes:aliases.update(hae=pr['height'],altitude=pr['height'])
                if 'altitudeSpec' in changes:
                    extra.pop('height',None)
                    aliases.update(altitudeSpec=pr['altitudeSpec'],hae=pr['height'],altitude=pr['height'])
                if 'speedMph' in changes:aliases.update(speed=pr['speedMph']/2.2369362920544)
                if 'heading' in changes:aliases.update(course=pr['heading'],heading=pr['heading'])
                if 'symbol' in changes or 'status' in changes:
                    aliases.update(sidc=pr['sidc'],SIDC=pr['sidc'],cot_type=pr['cotType'],iconsetpath=pr['iconsetpath'],iconset_path=pr['iconsetpath'],iconsetPath=pr['iconsetpath'])
                    if 'symbol' in changes:
                        sym=changes['symbol'];aliases.update(icon_mode='custom-registry' if pr['iconsetpath'] else 'milstd2525c',mil2525_name=sym.get('name',''),mil2525_label=sym.get('label',''))
                        # A local point's explicit selection supersedes imported/rendered aliases.
                        for target in (new,props):
                            for key in list(target):
                                k=key.lower()
                                if k in ('usericon_path','user_icon_path','icon_path','registry_icon','iconset_uid','iconset_name','icon_group','icon_filename','mil2525_sidc','milstd2525_sidc','symbol_id','symbolid','atak_cot_type','milstd2525_name','mil2525_file','mil2525_svg','symbologyconcepti580','symbologyconcept') or k.startswith(('takmap_symbology_','takmap_display_','takmap_transport_','data_sync_symbol_decision_','data_sync_current_iconset_path_','current_iconset_path_','mission_cot_raw_iconset_path_','authoritative_iconset_path_')):
                                    target.pop(key,None)
                        if pr['iconsetpath']:
                            icon=ns['_i555_registry_load']().get('by_path',{}).get(pr['iconsetpath'],{})
                            aliases.update(iconset_uid=icon.get('iconset_uid',''),iconset_name=icon.get('iconset_name',''),icon_group=icon.get('group_name',''),icon_filename=icon.get('filename',''))
                        else:aliases.update(iconset_uid='',iconset_name='',icon_group='',icon_filename='')
                new.update(aliases);props.update(aliases);new['native_display_i007']=dict(new.get('native_display_i007') or {},**aliases)
                imp['features'][i]=new;found=True
        if not found:raise ValueError('Local object was deleted')
        persisted=ns['_i682_store_catalog'](imports)
        saved_feature=next((f for imp in persisted['imports'] for f in imp.get('features',[]) if ns['_tak_existing_local_object_id'](f)==uid),None)
        results=[]
        # No new destination is enrolled or implicitly bridged. Each existing head is patched in place.
        for mid,store,h,data in updates:
            try:results.append(dict(meshId=mid,**store.local(kind,uid,data,expected=h['op_id'])))
            except Exception as e:results.append(dict(meshId=mid,ok=False,error=str(e)[:180]))
        hub.wakeup.set();return dict(ok=True,results=results,localSaved=True,**({'feature':saved_feature} if kind=='POINT' and 'symbol' in changes else {}))

def native_editor_delta(old,new,shared,kind):
    """Apply only explicitly changed native geometry/style to an existing scoped head."""
    import copy
    before,after=parse_properties(old,kind),parse_properties(new,kind)
    root=ET.fromstring(shared);src=ET.fromstring(new);d=root.find('detail');sd=src.find('detail')
    if d is None or sd is None:raise ValueError('Missing native detail')
    old_root=ET.fromstring(old);od=old_root.find('detail')
    def geometry_signature(detail):
        if detail is None:return []
        nodes=[e for e in detail if (e.tag=='link' and 'point' in e.attrib) or e.tag in ('__shapeExtras','polyline','takmapRangeRings')]
        for shape in detail.findall('shape'):
            nodes.extend(e for e in shape if e.tag!='link')
        return [ET.canonicalize(ET.tostring(e,encoding='unicode')) for e in nodes]
    if before['coords']!=after['coords'] or before['geometry']!=after['geometry'] or (kind!='POINT' and geometry_signature(od)!=geometry_signature(sd)):
        if kind!='POINT':
            for link in list(d.findall('link')):
                if 'point' in link.attrib:d.remove(link)
            for link in sd.findall('link'):
                if 'point' in link.attrib:d.append(copy.deepcopy(link))
            for tag in ('__shapeExtras','polyline','takmapRangeRings'):
                for v in d.findall(tag):d.remove(v)
                for v in sd.findall(tag):d.append(copy.deepcopy(v))
            # Preserve the existing scope's nested KML Style link during circle/ellipse edits.
            old_shape=d.find('shape');new_shape=sd.find('shape')
            if new_shape is None:
                if old_shape is not None:d.remove(old_shape)
            elif old_shape is None:d.append(copy.deepcopy(new_shape))
            else:
                for k,v in new_shape.attrib.items():old_shape.set(k,v)
                for node in list(old_shape):
                    if node.tag!='link':old_shape.remove(node)
                for node in new_shape:
                    if node.tag!='link':old_shape.append(copy.deepcopy(node))
            root.set('type',src.get('type'))
    oldpt=root.find('point');newpt=src.find('point');before_pt=old_root.find('point')
    if oldpt is not None and newpt is not None and before_pt is not None:
        for attr in ('lat','lon','hae','ce','le'):
            if before_pt.get(attr)!=newpt.get(attr) and newpt.get(attr) is not None:oldpt.set(attr,newpt.get(attr))
    b,a=before['properties'],after['properties'];keys=['name','remarks']+(['height','speedMph','heading'] if kind=='POINT' else ['stroke','strokeOpacity','weight','lineStyle']+(['method','direction','priority'] if kind=='ROUTE' else ['fill','fillOpacity']))
    changes={k:a[k] for k in keys if a[k]!=b[k] and a[k] is not None and (a[k]!='' or k=='remarks')}
    if kind=='POINT' and a.get('altitudeSpec')!=b.get('altitudeSpec'):
        changes.pop('height',None);changes['altitudeSpec']=a['altitudeSpec']
    if kind=='POINT' and any(a[k]!=b[k] for k in ('sidc','cotType','iconsetpath')):
        changes['symbol']={'sidc':a['sidc'],'cot_type':a['cotType'],'iconsetpath':a['iconsetpath']}
    raw=ET.tostring(root,encoding='utf-8');return patch_properties(raw,kind,changes) if changes else raw

def native_editor_save(ns,hub,uid,kind,save,after=None,before=None):
    """Explicit local editor only; received Mesh projections never call this path."""
    from contextlib import ExitStack
    with hub.lock,ExitStack() as stack:
        for _,t in sorted(hub.members.items()):stack.enter_context(t.store.lock)
        stack.enter_context(ns['_TAK_LOCAL_OBJECT_LOCK'])
        scopes=live_scopes(hub,kind,uid) if isinstance(uid,str) and uid.startswith('local-') else []
        if not scopes:return save()
        try:
            old=serialize_feature(ns,local_feature(ns,uid),kind,uid,hub.device)
            if before:old=before(old)
        except Exception as e:return {'ok':False,'error':'Shared native edit could not be prepared: '+str(e)[:180]},409
        outcome,status=save()
        if not isinstance(outcome,dict) or not outcome.get('ok'):return outcome,status
        results=[]
        try:new=after(old,outcome) if after else serialize_feature(ns,local_feature(ns,uid),kind,uid,hub.device)
        except Exception as e:return dict(outcome,meshSync=[{'ok':False,'error':str(e)[:180]}]),status
        for mid,t,h in scopes:
            try:
                original=bytes(h['payload'])
                patched=native_editor_delta(old,new,original,kind)
                if ET.canonicalize(original.decode('utf-8'))==ET.canonicalize(patched.decode('utf-8')):
                    results.append(dict(meshId=mid,ok=True,unchanged=True));continue
                results.append(dict(meshId=mid,**t.store.local(kind,uid,patched,expected=h['op_id'])))
            except Exception as e:results.append(dict(meshId=mid,ok=False,error=str(e)[:180]))
        hub.wakeup.set();return dict(outcome,meshSync=results),status

def serialize_feature(ns,f,kind,uid,device):
    if kind=='POINT':
        import copy
        f=copy.deepcopy(f);props=f.setdefault('properties',{});props.update(uid=uid,cot_uid=uid,event_uid=uid,preserve_event_uid_i555=True)
        f.update(uid=uid,cot_uid=uid,event_uid=uid,preserve_event_uid_i555=True)
        mapped=ns['_i580_transport_feature'](f) if '_i580_transport_feature' in ns else f
        built=ns['_i526_point_xml'](mapped,'',device)
        if not built.get('ok'):raise ValueError(built.get('error','Native point encoding failed'))
        raw=built['xml']
    elif kind=='ROUTE':
        built=ns['_v343_route_cot_events_for_feature'](f,0,'',device)
        if not built.get('ok'):raise ValueError(built.get('error','Native route encoding failed'))
        raw=built['events'][0]['xml']
    elif kind=='AREA' and f.get('range_rings'):
        r=normalize_range_rings(f['range_rings']);now=datetime.now(timezone.utc).isoformat().replace('+00:00','Z');stale=(datetime.now(timezone.utc)+timedelta(days=1)).isoformat().replace('+00:00','Z')
        e=ET.Element('event',dict(version='2.0',uid=uid,type='u-d-f',time=now,start=now,stale=stale,how='h-e'))
        ET.SubElement(e,'point',dict(lat=str(r['center'][0]),lon=str(r['center'][1]),hae='9999999.0',ce='9999999.0',le='9999999.0'));ET.SubElement(e,'detail')
        raw=range_rings_patch(ET.tostring(e,encoding='utf-8'),r)
        style=f.get('range_rings_style') or {};raw=patch_properties(raw,'AREA',dict(name=f.get('name') or 'Range Rings',stroke=style.get('stroke','#85cefa'),strokeOpacity=style.get('strokeOpacity',.85),weight=style.get('weight',1.7),lineStyle=style.get('lineStyle','solid'),fillOpacity=0))
    elif kind=='AREA':
        built=ns['_v346_shape_cot_event_for_feature'](f,0,'',device,'TAK Map')
        if not built.get('ok'):raise ValueError(built.get('error','Native area encoding failed'))
        raw=built['events'][0]['xml']
    else:raise ValueError('Unsupported object kind')
    root=ET.fromstring(raw);old=root.get('uid');root.set('uid',uid)
    detail=root.find('detail')
    if detail is not None:
        for link in detail.findall('link'):
            if link.get('uid','').startswith((old or 'never')+'.'):link.set('uid',uid+link.get('uid')[len(old):])
        # Do not attach an OpenTAKServer Mission relationship to Mesh objects.
        for link in list(detail.findall('link')):
            if link.get('relation')=='p-m':detail.remove(link)
        ET.SubElement(detail,'meshAuthor',{'app':'TAK Map','callsign':__import__('os').environ.get('TAK_MAP_MESH_CALLSIGN','TAK Map')[:80],'origin':device})
    raw=ET.tostring(root,encoding='utf-8',xml_declaration=True)
    if kind=='POINT':
        props=f.get('properties') or {};spec=f.get('altitudeSpec') or props.get('altitudeSpec')
        if not isinstance(spec,dict):
            from token_mesh_properties_i007 import number
            val=next((v for v in (number(f.get(k),-8999999,8999999) for k in ('hae','altitude','alt')) if v is not None),None)
            if val is None:val=next((v for v in (number(props.get(k),-8999999,8999999) for k in ('hae','altitude','alt')) if v is not None),None)
            spec={'reference':'GROUND','meters':None} if val is None else {'reference':'HAE','meters':val}
        raw=patch_properties(raw,kind,{'altitudeSpec':spec})
    if kind=='ROUTE':
        pr=parse_properties(raw,kind)['properties'];changes=dict(stroke=pr['stroke'],weight=max(1,round(pr['weight'])),lineStyle=pr['lineStyle'])
        from token_mesh_properties_i007 import METHODS,DIRECTIONS,PRIORITIES
        for k,opts in [('method',METHODS),('direction',DIRECTIONS),('priority',PRIORITIES)]:
            if pr[k] in opts:changes[k]=pr[k]
        raw=patch_properties(raw,kind,changes)
    extras=f.get('native_properties_i007') or {}
    if extras:
        # Stored fields originate from validated edits; the complete local geometry is serialized afresh.
        raw=patch_properties(raw,kind,extras)
    # Render canonical import provenance even when a legacy edited remarks overlay
    # contains the original basename-only generated lines.
    if f.get('source_kind')=='local' and f.get('import_id') and '_i044_local_remarks' in ns:
        remarks=parse_properties(raw,kind)['properties']['remarks']
        revised=ns['_i044_local_remarks'](f,remarks)
        if revised!=remarks:raw=patch_properties(raw,kind,{'remarks':revised})
    return raw

def safe_download_name(uid,oid):
    # Remote UIDs are untrusted. Only the locally defined safe filename form is used.
    if isinstance(uid,str) and uid.startswith('file:'):
        parts=uid.split(':',2)
        if len(parts)==3 and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._ -]{0,119}',parts[2]):return parts[2]
    return 'mesh-'+oid+'.bin'

_FILE_UPLOAD_SLOTS=threading.BoundedSemaphore(2)

def upload_file(h,hub,query):
    """Binary request, never JSON/base64; stage before allocating an operation."""
    from token_mesh_i660 import MAX_STREAM_PAYLOAD
    if h.headers.get('Transfer-Encoding'):raise ValueError('Chunked upload is not supported')
    size=int(h.headers.get('Content-Length','-1'))
    if not 0<=size<=MAX_STREAM_PAYLOAD:raise ValueError('FILE must be at most 512 MiB')
    def one(key):
        values=query.get(key,[])
        if len(values)!=1:raise ValueError('Missing or ambiguous '+key)
        return values[0]
    mid=canonical(one('meshId'));rid=canonical(one('requestId'));filename=one('filename');generation=int(one('generation'))
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._ -]{0,119}',filename):raise ValueError('Use a safe ASCII filename of 1–120 characters')
    s=hub.get(mid).store
    with s.lock:
        if not s.mesh_enabled() or s.weather_only() or s.generation!=generation:raise ValueError('Mesh unavailable or changed')
    if not _FILE_UPLOAD_SLOTS.acquire(False):raise ValueError('Upload slots busy; retry')
    old_timeout=None;reservation=None
    try:
        ticket=reserve(s.root,size);ticket.__enter__();reservation=ticket
        old_timeout=h.connection.gettimeout();h.connection.settimeout(30)
        deadline=time.monotonic()+24*3600
        digest=hashlib.sha256()
        with tempfile.TemporaryFile(dir=s.root) as stage:
            left=size
            while left:
                if time.monotonic()>deadline:raise ValueError('Upload deadline exceeded')
                with s.lock:
                    if not s.mesh_enabled() or s.weather_only() or s.generation!=generation:raise ValueError('Mesh changed during upload')
                part=h.rfile.read(min(left,1024*1024))
                if not part:raise ValueError('Incomplete upload')
                stage.write(part);digest.update(part);left-=len(part)
            stage.seek(0);result=s.local_file(rid,filename,stage,size,digest.hexdigest(),generation)
        hub.wakeup.set();return h._send_json(result,headers={'Cache-Control':'no-store'})
    finally:
        try:h.connection.settimeout(old_timeout)
        finally:
            if reservation:reservation.__exit__(None,None,None)
            _FILE_UPLOAD_SLOTS.release()

def range_rings_save(ns,hub,p):
    import copy
    from contextlib import ExitStack
    uid=p.get('uid');name=p.get('name');style=p.get('style');r=normalize_range_rings(p.get('definition'))
    if not isinstance(uid,str) or not uid or len(uid)>256 or not isinstance(name,str) or not name.strip() or len(name)>65 or not isinstance(style,dict):raise ValueError('Invalid range rings identity or name')
    if set(style)!={'stroke','strokeOpacity','weight','lineStyle'} or not re.fullmatch(r'#[0-9a-fA-F]{6}',str(style['stroke'])) or style['lineStyle'] not in ('solid','dashed'):raise ValueError('Invalid range rings style')
    from token_mesh_properties_i007 import required
    style=dict(stroke=style['stroke'],strokeOpacity=required(style['strokeOpacity'],.15,1),weight=required(style['weight'],1,5),lineStyle=style['lineStyle']);name=name.strip()
    if p.get('meshId'):
        with hub.lock:
            t=hub.get(p['meshId']);store=t.store
            with store.lock:
                if store.weather_only() or store.retired or p.get('generation')!=store.generation:raise ValueError('Membership is read-only or changed')
                with store._db() as db:prior=store._head(db,p['meshId'],'AREA',uid)
                if not prior or prior['type']=='REMOVE' or p.get('opId')!=prior['op_id']:raise ValueError('Object changed; reopen range rings')
                raw=bytes(prior['payload']);old=parse_properties(raw,'AREA')
                if old['geometry']!='range_rings':raise ValueError('Object is not range rings')
                raw=patch_properties(range_rings_patch(raw,r),'AREA',dict(name=name,fillOpacity=0,**style));out=store.local('AREA',uid,raw,expected=prior['op_id']);hub.wakeup.set();return out,200
    if not re.fullmatch(r'local-[a-f0-9]{32}',uid):raise ValueError('Invalid local identity')
    def commit():
        imports=ns['_tak_migrate_local_data_ids'](False)['imports'];matches=[(im,i,f) for im in imports for i,f in enumerate(im.get('features',[])) if ns['_tak_existing_local_object_id'](f)==uid]
        if len(matches)>1:raise ValueError('Ambiguous local identity')
        old=matches[0][2] if matches else None
        if old and not old.get('range_rings'):raise ValueError('Object is not range rings')
        if old and old.get('range_rings')==r and old.get('range_rings_style')==style and old.get('name')==name:return dict(ok=True,uid=uid,unchanged=True),200
        if old and p.get('revision')!=feature_revision(ns,local_feature(ns,uid)):raise ValueError('Local object changed; reopen range rings')
        if not old and p.get('revision') is not None:raise ValueError('Local object was deleted')
        ring=range_rings_vertices(r);f=copy.deepcopy(old or {});props=f.setdefault('properties',{});f.update(kind='shape',geometry='shape',shape_type='range_rings',range_rings=r,range_rings_style=style,name=name,callsign=name,coords=[ring],lat=r['center'][0],lon=r['center'][1],color=style['stroke'],shape_closed_i636=True)
        props.update(name=name,shape_type='range_rings',color=style['stroke'],stroke_color=style['stroke'],fill_opacity=0,weight=style['weight'],line_style=style['lineStyle'])
        if old:
            im,i,_=matches[0];im['features'][i]=f;im['counts']=ns['_import_summary'](im['features'])
        else:
            impid=uuid.uuid4().hex[:12];f.update(object_id=uid,source_id=uid,local_id=uid,_local_id=uid);f=ns['_tak_enrich_local_feature'](f,impid,'Range Rings',0,True);imports.append(dict(id=impid,name='Range Rings',uploaded=datetime.now(timezone.utc).isoformat(),size_bytes=0,features=[f],counts=ns['_import_summary']([f])))
        saved=ns['_i682_store_catalog'](imports);return dict(ok=True,uid=uid),200
    return native_editor_save(ns,hub,uid,'AREA',commit)

def handle(h,ns,hub,method,path,query):
    action=path[len(PREFIX):]
    binary=method=='POST' and action=='file-upload'
    if binary:
        # Close on rejection, since the unread request body cannot be reused.
        h.close_connection=True
        if not ns['_i005_mesh_authorized'](h,mutation=True,binary=True):return
    elif not ns['_i005_mesh_authorized'](h,mutation=method=='POST'):return
    try:
        if binary:return upload_file(h,hub,query)
        if method=='GET':
            if action=='chat':
                t=hub.get(query.get('meshId',[''])[0]);account,callsign=ns['_i016_chat_identity'](h._tak_map_session())
                with t.store.lock:
                    a=t.accounts()
                    if '_i017_chat_realm' in ns:a.bind_scope(account,ns['_i017_chat_realm'](h._tak_map_session()))
                    result=a.view(account,callsign,query.get('conversationId',[None])[0],query.get('before',[None])[0],int(query.get('limit',[200])[0]),fast=query.get('fast',['0'])[0]=='1');result['canConfigureStorage']=bool(ns['_i540_is_admin'](h._tak_map_session())) if '_i540_is_admin' in ns else bool(h._tak_map_session().get('is_admin'))
                return h._send_json(result,headers={'Cache-Control':'no-store'})
            if action=='local-properties':
                uid=query.get('uid',[''])[0]
                from contextlib import ExitStack
                with hub.lock,ExitStack() as stack:
                    for _,t in sorted(hub.members.items()):stack.enter_context(t.store.lock)
                    stack.enter_context(ns['_TAK_LOCAL_OBJECT_LOCK'])
                    f=local_feature(ns,uid);kind=feature_kind(ns,f);raw=serialize_feature(ns,f,kind,uid,hub.device);prop=parse_properties(raw,kind);pr=prop['properties'];sym=metadata(raw);sym.update(sidc=pr['sidc'],iconsetpath=pr['iconsetpath'])
                    scopes=[dict(meshId=mid,name=t.store.group()['name'],generation=t.store.generation,opId=h0['op_id']) for mid,t,h0 in live_scopes(hub,kind,uid)]
                    return h._send_json(dict(ok=True,object=dict(uid=uid,kind=kind,name=pr['name'],source='Local Data',local=True,revision=feature_revision(ns,f),scopes=scopes,symbol=sym,**prop)))
            if action=='pli':
                account=ns['_i635_user_key'](h._tak_map_session())
                if not account:return h._send_json(dict(ok=False,error='PLI account unavailable'),403)
                with hub.lock:rows=[t.pli_snapshot(account) for t in hub.members.values()]
                return h._send_json(dict(ok=True,memberships=[r for r in rows if r]),headers={'Cache-Control':'no-store'})
            if action=='status':return h._send_json(hub.status())
            if action=='objects':
                with hub.lock:ts=list(hub.members.values())
                diagnostics=[];inventory=query.get('inventory',['0'])[0]=='1';objects=[o for t in ts for o in projection(t,diagnostics,inventory)]
                return h._send_json(dict(ok=True,objects=objects,diagnostics=diagnostics))
            if action=='scopes':
                uid=query.get('uid',[''])[0];kind=query.get('kind',[''])[0];out=[]
                with hub.lock:ts=list(hub.members.items())
                for mid,t in ts:
                    if t.store.weather_only():continue
                    with t.store.lock,t.store._db() as db:
                        head=t.store._head(db,mid,kind,uid)
                        if kind=='FILE':
                            op=t.store.catalog_heads(mid,db).get(uid);head=dict(type=op['type'],op_id=op['opId']) if op else None
                        if head and head['type']!='REMOVE':out.append(dict(meshId=mid,name=t.store.group()['name'],opId=head['op_id'],generation=t.store.generation))
                return h._send_json(dict(ok=True,scopes=out))
            if action=='files':
                t=hub.get(query.get('meshId',[''])[0]);s=t.store;mid=s.group()['groupId']
                limit=100;offset=int(query.get('offset',['0'])[0])
                if not 0<=offset<=1000000:raise ValueError('Invalid file offset')
                rows=[dict(opId=o['opId'],uid=o['uid'],origin=o['origin'],sha256=o['payloadHash'],size=o['payloadSize'],created=o['created']) for o in s.catalog_heads(mid).values() if o['type']!='REMOVE' and not s.is_hidden('FILE',o['uid'])]
                rows=sorted(rows,key=lambda x:(x['created'],x['opId']),reverse=True)[offset:offset+limit+1]
                return h._send_json(dict(ok=True,files=rows[:limit],nextOffset=offset+limit if len(rows)>limit else None),headers={'Cache-Control':'no-store'})
            if action=='file-download':
                t=hub.get(query.get('meshId',[''])[0]);s=t.store;mid=s.group()['groupId'];oid=canonical(query.get('opId',[''])[0])
                op=next((o for o in s.catalog_heads(mid).values() if o['opId']==oid and o['type']!='REMOVE'),None)
                if op is None:return h._send_json(dict(ok=False,error='File not found in this Mesh'),404)
                row=(op['payloadHash'],op['payloadSize'],op['uid'])
                with t.open_selected_file(op) as stream:
                    digest=hashlib.sha256();n=0
                    while chunk:=stream.read(1024*1024):digest.update(chunk);n+=len(chunk)
                    if digest.hexdigest()!=row[0] or n!=row[1]:raise ValueError('File verification failed')
                    stream.seek(0);h.send_response(200);h.send_header('Content-Type','application/octet-stream');h.send_header('Content-Disposition',f'attachment; filename="{safe_download_name(row[2],oid)}"');h.send_header('X-Content-Type-Options','nosniff');h.send_header('Cache-Control','no-store');h.send_header('Content-Length',str(n));h.end_headers()
                    try:
                        while chunk:=stream.read(1024*1024):h.wfile.write(chunk)
                    except OSError:h.close_connection=True
                return
            if action=='journal':
                t=hub.get(query.get('meshId',[''])[0]);return h._send_json(t.store.journal(query.get('cursor',[None])[0],query.get('search',[''])[0],query.get('uid',[''])[0],query.get('kind',[''])[0]))
            return h._send_json(dict(ok=False,error='Use scoped POST for invitations and Mesh changes'),405)
        size=int(h.headers.get('Content-Length','0'))
        if not 0<size<=262144:raise ValueError('Invalid request size')
        p=ns['_read_json_body'](h)
        if action=='range-rings-save':
            result,status=range_rings_save(ns,hub,p);return h._send_json(result,status)
        if action.startswith('chat-'):
            t=hub.get(p.get('meshId'));account,callsign=ns['_i016_chat_identity'](h._tak_map_session())
            with t.store.lock:
                a=t.accounts()
                if '_i017_chat_realm' in ns:a.bind_scope(account,ns['_i017_chat_realm'](h._tak_map_session()))
                a.identity(account,callsign)
                if action=='chat-send':
                    if 'ownFingerprint' in p and p['ownFingerprint']!=a.fp(a.identity(account,callsign)[1]['body']):raise ValueError('Local identity changed')
                    started=time.monotonic();result=dict(ok=True,id=a.send(account,callsign,p.get('text'),p.get('recipient'),p.get('requestId'),immediate=p.get('async') is not True));__import__('logging').getLogger('tak-map.token-mesh.chat').debug('admission_ms=%d',int((time.monotonic()-started)*1000))
                elif action=='chat-trust':
                    if p.get('confirm') is not True:raise ValueError('Confirm independent fingerprint verification')
                    if 'ownFingerprint' in p and p['ownFingerprint']!=a.fp(a.identity(account,callsign)[1]['body']):raise ValueError('Local identity changed')
                    a.trust(account,p.get('endpointId'),p.get('fingerprint'));result=dict(ok=True)
                elif action=='chat-block':a.block(account,p.get('endpointId'),p.get('blocked'));result=dict(ok=True)
                elif action=='chat-read':
                    evidence=p.get('visibility')
                    if ('ids' not in p or not isinstance(p.get('conversationId'),str) or p.get('ownFingerprint')!=a.fp(a.identity(account,callsign)[1]['body'])):raise ValueError('Chat scope changed; refresh the browser')
                    if not isinstance(evidence,dict) or evidence.get('version')!=1 or not isinstance(evidence.get('viewId'),str) or not re.fullmatch(r'[0-9a-f]{32}',evidence['viewId']) or type(evidence.get('generation')) is not int or not 0<=evidence['generation']<=2**53-1 or type(evidence.get('dwellMs')) is not int or not 300<=evidence['dwellMs']<=10000:raise ValueError('Visible chat confirmation required; refresh the browser')
                    a.read_many(account,p['ids'],p['conversationId'],immediate=False,visibility=evidence)
                    result=dict(ok=True)
                elif action=='chat-retry':a.retry_failed(account,p.get('id'));result=dict(ok=True)
                elif action=='chat-verification-qr':
                    import qrcode
                    fp=p.get('fingerprint');from token_mesh_chat_codec_i014 import hexid
                    if not hexid(fp):raise ValueError('Invalid fingerprint')
                    qr=qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M,border=4);qr.add_data('TMS-FP1:'+fp);qr.make(fit=True)
                    result=dict(ok=True,matrix=qr.get_matrix())
                elif action=='chat-preferences':a.preferences(account,p.get('preferences'));result=dict(ok=True)
                elif action=='chat-read-receipts':
                    if type(p.get('enabled')) is not bool:raise ValueError('Read receipt preference must be boolean')
                    result=dict(ok=True,readReceipts=a.read_receipts(account,p['enabled']))
                elif action=='chat-message-status':result=a.view(account,callsign,p.get('conversationId'),ids=p.get('ids'),fast=p.get('fast') is True)
                elif action=='chat-storage-limits':
                    sess=h._tak_map_session()
                    if not (ns['_i540_is_admin'](sess) if '_i540_is_admin' in ns else sess.get('is_admin')):raise ValueError('Administrator required for Mesh storage limits')
                    result=dict(ok=True,storage=a.relay.limits(p.get('quota'),p.get('reserve')))
                elif action=='chat-export-identity':
                    if p.get('confirm') is not True:raise ValueError('Confirm protected identity export')
                    result=dict(ok=True,archive=a.export_identity(account,p.get('password')))
                elif action=='chat-import-identity':
                    result=a.import_identity(account,callsign,p.get('password'),p.get('archive'),p.get('confirm'))
                elif action=='chat-clear':
                    if p.get('confirm') is not True:raise ValueError('Confirm local history clearing')
                    a.clear_history(account,p.get('conversationId'));result=dict(ok=True)
                else:raise ValueError('Unknown Chat action')
            if action in ('chat-send','chat-read','chat-retry','chat-trust','chat-clear'):t.request_sync()
            hub.wakeup.set();return h._send_json(result,headers={'Cache-Control':'no-store'})
        if action=='pli-visibility':
            account=ns['_i635_user_key'](h._tak_map_session())
            if not account:return h._send_json(dict(ok=False,error='PLI account unavailable'),403)
            with hub.lock:
                t=hub.get(p.get('meshId'))
                with t.store.lock:
                    if not t.store.group():raise ValueError('Mesh no longer enrolled')
                    t.store.pli.set_visible(account,p.get('visible'))
            return h._send_json(dict(ok=True))
        if action=='local-edit':return h._send_json(local_update(ns,hub,p))
        if action=='create':return h._send_json(hub.create(p.get('name')))
        if action=='join':return h._send_json(hub.join(p.get('token')))
        if action=='publish-shared':
            source=p.get('source');mids=p.get('meshIds')
            if not isinstance(source,dict) or not isinstance(mids,list) or not 1<=len(mids)<=16:raise ValueError('Select Mesh destinations')
            uid=source.get('uid');kind=source.get('kind');origin=hub.get(source.get('meshId'))
            if kind not in ('POINT','AREA','ROUTE') or not isinstance(uid,str):raise ValueError('Invalid object')
            with origin.store.lock:
                if origin.store.weather_only() or not origin.store.mesh_enabled():raise ValueError('Read-only or paused source')
                with origin.store._db() as db:head=origin.store._head(db,source['meshId'],kind,uid)
                if not head or head['type']=='REMOVE' or head['op_id']!=source.get('opId'):raise ValueError('Object changed; reopen details')
                if uid.startswith('veil-fisb-'+source['meshId']+'-') and head['origin'].startswith('veil-weather-'):raise ValueError('Receive-only weather object')
                raw=origin.store.payload_for_operation(head['op_id'])
            results=[]
            for mid in dict.fromkeys(mids):
                try:results.append(dict(meshId=mid,uid=uid,**hub.get(mid).store.local(kind,uid,raw)))
                except (ValueError,KeyError,TypeError) as e:results.append(dict(meshId=mid,uid=uid,ok=False,error=str(e)))
            hub.wakeup.set();return h._send_json(dict(ok=True,results=results))
        if action=='publish-local':
            ids=p.get('ids');mids=p.get('meshIds')
            if not isinstance(ids,list) or not 1<=len(ids)<=50 or not isinstance(mids,list) or not 1<=len(mids)<=16:raise ValueError('Select objects and Mesh destinations')
            if any(not isinstance(i,str) or len(i)>512 for i in ids):raise ValueError('Invalid local object reference')
            fs=ns['_selected_local_data_features'](ids)
            if len(fs)!=len(set(ids)):raise ValueError('One or more local objects were not found')
            results=[]
            for f in fs:
                localid=ns['_tak_existing_local_object_id'](f)
                if not localid:raise ValueError('Stable local object identity required')
                kind=feature_kind(ns,f)
                uid=localid;raw=serialize_feature(ns,f,kind,uid,hub.device)
                for mid in dict.fromkeys(mids):
                    try:results.append(dict(meshId=mid,uid=uid,**hub.get(mid).store.local(kind,uid,raw)))
                    except (ValueError,KeyError,TypeError) as e:results.append(dict(meshId=mid,uid=uid,ok=False,error=str(e)))
            hub.wakeup.set();return h._send_json(dict(ok=True,results=results))
        if action=='publish-point':
            mids=p.get('meshIds');uid=canonical(p.get('uid'))
            if not isinstance(mids,list) or not 1<=len(mids)<=16:raise ValueError('Select Mesh destinations')
            raw=create_point(ns,p,uid,'',hub.device);results=[]
            for mid in dict.fromkeys(mids):
                try:results.append(dict(meshId=mid,**hub.get(mid).store.local('POINT',uid,raw)))
                except (ValueError,KeyError,TypeError) as e:results.append(dict(meshId=mid,ok=False,error=str(e)))
            hub.wakeup.set();return h._send_json(dict(ok=True,results=results))
        if action=='delete-scopes':
            if p.get('confirm') is not True:raise ValueError('Confirm removal')
            uid=p.get('uid');kind=p.get('kind');scopes=p.get('scopes');local=p.get('local')
            if kind not in ('POINT','ROUTE','AREA','FILE') or not isinstance(uid,str) or not isinstance(scopes,list) or len(scopes)>16 or type(local) is not bool or not (local or scopes):raise ValueError('Invalid removal selection')
            # Lock memberships in a fixed order, verify every requested head before modifying any.
            from contextlib import ExitStack
            with hub.lock,ExitStack() as stack:
                members=list(hub.members.items())
                for _,t in sorted(members):stack.enter_context(t.store.lock)
                live={}
                for mid,t in members:
                    with t.store._db() as db:
                        h0=t.store._head(db,mid,kind,uid)
                        if kind=='FILE':
                            op=t.store.catalog_heads(mid,db).get(uid);h0=dict(type=op['type'],op_id=op['opId'],origin=op['origin']) if op else None
                    if h0 and h0['type']!='REMOVE':live[mid]=(t.store,h0)
                selected={}
                for ref in scopes:
                    mid=ref['meshId']
                    if mid not in live or live[mid][1]['op_id']!=ref.get('opId') or live[mid][0].generation!=ref.get('generation'):raise ValueError('Object or membership changed; reopen deletion')
                    if live[mid][0].weather_only() or (uid.startswith('veil-fisb-'+mid+'-') and live[mid][1]['origin'].startswith('veil-weather-')):raise ValueError('Receive-only weather objects cannot be modified')
                    selected[mid]=live[mid]
                # Local-only suppression is persistent and does not alter the shared operation journal.
                if local:
                    # Local catalog removal is independent of Mesh tombstones, and never affects other IDs.
                    if kind!='FILE' and uid.startswith('local-') and ns['_selected_local_data_features']([uid]):
                        result=ns['tak_map_local_data_delete']([uid])
                        if not result.get('ok') or not result.get('deleted'):raise ValueError('Local deletion failed')
                    for store,_ in live.values():store.hide(kind,uid)
                results=[]
                for mid,(store,h0) in selected.items():results.append(dict(meshId=mid,**store.local(kind,uid,b'',True,h0['op_id'])))
            hub.wakeup.set();return h._send_json(dict(ok=True,results=results))
        mid=p.get('meshId');t=hub.get(mid);s=t.store
        if action=='invite':
            g=s.group();token=invitation(g)
            try:qr=base64.b64encode(invite_png(g)).decode()
            except Exception:qr=None
            return h._send_json(dict(ok=True,invite=token,qrPngBase64=qr,name=g['name']))
        if action=='leave':
            if p.get('confirm') is not True:raise ValueError('Confirm server-wide departure')
            return h._send_json(hub.leave(mid,p.get('generation')))
        with s.lock:
            if s.retired or p.get('generation')!=s.generation:raise ValueError('Membership changed; refresh')
            if action=='control':
                if p.get('confirm') is not True:raise ValueError('Confirm server-wide network change')
                s.set_mesh_enabled(p.get('enabled'));t.cancel()
            elif action=='map':s.set_visible(p.get('visible'))
            elif action=='sync':
                if not s.mesh_enabled():raise ValueError('Resume this Mesh before syncing')
                t.request_sync()
            elif action=='edit':
                kind=p.get('kind');uid=p.get('uid');expected=p.get('opId');changes=p.get('changes')
                if kind not in ('POINT','ROUTE','AREA') or not isinstance(uid,str) or not isinstance(changes,dict) or not changes:raise ValueError('Invalid object edit')
                with s._db() as db:prior=s._head(db,mid,kind,uid)
                if not prior or prior['type']=='REMOVE' or prior['op_id']!=expected:raise ValueError('Object changed; reopen properties')
                changes=validate_symbol(ns,changes,uid,hub.device)
                raw=patch_properties(bytes(prior['payload']),kind,changes)
                result=s.local(kind,uid,raw,expected=expected);hub.wakeup.set();return h._send_json(result)
            elif action=='remove':
                if p.get('confirm') is not True:raise ValueError('Confirm shared object removal')
                result=s.local(p.get('kind'),p.get('uid'),b'',True,p.get('opId'));hub.wakeup.set();return h._send_json(result)
            else:raise ValueError('Unsupported v3 Mesh action')
        hub.wakeup.set();return h._send_json(dict(ok=True))
    except (ValueError,KeyError,TypeError,ET.ParseError,AttributeError,OverflowError) as e:
        return h._send_json(dict(ok=False,error=str(e)[:240]),400)
    except Exception:
        return h._send_json(dict(ok=False,error='Mesh operation failed; local state may need review'),500)
