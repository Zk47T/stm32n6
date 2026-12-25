#!/usr/bin/env python3
"""Create an editable KiCad 10 placement study from placement.csv.
Writes to a new path only, so existing PCB editor work stays intact.
"""
from pathlib import Path
from math import sin, cos, radians
from uuid import uuid5, NAMESPACE_URL
import csv
import sys
from placement_geometry import land_boxes
from contacts import extra_pads, SLOTS, SLOT_RING

HERE = Path(__file__).resolve().parent
OX, OY = 110, 74  # A4 sheet origin offset, mm
with (HERE/'placement.csv').open() as f:
    rows = list(csv.DictReader(f))
objects = [r for r in rows if r['type'] != 'stake']
assert len(objects) == 450
assert len({r['ref'] for r in rows}) == len(rows)
out = []
emit = out.append
def uid(name):
    return f'(uuid "{uuid5(NAMESPACE_URL, "TnK-Rev1/" + name)}")'

def xy(x, y):
    return f'{round(x,6):g} {round(y,6):g}' if max(abs(x),abs(y))<10 else f'{x:.6f} {y:.6f}'

def at(x, y):
    return xy(OX+x, OY+y)

def header():
    emit('''(kicad_pcb (version 20260206) (generator "tnk_placement")
 (general (thickness 1.6)) (paper "A4")
 (title_block (title "TnK STM32N657 - placement study only") (rev "1")
   (comment 1 "No netlist or routing. Do not fabricate."))
 (layers
  (0 "F.Cu" signal) (4 "In1.Cu" signal "L2_GND") (6 "In2.Cu" signal "L3_SIG")
  (8 "In3.Cu" signal "L4_PWR") (10 "In4.Cu" signal "L5_GND") (2 "B.Cu" signal)
  (9 "F.Adhes" user) (11 "B.Adhes" user) (13 "F.Paste" user) (15 "B.Paste" user)
  (5 "F.SilkS" user) (7 "B.SilkS" user) (1 "F.Mask" user) (3 "B.Mask" user)
  (17 "Dwgs.User" user) (19 "Cmts.User" user) (21 "Eco1.User" user) (23 "Eco2.User" user)
  (25 "Edge.Cuts" user) (27 "Margin" user) (31 "F.CrtYd" user) (29 "B.CrtYd" user)
  (35 "F.Fab" user) (33 "B.Fab" user))
 (setup (pad_to_mask_clearance 0) (aux_axis_origin 110 74) (grid_origin 110 74))''')
    stroke = '(stroke (width 0.05) (type solid)) (layer "Edge.Cuts")'
    end = [(2.5,0),(73.5,0),(76,2.5),(76,59.5),(73.5,62),(2.5,62),(0,59.5),(0,2.5)]
    m = 2.5*(1-2**-.5)
    mid = [(76-m,m),(76-m,62-m),(m,62-m),(m,m)]
    for i, p in enumerate(end):
        shape = 'arc' if i%2 else 'line'
        arc = f'(mid {at(*mid[i//2])})' if i%2 else ''
        emit(f' (gr_{shape} (start {at(*p)}) {arc} (end {at(*end[(i+1)%8])}) {stroke} {uid("edge"+str(i))})')
    for j, txt in enumerate(['TnK  /  REV 1     76 x 62 mm     REAR   -   ETHERNET + SERVICE',
                             'OPTICS   -   PLACEMENT ONLY   /   NO NETLIST   /   DO NOT FABRICATE']):
        emit(f' (gr_text "{txt}" (at {at(38,-4 if not j else 65)}) (layer "Cmts.User") {uid(txt)}'
             ' (effects (font (size 1 1) (thickness 0.15))))')

