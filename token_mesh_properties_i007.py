from native_geometry_i027 import decode_axes, perimeter
"""Native CoT object property codec. Mutate only explicitly requested fields.
No remote XML entity expansion, no geometry reconstruction on style edits.
"""
import math,re
from xml.etree import ElementTree as ET
from datetime import datetime,timezone,timedelta

STYLES=('solid','dashed','dotted','outlined')
METHODS=('Driving','Walking','Watercraft','Flying','Swimming')
DIRECTIONS=('Infil','Exfil')
PRIORITIES=('Primary','Secondary','Tertiary')
STATUSES=('P','C','D','X','F')

def get(e,k,default=''):
    return e.get(k,default) if e is not None else default

def child(e,tag):
    x=e.find(tag)
    return x if x is not None else ET.SubElement(e,tag)

def number(v,lo=-1e100,hi=1e100):
    try:n=float(v)
    except (TypeError,ValueError):return None
    return n if math.isfinite(n) and lo<=n<=hi else None

def required(v,lo,hi):
    n=number(v,lo,hi)
    if n is None:raise ValueError('Invalid numeric property')
    return n

def argb(value):
    try:
        s=str(value).strip(); n=int(s[1:],16) if s.startswith('#') else int(s,16) if s.lower().startswith('0x') else int(s)
        if s.startswith('#') and len(s)==7:n|=0xff000000
        if not -2147483648<=n<=4294967295:return None
        return n&0xffffffff
    except (TypeError,ValueError):return None

def abgr(value):
    try:
        n=int(value,16)
        if len(value)!=8:return None
        return (n&0xff00ff00)|((n&255)<<16)|((n>>16)&255)
    except (TypeError,ValueError):return None

def signed(n):return str(n if n<0x80000000 else n-0x100000000)
def hexrgb(n):return '#%06x'%(n&0xffffff)
def kml(n):return '%08x'%((n&0xff00ff00)|((n&255)<<16)|((n>>16)&255))
def val(d,k):return get(d.find(k),'value')
def style_node(d):return d.find('shape/link/Style')
def coord(pt):
    lat=number(get(pt,'lat'),-90,90);lon=number(get(pt,'lon'),-180,180)
    return [lat,lon] if lat is not None and lon is not None else None

def distance(a,b):
    x,y=map(math.radians,(a[0],b[0]));d=math.radians(b[1]-a[1]);h=math.sin((y-x)/2)**2+math.cos(x)*math.cos(y)*math.sin(d/2)**2
    return 6371008.8*2*math.asin(math.sqrt(max(0,min(1,h))))

def measures(kind,geom,coords,axes):
    if kind=='POINT':return {}
    p=list(coords)
    if len(p)>2 and p[0]==p[-1]:p.pop()
    if axes:
        a,b=axes[:2];per=math.pi*(3*(a+b)-math.sqrt((3*a+b)*(a+3*b)))
        return dict(radius=a,area=math.pi*a*b,circumference=per) if geom=='circle' else dict(majorAxis=2*a,minorAxis=2*b,area=math.pi*a*b,perimeter=per)
    length=sum(distance(a,b) for a,b in zip(p,p[1:]))
    if kind=='ROUTE':return dict(distance=length)
    if geom in ('polyline','freehand') or len(p)<3:return dict(length=length,vertices=len(p))
    area=abs(sum(math.radians((b[1]-a[1]+180)%360-180)*(2+math.sin(math.radians(a[0]))+math.sin(math.radians(b[0]))) for a,b in zip(p,p[1:]+p[:1])))*6371008.8**2/2
    out=dict(area=area,perimeter=length+distance(p[-1],p[0]),vertices=len(p))
    if geom=='rectangle' and len(p)==4:out.update(length=distance(p[0],p[1]),width=distance(p[1],p[2]))
    return out

