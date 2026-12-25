#!/usr/bin/env python3
"""Native KiCad 10 coordination drawing. All projections in mm, 1:1.
Run with --check to reload and compare to the Main placement PCB using pcbnew.
Run with --svg /tmp/proof.svg to make an independent KiCad plot.
"""
from pathlib import Path
import argparse
import json
import math
import subprocess
import tempfile
import shutil
import sys
import uuid
sys.dont_write_bytecode = True
import stack as s

HERE = Path(__file__).resolve().parent
OUTPUT = HERE / 'TNK-Rev1-stack.kicad_pcb'
NAMES = ['Housing', 'Main', 'Safety', 'Power', 'Dimensions',
         'Port carriers', 'Signal paths', 'Clearance', 'Review notes']
C, M, S, P, D, E, W, K, N = range(1, 10)
TOP, LOW = (24, 59), (154, 59)
SIDE, REAR = (281, 54), (291, 133)
OPS = []
CHECKS = {}
GROUPS = {}


def uid(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, 'tnk.stack.review/' + name))


def pair(x, y):
    return f'{x:.6f} {y:.6f}'


def graphic(layer, item, group=''):
    ident = uid(f'{len(OPS)}-{item}')
    OPS.append(f' ({item} (layer "User.{layer}") (uuid "{ident}"))')
    if group:
        GROUPS.setdefault(group, []).append(ident)
    return ident


def width(w, dash=False):
    return f'(stroke (width {w:.3f}) (type {"dash" if dash else "solid"}))'


class View:
    def __init__(self, origin=(0, 0)):
        self.x, self.y = origin

    def xy(self, x, y):
        return pair(x+self.x, y+self.y)

    def line(self, a, b, layer=D, w=.15, dash=False, g=''):
        graphic(layer, f'gr_line (start {self.xy(*a)}) (end {self.xy(*b)}) {width(w,dash)}', g)

    def path(self, pts, layer=W, w=.2, dash=False, g=''):
        for a,b in zip(pts,pts[1:]):
            self.line(a,b,layer,w,dash,g)

    def rect(self, x, y, x2, y2, layer=C, w=.17, dash=False, g=''):
        return graphic(layer, f'gr_rect (start {self.xy(x,y)}) (end {self.xy(x2,y2)}) '
                       f'{width(w,dash)} (fill no)',g)

    def circle(self, x, y, r, layer=C, w=.15, g=''):
        return graphic(layer, f'gr_circle (center {self.xy(x,y)}) (end {self.xy(x+r,y)}) '
                       f'{width(w)} (fill no)',g)

    def label(self, x, y, t, size=1.55, layer=N, left=False, angle=0, bold=False, g=''):
        align='(justify left)' if left else ''
        graphic(layer, f'gr_text {json.dumps(t,ensure_ascii=False)} (at {self.xy(x,y)} {angle}) '
                f'(effects (font (size {size} {size}) (thickness {size*(.175 if bold else .133):.3f})) {align})', g)

    def dim(self,a,b,x,msg,vertical=False):
        swap=lambda y,z: (z,y) if vertical else (y,z)
        for i in a,b:
            self.line(swap(i-.64,x+.76),swap(i+.64,x-.76),D,.13)
        self.line(swap(a,x),swap(b,x),D,.13)
        self.label(*swap((a+b)/2,x-1.93),msg,1.4,D,angle=90 if vertical else 0)

    def arrow(self,a,b,layer=D):
        self.line(a,b,layer,.21)
        u=math.atan2(b[1]-a[1],b[0]-a[0])
        for d in (-.43,.43):
            self.line(b,(b[0]-1.55*math.cos(u+d),b[1]-1.55*math.sin(u+d)),layer,.21)

    def shell(self,w,h):
        self.rect(0,0,w,h,C,.33)
        self.rect(s.wall,s.wall,w-s.wall,h-s.wall,C,.16)

    def main(self,dashed):
        (x,y,_),(u,v,_)=s.MAIN
        r=2.5
        g='B  Main projection' if dashed else 'A  Main perimeter'
        thick=.12 if dashed else .37
        for a,b in [((x+r,y),(u-r,y)),((u,y+r),(u,v-r)),((u-r,v),(x+r,v)),((x,v-r),(x,y+r))]:
            self.line(a,b,M,thick,dashed,g)
        for cx,cy,t in [(u-r,y+r,-90),(u-r,v-r,0),(x+r,v-r,90),(x+r,y+r,180)]:
            def pt(o):
                return self.xy(cx+r*math.cos(math.radians(t+o)),cy+r*math.sin(math.radians(t+o)))
            graphic(M,f'gr_arc (start {pt(0)}) (mid {pt(45)}) (end {pt(90)}) {width(thick,dashed)}',g)

    def anchor(self,ref,name=None,layer=M,xy=None,shift=0):
        x,y,w,d=s.coord(ref)
        if xy: x,y=xy
        prefix='A' if self.x==TOP[0] else 'B'
        group=f'{prefix}  {name or ref}'
        ident=self.rect(x-w/2,y-d/2,x+w/2,y+d/2,layer,.23,False,group)
        align_x = 64.5 if ref in ('U2','U3') else x
        self.label(align_x,y+shift,name or ref,min(1.26,d*.43),layer,bold=True,g=group)
        CHECKS[ident]=(group,self.x+x,self.y+y)
        return x,y,w,d


