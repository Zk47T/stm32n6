#!/usr/bin/env python3
"""Deterministic VFBGA264 local geometry coupon. No CAD or net assignment.

Run from the project root:
python3 design/escape/escape_study.py design/escape/balls.csv /tmp/check-escape

Units mm. Top projection, origin at package center, A1 upper left, Y down.
The selected layout is frozen as directional exceptions and ten cap pairs.
Distinct balls are tested as separate conductors, even for equal reference nets.
"""
import csv, itertools, json, math, sys
from pathlib import Path

src, out = map(Path,sys.argv[1:])
out.mkdir(parents=True,exist_ok=True)
with src.open(encoding='utf-8-sig') as f:
    rows=list(csv.DictReader(f))
refs={r['ball'].upper():r['MB1939_U27_net'] for r in rows}
names='ABCDEFGHJKLMNPRTU'
grid={k:(int(k[1:])-9,names.index(k[0])-8) for k in refs}
assert len(rows)==len(refs)==264
assert set(grid.values())=={(i,j) for i,j in itertools.product(range(-8,9),repeat=2) if max(abs(i),abs(j))>2}
def pt(x,y):return round(x,4),round(y,4)
pads={k:pt(.8*x,.8*y) for k,(x,y) in grid.items()}
assert pads['A1']==(-6.4,-6.4)
# The regular solution points diagonally away from center. These exceptions
# reserve cap landing sites and propagate jog-free assignment to the perimeter.
exceptions={(-1,-1):'K12 M7 M8 M9 M10 M11 M13',(-1,1):'L12 M12 N9 N10 N11',
            (1,-1):'L6',(1,1):'H6 P5 P6 P7 P8 R4 R5 R6 R7 R8'}
shift={k:vec for vec,ks in exceptions.items() for k in ks.split()}
vias={}
for k,(i,j) in grid.items():
    if max(abs(i),abs(j))==8:continue
    dx,dy=shift.get(k,(1 if i>=0 else -1,1 if j>=0 else -1))
    vias[k]=pt(.8*i+.4*dx,.8*j+.4*dy)
assert len(vias)==len(set(vias.values()))==200
pairs=dict(zip('L6 L12 M7 M9 M11 N8 N10 N12 P11 R4'.split(),
               'H6 K12 N7 N9 N11 M8 M10 M13 M12 N5'.split()))
assert set(pairs)=={k for k,v in refs.items() if v=='VDDCORE'}
assert len(set(pairs.values()))==10 and all(refs[k]=='GND' for k in pairs.values())
caps=[]; lands={}
for k,g in pairs.items():
    x,y=vias[k]; gx,gy=vias[g]
    assert x==gx and math.isclose(abs(y-gy),1.6)
    sign=1 if y>gy else -1
    x,y=pt(x,(y+gy)/2)
    lands[k]=pt(x,y+.275*sign); lands[g]=pt(x,y-.275*sign)
    caps.append(dict(ball=k,x=x,y=y,angle=90*sign,gx=lands[g][0],gy=lands[g][1],
                     vx=lands[k][0],vy=lands[k][1],gball=g))
# Shapes: disks, axis-aligned rectangles, round-ended lines. All front stubs
# connect a grid vertex to its own half-cell center. Distinct centers imply
# disjoint interiors. Rear stubs are parallel. Assert no proper crossings.
D=math.dist
def dot(p,u):return p[0]*u[0]+p[1]*u[1]
def sub(p,q):return p[0]-q[0],p[1]-q[1]
def side(a,b,c):
    u,v=sub(b,a),sub(c,a)
    return u[0]*v[1]-u[1]*v[0]
def pseg(p,a,b):
    u=sub(b,a); t=max(0,min(1,dot(sub(p,a),u)/dot(u,u)))
    return D(p,(a[0]+u[0]*t,a[1]+u[1]*t))
def seg(a,b,c,d):
    if side(a,b,c)*side(a,b,d)<-1e-12 and side(c,d,a)*side(c,d,b)<-1e-12:return 0
    return min(pseg(a,c,d),pseg(b,c,d),pseg(c,a,b),pseg(d,a,b))
def rect(p,q,hx,hy):
    return math.hypot(max(0,abs(p[0]-q[0])-hx),max(0,abs(p[1]-q[1])-hy))
def same(S):return itertools.combinations(S.values(),2)
def across(A,B):
    return ((p,q) for k,p in A.items() for m,q in B.items() if k!=m)
gaps={}
gaps['front pad to pad']=min(D(p,q)-.400 for p,q in same(pads))
gaps['via to via copper']=min(D(p,q)-.450 for p,q in same(vias))
gaps['drill edge to drill edge']=min(D(p,q)-.200 for p,q in same(vias))
gaps['front pad to via, including linked']=min(D(p,q)-.425 for p in pads.values() for q in vias.values())
gaps['rear pad to via, including linked']=min(rect(p,q,.175,.175)-.225 for p in lands.values() for q in vias.values())
gaps['rear pad to unrelated via']=min(rect(p,q,.175,.175)-.225 for p,q in across(lands,vias))
gaps['rear pad to pad']=min(rect(p,q,.35,.35) for p,q in same(lands))
gaps['rear cap body to body']=min(rect((a['x'],a['y']),(b['x'],b['y']),.30,.60) for a,b in itertools.combinations(caps,2))
for side_name,anchors,width in [('front',pads,.1016),('rear',lands,.20)]:
    links={k:(anchors[k],vias[k]) for k in anchors if k in vias}
    gaps[side_name+' stub to unrelated via']=min(pseg(q,p,v)-.225-width/2 for (p,v),q in across(links,vias))
    gaps[side_name+' stub to stub']=min(seg(*a,*b)-width for a,b in same(links))
    if side_name=='front':
        distance=lambda p,v,q:pseg(q,p,v)-.20
    else:
        # Vertical stub to square pad. Distance from square to closest centerline point.
        distance=lambda p,v,q:rect((p[0],max(min(p[1],v[1]),min(q[1],max(p[1],v[1])))),q,.175,.175)
    gaps[side_name+' stub to unrelated pad']=min(distance(p,v,q)-width/2 for (p,v),q in across(links,anchors))
assert min(gaps.values())>=.1016-1e-9 and gaps['drill edge to drill edge']>=.5-1e-9
obj=dict(vias=[dict(ball=k,x=x,y=y,bx=pads[k][0],by=pads[k][1]) for k,(x,y) in vias.items()],caps=caps)
(out/'geometry.json').write_text(json.dumps(obj,indent=2)+'\n')
msg=['Local VFBGA264 geometry study | mm | Top view | +Y down | clockwise degrees',
     '264 lands, 200 interior diagonal stubs, 200 unique through vias, 64 perimeter balls unassigned.',
     '10 bottom 0201 bodies and 20 short pad links to separate VDDCORE and GND vias.',
     'Front pad Ø0.400, stub 0.1016. Tented via Ø0.450/0.200, annular ring 0.125 nominal.',
     'Rear lands 0.350 square, centers 0.550 apart, stub 0.200. Body 0.600 x 0.300.',
     'Distances below are nominal edge separations before tolerance or process compensation.', '']
msg += [f'{key:44s}{value:.6f}' for key,value in gaps.items()]
msg += ['', 'PASS for modeled geometry only. No netlist, plane, antipad, stackup, mask registration,',
        'assembly tolerance, breakout beyond vias, impedance, delay, test or fabrication approval.']
(out/'report.txt').write_text('\n'.join(msg)+'\n')
print('\n'.join(msg))