# i048: one native AREA per concentric range-ring group. The standard CoT
# outer boundary remains a compatibility fallback; this extension is authoritative.
RANGE_UNITS={'m':1,'km':1000,'mi':1609.344,'nmi':1852,'ft':.3048}
RANGE_DIRECTIONS=('N','NE','E','SE','S','SW','W','NW')
def normalize_range_rings(x):
    if not isinstance(x,dict) or x.get('version')!=1:raise ValueError('Unsupported range rings definition')
    c=x.get('center');n=x.get('ringCount');spacing=required(x.get('spacing_m'),.001,2000000)
    if not isinstance(c,list) or len(c)!=2 or type(n) is not int or not 1<=n<=20 or n*spacing>2000000:raise ValueError('Invalid range rings geometry')
    directions=x.get('labelDirections');units=x.get('displayUnits');labels=x.get('labels')
    if not isinstance(directions,list) or any(v not in RANGE_DIRECTIONS for v in directions) or units not in RANGE_UNITS or type(labels) is not bool:raise ValueError('Invalid range rings labels')
    return dict(version=1,center=[required(c[0],-90,90),required(c[1],-180,180)],ringCount=n,spacing_m=spacing,displayUnits=units,labels=labels,labelDirections=[v for v in RANGE_DIRECTIONS if v in directions])

def range_rings_vertices(definition):
    r=normalize_range_rings(definition);lat,lon=map(math.radians,r['center']);delta=r['spacing_m']*r['ringCount']/6371008.8;out=[]
    for i in range(96):
        br=i*math.pi/48;a=math.asin(max(-1,min(1,math.sin(lat)*math.cos(delta)+math.cos(lat)*math.sin(delta)*math.cos(br))));b=lon+math.atan2(math.sin(br)*math.sin(delta)*math.cos(lat),math.cos(delta)-math.sin(lat)*math.sin(a));out.append([math.degrees(a),(math.degrees(b)+540)%360-180])
    return out+[out[0]]

def range_rings_patch(raw,definition):
    r=normalize_range_rings(definition);root=ET.fromstring(raw);d=child(root,'detail');p=child(root,'point');root.set('type','u-d-f')
    p.set('lat',str(r['center'][0]));p.set('lon',str(r['center'][1]));p.set('hae','9999999.0')
    for e in list(d):
        if e.tag in ('takmapRangeRings','shape','polyline') or e.tag=='link' and 'point' in e.attrib:d.remove(e)
    child(d,'__shapeExtras').set('closed','true')
    for a,b in range_rings_vertices(r):ET.SubElement(d,'link',{'point':f'{a:.8f},{b:.8f},0'})
    ET.SubElement(d,'takmapRangeRings',{'version':'1','ringCount':str(r['ringCount']),'spacingM':str(r['spacing_m']),'displayUnits':r['displayUnits'],'labels':'true' if r['labels'] else 'false','labelDirections':','.join(r['labelDirections'])})
    return ET.tostring(root,encoding='utf-8',xml_declaration=True)

