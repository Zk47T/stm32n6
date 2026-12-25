#!/usr/bin/env python3
"""Generate Rev 1 packaging review SVGs and checks from stack.json and placement.csv.
Use --pdf to render the same SVGs as two vector A3 pages with PyGObject, librsvg
and pycairo. No geometry is obtained from downloaded models.
"""
import argparse
import csv
import json
import math
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
S = json.loads((HERE / 'stack.json').read_text())
BOXES = S['boxes_xyz_min_max']
with (HERE.parent / 'placement.csv').open(newline='') as f:
    CSV = {r['ref']: r for r in csv.DictReader(f)}
X, Y, Z = S['case']['xyz']
wall = S['case']['wall_assumption']
MAIN, SAF, PWR, ETH, CAM = (BOXES[n] for n in
                           ('main', 'safety', 'power', 'ethernet_adapter', 'optics_carrier'))
mx, my, mz = MAIN[0]
A, B = S['j9'], S['j10']
R9, R10 = A['bend_radius_trial'], B['bend_radius_trial']
j9y, j9v = A['upper_y'], A['lower_y']
j9z, j9w = mz - A['mated_exit_height_max'], PWR[1][2] + A['mated_exit_height_max']
straight = A['straight_at_each_exit']
j10y, j10z = B['upper_yz']
j10v, j10w = B['lower_yz']
turn = B['tangent_y']
LINES = S['concept_lines_xyz']
PN = S['panel_reservations_xz']
DIA = S['panel_reservation_diameter']
INK, MUTED, RULE, BASE = '#122d3a', '#506774', '#c4d1d5', '#edf3f5'
M, MT = '#11685e', '#dcefe9'
E, ET = '#216393', '#dfedf7'
P, PT = '#9d5316', '#fcebd8'
Q, QT = '#6b4981', '#eee5f4'
F, FT = '#8d4551', '#f7e6e9'
DIM, WHITE, CHARCOAL = '#58717f', '#ffffff', '#2b434f'
OUTPUT = []


def coord(ref):
    r = CSV[ref]
    return (mx + float(r['x_mm']), my + float(r['y_mm']),
            float(r['width_mm']), float(r['depth_mm']))


def near(a, b):
    if abs(a-b) > 1e-5:
        raise ValueError(f'Coordinate mismatch {a} / {b}')


def geometry():
    # y,z arcs. Endpoints and tangents are exact before discretization.
    def arc(y, z, r, a, b):
        return [(y + r * math.cos(t), z + r * math.sin(t))
                for t in [math.radians(a + (b-a)*i/24) for i in range(25)]]
    wire = ([(j9y,j9z)] + arc(j9y+R9, j9z-straight, R9, 180, 270) +
            arc(j9v-R9, j9w+straight, R9, 90, 0) + [(j9v,j9w)])
    loop = ([(j10y, j10z)] + arc(turn, j10z-R10, R10, 90, 180) +
            arc(turn, j10w+R10, R10, 180, 270) + [(j10v, j10w)])
    return wire, loop


WIRE, LOOP = geometry()


USB = S['j2_service']
ux,uz = USB['axis_xz']
uw,uh,ud = USB['body_whd']
uf = USB['face_y']
travel = USB['insertion_travel']
ue = USB['exit_y_seated']
ur = USB['cable_diameter']/2
ul,ut = ux-uw/2, ux+uw/2
uy = uf-ud-travel
socket = USB['adapter_socket_width']
gx,gz = PN['ethernet']
jx,jy,jw,jd = coord('J4')
sx = LINES['ethernet_mdi'][-1][0]


def service_gaps(u=USB,adapter=ETH,port=gx,j10=B):
    # A conservative top-down sweep. No reliance on clearing the underside
    # plug in Z. The lead and backshell enter through an open lid, not a wall.
    x,z = u['axis_xz']
    width,height,depth = u['body_whd']
    left,right = x-width/2,x+width/2
    run,r = u['insertion_travel'],u['cable_diameter']/2
    y,exit_y = u['face_y'],u['exit_y_seated']
    edge = sx+u['adapter_socket_width']/2
    plug_left = j10['x']-coord('J10')[2]/2
    wire_left = j10['x']-j10['bundle_width_trial']/2
    return {
        'J2 drop-in body to inside of rear panel, Y': y-depth-run-wall,
        'J2 body to Ethernet adapter, X': left-adapter[1][0],
        'J2 body to M12-X reservation, X': left-port-DIA/2,
        'J2 body to J4 flex width reservation, X': left-jx-jw/2,
        'J2 body to adapter socket, X': left-edge,
        'J2 body to J10 plug width reservation, X': plug_left-right,
        'J2 body to J10 cable reservation, X': wire_left-right,
        'J2 lead to rear panel during insertion, Y': exit_y-run-r-wall,
        'J2 lead to adapter, X': x-r-adapter[1][0],
        'J2 lead to J10 plug width reservation, X': plug_left-x-r,
        'J2 lead to J10 cable reservation, X': wire_left-x-r,
        'Lead contained by plug along X': width/2-r,
        'Lead contained by plug fore and aft': min(y-exit_y,exit_y-y+depth)-r,
        'M12-X reservation to left inner wall, X': port-DIA/2-wall,
        'Adapter PCB to left inner wall, X': adapter[0][0]-wall,
        'J4 adapter socket to right PCB edge, X': adapter[1][0]-edge,
        'J4 adapter socket to left PCB edge, X': sx-u['adapter_socket_width']/2-adapter[0][0],
        'Comparison plug to Ethernet adapter only, X': x-u['comparison_width']/2-adapter[1][0],
    }


