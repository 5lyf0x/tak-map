#!/usr/bin/env python3
"""i007 native property regression fixtures, isolated from production data."""
import unittest,tempfile,uuid
from pathlib import Path
from xml.etree import ElementTree as E
from token_mesh_properties_i007 import parse,patch
from token_mesh_v3_i006 import Hub
from token_mesh_i660 import MeshStore
from token_mesh_api_i006 import projection

def event(uid,typ,detail):
    return f'<event uid="{uid}" type="{typ}" time="2026-01-01T00:00:00Z"><point lat="34" lon="-118" hae="300"/><detail><contact callsign="Test"/>{detail}<unknown keep="yes"/></detail></event>'.encode()
class Properties(unittest.TestCase):
    def test_circle(self):
        raw=event('circle','u-d-c-c','<shape><ellipse major="100" minor="100" angle="0"/><link type="b-x-KmlStyle"><Style><LineStyle><color>ff0000ff</color><width>4</width></LineStyle><PolyStyle><color>8000ff00</color></PolyStyle></Style></link></shape>')
        p=parse(raw,'AREA')['properties'];self.assertEqual(p['stroke'],'#ff0000');self.assertEqual(p['fill'],'#00ff00');self.assertAlmostEqual(p['measurements']['radius'],100);self.assertAlmostEqual(p['fillOpacity'],50.2)
        new=patch(raw,'AREA',dict(stroke='#123456',fill='#abcdef',fillOpacity=40,weight=5,lineStyle='dashed'));x=E.fromstring(new);self.assertEqual(x.findtext('detail/shape/link/Style/LineStyle/color'),'ff563412');self.assertEqual(x.findtext('detail/shape/link/Style/PolyStyle/color'),'66efcdab');self.assertEqual(x.find('detail/shape/ellipse').attrib,E.fromstring(raw).find('detail/shape/ellipse').attrib);self.assertEqual(parse(new,'AREA')['properties']['lineStyle'],'dashed')
    def test_routes(self):
        raw=event('route','b-m-r','<link point="34,-118,300" uid="a" type="b-m-p-w"/><link point="35,-119,400" uid="b" type="b-m-p-w"/><link_attr color="-65536" stroke="3" style="0" type="Ground" method="Driving" direction="Infil" routetype="Primary" custom="keep"/>')
        for mode in ('Driving','Walking','Watercraft','Flying','Swimming'):
            n=patch(raw,'ROUTE',dict(method=mode,direction='Exfil',priority='Tertiary',weight=4,lineStyle='outlined',stroke='#00ff00'));e=E.fromstring(n);self.assertEqual(e.find('detail/link_attr').get('method'),mode);self.assertEqual(e.find('detail/link_attr').get('style'),'3');self.assertEqual(e.find('detail/link_attr').get('custom'),'keep');self.assertEqual(e.find('detail/unknown').get('keep'),'yes');self.assertEqual([l.attrib for l in e.findall('detail/link')],[l.attrib for l in E.fromstring(raw).findall('detail/link')]);self.assertEqual(parse(n,'ROUTE')['properties']['priority'],'Tertiary')
        with self.assertRaises(ValueError):patch(raw,'ROUTE',dict(weight=2.5))
    def test_point(self):
        raw=event('point','a-f-G-U-C-I','<__milicon id="SFGPUCI--------"/><track speed="10" course="45"/><remarks>Old</remarks>')
        p=parse(raw,'POINT')['properties'];self.assertAlmostEqual(p['speedMph'],22.369362920544);self.assertEqual(p['status'],'P');n=patch(raw,'POINT',dict(status='D',center=[34.1,-118.1],remarks='New',heading=90));p=parse(n,'POINT')['properties'];self.assertEqual(p['status'],'D');self.assertEqual(p['remarks'],'New');self.assertEqual(p['center'],[34.1,-118.1]);self.assertEqual(p['heading'],90)
    def test_polygon(self):
        raw=event('poly','u-d-p','<link point="34,-118"/><link point="34.01,-118"/><link point="34.01,-118.01"/>');p=parse(raw,'AREA');self.assertEqual(p['geometry'],'polygon');self.assertGreater(p['properties']['measurements']['area'],0)
    def test_scoped_revision_and_hide(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);h=Hub(p/'hub',MeshStore(p/'old'))
            try:
                mid=h.create('Test')['meshId'];other=h.create('Other')['meshId'];t=h.get(mid);s=t.store;uid=str(uuid.uuid4());raw=event(uid,'a-f-G','');op=s.local('POINT',uid,raw)['operation'];s.set_mesh_enabled(False);new=patch(raw,'POINT',dict(name='Edited'));updated=s.local('POINT',uid,new,expected=op['opId'])['operation'];self.assertEqual(updated['type'],'UPDATE');self.assertEqual(len(h.get(other).store.heads(other)),0)
                with self.assertRaises(ValueError):s.local('POINT',uid,raw,expected=op['opId'])
                s.hide('POINT',uid);self.assertTrue(s.is_hidden('POINT',uid));self.assertEqual(projection(t),[]);self.assertEqual(s.journal()['total'],2)
                s.local('POINT',uid,b'',True,updated['opId']);self.assertEqual(s.journal()['total'],3)
            finally:h.stop()
if __name__=='__main__':unittest.main()