def plan(v,lower):
    v.shell(100,120)
    v.dim(0,100,-4,'100')
    v.dim(0,120,-5,'120',True)
    v.label(50,-10,'REAR   /   PANEL',1.44,N,bold=True)
    v.label(50,124,'FRONT   /   OPTICS',1.44,N,bold=True)
    v.arrow((6,104),(15,104))
    v.arrow((6,104),(6,113))
    v.label(18.3,104,'+X',1.25)
    v.label(6,115.5,'+Y',1.25)
    for b,layer in ((s.SAF,S),(s.PWR,P)):
        (x,y,_),(u,t,_)=b
        v.rect(x,y,u,t,layer,.32 if lower else .135,not lower)
    v.main(lower)
    for i,(x,y) in enumerate(s.S['main_mount_centers_xy'],1):
        g=f'{"B" if lower else "A"}  H{i}'
        v.circle(x,y,3.10,K,.12,g)
        v.circle(x,y,2.5,C,.12,g)
        ident=v.circle(x,y,1.35,M,.18,g)
        CHECKS[ident]=(g,v.x+x,v.y+y)
        if not lower: v.label(x,y,'H'+str(i),.76,M,g=g)
    for b,name in [(s.ETH,'Ethernet'),(s.CAM,'Optics')]:
        (x,y,_),(u,t,_)=b
        v.rect(x,y,u,t,E,.32,g=name+' projection '+str(v.x))
    for x in (s.PN['ethernet'][0],s.PN['power_and_io_in'][0]):
        v.rect(x-s.DIA/2,0,x+s.DIA/2,16,E,.20)
        v.label(x,6.2,'M12-X' if x==s.gx else 'M12  x  2',1.66,E,bold=True)
        v.label(x,10.7,'1 Gbit/s' if x==s.gx else 'IN  /  OUT',1.36,E)
    xc=s.S['lens_axis_xz'][0]
    v.rect(xc-11,97.6,xc+11,115.6,E,.2)
    for y in (100,102,112,114):
        v.line((xc-11,y),(xc+11,y),E)
    v.label(xc,107,'LENS',1.8,E,bold=True)
    v.label(81.5,107,'Front carrier',1.46,E)
    v.path([(73,104.5),(68,100),(68,97.6)],E,.12)
    (x,y),(u,t)=s.A['access_xy']
    v.rect(x,y,u,t,K,.14,True)
    if not lower:
        for ref in ['J2','J3','J4','J5','J6','J7','J8','J9','J10','U1','U2','U3','U4']:
            v.anchor(ref,layer=P if ref=='J9' else S if ref=='J10' else M,
                     shift=4.1 if ref=='J3' else 0)
        for ref in ['J4','J5','J10']:
            x,y,w,d=s.coord(ref)
            a,b=(y+d/2,s.MAIN[1][1]) if ref=='J5' else (s.my,y-d/2)
            v.rect(x-w/2,a,x+w/2,b,K,.12,True)
        for ref in ('H5','H6'):
            x,y,w,_=s.coord(ref)
            v.circle(x,y,w/2,K)
        x,y,_,_=s.coord('J7')
        v.path([(x+a,y+b) for a,b in [(-6.55,-2.9),(5.35,-2.9),(5.35,8.5),
                (-4.8,8.5),(-4.8,2.2),(-6.55,2.2),(-6.55,-2.9)]],K,.13,True)
        for key in ('ethernet_mdi','csi','led'):
            pts=[p[:2] for p in s.LINES[key]]
            if key=='led':
                pts[0]=[pts[0][0],pts[0][1]+s.coord('J6')[3]/2]
            v.path(pts,W,.48)
        v.rect(s.sx-s.socket/2,s.ETH[1][1],s.sx+s.socket/2,s.ETH[1][1]+1,E,.16)
        v.rect(s.jx-s.jw/2,s.ETH[1][1],s.jx+s.jw/2,s.jy-s.jd/2,E,.13,True)
        # A rigid 90-degree up-exit service tool drops inside the enclosure.
        # The swept body never goes through the rear panel.
        g='A  J2 service body and slide'
        v.rect(s.ul,s.uy,s.ut,s.uf,K,.16,True,g)
        v.rect(s.ul,s.uf-s.ud,s.ut,s.uf,K,.19,False,g)
        v.circle(s.ux,s.ue,s.ur,K,.16,g)
        v.arrow((s.ux,s.ue-s.travel),(s.ux,s.ue),K)
        v.label(s.ux,s.uy+2.6,'DROP',1.13,K,g=g)
        v.label(s.ux,s.uf-3.35,f'+{s.travel:g} mm',1.22,K,g=g)
        v.label(52.6,6.9,'Lid removed',1.46,K,bold=True)
        v.label(52.6,11,'J2 from above',1.40,K)
        v.label(52.6,17,'J10 below J3',1.32,S)
        v.path([(53,19),(53,23),(50,26.8),(50,28.8)],S,.16)
        v.label(25.4,60.5,'MAIN',2.6,M,bold=True)
        v.label(25.4,66,'76 x 62',1.66,M)
        v.label(25.4,70.5,'Z 39.4 - 41',1.4,M)
        v.label(45.6,63,'N657',1.26,M)
        v.label(45.6,74,'J9 / J10 underside',1.4,N)
        v.label(45.6,78.2,'No 24 V on Main',1.4,N)
        v.label(76,52,'5 V',1.3,P)
        v.path([(76,49),(76,44),(72,40.2)],P,.16)
        v.label(30.4,81.6,'Pogo',1.13,K)
        v.line((27.7,81.6),(25.15,81.6),K,.14)
        v.label(50,93.6,'CSI',1.22,E)
    else:
        for a,b in s.S['ledge_x']:
            for c,d in s.S['ledge_y']:
                v.rect(a,c,b,d,K,.135,True)
        x=s.B['x']
        v.rect(x-9,7.75,x+9,s.j10v,S,.16,True)
        v.label(x,13.2,'J10 loop',1.55,S)
        v.label(x,18,'R9',1.3,S)
        v.anchor('J10','SPI / STOP',S,(x,s.j10v+float(s.CSV['J10']['depth_mm'])/2))
        v.anchor('J9','5 V',P,(s.A['x'],s.j9v))
        v.anchor('J9','J9',P)
        v.line((s.A['x'],s.j9y+3.1),(s.A['x'],s.j9v-3.1),P,.47)
        v.label(34.5,48.7,'SAFETY',2.8,S,bold=True)
        v.label(34.5,54.2,'57 x 66     /     Z 9 - 10.6',1.52,S)
        v.label(34.5,61.8,'TMS570LS3137',1.75,S,bold=True)
        v.label(34.5,67,'OSSD   /   EDM   /   Inputs',1.48,S)
        v.label(88.7,58,'POWER',1.42,P,bold=True)
        v.label(88.7,62.5,'28 x 66',1.19,P)
        v.label(88.7,66.5,'Z 5 - 6.6',1.1,P)
        for key in ['field_io_in_to_safety','field_io_out_to_safety','field_in_to_power','power_to_safety']:
            pts=[a[:2] for a in s.LINES[key]]
            field='io_' in key
            v.path(pts,W if field else P,.28,field)
            v.circle(*pts[-1],.69,W if field else P,.19)
        v.label(38.2,78,'Safety supply',1.46,P)
        v.line((49,78),(56,78),P,.17)
        v.label(43,38.2,'Field I/O',1.5,W)
        v.path([(50.5,38.2),(54,38.2),(57.5,41.5)],W,.15)
        v.label(s.gx,21.9,'Port adapter',1.4,E)
        v.label(39,85,'3 mm board gap',1.32,D)
        v.path([(51,85),(59,85),(64.5,81)],D,.16)