def require_service_gaps(gaps):
    for key,value in gaps.items():
        if value <= 1e-6:
            raise ValueError('USB clearance required: '+key)


def service_regressions():
    # Each altered input must be rejected by the same clearance guard.
    trials = [
        ('former adapter',service_gaps(adapter=[[8,17,24],[34,18.6,53]]),'J2 body to Ethernet adapter'),
        ('wide body',service_gaps(u=dict(USB,body_whd=[14,uh,ud])),'J2 body to J10 plug'),
        ('long insertion',service_gaps(u=dict(USB,insertion_travel=11)),'J2 drop-in body'),
        ('oversize J10 bundle',service_gaps(j10=dict(B,bundle_width_trial=21)),'J2 body to J10 cable'),
        ('oversize socket',service_gaps(u=dict(USB,adapter_socket_width=20)),'J2 body to adapter socket'),
        ('old port axis',service_gaps(port=21),'J2 body to M12-X'),
    ]
    for name,trial,reason in trials:
        try:
            require_service_gaps(trial)
        except ValueError as error:
            if reason in str(error):
                continue
            raise
        raise ValueError('Negative interference test unexpectedly accepted: '+name)
    return len(trials)


def checks():
    report = []
    def note(title, value):
        report.append(f'{title:<53} {value:7.3f} mm')
        if value < -1e-6:
            raise ValueError('Nominal package conflict: ' + title)
    for name, pair in BOXES.items():
        lo, hi = pair
        if not all(wall <= a < b <= ab-wall for a,b,ab in zip(lo,hi,(X,Y,Z))):
            raise ValueError('Board outside case: ' + name)
    # Reject intersecting nominal board volumes before adding connector profiles.
    for i, (name, (lo, hi)) in enumerate(BOXES.items()):
        for other, (low, high) in list(BOXES.items())[i+1:]:
            if all(min(b,d) > max(a,c) for a,b,c,d in zip(lo, hi, low, high)):
                raise ValueError('Overlapping board volumes: ' + name + ' / ' + other)
    near(MAIN[1][0]-mx, 76)
    near(MAIN[1][1]-my, 62)
    near(MAIN[1][2]-mz, 1.6)
    for ref, location in [('J4','ethernet_mdi'), ('J5','csi'), ('J6','led')]:
        x,y,w,d = coord(ref)
        near(x, LINES[location][0][0])
        near(y + (-d/2 if ref=='J4' else d/2 if ref=='J5' else 0), LINES[location][0][1])
    x,y,w,d = coord('J9')
    near(x,A['x'])
    near(y,j9y)
    x,y,w,d = coord('J10')
    near(x,B['x'])
    near(y-d/2,j10y)
    near(mz-float(CSV['J10']['height_mm'])/2,j10z)
    near(SAF[1][2]+float(CSV['J10']['height_mm'])/2,j10w)
    near(j9z-j9w,2*(R9+straight))
    for ref in ('J2','J4','J5','J6','J9','J10'):
        if CSV[ref]['assembly']!='FIT':
            raise ValueError('Assembly has changed: ' + ref)
    if CSV['J9']['face']!='B' or CSV['J10']['face']!='B' or CSV['J10']['type']!='side12':
        raise ValueError('Review the interconnect')
    note('J9 lower header to left Power board edge',
         A['x']-float(CSV['J9']['width_mm'])/2-PWR[0][0])
    note('Nominal Power standoff', PWR[0][2]-wall)
    note('Nominal Safety standoff', SAF[0][2]-wall)
    note('Main support posts above ledge', mz-S['ledge_z'][1])
    note('Ledge outside J9-nearest post', S['main_mount_centers_xy'][1][0] -
         S['post_radius'] - S['ledge_x'][1][0])
    note('Power to Safety board-edge spacing in plan', PWR[0][0]-SAF[1][0])
    note('Face gap from Main to Power', mz-PWR[1][2])
    note('Face gap from Main to Safety', mz-SAF[1][2])
    note('Main top face to inner lid', Z-wall-MAIN[1][2])
    note('J9 free Z between housing exits', j9z-j9w)
    note('J9 straight Y between bends', j9v-j9y-2*R9)
    note('J9 axial straight at each exit', (j9z-j9w-2*R9)/2)
    if straight <= 0:
        raise ValueError('Insufficient J9 space for an axial straight section')
    note('Power panel margin below 1.5 mm trial features', PWR[0][2]-wall-1.5)
    note('J9 centerline to field IN crossing in Z', j9w + straight + R9 -
         LINES['field_io_in_to_safety'][-1][2])
    note('J9 model centerline outside housings', j9v-j9y-2*R9+math.pi*R9+2*straight)
    note('J9 access to rear right ledge along X', S['ledge_x'][1][0]-A['access_xy'][1][0])
    note('J10 central vertical tangent', j10z-j10w-2*R10)
    note('J10 loop to inner rear wall, with bundle thickness',
         turn-R10-B['bundle_thickness_trial']/2-wall)
    note('J10 model centerline between header faces',
         j10y+j10v-2*turn+j10z-j10w-2*R10+math.pi*R10)
    note('J10 to Ethernet adapter, transverse edge gap', B['x']-w/2-ETH[1][0])
    note('J10 to right M12 columns, transverse edge gap',
         PN['io_out'][0]-DIA/2-B['x']-w/2)
    note('J10 to Safety right PCB edge at header', SAF[1][0]-B['x']-w/2)
    note('J4 to adapter face, Y span only', LINES['ethernet_mdi'][0][1]-ETH[1][1])
    note('J5 to optics face, Y span only', CAM[0][1]-LINES['csi'][0][1])
    note('Right M12 reservation-to-reservation gap',
         math.dist(PN['power_and_io_in'], PN['io_out'])-DIA)
    note('Minimum M12 reservation to inner wall', min(
        min(x-wall, X-wall-x, z-wall, Z-wall-z)-DIA/2 for x,z in PN.values()))
    x,y,w,d = coord('J2')
    near(ux,x)
    near(uf,y-d/2)
    near(LINES['ethernet_mdi'][-1][1],ETH[1][1])
    near(sx,jx)
    near(gx,(ETH[0][0]+ETH[1][0])/2)
    if CSV['J2']['face']!='T' or not MAIN[1][2] < uz < MAIN[1][2]+float(CSV['J2']['height_mm']):
        raise ValueError('Check USB axis against top-mounted J2')
    gaps=service_gaps()
    require_service_gaps(gaps)
    for title,value in gaps.items():
        note(title,value)
    rejected=service_regressions()
    for x,y in S['main_mount_centers_xy']:
        near(abs(mx+38-x),34.4)
        near(abs(my+31-y),27.4)
    out = ['TnK  /  REV 1  /  PROPOSED ENVELOPES AND CABLE CENTERLINES', '',
           'All section dimensions are nominal. Negative clearances stop the geometry build.',
           'J2 service requires lid removal. Lower the plug inside the rear wall, then slide toward Main.',
           'Ethernet stays fitted. Check the actual up-exit tool, shell, latch and cable tolerances.',
           'The J10 plug reservation uses header width. The 14 mm comparison fails this J10 screen.', ''] + report + [
           '',f'{rejected} adverse variants rejected (adapter, wide plug, travel, J10 bundle, socket, M12 axis).',
           '', 'This screen checks selected board windows and centerlines only.',
           'No tolerance stack, connector-body fit, bend approval, electrical sign-off,',
           'mechanical strength, thermal, ingress or safety validation is implied.']
    (HERE/'checks.txt').write_text('\n'.join(out)+'\n')


