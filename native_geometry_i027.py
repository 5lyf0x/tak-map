"""XTAK host DrawingCircleImporter/DrawingEllipseImporter CoT convention.
Internal axes are radii, angles clockwise from north. Never rewrite stored payloads on read.
"""
import math

def decode_axes(cot_type, major, minor, bearing, swap=False):
    a,b=float(major),float(minor); angle=float(bearing or 0)
    if not all(math.isfinite(v) for v in (a,b,angle)) or min(a,b)<=0: raise ValueError('Invalid ellipse axes')
    circle=cot_type=='u-d-c-c' and abs(a-b)<.001 and abs(angle%360)<.001
    if not circle:
        a/=2; b/=2
        if swap: a,b,angle=b,a,angle-90
    return a,b,angle%360

def encode_axes(kind, a,b,bearing):
    if kind=='circle': return float(a),float(a),360.0
    if b>a: a,b,bearing=b,a,bearing+90
    return 2*float(a),2*float(b),float(bearing)%360

def fit_ellipse(vertices,center):
    lat,lon=center; r=6378137.; c=max(1e-6,math.cos(math.radians(lat)))
    en=[(math.radians((p[1]-lon+180)%360-180)*r*c,math.radians(p[0]-lat)*r) for p in vertices]
    xx=sum(e*e for e,n in en); yy=sum(n*n for e,n in en); xy=sum(e*n for e,n in en)
    theta=.5*math.atan2(2*xy,xx-yy)
    ca,sa=math.cos(theta),math.sin(theta)
    a=max(abs(e*ca+n*sa) for e,n in en); b=max(abs(-e*sa+n*ca) for e,n in en)
    return a,b,(90-math.degrees(theta))%360

def perimeter(center,a,b,bearing,count=96):
    lat,lon=map(math.radians,center); theta=math.radians(bearing); out=[]
    for i in range(count):
        t=2*math.pi*i/count;x=a*math.cos(t);y=b*math.sin(t)
        east=x*math.sin(theta)+y*math.cos(theta);north=x*math.cos(theta)-y*math.sin(theta)
        d=math.hypot(east,north)/6371008.8;br=math.atan2(east,north)
        dest=math.asin(max(-1,min(1,math.sin(lat)*math.cos(d)+math.cos(lat)*math.sin(d)*math.cos(br))))
        lng=lon+math.atan2(math.sin(br)*math.sin(d)*math.cos(lat),math.cos(d)-math.sin(lat)*math.sin(dest))
        out.append([math.degrees(dest),(math.degrees(lng)+180)%360-180])
    return out