def parse(raw,kind):
    root=ET.fromstring(raw);d=root.find('detail');d=d if d is not None else ET.Element('detail');pt=root.find('point');center=coord(pt)
    if center is None:raise ValueError('Invalid object center')
    typ=root.get('type','');route=d.find('link_attr');st=style_node(d);ell=d.find('shape/ellipse')
    geometry='point' if kind=='POINT' else 'route' if kind=='ROUTE' else 'rectangle' if typ=='u-d-r' else 'polyline' if typ in ('u-d-f','u-d-f-m') and not (get(d.find('__shapeExtras'),'closed')=='true' or get(d.find('polyline'),'closed')=='true') else 'polygon'
    coords=[];axes=None
    for link in d.findall('link'):
        text=link.get('point','').split(',');a=number(text[0],-90,90);b=number(text[1],-180,180) if len(text)>1 else None
        if a is not None and b is not None:coords.append([a,b])
    if kind=='AREA' and geometry=='polyline' and len(coords)>3 and coords[0]==coords[-1]:geometry='polygon'
    if ell is not None and kind=='AREA':
        a=number(ell.get('major'),.001,10000000);b=number(ell.get('minor'),.001,10000000);angle=number(ell.get('angle','0'))
        if a is not None and b is not None and angle is not None:
            a,b,angle=decode_axes(typ,a,b,angle,ell.get('swapAxis','').lower() in ('true','1'))
            axes=(a,b,angle);geometry='circle' if abs(a-b)<.01 else 'ellipse'
            coords=perimeter(center,a,b,angle)
    if kind=='POINT':coords=[center]
    s=argb(get(route,'color')) if kind=='ROUTE' else None
    if s is None:s=argb(val(d,'strokeColor') or val(d,'color'))
    f=argb(val(d,'fillColor'));w=number(get(route,'stroke'),.01,100) if kind=='ROUTE' else None
    if w is None:w=number(val(d,'strokeWeight'),.01,100)
    if st is not None:
        if s is None:s=abgr(st.findtext('LineStyle/color',''))
        if f is None:f=abgr(st.findtext('PolyStyle/color',''))
        if w is None:w=number(st.findtext('LineStyle/width'),.01,100)
    line=val(d,'strokeStyle').lower()
    if kind=='ROUTE' and get(route,'style') in ('0','1','2','3'):line=STYLES[int(get(route,'style'))]
    if line not in STYLES:line='solid'
    sidc=get(d.find('__milicon'),'id') or get(d.find('__milicon'),'sidc') or get(d.find('__milsym'),'id') or get(d.find('__milsym'),'sidc') or get(d.find('takmap_point'),'displaySidcI580') or get(d.find('takmap_point'),'sidc')
    ui=d.find('usericon');iconpath=get(ui,'iconsetpath') or get(ui,'iconsetPath');track=d.find('track');height=number(get(pt,'hae'),-8999999,8999999);speed=number(get(track,'speed'),0,100000);heading=number(get(track,'course'),0,360)
    info=d.find('__routeinfo');info2=d.find('routeInfo')
    props=dict(name=get(d.find('contact'),'callsign') or d.findtext('title') or root.get('uid',''),center=center,height=height,speedMph=None if speed is None else speed*2.2369362920544,heading=heading,remarks=d.findtext('remarks',''),sidc=sidc,cotType=typ,iconsetpath=iconpath,status=sidc[3] if re.fullmatch(r'S[A-Z0-9-]{14}',sidc or '') and sidc[3] in STATUSES else '',stroke=hexrgb(s if s is not None else 0xff39addd),strokeOpacity=(s>>24)/255 if s is not None else 1,fill=hexrgb(f if f is not None else (s if s is not None else 0xff39addd)),fillOpacity=round((f>>24)*100/255,2) if f is not None else 10,weight=w if w is not None else 2,lineStyle=line,method=get(route,'method') or get(info,'method') or get(info2,'method'),direction=get(route,'direction') or get(info,'direction') or get(info2,'direction'),priority=get(route,'routetype') or get(info,'routetype') or get(info2,'routeType'))
    if kind=='POINT':
        alt=d.find('takmapAltitude')
        ref=get(alt,'reference').upper()
        value=number(get(alt,'meters'),-8999999,8999999)
        props['altitudeSpec']={'reference':ref,'meters':value} if ref in ('HAE','MSL','AGL') and value is not None else {'reference':'GROUND','meters':None} if ref=='GROUND' or height is None else {'reference':'HAE','meters':height}
    extension=d.find('takmapRangeRings') if kind=='AREA' else None
    if extension is not None and extension.get('version')=='1':
        definition=normalize_range_rings(dict(version=1,center=center,ringCount=int(extension.get('ringCount','0')),spacing_m=extension.get('spacingM'),displayUnits=extension.get('displayUnits'),labels=extension.get('labels')=='true',labelDirections=[v for v in extension.get('labelDirections','').split(',') if v]))
        props['range_rings']=definition;geometry='range_rings';coords=range_rings_vertices(definition);axes=None
    props['measurements']=measures(kind,geometry,coords,axes)
    return dict(geometry=geometry,coords=coords,properties=props)

