#!/usr/bin/env python3
"""Re-export and audit the checked-in native KiCad project, leaving the Main PCB alone."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from verify import Circuit, require
HERE=Path(__file__).resolve().parent
PROJ=HERE/'TNK-Rev1.kicad_sch'
PCB=HERE.parent/'TNK-Rev1.kicad_pcb'
def run(*args):
    return subprocess.run(args,check=True,capture_output=True,text=True).stdout.strip()
def digest(p):
    return sha256(p.read_bytes()).hexdigest()
def table(rows):
    f=io.StringIO()
    csv.writer(f,lineterminator='\n').writerows(rows)
    return f.getvalue()
def check_pins(root,c):
    pins=Counter((ref+'.'+pin) for ref,pins in c.pins.items() for pin in pins)
    require(pins==Counter(c.net.keys()),'Physical pin coverage differs from saved XML nodes')
    for net,nodes in c.members.items():
        if len(nodes)==1:
            require(nodes<=c.nc,'Unexpected isolated terminal on '+c.names[net])
        else:require(not nodes & c.nc,'NC marker on a connected terminal')
    named={}
    for node in root.findall('./nets/net/node'):
        k=node.attrib['ref']+'.'+node.attrib['pin']
        named[k]=node.get('pinfunction','').removesuffix('_'+node.attrib['pin'])
    with (HERE/'data/mcu.csv').open() as f:balls=list(csv.DictReader(f))
    with (HERE/'data/peripherals.csv').open() as f:peripherals=list(csv.DictReader(f))
    for row in peripherals:
        k={'U26':'U2','U25':'U3','U44':'U4'}[row['ref']]+'.'+row['pin']
        require(named[k]==row['signal'],f'Reference terminal changed at {k} ({named[k]})')
    signals=[['ball','pin','domain','schematic_function','rev1_net','dk_net','nucleo_net']]
    for r in balls:
        k='U1.'+r['ball']
        require(named[k].split('/')[0]==r['pin'],f'MCU pin name mismatch at {k}')
        signals.append([r['ball'],r['pin'],r['domain'],named[k],'NC' if k in c.nc else c.names[c.net[k]],r['dk_net'],r['nucleo_net']])
    require(len(balls)==264 and len(peripherals)==89,'Incomplete source ledgers')
    return table(signals)
def check_converters(c):
    # Physical terminal groups. A source flag by itself cannot satisfy these tests.
    nets=[]
    for group in [
       'J9.A1 U6.A2 U7.1 U7.6 U9.3 U9.4 U10.3 U10.4',
       'J9.B1 U6.C2 U7.4 U7.8 U7.9 U8.5 U8.EP U9.2 U9.5 U10.2 U10.5 Q4.2 R419.2 R416.2 R421.2',
       'U1.E2 U7.2 U6.A1 R413.1 TP9.1','U1.L2 R418.1 R419.1','U6.B2 L1.1',
       'U1.L6 L1.2 R415.1 C445.1 TP14.1','U6.C1 R415.2 R416.1 R417.1 C445.2',
       'R417.2 Q4.3','R418.2 Q4.1','U7.7 L2.1','U7.3 R420.2 R421.1',
       'L2.2 R420.1 U8.8 TP4.1 R422.2','U7.5 R422.1','R413.2 U8.6',
       'U8.1 TP5.1','U9.1 TP2.1','U10.1 TP3.1','U1.F1 C436.1']:
        nets.append(c.tied(*group.split()))
    require(len(nets)==len(set(nets)), 'Regulator networks shorted')
    for ref,val in {'R415':'56k','R416':'160k','R417':'422k','R418':'150k','R419':'1M',
            'R420':'75k','R421':'24k','L1':'240n','L2':'2u2','C445':'100p','C436':'4u7'}.items():
        require(c.parts[ref].findtext('value')==val and not c.is_dnp(c.parts[ref]),'Review '+ref)
    c.tied('R131.2','R406.1','R410.2')
    c.tied('R410.1','U3.B4')
    for n,p in [('X1','U1.A7'),('X2','U1.D1'),('X3','U4.36')]:
        c.resistor(n+'.1',p,0)
    for pin,p in [('X1.3','U1.B7'),('X2.2','U1.C1'),('X3.3','U4.37')]:
        c.resistor(pin,p,0)
    for p in ['U1.G4','U1.P8']:c.resistor(p,'U1.A17',10000)
    c.tied('C487.1','U1.G3','TP8.1')
    c.tied('C487.2','U1.A17')
def check_bypass(c):
    """Sum nominal capacitance from the actual exported nets, independent of drawing labels."""
    ground=c.net['J9.B1']
    def load(pin):
        rail=c.net[pin]
        total=0
        for ref,part in c.parts.items():
            if not re.fullmatch(r'C{1,2}[0-9]+',ref) or c.is_dnp(part):continue
            if {c.net[ref+'.1'],c.net[ref+'.2']}!={ground,rail}:continue
            value=part.findtext('value')
            m=re.fullmatch(r'([0-9]+)([unp])([0-9]*)',value)
            require(m is not None,'Unknown capacitance '+value)
            total+=float(m[1]+'.'+m[3])*{'u':1,'n':.001,'p':.000001}[m[2]]
        return round(total,4)
    values=[load(pin) for pin in ('U8.1','U2.D1','U3.B4','U13.4')]
    require(values==[12.1,9.6,14.4,.2],f'Review U8 nominal output network {values}')
    return (f'U8 nominal shunt capacitance = {sum(values[:3]):.1f} uF before SD selection, '
            f'{sum(values):.1f} uF with SD_IO on 1.8 V. Review against DS12423, effective C and ESR.')
def inventory(c):
    import pcbnew
    b=pcbnew.LoadBoard(str(PCB))
    fp={f.GetReference():f for f in b.GetFootprints()}
    rows=[['reference','schematic_value','schematic_population','board_role','board_side','x_mm','y_mm','symbol_pin_ids','board_pad_ids','comparison']]
    counts=Counter()
    def refkey(ref):
        prefix,number=re.fullmatch(r'([A-Z]+)([0-9]+)',ref).groups()
        return prefix,int(number)
    for ref in sorted(set(c.parts)|set(fp),key=refkey):
        part=c.parts.get(ref)
        f=fp.get(ref)
        p=set(c.pins.get(ref,[]))
        q={a.GetNumber() for a in f.Pads() if a.GetNumber()} if f else set()
        pop=('DNP' if c.is_dnp(part) else 'proposed') if part is not None else ''
        if part is None:status='board only'
        elif not f:status='schematic only'
        elif not q:status='envelope without pads'
        elif p!=q:status='different pad IDs'
        else:status='same IDs only'
        counts[status]+=1
        desc=[f.GetValue(),'B' if f.IsFlipped() else 'T',f'{f.GetPosition().x/1e6-110:.3f}',f'{f.GetPosition().y/1e6-74:.3f}'] if f else ['']*4
        rows.append([ref,part.findtext('value') if part is not None else '',pop,*desc,len(p),len(q),status])
    require(all(a.GetNetCode()==0 for a in b.GetPads()),'Reassess comparison now that Main contains assigned PCB nets')
    return table(rows),[f'Main placement has {len(fp)} footprints. All pads are unassigned.',
        ', '.join(f'{status} = {n}' for status,n in sorted(counts.items()))+'.',
        'IDs are sets of pin or pad numbers, excluding blank pads. Repeated pad numbers count once.',
        'No footprint identity, orientation, association, clearance, routed parity or release is implied.']
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--refresh',action='store_true',help='replace PDF, review tables and review.txt after checks')
    args=parser.parse_args()
    with TemporaryDirectory() as d:
        tmp=Path(d)
        def cli(*cmd):
            return run('kicad-cli','sch',*cmd,PROJ)
        log=['TnK Rev 1   /   Native schematic review   /   KiCad '+run('kicad-cli','version')]
        cli('erc','--format','json','--severity-all','--exit-code-violations','-o',tmp/'erc.json')
        report=json.loads((tmp/'erc.json').read_text())
        require(len(report['sheets'])==14 and all(not s['violations'] for s in report['sheets']),'ERC review required')
        log+=['14 sheets. ERC has 0 errors, 0 warnings and 0 exclusions under the project settings.',
              'KiCad default ignored checks: '+', '.join(o['key'] for o in report['ignored_checks'])+'.']
        xml=tmp/'project.xml'
        cli('export','netlist','--format','kicadxml','-o',xml)
        root=ET.parse(xml).getroot()
        c=Circuit(root)
        signals=check_pins(root,c)
        check_converters(c)
        dnp=sum(c.is_dnp(p) for p in c.parts.values())
        log+=[f'{len(c.parts)} component references including {dnp} DNP, excluding power flags. {len(c.net)} physical pin instances.',
            f'{len(c.members)-len(c.nc)} connected networks plus {len(c.nc)} deliberate single-pin NCs.',
            'All physical pins accounted for. U1 through U4 pin functions match both source ledgers.',
            'Converter terminal groups, feedback values, oscillator links and boot pulls pass.']
        log+=run(sys.executable,HERE/'verify.py',xml).splitlines()[1:]
        log.append(check_bypass(c))
        (tmp/'svg').mkdir()
        cli('export','svg','-o',str(tmp/'svg')+'/' )
        log+=[run(sys.executable,HERE/'src/check_drawing.py',tmp/'svg')]
        parts,notes=inventory(c)
        log+=['',*notes,'']
        files={'pin-review.csv':signals,'placement-gaps.csv':parts}
        pdf=HERE/'TNK-Rev1.pdf'
        if args.refresh:
            cli('export','pdf','-o',tmp/pdf.name)
            pdf.write_bytes((tmp/pdf.name).read_bytes())
            for name,content in files.items():(HERE/name).write_text(content)
        for name,content in files.items():require((HERE/name).read_text()==content,'Stale '+name)
        require(re.search(r'^Pages:\s+14$',run('pdfinfo',pdf),re.M),'Wrong page count')
        log+=['A3 schematic PDF contains 14 pages.','SHA-256 of reviewed files']
        sources=[*HERE.glob('*.kicad_*'),HERE/'sym-lib-table',*HERE.glob('*.csv'),*HERE.glob('*.py'),
                 *HERE.glob('src/*.py'),*HERE.glob('data/*.csv'),pdf,PCB,HERE.parent/'fixture.csv',HERE.parent/'placement.csv']
        for p in sorted(sources):
            if p.suffix=='.kicad_prl' or p.name.startswith('~'):continue
            log.append(f'{digest(p)}  {p.relative_to(HERE.parent)}')
        text='\n'.join(log)+'\n'
        if args.refresh:(HERE/'review.txt').write_text(text)
        require((HERE/'review.txt').read_text()==text,'Review hash changed. Reinspect before --refresh.')
        print(text.split('SHA-256')[0])
if __name__=='__main__':
    main()