def side(v):
    v.shell(120,60)
    v.dim(0,60,125,'60',True)
    for b,col in [(s.MAIN,M),(s.PWR,P),(s.SAF,S),(s.ETH,E),(s.CAM,E)]:
        (_,y,z),(_,t,r)=b
        v.rect(y,60-r,t,60-z,col,.26)
    for y in s.S['ledge_y']:
        v.rect(y[0],60-s.S['ledge_z'][1],y[1],60-s.S['ledge_z'][0],K)
    for y in [31.6,86.4]:
        v.rect(y-2.5,60-s.mz,y+2.5,60-s.S['ledge_z'][1],C,.17)
    for a,z,b,t,layer in [(s.j9y-3.1,s.j9z,s.j9y+3.1,s.mz,P),
                          (s.j9v-3.1,s.PWR[1][2],s.j9v+3.1,s.j9w,P),
                          (s.j10y,35.15,s.j10y+5.4,s.mz,S),
                          (s.j10v,10.6,s.j10v+5.4,14.85,S)]:
        v.rect(a,60-t,b,60-z,layer)
    for a,col in [(s.WIRE,P),(s.LOOP,S)]:
        v.path([(y,60-z) for y,z in a],col,.32)
    for key in ('ethernet_mdi','csi','led'):
        v.path([(y,60-z) for x,y,z in s.LINES[key]],E,.34)
    v.rect(97.6,19,115.6,41,E)
    v.label(106.6,30,'Lens',1.68,E)
    v.label(59,10.2,'MAIN    /    17 to lid',1.76,M,bold=True)
    v.label(53,32.6,'J9    2 x R6.35',1.42,P)
    v.label(22.2,34.8,'J10',1.42,S)
    v.label(22.2,39.5,'R9',1.25,S)
    v.label(43.5,45.8,'SAFETY',1.5,S,bold=True)
    v.label(103,54.1,'POWER',1.5,P,bold=True)
    v.label(5.05,11.5,'M12',1.24,E)
    v.rect(s.uf-s.ud,60-s.uz-s.uh/2,s.uf,60-s.uz+s.uh/2,K,.19)
    v.rect(s.uy,60-s.uz-s.uh/2,s.uf-s.travel,60-s.uz+s.uh/2,K,.13,True)
    v.arrow((s.ue-s.travel,5.2),(s.ue-s.travel,60-s.uz-s.uh/2-.8),K)
    v.arrow((s.ue-s.travel,60-s.uz),(s.ue,60-s.uz),K)
    v.label(13,5.7,'J2',1.25,K)
    v.line((s.ue-s.ur,60-s.uz-s.uh/2),(s.ue-s.ur,4),K,.13,True)
    v.line((s.ue+s.ur,60-s.uz-s.uh/2),(s.ue+s.ur,4),K,.13,True)
    v.label(104,11,'J6',1.25,E)
    v.label(104,15.5,'J5',1.25,E)
    v.arrow((102,46),(114,46))
    v.label(108,49,'+Y',1.28)