def trial_pads(ref):
    """Unconnected trial lands, local frame. The remaining parts use mechanical outlines."""
    if ref in ('U1','U2','U3','U5'):
        n, pitch, diameter = {'U1':(17,.80,.40), 'U5':(15,.65,.25)}.get(ref,(5,1.,.45))
        for j,letter in enumerate('ABCDEFGHJKLMNPRTU'[:n]):
            for i in range(n):
                ring = max(abs(i-n//2),abs(j-n//2))
                if (n==17 and ring<=2) or (n==15 and ring==3) or (n==5 and i==j==0):
                    continue
                yield letter+str(i+1), (i-n//2)*pitch, (j-n//2)*pitch, diameter, diameter, 'circle'
    elif ref == 'U4':
        for i in range(10):
            t = (i-4.5)*.4
            for k,(x,y) in enumerate([(-2.45,t),(t,2.45),(2.45,-t),(-t,-2.45)]):
                w,h = (.2,.7) if k%2 else (.7,.2)
                yield str(1+10*k+i),x,y,w,h,'rect'
        yield '41',0,0,3.8,3.8,'rect'
    elif ref.startswith('CC'):
        for i,dx in enumerate([.275,-.275],1):
            yield str(i), dx, 0, .35, .35, 'rect'

def footprint(row):
    ref, kind, role = (row[k] for k in ('ref','type','role'))
    x,y,w,h = [float(row[k+'_mm']) for k in ('x','y','width','depth')]
    face = 'F' if row['face']=='T' else 'B'
    mirror = ' (justify mirror)' if face=='B' else ''
    angle = -int(row['rotation_hint_deg'])
    c,s = round(cos(radians(angle))), round(sin(radians(angle)))
    def local(dx,dy):
        return dx*c-dy*s,dx*s+dy*c
    pads = list(trial_pads(ref))
    assembly = row.get('assembly', 'MOUNT')
    pads.extend(extra_pads(row))
    if kind == 'usb':
        # Convert the DK projected contacts back into local coordinates.
        # Neutral IDs pending connector and pinout selection. No shell drills.
        for j, (dx, dy, pw, ph) in enumerate(land_boxes(ref), 1):
            if s:
                pw, ph = ph, pw
            pads.append((f'L{j}', *local(dx, dy), pw, ph, 'rect'))
    hole = kind in ('hole', 'guide')
    label = 'MOUNT' if hole else ('TRIAL' if pads else 'SPACE')
    name = f'{label}_{kind}_{w:g}x{h:g}'
    emit(f' (footprint "{name}" (layer "{face}.Cu") {uid(ref)} (at {at(x,y)} {angle})')
    dnp = ' dnp' if assembly == 'DNP' else ''
    emit(f'  (attr board_only exclude_from_pos_files exclude_from_bom{dnp})')
    emit(f'  (property "Rev1 Assembly" "{assembly}" (at 0 0 0) (layer "{face}.Fab") (hide yes) {uid(ref+"assembly")}'
         f' (effects (font (size 0.5 0.5) (thickness 0.08)){mirror}))')
    # Fab text remains a component property and moves with its footprint.
    show = min(h,w)>=1.36 and not hole and kind!="tp" and not kind.startswith(("c0","r0"))
    size = round(min(.84, .62*h, w/(len(ref)+1)),3)
    hidden = '' if show else '(hide yes)'
    emit(f'  (property "Reference" "{ref}" (at 0 0 0) (layer "{face}.Fab") {hidden} {uid(ref+"ref")}'
         f' (effects (font (size {size} {size}) (thickness {round(size*.15,4)})){mirror}))')
    emit(f'  (property "Value" "{role}" (at 0 0 0) (layer "{face}.Fab") (hide yes) {uid(ref+"value")}'
         f' (effects (font (size 0.5 0.5) (thickness 0.08)){mirror}))')
    def rect(dx,dy,width,height,layer,tag,stroke=.05):
        a,b=local(dx-width/2,dy-height/2),local(dx+width/2,dy+height/2)
        emit(f'  (fp_rect (start {xy(*a)}) (end {xy(*b)}) (stroke (width {stroke}) (type solid))'
             f' (fill no) (layer "{layer}") {uid(ref+tag)})')
    def circle(dx,dy,r,layer,tag):
        emit(f'  (fp_circle (center {xy(dx,dy)}) (end {xy(dx+r,dy)}) (stroke (width 0.06) (type solid))'
             f' (fill no) (layer "{layer}") {uid(ref+tag)})')
    if hole:
        emit(f'  (pad "" np_thru_hole circle (at 0 0) (size {w} {w}) (drill {w}) (layers "*.Cu" "*.Mask") {uid(ref+"drill")})')
        for f in 'FB':
            circle(0,0,3.1 if kind=='hole' else w/2+.24,f+'.CrtYd',f+'clear')
    else:
        if kind=='tp':
            circle(0,0,w/2,face+'.Fab','body')
        else:
            rect(0,0,w,h,face+'.Fab','body',.07)
        rect(0,0,w,h,face+'.CrtYd','box')
        for i,b in enumerate(land_boxes(ref)):
            rect(*b,face+'.Fab',f'land{i}',.035)
        if ref in ('J1','J2'):
            for t in rows:
                if t['ref'].startswith(ref+'-S'):
                    rect(float(t['x_mm'])-x,float(t['y_mm'])-y,float(t['width_mm']),float(t['depth_mm']),'B.Fab',t['ref'])
        if ref in ('U1','U2','U3','U4','U5'):
            mw,mh = (h,w) if s else (w,h)
            circle(-mw/2+.33,-mh/2+.33,.16,face+'.Fab','pin1')
        if ref == 'J9':
            # Electrically floating solderable hold-downs. Retain the drawing's
            # finished opening. The fabricator must allow for slot plating.
            for j,(dx,dy,sw,sh) in enumerate(SLOTS, 1):
                outer = xy(sw + 2*SLOT_RING, sh + 2*SLOT_RING)
                emit(f'  (pad "MP{j}" thru_hole oval (at {xy(dx,dy)}) (size {outer})'
                     f' (drill oval {sw} {sh}) (layers "*.Cu" "*.Mask") {uid(ref+"slot"+str(j))})')
                rect(dx,dy,sw,sh,'F.Fab',f'tab{j}')
            # Bias the proposed access window toward the rear, clear of C240.
            rect(0,-.5,10,8,'Dwgs.User','interface')
        if ref in ('J7','J8','J10'):
            circle(pads[0][1],pads[0][2],.17,face+'.Fab','pin1')
        if ref in ('J4','J5','J10'):
            # Straight, full-width access to the edge, in common top projection.
            depth = 62-y-h/2 if ref=='J5' else y-h/2
            offset = (depth+h)/2 * (1 if ref=='J5' else -1)
            rect(0,offset,w,depth,'Dwgs.User','exit')
        if ref == 'J7':
            # The stepped access window includes H5/H6, clear of the H3 standoff.
            # Tie its geometry to J7 so it moves with that footprint in the editor.
            points = [(-6.55,-2.9),(5.35,-2.9),(5.35,8.5),(-4.8,8.5),
                      (-4.8,2.2),(-6.55,2.2)]
            for j,(a,b) in enumerate(zip(points,points[1:]+points[:1])):
                emit(f'  (fp_line (start {xy(*a)}) (end {xy(*b)}) (stroke (width 0.05) (type solid))'
                     f' (layer "Dwgs.User") {uid(ref+"window"+str(j))})')
        for index, (num,dx,dy,pw,ph,style) in enumerate(pads):
            emit(f'  (pad "{num}" smd {style} (at {xy(dx,dy)} {angle}) (size {xy(pw,ph)})'
                 f' (layers "{face}.Cu" "{face}.Mask") {uid(ref+"pad"+str(index)+"-"+num)})')
    emit(' )')

def main():
    if len(sys.argv)!=2:
        sys.exit('Usage: python3 make_placement.py NEW_FILE.kicad_pcb')
    header()
    for r in objects:
        footprint(r)
    for i,(x,y) in enumerate([(3.6,3.6),(72.4,3.6),(3.6,58.4),(72.4,58.4)],1):
        footprint(dict(ref=f'H{i}',type='hole',role='Mounting hole',face='T',x_mm=x,y_mm=y,
                       width_mm=2.7,depth_mm=2.7,rotation_hint_deg=0))
    for line, label in enumerate([
        'REV 1    /    J2  USB DEVICE ONLY     J7 + J8  FIXTURE     J9  5V INPUT     J10  SAFETY',
        'Dwgs.User   /   Flex exits, rear Safety exit, J9 access and pogo access window',
        'DNP   /   J1 + probe, SW1-SW3, D3 and proposed support parts. Verify against schematic.'
    ]):
        emit(f' (gr_text "{label}" (at {at(38,68+line*2.4)}) (layer "Cmts.User") {uid(label)}'
             ' (effects (font (size 0.74 0.74) (thickness 0.12))))')
    emit(')')
    with Path(sys.argv[1]).open('x',encoding='utf-8') as f:
        f.write('\n'.join(line.rstrip() for line in out)+'\n')

if __name__ == '__main__':
    main()
