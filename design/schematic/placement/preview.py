#!/usr/bin/env python3
"""Build the 44-path native placement experiment. No modifications to the source PCB."""
import argparse,csv,json,math,re,sys,tempfile,subprocess
from collections import Counter,defaultdict
from itertools import combinations
from pathlib import Path
from xml.etree import ElementTree as ET
import pcbnew
HERE=Path(__file__).resolve().parent
DESIGN=HERE.parents[1]
sys.path.insert(0,str(DESIGN))
import make_placement as template

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('xml',type=Path)
parser.add_argument('board',type=Path,help='New output file, ending in .kicad_pcb')
args=parser.parse_args()
if not __debug__:parser.error('Run without -O to enable geometry assertions')
if args.board.suffix!='.kicad_pcb' or args.board.exists() or args.board.with_suffix('.csv').exists():
    parser.error('Supply a new .kicad_pcb path with no existing sibling CSV')
root=ET.parse(args.xml)
by_pin={(p.get('ref'),p.get('pin')):net.get('name') for net in root.findall('nets/net') for p in net.findall('node')}
with (HERE/'ordering.csv').open() as f:paths=list(csv.DictReader(f))
slots={p['ref']:p for p in template.objects}
perm={row['series']:row['candidate_slot_of'] for row in paths}
assert len(perm)==44 and set(perm)==set(perm.values())
# Fit the second flash select resistor and its bias, preserving a 0.35 mm
# nominal gap to the next existing column of trial 0201 envelopes.
extras={'R406':(52.15,38.46),'R410':(52.15,37.73)}
for ref,(x,y) in extras.items():
    for q in slots.values():
        if q['face']!='T':continue
        gap=max(abs(x-float(q['x_mm']))-(1+float(q['width_mm']))/2,
                abs(y-float(q['y_mm']))-(.35+float(q['depth_mm']))/2)
        assert gap>=.2999,(ref,q['ref'],gap)
    slots[ref]=dict(slots['R121'],ref=ref,x_mm=x,y_mm=y)
rows={r:dict(slots[perm.get(r,r)],ref=r) for r in slots}
for row in paths:
    r=row['series']
    rows[r]['role']=row['signal']+(' 22R' if row['peer_pin'].startswith('U4.') else ' 0R')
    for col in ('x','y'):assert float(rows[r][col+'_mm'])==float(row['candidate_'+col])
# Second iteration. Keep RX damping close to the south-facing PHY outputs.
# Pin 1 is the MCU side of every series element in the schematic.
for r in range(132,138):
    rows[f'R{r}']['rotation_hint_deg']=180
for j in range(6):
    rows[f'R{157+j}'].update(x_mm=round(17.2-.9*j,3),y_mm=20.15,
                  width_mm=.6,depth_mm=1.45,rotation_hint_deg=-90)
rows['R163'].update(x_mm=18.15,y_mm=16.5)
for q in paths:
    row=rows[q['series']]
    for col in ('x','y'):q['candidate_'+col]=row[col+'_mm']
rows['R406']['role']='NOR_CS_N 0R'
rows['R410']['role']='CS_BIAS pull-up 10k'
# Deliberately include only selected signal pad nets. For R410 pin 1 the
# local NOR supply remains unassigned, just like all other power pads.
res=set(perm)|set(extras)
keys={(r,i) for r in res for i in ('1','2')} - {('R410','1')}
for row in paths:keys.update(tuple(row[t].split('.')) for t in ('mcu_pin','peer_pin'))
expected={k:by_pin[k] for k in keys}
names={v:i+1 for i,v in enumerate(sorted(set(expected.values())))}
assert len(names)==89 and len(keys)==179
assert Counter(Counter(expected.values()).values())=={2:88,3:1}
# Positive placement clearance is separate from electrical DRC.
for ref in res:
    a=rows[ref]
    for other,b in rows.items():
        if other==ref or b['face']!='T':continue
        gap=max(abs(float(a[k+'_mm'])-float(b[k+'_mm']))-
                (float(a[w+'_mm'])+float(b[w+'_mm']))/2 for k,w in [('x','width'),('y','depth')])
        assert gap>=.24999,(ref,other,gap)
standard_contacts=template.extra_pads
def contacts(row):
    if row['ref'] not in res:
        yield from standard_contacts(row)
        return
    w,h=sorted([float(row['width_mm']),float(row['depth_mm'])],reverse=True)
    pw=.35 if row['type']=='r0201' else .5
    for i,d in enumerate([-1,1],1):yield str(i),d*(w-pw)/2,0,pw,h,'rect'