def rear(v):
    v.shell(100,60)
    for key,(x,z) in s.PN.items():
        y=60-z
        v.circle(x,y,s.DIA/2,E,.3)
        v.circle(x,y,6,E,.12)
        v.line((x-7.2,y),(x+7.2,y),E,.12)
        v.line((x,y-7.2),(x,y+7.2),E,.12)
        v.label(x,y+8.45,{'ethernet':'GbE','io_out':'OUT','power_and_io_in':'IN'}[key],1.38,E)
    v.label(43,13,f'X {s.gx:g}    Z {s.gz:g}',1.35,E)
    v.label(50,6,'Rear stays closed during USB service',1.25,K)
    v.label(57,20,'X 81    Z 43',1.35,E)
    v.label(57,46,'X 81    Z 17',1.35,E)
    v.label(47,30,'3 x DIA 24',1.8,N,bold=True)
    v.label(47,35.4,'Check gaskets and tools',1.2,N)
    v.label(47,39,'2 mm between IN / OUT',1.2,N)
    v.arrow((8,52),(19,52))
    v.arrow((8,52),(8,41))
    v.label(22,52,'+X',1.3)
    v.label(8,38,'+Z',1.3)
    v.label(47,52,'Looking out from inside',1.33,N)


def sheet():
    v=View()
    v.rect(10,10,410,287,D,.24)
    for y in (34,199,272):
        v.line((10,y),(410,y),D,.23)
    v.label(17,20,'TnK    /    SYSTEM ASSEMBLY',3.6,N,True,bold=True)
    v.label(17,28,'STM32N657     /     Main, Safety and Power     /     Mechanical coordination only',1.78,N,True)
    v.label(342,19.6,'REV 1     /     PROPOSED',2.8,P,bold=True)
    v.label(342,27.6,'1 : 1     /     A3     /     mm     /     DO NOT FABRICATE',1.75,N)
    for x,y,k,t in [(17,41,'A','Main and service access    /    XY'),
                    (147,41,'B','Lower boards and cables    /    XY'),
                    (277,41,'C','Side projection    /    YZ   -   multiple X stations'),
                    (277,123,'D','Rear panel    /    XZ')]:
        v.label(x,y,k,2.45,M,True,bold=True)
        v.label(x+8,y,t,2.16,N,True,bold=True)
    for x in (140,270):
        v.line((x,38),(x,195),D,.115)
        v.line((x,203),(x,268),D,.115)
    plan(View(TOP),False)
    plan(View(LOW),True)
    side(View(SIDE))
    rear(View(REAR))
    g=s.service_gaps()
    v.label(74,192.3,f"J2    /    Adapter {g['J2 body to Ethernet adapter, X']:.2f}    /    J10 plug {g['J2 body to J10 plug width reservation, X']:.3f}    /    Rear {g['J2 drop-in body to inside of rear panel, Y']:.1f}",1.46,K)
    v.label(204,192.3,'Dashed Main outline    /    Field I/O shown dashed to Safety',1.46,K)
    for x,t in [(17,'Interface anchors    /    case XY'),(147,'Harness and port checks'),(277,'Assembly and release constraints')]:
        v.label(x,208,t,2.16,N,True,bold=True)
        v.line((x,213),(x+116,213),D,.14)
    for i, (t,a,b,col) in enumerate([
        ('Header centre','X','Y',N),
        ('J9    Main bottom',s.A['x'],s.j9y,P),
        ('J9    Power top',s.A['x'],s.j9v,P),
        ('J10   Main bottom',s.B['x'],s.coord('J10')[1],S),
        ('J10   Safety top',s.B['x'],s.j10v+s.coord('J10')[3]/2,S),
        ('J4    Ethernet',*s.coord('J4')[:2],E),
        ('J5    Camera',*s.coord('J5')[:2],E)]):
        y=218+i*7.2
        v.label(17,y,t,1.72,col,True,bold=i==0)
        for x,value in [(90,a),(117,b)]:
            v.label(x,y,value if i==0 else f'{value:.2f}',1.72,col,bold=i==0)
    v.label(17,267,'Grid origin at A rear-left. B shifts +130 in X.',1.56,D,True)
    for x,rows in [(147,[
        (P,'J9     /    Locking harness   -   5 V and returns'),
        (N,'32.8 face gap. Two 8.05 housings. R6.35 with 2 at each exit.'),
        (S,'J10   /    SPI and STOP_REQ directly to Safety'),
        (N,'Rear entry under J3. R9 turn. Check latch and SD access.'),
        (E,'J4     /    4 x 100 ohm MDI pairs   -   10.30 face span'),
        (N,'Keep RGMII on Main. One isolation stage in M12-X.'),
        (E,'J5     /    7.07 face span    -    check both connector bodies'),
        (N,'Confirm flex contacts, stiffeners, retention and bend limits.')]),
        (277,[
        (M,'Main    /    H1-H4    DIA 2.7    /    posts DIA 5'),
        (N,'Centres X 11.6 or 80.4, Y 31.6 or 86.4. Lower holes open.'),
        (K,'J9 access to ledge 0.4    /    Floor margin under Power 1.5'),
        (N,'Assumes underside parts up to 1.5 and a 2 mm case wall.'),
        (K,f'Lid off. Lower {s.uw:g} x {s.uh:g} x {s.ud:g} plug. Slide +Y by {s.travel:g} to J2.'),
        (N,f"J4 socket gap {g['J2 body to adapter socket, X']:.1f}. J10 cable gap {g['J2 body to J10 cable reservation, X']:.1f}. Keep Ethernet fitted."),
        (S,'Safety owns OSSD, EDM and field inputs.'),
        (N,'Three port positions follow slide 2. Confirm count and coding.')])]:
        for i,(col,msg) in enumerate(rows):
            v.label(x,218+6.76*i,msg,1.64,col,True,bold=i%2==0)
    v.label(17,279.4,'USER LAYERS ONLY    /    No netlist, copper, drills or manufacturing outlines',1.75,N,True,bold=True)
    v.label(278,279.4,'Origin A   (24, 59)     /     Origin B   (154, 59)     /     +Z to lid',1.57,D,True)


