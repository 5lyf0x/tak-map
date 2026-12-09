import sys,math,xml.etree.ElementTree as ET
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from native_geometry_i027 import decode_axes,encode_axes,perimeter,fit_ellipse
from token_mesh_properties_i007 import parse
def test_native_circle_and_ellipse():
 assert decode_axes("u-d-c-c",60,60,360)==(60,60,0)
 assert decode_axes("u-d-c-e",240,120,37)==(120,60,37)
 assert decode_axes("u-d-c-e",120,240,127,True)==(120,60,37)
 assert encode_axes("ellipse",120,60,37)==(240,120,37)
 assert encode_axes("ellipse",60,120,307)==(240,120,37)
def test_native_mesh_projection():
 raw='<event uid="oval" type="u-d-c-e"><point lat="34.1" lon="-118.4"/><detail><contact callsign="Oval"/><shape><ellipse major="240" minor="120" angle="37"/></shape></detail></event>'
 result=parse(raw,"AREA")
 assert result["properties"]["center"]==[34.1,-118.4]
 assert result["properties"]["measurements"]["majorAxis"]==240
 assert result["properties"]["measurements"]["minorAxis"]==120
 a,b,angle=fit_ellipse(result["coords"],[34.1,-118.4])
 assert abs(a-120)<.3 and abs(b-60)<.3
 assert abs((angle-37+90)%180-90)<.1