def patch(raw,kind,changes):
    if not isinstance(changes,dict):raise ValueError('Object changes required')
    allowed={'name','remarks'}|({'center','height','altitudeSpec','speedMph','heading','status','symbol'} if kind=='POINT' else {'stroke','strokeOpacity','weight','lineStyle'}|({'method','direction','priority'} if kind=='ROUTE' else {'fill','fillOpacity','radiusM'}))
    if set(changes)-allowed:raise ValueError('Unsupported property')
    root=ET.fromstring(raw);d=child(root,'detail');p=child(root,'point');parsed=parse(raw,kind);props=parsed['properties']
    if 'radiusM' in changes:
        if kind!='AREA' or parsed['geometry']!='circle' or d.find('shape/ellipse') is None:raise ValueError('Radius requires a native circle')
        radius=required(changes['radiusM'],.01,10000000)
        from native_geometry_i027 import encode_axes
        # Preserve the original CoT representation, including equal-axis ellipses.
        ell=d.find('shape/ellipse');a,b,angle=encode_axes('circle',radius,radius,0) if root.get('type')=='u-d-c-c' else (radius*2,radius*2,float(ell.get('angle','0')))
        ell.set('major',str(a));ell.set('minor',str(b));ell.set('angle',str(angle))
        if root.get('type')=='u-d-c-c':ell.attrib.pop('swapAxis',None)
    if 'name' in changes:
        n=changes['name']
        if not isinstance(n,str) or not n.strip() or len(n)>120:raise ValueError('Invalid name')
        child(d,'contact').set('callsign',n.strip())
    if 'remarks' in changes:
        v=changes['remarks']
        if not isinstance(v,str) or len(v)>3000:raise ValueError('Invalid remarks')
        child(d,'remarks').text=v
    if kind=='POINT':
        if 'center' in changes:
            a=changes['center']
            if not isinstance(a,list) or len(a)!=2:raise ValueError('Invalid coordinates')
            p.set('lat',str(required(a[0],-90,90)));p.set('lon',str(required(a[1],-180,180)))
        if 'height' in changes:
            p.set('hae',str(required(changes['height'],-8999999,8999999)))
            for old in d.findall('takmapAltitude'):d.remove(old)
        if 'altitudeSpec' in changes:
            spec=changes['altitudeSpec']
            if not isinstance(spec,dict):raise ValueError('Invalid altitude')
            ref=spec.get('reference')
            if ref not in ('GROUND','HAE','MSL','AGL'):raise ValueError('Invalid altitude reference')
            value=None if ref=='GROUND' else required(spec.get('meters'),0 if ref=='AGL' else -8999999,8999999)
            for old in d.findall('takmapAltitude'):d.remove(old)
            attrs={'reference':ref}
            if value is not None:attrs['meters']=str(value)
            ET.SubElement(d,'takmapAltitude',attrs)
            # Never label MSL or relative height as ellipsoidal altitude. Standard unknown sentinel.
            p.set('hae',str(value) if ref=='HAE' else '9999999.0')
        if 'speedMph' in changes:child(d,'track').set('speed',str(required(changes['speedMph'],0,223693)/2.2369362920544))
        if 'heading' in changes:child(d,'track').set('course',str(required(changes['heading'],0,360)))
        if 'symbol' in changes:
            sym=changes['symbol'];sidc=sym.get('sidc','');ct=sym.get('cot_type','');path=sym.get('iconsetpath','')
            if not ct or not re.fullmatch(r'a-[a-zA-Z0-9-]+',ct):raise ValueError('Invalid marker type')
            root.set('type',ct)
            for tag in ('__milicon','__milsym','usericon','takmap_point'):
                for x in d.findall(tag):d.remove(x)
            if path:child(d,'usericon').set('iconsetpath',path)
            if sidc:child(d,'__milicon').set('id',sidc)
        if 'status' in changes:
            sidc=get(d.find('__milicon'),'id') or props['sidc'];v=changes['status']
            if v not in STATUSES or not re.fullmatch(r'S[A-Z0-9-]{14}',sidc or ''):raise ValueError('Status not supported for this symbol')
            sidc=sidc[:3]+v+sidc[4:];child(d,'__milicon').set('id',sidc)
            for x in d.findall('__milsym'):x.set('id',sidc)
            for x in d.findall('takmap_point'):
                for k in ('sidc','displaySidcI580'):
                    if k in x.attrib:x.set(k,sidc)
    else:
        style=changes.get('lineStyle',props['lineStyle']);weight=required(changes['weight'],.5,12) if 'weight' in changes else props['weight']
        if style not in STYLES:raise ValueError('Invalid line style')
        if kind=='ROUTE' and 'weight' in changes and weight!=int(weight):raise ValueError('Route thickness must be an integer')
        for key in ('stroke','fill'):
            if key in changes and not re.fullmatch(r'#[0-9a-fA-F]{6}',str(changes[key])):raise ValueError('Invalid color')
        stroke=(round(required(changes.get('strokeOpacity',props['strokeOpacity']),0,1)*255)<<24)|int(changes.get('stroke',props['stroke'])[1:],16)
        fill=(round(required(changes.get('fillOpacity',props['fillOpacity']),0,100)*255/100)<<24)|int(changes.get('fill',props['fill'])[1:],16)
        if kind=='ROUTE' and set(changes)&{'stroke','strokeOpacity','weight','lineStyle','method','direction','priority'}:
            route=child(d,'link_attr')
            # Required native route color and transportation attributes when adding link_attr to old TAK Map routes.
            if not route.get('color'):route.set('color',signed(stroke))
            if not route.get('type'):route.set('type','Ground')
            for k,attr,opts in [('method','method',METHODS),('direction','direction',DIRECTIONS),('priority','routetype',PRIORITIES)]:
                if k in changes:
                    if changes[k] not in opts:raise ValueError('Invalid route '+k)
                    route.set(attr,changes[k])
                    for tag in ('__routeinfo','routeInfo'):
                        if d.find(tag) is not None:d.find(tag).set('routeType' if tag=='routeInfo' and k=='priority' else attr,changes[k])
                elif props[k] and not route.get(attr):route.set(attr,props[k])
            if set(changes)&{'stroke','strokeOpacity'}:route.set('color',signed(stroke))
            if 'weight' in changes:route.set('stroke',str(int(weight)))
            if 'lineStyle' in changes:route.set('style',str(STYLES.index(style)))
        if set(changes)&{'stroke','strokeOpacity'}:
            child(d,'strokeColor').set('value',signed(stroke))
            if d.find('color') is not None:d.find('color').set('value',signed(stroke))
        if 'weight' in changes:child(d,'strokeWeight').set('value',str(weight))
        if 'lineStyle' in changes:child(d,'strokeStyle').set('value',style)
        if 'fill' in changes or 'fillOpacity' in changes:child(d,'fillColor').set('value',signed(fill))
        if set(changes)&{'stroke','strokeOpacity','fill','fillOpacity'} and d.find('color') is not None:
            generic=d.find('color');d.remove(generic);d.insert(0,generic)
            if kind=='AREA' and d.find('fillColor') is None:child(d,'fillColor').set('value',signed(fill))
        # Circle importer explicitly reads nested KML ABGR colors. Keep both representations consistent.
        if d.find('shape/ellipse') is not None and set(changes)&{'stroke','strokeOpacity','fill','fillOpacity','weight'}:
            st=style_node(d)
            if st is None:
                link=ET.SubElement(d.find('shape'),'link',{'uid':root.get('uid','')+'.Style','type':'b-x-KmlStyle','relation':'p-c'});st=child(link,'Style')
            ls=child(st,'LineStyle');ps=child(st,'PolyStyle')
            if set(changes)&{'stroke','strokeOpacity'} or ls.find('color') is None:child(ls,'color').text=kml(stroke)
            if 'weight' in changes or ls.find('width') is None:child(ls,'width').text=str(weight)
            if 'fill' in changes or 'fillOpacity' in changes or ps.find('color') is None:child(ps,'color').text=kml(fill)
    return ET.tostring(root,encoding='utf-8',xml_declaration=True)