def build():
    s.checks()
    sheet()
    header=['(kicad_pcb (version 20260206) (generator "tnk_stack_review")',
            ' (general (thickness 1.6)) (paper "A3")',
            ' (title_block (title "TnK mechanical coordination only") (rev "1")',
            '  (comment 1 "User layers only. No routing, drills or fabrication data."))',
            ' (layers (0 "F.Cu" signal) (2 "B.Cu" signal)']
    header.extend(f'  ({37+2*i} "User.{i}" user "{name}")' for i,name in enumerate(NAMES,1))
    header+=[' )',f' (setup (aux_axis_origin {pair(*TOP)}) (grid_origin {pair(*TOP)}))']
    for g,members in GROUPS.items():
        ids=' '.join(f'"{item}"' for item in members)
        OPS.append(f' (group "{g}" (uuid "{uid(g)}") (members {ids}))')
    OUTPUT.write_text('\n'.join(header+OPS+[')','']),encoding='utf-8')


def check(work):
    import pcbnew as pcb
    # Reload the emitted drawings. Match object coordinates after KiCad unit conversion.
    # Isolate KiCad's editor-local .prl side effects from both design folders.
    mechanical=pcb.LoadBoard(str(work/OUTPUT.name))
    main=pcb.LoadBoard(str(shutil.copy(HERE.parent/'TNK-Rev1.kicad_pcb',work)))
    if len(mechanical.GetFootprints()) or len(mechanical.GetTracks()) or len(mechanical.Zones()):
        raise ValueError('Coordination file contains electrical objects')
    drawings={obj.m_Uuid.AsString():obj for obj in mechanical.GetDrawings()}
    for obj in drawings.values():
        if not 39 <= obj.GetLayer() <= 55:
            raise ValueError('Non-user drawing')
    for ident,(name,x,y) in CHECKS.items():
        pt=drawings[ident].GetCenter()
        for value,expected in [(pt.x,x),(pt.y,y)]:
            s.near(pcb.ToMM(value),expected)
    grid=main.GetDesignSettings().GetGridOrigin()
    expected={ref:s.coord(ref)[:2] for ref in ['U1','U2','U3','U4']+['J'+str(i) for i in range(2,11)]}
    expected.update({f'H{i}':center for i,center in enumerate(s.S['main_mount_centers_xy'],1)})
    for ref,(x,y) in expected.items():
        fp=main.FindFootprintByReference(ref)
        pos=fp.GetPosition()
        s.near(pcb.ToMM(pos.x-grid.x)+s.mx,x)
        s.near(pcb.ToMM(pos.y-grid.y)+s.my,y)
        if fp.IsFlipped() != (ref in ['J9','J10']):
            raise ValueError('Review side change on '+ref)
    print(f'KiCad {pcb.Version()} verified {len(expected)} original Main anchors, '
          f'{len(CHECKS)} drawing centres and {len(drawings)} user-layer items.')
    print('No electrical footprints, tracks, vias, zones or fabrication-layer graphics.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    parser.add_argument('--svg',type=Path)
    parser.add_argument('--preview',action='store_true')
    args=parser.parse_args()
    build()
    with tempfile.TemporaryDirectory(prefix='tnk-stack-') as scratch:
        work=Path(scratch)
        tmp=shutil.copy(OUTPUT,work)
        if args.svg or args.preview:
            svg=args.svg or work/'proof.svg'
            subprocess.run(['kicad-cli','pcb','export','svg','--mode-single','--exclude-drawing-sheet',
                           '--page-size-mode','1','--layers',','.join(f'User.{i}' for i in range(1,10)),
                           '-o',str(svg),str(tmp)],check=True)
        if args.preview:
            import cairo
            import gi
            gi.require_version('Rsvg','2.0')
            from gi.repository import Rsvg
            src=Rsvg.Handle.new_from_file(str(svg))
            w,h=3360,2376
            viewport=Rsvg.Rectangle()
            viewport.x=viewport.y=0
            viewport.width=w
            viewport.height=h
            img=cairo.ImageSurface(cairo.FORMAT_ARGB32,w,h)
            ctx=cairo.Context(img)
            ctx.set_source_rgb(.062,.101,.140)
            ctx.paint()
            src.render_document(ctx,viewport)
            img.write_to_png(str(HERE/'kicad-review.png'))
        if args.check:
            check(work)