def f(n):
    return f'{n:.3f}'.rstrip('0').rstrip('.')


def add(s):
    OUTPUT.append(s)


def rect(x,y,w,h,fill='none',stroke='none',lw=1.5,r=0,dash=''):
    add(f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="{r}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="{lw}"' +
        (f' stroke-dasharray="{dash}"' if dash else '') + '/>')


def line(pts,c=RULE,w=1.5,dash=''):
    add('<polyline points="'+' '.join(f'{f(x)},{f(y)}' for x,y in pts)+
        f'" fill="none" stroke="{c}" stroke-width="{w}" stroke-linejoin="round" '
        'stroke-linecap="round"'+(f' stroke-dasharray="{dash}"' if dash else '')+'/>')

def circle(x,y,r,fill='none',stroke='none',w=1):
    add(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="{fill}" stroke="{stroke}" stroke-width="{w}"/>')


def text(x,y,t,size=16,c=INK,bold=False,anchor='start',rot=0):
    add(f'<text x="{f(x)}" y="{f(y)}" text-anchor="{anchor}" font-family="Lato, sans-serif" '
        f'font-size="{size}" font-weight="{700 if bold else 400}" fill="{c}"' +
        (f' transform="rotate({rot} {f(x)} {f(y)})"' if rot else '') + f'>{escape(t)}</text>')


def body(x,y,rows,size=17,dy=24,c=MUTED):
    for i,row in enumerate(rows):
        text(x,y+i*dy,row,size,c)


def hdim(x1,x2,y,t,projection=None):
    for x in (x1,x2):
        if projection is not None:line([(x,projection),(x,y)],RULE,1.2)
        line([(x-4,y+5),(x+4,y-5)],DIM,1.5)
    line([(x1,y),(x2,y)],DIM,1.2)
    text((x1+x2)/2,y-7,t,16,DIM,True,'middle')


def vdim(x,y1,y2,t,projection=None):
    for y in (y1,y2):
        if projection is not None:line([(projection,y),(x,y)],RULE,1.2)
        line([(x-4,y+5),(x+4,y-5)],DIM,1.5)
    line([(x,y1),(x,y2)],DIM,1.2)
    text(x-8,(y1+y2)/2,t,16,DIM,True,'middle',-90)


def title(n,main,sub):
    OUTPUT.clear()
    add('<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 1680 1188">')
    add(f'<title>{escape(main)}</title>')
    rect(0,0,1680,1188,WHITE)
    text(56,43,'TnK    /    STM32N657       •       REV 1',18,M,True)
    text(1624,43,f'PACKAGING STUDY      /      0{n} OF 02',16,MUTED,True,'end')
    line([(56,60),(1624,60)])
    text(56,112,main,40,INK,True)
    text(56,147,sub,20,MUTED)
    line([(56,1119),(1624,1119)])
    text(56,1153,'A3   /   mm     •     X right, Y toward optics, Z up     •     Outer case datum at left, rear and floor',16,MUTED,True)
    text(1624,1153,'PROPOSAL ONLY     /     DO NOT FABRICATE',16,P,True,'end')


def save(stem):
    add('</svg>')
    (HERE/(stem+'.svg')).write_text('\n'.join(OUTPUT)+'\n',encoding='utf-8')


def header(x,y,n,t):
    text(x,y,n,18,M,True)
    text(x+46,y,t,23,INK,True)


def case(x,y,w,h,s):
    rect(x,y,w*s,h*s,BASE,INK,2.3,5)
    rect(x+wall*s,y+wall*s,(w-2*wall)*s,(h-2*wall)*s,WHITE,'#9db0b8',1.4,2)


def xy_plan(lower):
    x0,y0,s=112,268,6.3
    def Xp(x):return x0+x*s
    def Yp(y):return y0+y*s
    def box(x,y,w,h,fill,c='none',lw=1.5,dash=''):
        rect(Xp(x),Yp(y),w*s,h*s,fill,c,lw,2,dash)
    def ctr(x,y,t,c=INK,sz=16):
        text(Xp(x),Yp(y)+sz*.35,t,sz,c,True,'middle')
    def route(pts,c,width=5,dash=''):
        line([(Xp(x),Yp(y)) for x,y,*_ in pts],c,width,dash)
    def board(b,fill,c,dash=''):
        (x,y,_),(u,v,_)=b
        box(x,y,u-x,v-y,fill,c,2.2,dash)
    def part(ref,c,hidden=False):
        x,y,w,h=coord(ref)
        box(x-w/2,y-h/2,w,h,WHITE if hidden else c,c,2,'4 3' if hidden else '')
        ctr(x,y,ref,c if hidden else WHITE,14)
    hd=Xp(100)
    case(x0,y0,100,120,s)
    hdim(x0,hd,y0-23,'100',y0)
    vdim(x0-30,y0,Yp(120),'120',x0)
    for x in (gx,81):
        box(x-DIA/2,0,DIA,16,ET if x==gx else BASE,E if x==gx else DIM)
    ctr(gx,6.8,'M12-X',E,17)
    ctr(gx,10.5,'1 Gb/s',E,15)
    ctr(81,6.8,'M12 × 2',CHARCOAL,17)
    ctr(81,10.5,'IN  /  OUT',CHARCOAL,15)
    ctr(50,5.5,'REAR',MUTED)
    board(ETH,ET,E)
    board(CAM,MT,M)
    box(39,97.6,22,18,BASE,DIM)
    for i in (101,103,105,112,114):
        route([(39,i),(61,i)],DIM,1.4)
    ctr(50,108.7,'LENS',INK,15)
    ctr(69.4,94,'OPTICS CARRIER',M,14)
    if lower:
        board(SAF,QT,Q)
        board(PWR,PT,P)
        board(MAIN,'none',M,'8 6')
        for x,y in S['main_mount_centers_xy']:
            circle(Xp(x),Yp(y),3.1*s,WHITE,M,1.2)
            circle(Xp(x),Yp(y),1.35*s,BASE,M,1.2)
        for key in ['field_io_in_to_safety','field_io_out_to_safety','field_in_to_power','power_to_safety']:
            seg=LINES[key]; c=F if 'io_' in key else P
            route(seg,WHITE,8)
            route(seg,c,4,'7 4' if 'io_' in key else '')
            for x,y,z in seg[-1:]:
                circle(Xp(x),Yp(y),5,c,WHITE,1.3)
        # Upper and lower Power connectors, separated in Y.
        box(67,32.2,10,8,'none',P,1.4,'4 3')
        route([(72,36.7),(72,66.7)],WHITE,11)
        route([(72,36.7),(72,66.7)],P,6)
        for a in (36.7,66.7):box(68.15,a-3.1,7.7,6.2,P)
        ctr(72,36.7,'J9',WHITE,14)
        ctr(72,66.7,'5 V',WHITE,13)
        for dx in (-7,-4.5,-2,2,4.5,7):route([(B['x']+dx,9),(B['x']+dx,29)],Q,2.2)
        box(42.525,25.8,18.45,5.4,Q)
        ctr(51.75,28.5,'SAFETY',WHITE,14)
        ctr(37.65,17,'J10',Q,15)
        route([(40.5,17),(44.75,17)],Q,1.2)
        ctr(32.5,46,'SAFETY',Q,23)
        ctr(32.5,51,'57 × 66',Q,18)
        ctr(32.5,59,'TMS570LS3137',Q,17)
        ctr(32.5,63.4,'OSSD  /  EDM  /  inputs',Q,16)
        ctr(79.65,60.4,'POWER',P,13)
        ctr(79.65,64.1,'28 × 66',P,13)
        ctr(39,78,'Separate Safety supply',P,16)
        ctr(35,87,'Main projection',M,15)
        ctr(gx,21,'Adapter',E,13)
    else:
        board(SAF,WHITE,Q,'7 5')
        board(PWR,WHITE,P,'7 5')
        board(MAIN,MT,M)
        # Preserve exact Main placement and reserve DNP by outline only.
        for ref,r in CSV.items():
            if r['face']!='T' or r['type']=='stake' or ref.startswith('J'):continue
            x,y,w,h=coord(ref)
            state=r['assembly']
            if state=='DNP':
                if ref=='U5':box(x-w/2,y-h/2,w,h,'none','#769f96',1.5,'5 4')
                continue
            if state=='GUIDE':
                circle(Xp(x),Yp(y),w/2*s,WHITE,M)
            else:box(x-w/2,y-h/2,w,h,'#90b9af')
        for x,y in S['main_mount_centers_xy']:
            circle(Xp(x),Yp(y),3.1*s,'none',M,1.3)
            circle(Xp(x),Yp(y),1.35*s,WHITE,M,1.3)
        for ref,clr in [('J4',E),('J2',CHARCOAL),('J3',CHARCOAL),('J5',M),('J6',M),('U1',M),('U2',M),('U3',M),('U4',E)]:
            part(ref,clr)
        part('J9',P,True)
        box(sx-socket/2,ETH[1][1],socket,1.0,ET,E,1.4)
        for m in (-3,-1,1,3):route([(sx+m,18.6),(jx+m,28.9)],E,3.5)
        # The service body moves wholly inside the housing, from the open top.
        box(ul,uy,uw,ud+travel,'none',F,1.8,'5 3')
        box(ul,uf-ud,uw,ud,FT,F,1.6)
        circle(Xp(ux),Yp(ue),ur*s,WHITE,F,1.7)
        route([(ux,ue-travel),(ux,ue)],F,2.3)
        route([(ux-1.1,ue-1.5),(ux,ue),(ux+1.1,ue-1.5)],F,2.3)
        ctr(ux,22.1,'USB',F,14)
        ctr(54.4,11.6,'Lid off',F,16)
        ctr(54.4,15.6,'Drop in first',F,15)
        ctr(54.4,19.6,f'Slide {travel} mm',F,15)
        ctr(54.4,23.6,'toward J2',F,15)
        for m in (-4,-2,0,2,4):route([(38.6+m,88.93),(38.6+m,96)],M,1.8)
        route(LINES['led'],M,4)
        route([(13.25,77.7),(25.15,77.7),(25.15,89.1),(15,89.1),
               (15,82.8),(13.25,82.8),(13.25,77.7)],CHARCOAL,1.4,'4 2')
        for i in range(5):
            for j in (-1,1):
                circle(Xp(19.8+(i-2)*1.27),Yp(80.6+j*.635),2.45,CHARCOAL)
        for i in range(4):circle(Xp(19.8+(i-1.5)*1.64),Yp(86.4),3,CHARCOAL)
        ctr(19.5,72.2,'J7 / J8',CHARCOAL,14)
        ctr(24.25,65.55,'DNP',MUTED,14)
        ctr(9.7,22.6,'MDI',E,14)
        route([(13,22.6),(17,22.6)],E,1.2)
        ctr(48,74.7,'MAIN    76 × 62',M,19)
        ctr(72,42.6,'below',P,13)
    hdim(Xp(8),Xp(84),Yp(120)+32,'Main 76')
    vdim(Xp(100)+31,Yp(28),Yp(90),'Main 62')
    text(x0,Yp(120)+64,'Lower tier and rear ports are proposed envelopes.' if lower else
         f'J2 service body {uw:g} × {uh:g} × {ud:g}. Keep the rear wall in place.',17,MUTED)


def side():
    a,b,k=858,268,6.05
    def u(y):return a+y*k
    def v(z):return b+(60-z)*k
    def box(y,z,dy,dz,color,stroke='none'):
        rect(u(y),v(z+dz),dy*k,dz*k,color,stroke,1.4)
    def path(yz,color,width=4):
        line([(u(y),v(z)) for y,z in yz],color,width)
    def lab(y,z,msg,color=INK,size=15):
        text(u(y),v(z)+size*.32,msg,size,color,True,'middle')
    case(a,b,120,60,k)
    hdim(a,u(120),b-23,'120',b)
    vdim(u(120)+33,b,v(0),'60',u(120))
    # Multiple X stations projected on the YZ plane.
    box(0,27,17,24,ET,E)
    box(17,24,1.6,29,E)
    lab(8.7,42,'M12',E,16)
    lab(8.7,38,'+ MAG',E,15)
    box(96,10,1.6,40,M)
    box(97.6,19,18,22,BASE,DIM)
    for y in [100,102,104,112,114]:path([(y,19),(y,41)],DIM,1.1)
    lab(108,30,'Lens',INK)
    box(25,9,66,1.6,Q)
    box(25,5,66,1.6,P)
    box(28,39.4,62,1.6,M)
    for y in (31.6,86.4):
        box(y-2.5,32.4,5,7,'#acbec5')
        box(y-4.6,31,9,1.4,'#819ba6')
    for y in (30,86):
        box(y-2,2,4,7,'#acbec5')
    box(28.9,41,6.2,2.5,E)
    box(82.05,41,5.76,2.05,M)
    box(83.325,41,4.95,4.2,M)
    box(51.8,41,14,1,M)
    path([(18.6,42.25),(28.9,42.25)],E)
    path([(88.93,42.2),(96,42.2)],M,3)
    path([(85.8,45.2),(85.8,48.3),(96,47)],M,3)
    box(j9y-3.1,j9z,6.2,8.05,P)
    box(j9v-3.1,6.6,6.2,8.05,P)
    path(WIRE,WHITE,8)
    path(WIRE,P,4.7)
    box(28.8,35.15,5.4,4.25,Q)
    box(25.8,10.6,5.4,4.25,Q)
    # The Ethernet housing and Safety cable are laterally separated, see plan.
    path(LOOP,WHITE,8)
    path(LOOP,Q,4.7)
    lab(57,50,'Main',M,19)
    lab(55,45.9,'Z 39.4 to 41.0',M,15)
    lab(47,13.7,'Safety    /    Z 9 to 10.6',Q,15)
    lab(107,6.5,'Power',P,16)
    lab(107,10.2,'Z 5 to 6.6',P,14)
    path([(91,5.8),(99,5.8)],P,1.5)
    lab(53,29,'J9    5 V',P,17)
    lab(20.8,23,'J10',Q,17)
    lab(22.7,19.6,'Safety',Q,15)
    lab(25.3,46.8,'J4',E)
    lab(84.5,52.1,'J5 / J6',M)
    vdim(u(80),v(39.4),v(10.6),'28.8 gap')
    vdim(u(108),v(58),v(41),'17')
    path([(106,41),(111,41)],DIM,1)
    text(a,v(0)+31,'Projection combines several X positions. The J10 loop and M12-X are in separate lanes.',16,MUTED)


def rear():
    a,b,k=858,770,4.8
    case(a,b,100,60,k)
    for ref,(x,z) in PN.items():
        cx,cy=a+x*k,b+(60-z)*k
        clr=E if ref=='ethernet' else P if ref=='power_and_io_in' else F
        fill=ET if ref=='ethernet' else PT if ref=='power_and_io_in' else FT
        circle(cx,cy,DIA*k/2,fill,clr,2)
        circle(cx,cy,k*6,'none',clr,1.3)
        text(cx,cy+5,{'ethernet':'GbE','power_and_io_in':'IN','io_out':'OUT'}[ref],16,clr,True,'middle')
    text(a+k*47,b+k*33,'X →',17,MUTED,True,'middle')
    text(a+k*47,b+k*26,'Z ↑',17,MUTED,True,'middle')
    text(a+k*47,b+k*11,'No rear USB port',15,F,True,'middle')
    text(a+k*47,b+k*54,'Inside view',15,MUTED,True,'middle')
    u=a+100*k+30
    text(u,b+16,'Axes in X, Z',18,INK,True)
    for i,(t,c) in enumerate([(f'GbE      {gx:g}, {gz:g}',E),('IN          81, 17',P),('OUT     81, 43',F)]):
        text(u,b+51+i*26,t,17,c,True)
    body(u,b+148,['Ø24 reserved per port.','Only 2 mm between','the right-hand zones.','Check nuts, tooling,','seals and plug boots.'],17,23)
    text(a,b+60*k+32,'Slide 2 shows three ports. Slide 1 shows two and includes RS485. Confirm before cutting.',16,MUTED)


def detail(n):
    # YZ sections at centerline X = 72 or X = 51.75.
    power=n==9
    k=8.4 if power else 8.9
    a,b=864,268 if power else 691
    origin=28 if power else 0
    def u(y):return a+k*(y-origin)
    def v(z):return b+k*(43-z)
    def box(y,z,h,t,c):rect(u(y),v(z+t),k*h,t*k,c)
    def desc(y,z,msg,clr=INK,sz=15):text(u(y),v(z)+sz*.3,msg,sz,clr,True,'middle')
    def path(yz,color,w=6):line([(u(y),v(z)) for y,z in yz],color,w)
    if power:
        box(28,39.4,48,1.6,M)
        box(28,5,48,1.6,P)
        box(j9y-3.1,j9z,6.2,8.05,P)
        box(j9v-3.1,6.6,6.2,8.05,P)
        path(WIRE,PT,17)
        path(WIRE,P)
        desc(58,36,'Main underside',M,17)
        desc(42,10.3,'Power top',P,17)
        hdim(u(j9y),u(j9v),v(4)+24,'30.0 offset')
        vdim(u(72),v(j9z),v(j9w),'16.7',u(69.8))
        desc(37,20.8,'R6.35',P)
        desc(54,18,'17.3 straight',P)
        text(1301,b+19,'Power sits 4 mm lower',20,P,True)
        body(1301,b+55,['32.8 mm face gap, less two','8.05 mm housings, leaves','16.7 mm between wire exits.'],17,24)
        body(1301,b+147,['Each end has a 2 mm straight','before its R6.35 bend. Confirm','crimp relief and wire radius. Allow','3 mm standoffs below Power.'],17,24)
        text(1301,b+268,'41.25 mm outside housings',17,INK,True)
        text(1301,b+296,'Confirm cut length with supplier.',16,MUTED)
    else:
        box(0,7,2,36,BASE)
        box(28,39.4,16,1.6,M)
        box(25,9,19,1.6,Q)
        box(j10y,35.15,5.4,4.25,Q)
        box(j10v,10.6,5.4,4.25,Q)
        box(28.15,41,14.8,2,CHARCOAL)
        path(LOOP,QT,k*B['bundle_thickness_trial'])
        path(LOOP,Q,4)
        desc(22.1,41.8,'J3 microSD',CHARCOAL,15)
        path([(26.6,41.8),(28.15,41.8)],CHARCOAL,1.5)
        desc(38,33,'Main',M,16)
        desc(37,16,'Safety',Q,16)
        desc(17,30,'R9',Q)
        desc(17,20,'R9',Q)
        vdim(u(26),v(j10z),v(j10w),'24.55')
        hdim(u(2),u(7.75),v(8)+18,'5.75')
        text(1301,b+11,'Rear-facing harness',20,Q,True)
        body(1301,b+48,['Side-entry JST GH headers align','on X = 51.75. Allow 18 × 2.5 mm','for the illustrative wire bundle.'],17,24)
        body(1301,b+140,['Check both plugs, latches and','pull relief at the tangent points.','Load the card and mate the cable','before fitting the rear panel.'],17,24)
        text(1301,b+262,'53.42 mm between faces',17,INK,True)
        text(1301,b+290,'Includes both plug regions.',16,MUTED)


def service_sheet():
    """Separate service detail, using the same datums as the two assembly sheets."""
    OUTPUT.clear()
    add('<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 1680 1188">')
    add('<title>Rev 1 · J2 service motion inside the open enclosure</title>')
    rect(0,0,1680,1188,WHITE)
    text(56,43,'TnK    /    STM32N657       •       REV 1',18,M,True)
    text(1624,43,'SERVICE DETAIL      /      J2',16,MUTED,True,'end')
    line([(56,60),(1624,60)])
    text(56,112,'USB service with Ethernet installed',40,INK,True)
    text(56,150,'Disconnect power and remove the lid. Lower the plug inside the rear wall, then slide it toward Main. Keep the rear panel intact.',20,MUTED)
    header(56,207,'01','Top view    /    Rear portion of enclosure')
    header(1060,207,'02',f'Section at X = {ux:g}    /    Lid off')
    k=14.85
    def x(t):return 62+k*t
    def y(t):return 254+k*t
    def mark(a,b,t,c=INK,sz=17):
        text(x(a),y(b)+sz*.32,t,sz,c,True,'middle')
    def shape(a,b,h,d,fill,stroke,w=1.65,dash=''):
        rect(x(a),y(b),h*k,d*k,fill,stroke,w,1.6,dash)
    # Project the swept area and connector-width reservations independently.
    shape(0,0,64,wall,BASE,INK)
    shape(0,wall,wall,34.8,BASE,INK)
    mark(34,1,'REAR WALL    /    2 mm',INK,16)
    shape(gx-DIA/2,wall,DIA,16-wall,ET,E)
    mark(gx,6,'M12-X    /    1 Gbit/s',E,20)
    mark(gx,9.2,f'Axis X {gx:g}    Z {gz:g}',E)
    mark(gx,12.6,'Integrated magnetics',E)
    shape(ETH[0][0],ETH[0][1],ETH[1][0]-ETH[0][0],ETH[1][1]-ETH[0][1],E,E)
    mark(10,17.74,'Port PCB',WHITE,14)
    shape(sx-socket/2,ETH[1][1],socket,1.2,ET,E)
    for off in (-3,-1,1,3):
        line([(x(sx+off),y(19.8)),(x(jx+off),y(28.9))],E,3)
    shape(jx-jw/2,19.8,jw,28.9-19.8,'none',E,1.2,'6 4')
    mark(9,22.1,'J4 flex',E)
    mark(9,24.2,'4 pairs',E,16)
    line([(x(11.8),y(22.1)),(x(15.2),y(22.1))],E,1.4)
    # The J10 width proxy uses the board header, with an independent cable envelope.
    bx=B['x']; bw=B['bundle_width_trial']; pw=coord('J10')[2]
    cable_y=turn-R10-B['bundle_thickness_trial']/2
    shape(bx-bw/2,cable_y,bw,turn-cable_y,QT,Q,1.6,'6 5')
    shape(bx-pw/2,turn,pw,j10y-turn,QT,Q,1.6,'6 5')
    mark(bx,11.8,'J10 wires',Q,19)
    mark(bx,14.45,f'{bw:g} wide',Q)
    mark(bx,21.7,'Plug allowance',Q,18)
    mark(bx,24.2,f'{pw:g} wide',Q)
    mark(bx,26.4,'Verify latch',Q,15)
    # Body at seated position and swept volume during insertion.
    shape(ul,uy,uw,ud+travel,'none',F,2,'7 5')
    shape(ul,uf-ud,uw,ud,FT,F,2)
    for yy in (ue-travel,ue):
        circle(x(ux),y(yy),ur*k,WHITE,F,2)
    line([(x(ux),y(ue-travel)),(x(ux),y(ue))],F,3.2)
    line([(x(ux-1),y(ue-1.3)),(x(ux),y(ue)),(x(ux+1),y(ue-1.3))],F,3.2)
    mark(ux,5.2,'DROP',F,15)
    mark(ux,21.65,f'+Y    {travel:g} mm',F,19)
    mark(ux,24,'SLIDE',F,15)
    shape(mx,my,56,8.8,MT,M)
    for ref,c in [('J4',E),('J2',F),('J10',Q)]:
        px,py,w,d=coord(ref)
        shape(px-w/2,py-d/2,w,d,c,c)
        mark(px,py,ref+'    /    below' if ref=='J10' else ref,WHITE,18)
    mark(11.5,32,'Main',M)
    # Section through J2, with open top. Horizontal dimensions are Y.
    h=15.0
    def fy(t):return 1064+h*t
    def fz(t):return 254+h*(68-t)
    def wallbox(a,z,w,t,fill,stroke,dash=''):
        rect(fy(a),fz(z+t),w*h,t*h,fill,stroke,1.65,0,dash)
    def label(a,z,t,c=INK,sz=16):
        text(fy(a),fz(z)+sz*.31,t,sz,c,True,'middle')
    wallbox(0,32,wall,28,BASE,INK)
    text(fy(1)+5,fz(45),'REAR WALL',14,INK,True,'middle',-90)
    line([(fy(wall),fz(60)),(fy(36),fz(60))],DIM,1.45,'8 6')
    label(28,62.3,'Lid removed',MUTED,17)
    wallbox(my,MAIN[0][2],8,1.6,M,M)
    wallbox(uf,MAIN[1][2],coord('J2')[3],float(CSV['J2']['height_mm']),CHARCOAL,CHARCOAL)
    label(31,uz,'J2',WHITE,17)
    label(32,37.2,'Main',M,17)
    wallbox(uy,uz-uh/2,ud,uh,'none',F,'6 4')
    wallbox(uf-ud,uz-uh/2,ud,uh,FT,F)
    wallbox(ue-ur,uz+uh/2,2*ur,66-uz-uh/2,FT,F)
    label(26.5,55.8,f'Ø{2*ur:g} lead',F,17)
    label(26.5,53.5,'Upward exit',F,16)
    line([(fy(ue+ur),fz(55)),(fy(22),fz(55))],F,1.5)
    line([(fy(ue-travel),fz(65)),(fy(ue-travel),fz(47.2))],F,3)
    line([(fy(ue-travel-1),fz(48.6)),(fy(ue-travel),fz(47.2)),(fy(ue-travel+1),fz(48.6))],F,3)
    label(8.9,66.5,'1    Lower',F,16)
    line([(fy(ue-travel),fz(uz)),(fy(ue),fz(uz))],F,3)
    line([(fy(ue-1.3),fz(uz+1)),(fy(ue),fz(uz)),(fy(ue-1.3),fz(uz-1))],F,3)
    label(21.3,uz,'2    Slide',F,16)
    hdim(fy(uy),fy(uf-ud),fz(36),f'{travel:g} travel')
    text(fy(3.2),805,f'Trial body    {uw:g} wide  ×  {uh:g} high  ×  {ud:g} deep',18,INK,True)
    line([(56,840),(1624,840)])
    gaps=service_gaps()
    def table(xx,title,pairs):
        text(xx,885,title,22,INK,True)
        for i,(name,key) in enumerate(pairs):
            text(xx,928+34*i,name,18,MUTED)
            text(xx+425,928+34*i,f'{gaps[key]:.3f}',18,M,True,'end')
    table(56,'Left side   /   X gaps',[
        ('Ethernet PCB','J2 body to Ethernet adapter, X'),
        ('M12-X envelope','J2 body to M12-X reservation, X'),
        ('J4 flex corridor','J2 body to J4 flex width reservation, X'),
        ('J4 socket on adapter','J2 body to adapter socket, X')])
    table(560,'Right and rear   /   X or Y gaps',[
        ('J10 plug width allowance','J2 body to J10 plug width reservation, X'),
        ('J10 cable allowance','J2 body to J10 cable reservation, X'),
        ('Plug to inner rear wall','J2 drop-in body to inside of rear panel, Y'),
        ('Lead to inner rear wall','J2 lead to rear panel during insertion, Y')])
    text(1060,885,'Before freezing the enclosure',22,INK,True)
    body(1060,927,['The 14 mm comparison plug clears the adapter by 1 mm.',
                    'It fails the J10 width check. Use the slim service tool.',
                    'Measure the actual nose, overmold and latch tolerances.',
                    'Remove the lead before refitting and sealing the lid.'],18,34)
    line([(56,1080),(1624,1080)])
    text(56,1123,'Nominal dimensions in mm    /    Projected service envelopes only    /    No rear USB cutout',18,MUTED,True)
    text(1624,1123,'REVIEW ONLY',18,P,True,'end')
    save('usb-service')


def pages():
    title(1,'How the three boards fit together',
          'Ethernet stays fitted. Remove the lid for J2 service. Lower the up-exit plug inside the rear wall, then slide it toward Main.')
    header(56,201,'01','Main overlay    /    XY')
    xy_plan(False)
    header(850,201,'02','Side projection    /    YZ')
    side()
    header(850,734,'03','Rear panel reservations    /    XZ')
    rear()
    save('assembly')
    title(2,'Where the harnesses go',
          'Main receives 5 V at J9. Safety has its own supply and owns the field I/O. Solid paths show power or internal signals. Dashed red paths show proposed I/O.')
    header(56,201,'04','Lower tier    /    Main lifted')
    xy_plan(True)
    header(850,201,'05','J9 power harness    /    X = 72')
    detail(9)
    line([(850,632),(1624,632)])
    header(850,666,'06','J10 Safety loop    /    X = 51.75')
    detail(10)
    text(851,1089,'All centerlines and envelopes are proposals. Check radius, exit length, cable travel and heat.',16,MUTED)
    save('harnesses')
    service_sheet()


def pdf():
    import cairo
    import gi
    gi.require_version('Rsvg','2.0')
    from gi.repository import Rsvg
    w,h=420*72/25.4,297*72/25.4
    target=cairo.PDFSurface(str(HERE/'TNK-Rev1-stack.pdf'),w,h)
    target.set_metadata(cairo.PDF_METADATA_TITLE,'TnK Rev 1 | PCB stack and harness review')
    viewport=Rsvg.Rectangle()
    viewport.x=viewport.y=0
    viewport.width,viewport.height=w,h
    ctx=cairo.Context(target)
    for stem in ('assembly','harnesses'):
        handle=Rsvg.Handle.new_from_file(str(HERE/(stem+'.svg')))
        handle.render_document(ctx,viewport)
        ctx.show_page()
    target.finish()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pdf',action='store_true',help='also build the two-page A3 PDF')
    args=parser.parse_args()
    checks()
    pages()
    if args.pdf:
        pdf()