# Keep standard plate, outlines and all old component UUIDs. Only the R groups
# acquire additional trial pads. Pin 1 faces the MCU in the memory rows.
template.extra_pads=contacts
template.header()
for i,s in enumerate(template.out):
    template.out[i]=s.replace('No netlist or routing. Do not fabricate.','44 high-speed paths only. No tracks. Do not fabricate.').replace('PLACEMENT ONLY   /   NO NETLIST','44 BUS PATHS ONLY   /   NO ROUTING')
for n,idx in names.items():template.emit(f' (net {idx} "{n}")')
for ref,row in rows.items():
    k=len(template.out)
    template.footprint(row)
    for i in range(k,len(template.out)):
        line=template.out[i]
        pin=re.match(r'\s*\(pad "([^"]+)"',line)
        if pin and (ref,pin[1]) in expected:
            n=expected[ref,pin[1]]
            template.out[i]=line[:-1]+f' (net {names[n]} "{n}"))'
for i,(x,y) in enumerate([(3.6,3.6),(72.4,3.6),(3.6,58.4),(72.4,58.4)],1):
    template.footprint(dict(ref=f'H{i}',type='hole',role='Mounting hole',face='T',x_mm=x,y_mm=y,
                       width_mm=2.7,depth_mm=2.7,rotation_hint_deg=0))
for j,txt in enumerate(['PSRAM + NOR + RGMII + CLKOUT   /   89 nets only    /    other pads intentionally unassigned',
     'R406 and R410 added. No power, strap branches or verified footprints. Do not update from schematic.']):
    template.emit(f' (gr_text "{txt}" (at {template.at(38,68+j*2.4)}) (layer "Cmts.User") {template.uid(txt)} (effects (font (size 0.74 0.74) (thickness 0.12))))')
template.emit(')')
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
def cuts(a,b,c,d):return cross(a,b,c)*cross(a,b,d)<0 and cross(c,d,a)*cross(c,d,b)<0
def um(x,y):return round(1000*float(x)),round(1000*float(y))
def screen(paths):
    groups=defaultdict(list)
    for q in paths:
        points=[um(q[f'{field}_x'],q[f'{field}_y']) for field in ['mcu','candidate','peer']]
        if q['series']=='R131':points.insert(2,um(*extras['R406']))
        groups[q['bus']].append(list(zip(points,points[1:])))
    for bus,rays in groups.items():
        count=sum(cuts(*a,*b) for i,j in combinations(rays,2) for a in i for b in j)
        length=sum(math.dist(*line) for ray in rays for line in ray)/1000
        print(f'{bus}: {count} projected crossings and {length:.3f} mm total through series centres')
with tempfile.TemporaryDirectory() as d:
    trial=Path(d)/args.board.name
    trial.write_text('\n'.join(template.out)+'\n')
    b=pcbnew.LoadBoard(str(trial))
    board_nets={(f.GetReference(),p.GetNumber()):p.GetNetname() for f in b.GetFootprints() for p in f.Pads() if p.GetNetCode()}
    assert board_nets==expected and len(b.GetFootprints())==456
    assert b.GetCopperLayerCount()==6 and not b.GetTracks() and not b.GetAreaCount()
    for f in b.GetFootprints():
        r=f.GetReference()
        if r not in rows:continue
        for key,loc,offset in zip(['x_mm','y_mm'],[f.GetPosition().x,f.GetPosition().y],[110,74]):
            assert abs(loc/1e6-offset-float(rows[r][key]))<1e-5
    report=Path(d)/'drc.json'
    subprocess.run(['kicad-cli','pcb','drc','--format','json','-o',report,trial],check=True,capture_output=True)
    drc=json.loads(report.read_text())
    assert not drc['violations'],str(drc['violations'])[:400]
    assert len(drc['unconnected_items'])==90
    print('Placement study only. KiCad DRC found 0 geometric violations and 90 unconnected items.')
    print('No tracks, zones, production footprints or complete PCB netlist. Do not fabricate.')
    print('Trial PCB read back with 456 footprints. All 179 assigned pads match the 89 selected nets.')
    screen(paths)
    with args.board.open('xb') as f:f.write(trial.read_bytes())
    with args.board.with_suffix('.csv').open('x') as out:
        w=csv.writer(out,lineterminator='\n')
        w.writerow(['ref','role','size','x_mm','y_mm','kicad_angle','pin1_net','pin2_net'])
        for ref in sorted(res):
            q=rows[ref]
            w.writerow([ref,q['role'],q['type'],q['x_mm'],q['y_mm'],-int(q['rotation_hint_deg']),
                        expected.get((ref,'1'),'outside study'),expected[ref,'2']])
