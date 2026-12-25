#!/usr/bin/env python3
"""Rebuild the editable Rev 1 schematic into an empty directory."""
from draw import *
import argparse
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('destination',type=Path)
out=parser.parse_args().destination.resolve()
if out.exists() and any(out.iterdir()):parser.error('Use an empty output directory to protect manual edits')
def rows(name):
    with (BASE/'data'/name).open() as f:return list(csv.DictReader(f))
mcu={r['ball']:r for r in rows('mcu.csv')}
byname={r['pin']:k for k,r in mcu.items()}
per={ref:{r['pin']:r['signal'] for r in rows('peripherals.csv') if r['ref']==ref} for ref in ['U26','U25','U44']}
taken=set()
I,O,B,P,V,W='input','output','bidirectional','passive','power_in','power_out'
def lineitems(items):
    ans=[]
    for entry in items:
        if not entry:ans.append(None);continue
        k,*more=entry.split()
        b=k if k in mcu else byname[k]
        assert b not in taken,b
        taken.add(b)
        n=mcu[b]['pin']
        if len(more)>1:n+='/'+more[1]
        ans.append((b,n,more[0] if more else B))
    return ans
def cpu(s,num,x,y,w,left,right,step=5):
    return s.block('U1','STM32N657X0H3Q',x,y,w,lineitems(left),lineitems(right),step,num)
def page(file,short,title,info):
    p=Page(file,title,info);p.short=short;return p
def group(s,pins,keys,net,delta=6):
    pts=[pins[str(k)] for k in keys];pts.sort(key=lambda p:p[1])
    x,y,d=pts[0];xx=x+d*delta
    for i,(u,v,di) in enumerate(pts):
        assert u==x and di==d
        s.wire((x,v),(xx,v))
        if i:s.wire((xx,pts[i-1][1]),(xx,v))
        if i<len(pts)-1:s.dot(xx,v)
    s.wire((xx,y),(xx+d*5,y));s.tag(xx+d*5,y,net,d>0)
def caps(ids,v):return [('C'+str(i),v) for i in ids]
def tp(s,i,x,y,n):
    ref='TP'+str(i);pin=[('1','~',P,0,0,90,1)]
    register('TestPad',ref,'Test pad',1,['(circle (center 0 1.905)(radius 0.635)(stroke(width .254)(type default))(fill(type none)))'],pin,True)
    s.place('TestPad',ref,n,x,y,pin,(x,y-4),(x,y+3),size=1.12)
    s.wire((x-5,y),(x,y));s.tag(x-5,y,n,False)
def flag(s,x,y,n):
    num=sum(1 for r,u in USED if r.startswith('#FLG'))+1;ref='#FLG%03d'%num
    pin=[('1','~',W,0,0,90,1)]
    register('Driven',ref,'Driven',1,[seg((0,-1),(-1.6,-2),(0,-3),(1.6,-2),(0,-1))],pin,True)
    s.place('Driven',ref,'Rail source',x,y,pin,(x,y-5),(x,y+2.7),size=1.04)
    s.wire((x-6,y),(x,y));s.tag(x-6,y,n,False)
def path(s,l,r,ref,v,mid,n1=None,n2=None,k='R'):
    x,y,_=l;z,t,_=r;assert y==t and x<mid<z,(ref,l,r)
    s.part(ref,v,mid,y,k)
    s.wire((x,y),(mid-4,y));s.wire((mid+4,y),(z,y))
    if n1:s.tag(x+5,y,n1)
    if n2:s.tag(z-5,y,n2,False)
def connector(s,ref,val,x,y,w,signals,step=5):
    pins=s.block(ref,val,x,y,w,[(n,t or 'RESERVED') for n,t in signals],step=step)
    s.leads(pins,dict(signals))
    return pins
# 1. The root is also the board boundary drawing.
s=page('main','Interfaces','Main Board    /    Power and Safety interfaces',
       'V1.2    •    5 V only at J9    /    J10 is a logic link    /    contact assignments are provisional and require matching peer drawings')
s.head(14,29,'01A    Regulated input from Power')
s.head(136,29,'01B    Dedicated stop request and SPI5    /    common-return bench option')
J9=[(k+str(i),n) for k,n in [('A','MAIN_5V'),('B','GND')] for i in range(1,4)]
p=s.block('J9','Keyed 2x3 right-angle SMT',20,47,47,[],J9+[('MP1','SMT HOLD'),('MP2','SMT HOLD')],
          info='Provisional cable header on Main rear face. No through-board tabs under J5. Confirm 5 V rating and keying.')
group(s,p,['A1','A2','A3'],'MAIN_5V');group(s,p,['B1','B2','B3'],'GND')
s.nc(p['MP1']);s.nc(p['MP2'])
flag(s,111,47,'MAIN_5V');flag(s,111,64,'GND')
s.bank(42,95,'MAIN_5V',[('C240','10u'),('C241','100n')])
tp(s,1,90,96,'MAIN_5V');tp(s,6,90,109,'GND')
s.notes(14,121,['Power supplies a current-limited 5 V branch. Validate startup and reverse-current protection.',
                'A/B are geometry IDs. Confirm the mating view, polarity and sharing before ordering.',
                'Keep MP1 and MP2 floating. SMT only behind J5. Use one source. No VBUS tie.',
                'Input protection U11, bulk capacitance, supervisor and watchdog remain open.'])
safe=[('D12','STOP_REQ',O),('R14','SPI5_NSS',O),('A12','SPI5_SCK',O),('T11','SPI5_MOSI',O),('C2','SPI5_MISO',I)]
u=cpu(s,1,137,47,56,[],[b+' '+typ+' '+n for b,n,typ in safe],10)
# The FX23L has two signal rows of ten plus four power contacts. The drawing
# groups by function. P1-P4 are local IDs for the electrically unused power pins.
J10=sum(([(str(2*i+1),n),(str(2*i+2),'GND')] for i,(_,n,t) in enumerate(safe)),[])
J10+=[(str(i),None) for i in range(11,21)]+[(f'P{i}',None) for i in range(1,5)]
p=s.block('J10','FX23L-20P-0.5SV12',265,47,47,
          [(k,n or 'SPARE') for k,n in J10[:12]],
          [(k,'POWER' if k.startswith('P') else 'SPARE') for k,n in J10[12:]],
          info='Candidate on Main rear face. Confirm SJ10 mating orientation and 12 mm stack. Leave 11-20 and P1-P4 open on both boards.')
for i,(b,n,t) in enumerate(safe):
    path(s,u[b],p[str(i*2+1)],f'R{401+i}',('0R' if i in (0,4) else '22R'),221,n+'_IO',n)
    s.lead(p[str(i*2+2)],'GND')
s.nc(p['11']);s.nc(p['12'])
for n,i,x in [('STOP_REQ',13,161),('SPI5_SCK',10,192),('SPI5_MISO',11,224),('SPI5_MOSI',12,256)]:tp(s,i,x,107,n)
s.notes(136,119,['PD6 goes to a Safety interrupt independently of SPI. The Safety team defines request polarity and receiver bias.',
 'Main is the proposed SPI controller. Select AF5. Tune source resistors after edge measurements. Terminate MISO at Safety.',
 'For separate grounds replace the direct link with a qualified isolated interface. Verify power-off injection in both directions.',
 'TMS570 on Safety owns the OSSD pairs, EDM and four field inputs. Faults and timeouts must turn outputs off.',
 'Measure decision to IRQ entry against the <100 us event target. Verify CRC, heartbeat, counter and timeout separately.'])
s.line(128,29,128,139);s.line(13,144,317,144)
s.head(14,150,'Drawing index    /    open each sheet for circuitry and review conditions')
s.note(14,206,'Bench bring-up only   •   No direct machine control   •   No assignment is approved for a production harness.',1.45,True,'148 66 30')
# Append new objects after the original ones to retain all existing UUIDs.
for pin,_ in J10[12:]:s.nc(p[pin])
s.note(136,139,'J10 mates to SJ10 across 12 mm. Leave 11–20 and all four power contacts open. P1–P4 are provisional local IDs.')
s.note(14,137,'Route the J9 cable around Safety to P9 on Power. Keep the two supply branches separate.')
def write_ports():
    with (out/'interfaces.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(['reference','pad_id','proposed_net','connection','status'])
        for ref,nom,where in [('J9',J9,'Power 5 V harness'),('J10',J10,'J10 to SJ10 mezzanine'),('J4',J4,'PHY-side flex to magnetics'),('J5',J5,'Camera and auxiliary sensors'),('J6',J6,'Optical indicators'),('J7',J7,'SWD fixture'),('J8',J8,'UART fixture')]:
            for pin,n in nom:w.writerow([ref,pin,n or 'NC',where,'PROPOSED'])
def dev(src,pin,t=P):return (str(pin),per[src][str(pin)],t)
def linkbank(s,x,y,rail,src,r,c,n):
    s.branch('R'+str(r),'0R',x,y,src,rail)
    flag(s,x+44,y,rail)
    s.bank(x-5,y+16,rail,[('C'+str(c+j),['4u7','100n'][j%2]) for j in range(2*n)])
def mempins(ps):
    return [('PP'+str(i)) for i in range(16)]+['PO2','PO3','PO4','PO0'] if ps else ['PN'+str(j) for j in [2,3,4,5,8,9,10,11,0,6,1]]
for ps in (True,False):
    src='U26' if ps else 'U25';tag='RAM' if ps else 'NOR'
    ports=mempins(ps)
    names=['D'+str(i) for i in range(16 if ps else 8)]+(['DQS0','DQS1','CLK','CE_N'] if ps else ['DQS','CLK','CS_N'])
    pads='D3 D2 C4 D4 D5 E3 E2 E1'.split()+('C2 B1 A2 A4 A5 B4 B5 C5 C3 B3 B2 A3' if ps else 'C3 B2 C2').split()
    s=page('02-psram' if ps else '03-nor',tag+' memory',
           'Working memory    /    x16 PSRAM    •    32 MiB' if ps else 'Boot and model storage    /    x8 NOR    •    128 MiB',
           'MB1939 C-02    /    '+src+'    •    XSPIM port '+('1    /    VDDIO2' if ps else '2    /    VDDIO3')+'    •    Switched 1.8 V    /    separate link for rail measurement')
    s.head(14,29,'Bus mapping    /    fitted zero-ohm series links')
    s.head(221,29,'Memory supply and bias')
    u=cpu(s,2 if ps else 3,14,45,43,[],[p+' '+(O if j>=len(names)-2 else B)+' '+names[j] for j,p in enumerate(ports)],7)
    rail=tag+'_1V8'
    supplies=['D1','E4'] if ps else ['B4','D1','E4']
    grounds=['C1','E5'] if ps else ['B3','C1','E5']
    unconnected=[] if ps else ['A2','A3','B1','B5','C5']
    right=[dev(src,k,V) for k in supplies]+[None]+[dev(src,k,V) for k in grounds]
    if not ps:right += [None,dev(src,'A4',I),dev(src,'A5'),None]+[dev(src,k) for k in unconnected]
    p=s.block('U2' if ps else 'U3','APS256XXN-OBR-BG' if ps else 'MX66UW1G45GXDI00',144,45,45,
        [dev(src,k,I if i>=len(pads)-2 else B) for i,k in enumerate(pads)],right,7)
    for i,(port,pad,n) in enumerate(zip(ports,pads,names)):
        signal=tag+'_'+n;ref='R'+str(i+(101 if ps else 121))
        if not ps and n=='CS_N':
            y=p[pad][1]
            path(s,u[byname[port]],(108,y,0),ref,'0R',79,signal+'_IO','CS_BIAS')
            path(s,(108,y,0),p[pad],'R406','0R',116,None,signal)
        else:path(s,u[byname[port]],p[pad],ref,'0R',100,signal+'_IO',signal)
    group(s,p,supplies,rail);group(s,p,grounds,'GND')
    for k in unconnected:s.nc(p[k])
    linkbank(s,243,45,rail,'V1V8',407 if ps else 408,401 if ps else 405,len(supplies))
    s.branch('R409' if ps else 'R410','10k',244,91,rail,'RAM_CE_N' if ps else 'CS_BIAS')
    if ps:
        s.head(221,111,'Length matching    /    DK sheet 6')
        s.notes(221,120,['Use one capacitor pair at D1/C1 and one at E4/E5.',
          'Use the actual package delays and board propagation speed.',
          '45–55 ohm lines. Within each byte match data and DQS to 1.27 mm.',
          'Match clock to each byte within 2.54 mm and CE to clock within 17.78 mm.',
          'Recalculate the timing margin for the actual stack and speed grade.'])
        s.notes(221,158,['PSRAM has no reset contact. Verify recovery after MCU-only reset.',
            'Check power removal and restart against AN5967 and the memory data.',
            'AP Memory device suffix and footprint require procurement approval.',
            'Confirm latency, DQS training and memory tests across temperature.',
            'Keep Power converter fields and cable returns outside this region.'])
    else:
        s.leads(p,{'A4':'NOR_RST_N','A5':'NOR_ECS_N'})
        s.branch('R411','10k',244,105,rail,'NOR_RST_N')
        s.branch('R412','10k',244,119,rail,'NOR_ECS_N')
        s.branch('D4','BAT60J',244,133,'NOR_RST_N','NRST','D');tp(s,16,294,119,'NOR_ECS_N')
        s.head(14,152,'Boot review    /    DK sheet 7')
        s.notes(14,161,['Keep both select links and the pull-up between them. The diode cathode faces NRST. Confirm physical diode pin numbering.',
           'B1 and B5 are DNU. Leave A2, A3 and C5 unused. Fit a capacitor pair at each of B4/B3, D1/C1 and E4/E5.',
           '45–55 ohm lines. Match DQ, DQS and clock within 1.27 mm including package delays. CS to clock within 19.05 mm.',
           'Confirm cold boot and signed image recovery using the loader built for this device and port configuration.'])
# Supply distribution
s=page('04-mcu-power','MCU supplies','MCU supply and return balls    /    external core converter',
       'MB1939    /    AN5967 external SMPS option    •    Maintain individual local capacitors even where rail names are shared')
def balls(names):
    return [k for n in names.split() for k,r in mcu.items() if r['pin']==n]
groups_l=[('VDD_IO',balls('VDD VDDIO4 VBAT')),('AON_1V8',balls('PDR_ON VDDA18AON')),('VCORE',balls('VDDCORE VDDCSI')),
        ('V1V8',balls('VDDIO2 VDDIO3 VDDA18USB VDDA18ADC VDDA18PLL VDDA18CSI VREF+')),('SD_IO',balls('VDDIO5')),('V3V3',['A4']),('V08CAP',['F1'])]
groups_r=[('GND',balls('VSS VSSSMPS VSSAPMU VSSAON VSSA VREF- VDDSMPS VDDA18PMU')),('SMPS_FLOAT',balls('VFBSMPS VLXSMPS'))]
def supply_keys(groups):return [k+' '+(P if n in ['V08CAP','SMPS_FLOAT'] else V) for n,ks in groups for k in ks]
s.head(14,29,'Domain assignments');s.head(149,29,'Local bypass    /    values subject to bias and tolerance checks')
u=cpu(s,4,45,43,54,supply_keys(groups_l),supply_keys(groups_r),4)
for n,keys in groups_l+groups_r:group(s,u,keys,n)
s.bank(168,43,'VCORE',[('CC'+str(i),'1u') for i in range(1,11)])
s.bank(168,71,'V1V8',caps(range(411,421),'100n')+[('C488','100n'),('C421','1u')],dx=12)
s.bank(168,99,'VDD_IO',caps(range(422,431),'100n'))
s.bank(168,127,'SD_IO',caps([431,432],'100n'));s.bank(226,127,'AON_1V8',caps([433,434],'100n'))
s.bank(279,127,'V3V3',[('C435','1u')]);s.bank(168,155,'V08CAP',[('C436','4u7')])
s.notes(197,157,['F1 has its own capacitor. No external load.',
    'Reserve local pairs at the ADC reference and VBAT.',
    'Connect VDDCSI to the external core rail. Filter and verify noise at the camera.'])
s.notes(149,183,['SMPS_FLOAT joins only G2 and J1–J6. Leave the group electrically floating.',
    'G1 and K1–K6 go to ground with the internal converter disabled. Check the external supply boot configuration.',
    'Validate physical return vias and placement at each pad. This sheet aggregates parallel components by net.'])
s=page('05-rails','Supply sequence','Standby rails and switched supplies    /    J9 input',
       'Controlled 5 V input    •    Short monitor links replace DK current meters    •    Review all ramp, thermal and output-discharge limits')
s.head(14,29,'First stage    /    applied whenever the 5 V harness is powered')
for j,(rail,suffix) in enumerate([('VDD_IO','33'),('AON_1V8','18')]):
    x=44+j*151
    p=s.block('U'+str(9+j),'LD39020ADTPU'+suffix+'R',x,46,38,[('4','VIN',V),('3','EN',I)],[('1','OUT',W),('2','GND',V),('5','EP',V)],6)
    group(s,p,['4','3'],'MAIN_5V');group(s,p,['2','5'],'GND');s.lead(p['1'],rail)
    s.bank(x,76,'MAIN_5V',caps([437+3*j],'1u'));s.bank(x+53,76,rail,caps([438+3*j,439+3*j],'1u'))
    tp(s,2+j,x+83,46,rail)
s.line(14,103,316,103)
s.head(14,112,'Secondary enable    /    MCU output')
u=cpu(s,5,14,130,42,[],['E2 output','L2 output VOS'],10);s.leads(u,{'E2':'PWR_ON','L2':'VOS_SEL'})
tp(s,9,99,130,'PWR_ON');tp(s,15,99,146,'GND')
s.notes(14,162,['PWR_ON enables U6 and U7. U8 also needs V3V3.',
    'Do not force the MCU enable pin from Power.',
    'VDD_IO is 3.3 V. AON_1V8 is 1.8 V.',
    'Prove rail sequencing at insertion, power loss and restart.',
    'Confirm watchdog and brownout cooperation with Safety.'])
s.line(120,111,120,197)
s.head(133,112,'Switched 1.8 V    /    VDDIO2, VDDIO3, memories and analog domains')
p=s.block('U8','LD56100DPU18R',197,132,40,[('7','IN',V),('8','IN',V),('6','EN',I),('3','LCON',I)],[('1','OUT',W),('2','OUT',P),('4','FB',I),('5','GND',V),('EP','PAD',V)],6)
group(s,p,'78','V3V3');group(s,p,'124','V1V8');group(s,p,['5','EP'],'GND')
for k,ref,n in [('6','R413','PWR_ON'),('3','R414','GND')]:
    y=p[k][1];s.part(ref,'0R',173,y);s.wire((177,y),(197,y));s.wire((169,y),(157,y));s.tag(157,y,n,False)
s.bank(169,174,'V3V3',caps([443],'10u'));s.bank(235,174,'V1V8',caps([444],'10u'))
tp(s,5,291,132,'V1V8')
s.notes(133,196,['R414 selects 0.5 A mode. At 0.5 A the pass element alone dissipates 0.75 W nominal.',
    'Review 36.1 uF distributed nominal load against DS12423 before release. Confirm effective capacitance, ESR and stability.'])
s=page('06-converters','Core and 3V3','Local buck converters    /    VOS selection',
       'MB1939 C-02 sheet 5    •    Check fitted values and stability against selected component revisions    /    no measured power margin yet')
s.head(14,29,'Core    /    PF4 low selects nominal 0.81 V    •    high selects nominal 0.89 V')
p=s.block('U6','TPS62088YFP',45,47,36,[('A2','VIN',V),('A1','EN',I),('C2','GND',V)],[('B2','SW',O),('B1','PG','open_collector'),('C1','FB',I)],8)
s.leads(p,{'A2':'MAIN_5V','A1':'PWR_ON','C2':'GND','B1':'CORE_PG'})
def mos(s,ref,value,x,y):
    # Left gate, drain above, source below. Gate pin 1, source 2, drain 3.
    shape=[seg((-3,-2.4),(-3,2.4)),seg((-5,0),(-3,0)),seg((0,-4),(0,-2),(-2,-2)),
           seg((0,4),(0,2),(-2,2)),seg((-2,0),(0,0),(0,2)),seg((-1.8,0),(-.85,-.5),(-.85,.5),(-1.8,0))]
    shape += [seg((-2,t-.62),(-2,t+.62)) for t in (-2,0,2)]
    pins=[('1','G',I,-7,0,0,2),('2','S',P,0,6,90,2),('3','D',P,0,-6,270,2)]
    register('NMOS_GSD',ref,value,1,shape,pins,True)
    return s.place('NMOS_GSD',ref,value,x,y,pins,(x+3,y-1),(x+3,y+1.3),align='left',size=1.10)
def buck(s,y,xstart,x,v,li,lv,hi,lo,rv,rl):
    s.part(li,lv,x-22,y,'L');s.wire((xstart,y),(x-26,y));s.wire((x-18,y),(x,y),(x+18,y))
    s.tag(x+18,y,v);s.dot(x,y)
    s.part(hi,rv,x,y+8,v=True);s.wire((x,y),(x,y+4));s.wire((x,y+12),(x,y+16))
    s.wire((xstart,y+16),(x,y+16));s.dot(x,y+16)
    s.part(lo,rl,x,y+24,v=True);s.wire((x,y+16),(x,y+20));s.wire((x,y+28),(x,y+32),(x+6,y+32));s.tag(x+6,y+32,'GND')
buck(s,47,81,144,'VCORE','L1','240n','R415','R416','56k','160k')
s.part('C445','100p',132,55,'C',True);s.wire((132,47),(132,51));s.dot(132,47);s.wire((132,59),(132,63));s.dot(132,63)
s.wire((144,63),(176,63),(176,67));s.part('R417','422k',176,71,v=True)
s.wire((176,75),(176,81));mos(s,'Q4','Si1062X',176,87);s.wire((176,93),(176,99),(182,99));s.tag(182,99,'GND')
s.part('R418','150k',144,87);s.wire((148,87),(169,87));s.wire((140,87),(121,87),(108,87));s.tag(108,87,'VOS_SEL',False)
s.part('R419','1M',121,95,v=True);s.wire((121,87),(121,91));s.dot(121,87);s.wire((121,99),(121,103),(127,103));s.tag(127,103,'GND')
s.bank(43,84,'MAIN_5V',caps([446,447],'10u'));tp(s,17,87,77,'CORE_PG')
s.bank(230,47,'VCORE',caps(range(448,452),'22u'));flag(s,228,85,'VCORE');tp(s,14,280,85,'VCORE')
s.line(14,112,317,112);s.head(14,121,'Switched 3.3 V    /    Ethernet, SD, camera option and U8 input')
p=s.block('U7','ST1S31PUR',45,139,36,[('1','VIN_A',V),('6','VIN_SW',V),('2','EN',I),('4','GND',V),('8','GND',V),('9','EP',V)],
     [('7','SW',O),('5','PG','open_collector'),('3','FB',I)],8)
group(s,p,'16','MAIN_5V');group(s,p,'489','GND');s.leads(p,{'2':'PWR_ON','5':'3V3_PG'})
buck(s,139,81,144,'V3V3','L2','2u2','R420','R421','75k','24k')
s.branch('R422','560R',114,185,'3V3_PG','V3V3')
s.bank(193,139,'MAIN_5V',[('C452','10u'),('C453','1u')]);s.bank(261,139,'V3V3',caps([454,455],'22u'))
flag(s,200,177,'V3V3');tp(s,4,259,177,'V3V3')
s.notes(14,196,['Keep each hot loop local. Kelvin-sense VCORE at the MCU and V3V3 at its output bank. TP17 needs an external pull-up to a compatible rail for PG readout.',
    'Review the 560 ohm PG pull-up and total sink current. Set VOS before raising the operating frequency and check the transient at the MCU.'])
s=page('07-rgmii','RGMII and MDI','Gigabit Ethernet    /    RGMII to four MDI pairs',
       'MB1939 C-02 sheet 13    •    3.3 V I/O    /    PHY on Main    /    J4 is upstream of the isolation transformer')
s.head(14,29,'MAC    /    series damping and clock');s.head(226,29,'J4    /    rear magnetics carrier')
ports='PF0 PF11 PF12 PF13 PG3 PG4 PF7 PF10 PF14 PF15 PF8 PF9 PF2 PD1 PD12 PD3'.split()
rg=[20,19,18,17,16,15,27,26,25,24,23,22,35,13,14,31]
mdipins=[1,2,4,5,6,7,9,10]
u=cpu(s,6,14,45,50,[],[port+' '+(O if i<6 or i==13 else B if i==14 else I)+' '+per['U44'][str(num)].split('_')[0] for i,(port,num) in enumerate(zip(ports,rg))],7)
p=s.block('U4','RTL8211F-CG',142,45,60,[dev('U44',k,I if i<6 or i==13 else B if i==14 else 'open_collector' if i==15 else O) for i,k in enumerate(rg)],
        [dev('U44',k,B) for k in mdipins],7,1)
for i,(port,num) in enumerate(zip(ports,rg)):
    b=byname[port];n=mcu[b]['dk_net'];x,y,_=u[b]
    if i<=12:
        path(s,u[b],p[str(num)],'R'+str(132+i if i<6 else 157+i-6),'22R',92 if i<6 else 114,n,n+'_PHY')
    else:s.lead(u[b],n,9);s.lead(p[str(num)],n,9)
mdi=['MDI'+str(i//2)+'_'+('N' if i%2 else 'P') for i in range(8)]
for k,n in zip(mdipins,mdi):s.lead(p[str(k)],n)
J4=[(str(i),'GND') for i in range(1,16)]
for j,n in enumerate(mdi):
    k=2+(j//2)*3+j%2;J4[k-1]=(str(k),n)
connector(s,'J4','FH41 • 15-way',266,45,44,J4,6)
s.line(14,159,316,159)
s.head(14,168,'Strap values sampled during PHY reset    /    place on the MCU side of the corresponding series link')
for j,(port,hi) in enumerate(zip(ports[6:12],[0,0,1,1,0,1])):
    s.branch('R'+str(423+j),'4k7',43+(j%3)*65,181+(j//3)*11,mcu[byname[port]]['dk_net'],'ETH_D3' if hi else 'GND')
s.notes(217,178,['J4 assignments are provisional. GND is Main return.',
    'Route four 100 ohm differential pairs. Keep pairs together.',
    'Use a single, qualified isolation stage at the rear M12.',
    'No Power Board hop. No PoE or magnetics on this sheet.',
    'Check the actual center taps, TVS and shield bonds.'])
s=page('08-phy','PHY support','Ethernet bias, clock and local converter',
      'RTL8211F-CG    /    verify ordering suffix and temperature grade    •    confirm address 001 and delay configuration on hardware')
s.head(14,29,'PHY supplies and controls');s.head(148,29,'Local filtering    /    keep both sides of L3 shorter than 5 mm')
powerpins=[11,40,28,29,3,8,38,21,41]
other=[30,39,12,36,37,32,33,34]
p=s.block('U4','RTL8211F-CG',45,45,62,[dev('U44',j,V) for j in powerpins],[dev('U44',j,O if j in [30,37] else B if j in [32,33,34] else P if j==39 else I) for j in other],7,2)
for keys,n in [([11,40],'ETH_A3'),([28,29],'ETH_D3'),([3,8,38],'ETH_A1'),([21],'ETH_D1'),([41],'GND')]:group(s,p,keys,n)
ctrl=['PHY_SW','RSET','PHY_RST_N','PHY_XI','PHY_XO','CFG_EXT','CFG_LD0','CFG_LD1']
s.leads(p,dict(zip(other,ctrl)))
s.branch('R429','0R',171,43,'V3V3','ETH_3V3')
s.branch('L3','4u7 1A',240,43,'PHY_SW','ETH_1V05','L')
s.bank(291,38,'ETH_1V05',[('C456','22u'),('C457','100n')])
cnum=458
for i,(n,ref,val,src,n22,n100) in enumerate([('ETH_A3','FB1','100R@100M','ETH_3V3',1,3),('ETH_D3','FB2','100R@100M','ETH_3V3',2,5),
        ('ETH_A1','R430','0R','ETH_1V05',1,3),('ETH_D1','R431','0R','ETH_1V05',1,1)]):
    y=65+24*i
    s.branch(ref,val,162,y,src,n,'FB' if i<2 else 'R')
    flag(s,202,y,n)
    s.bank(233,y-6,n,caps(range(cnum,cnum+n22),'22u')+caps(range(cnum+n22,cnum+n22+n100),'100n'),dx=11)
    cnum+=n22+n100
for i,(net,dest,val) in enumerate([('RSET','GND','2k49 1%'),('PHY_RST_N','ETH_3V3','10k'),('ETH_MDC','ETH_D3','1k5'),('ETH_MDIO','ETH_D3','1k5'),('ETH_MDINT','ETH_D3','1k5'),('CFG_EXT','ETH_D3','4k7'),('CFG_LD0','GND','4k7'),('CFG_LD1','GND','4k7')]):
    s.branch('R'+str(i+432),val,42+65*(i//4),122+12*(i%4),net,dest)
s.branch('D7','BAT60J',42,172,'PHY_RST_N','NRST','D')
def crystal(s,ref,val,x,y,c1,cap,r1,ln,rn,case=True):
    # Resonator, ground case and symmetric series and load networks.
    pins=[('1','~',P,-4,0,0,2),('3' if case else '2','~',P,4,0,180,2)]
    sh=[rect(-.68,-1.4,.68,1.4),seg((-1.25,-1.6),(-1.25,1.6)),seg((1.25,-1.6),(1.25,1.6)),seg((-2,0),(-1.25,0)),seg((1.25,0),(2,0))]
    if case:
        pins += [('2','~',P,-1,5,90,2),('4','~',P,1,5,90,2)]
        sh += [seg((-2.1,2),(-2.1,3),(2.1,3),(2.1,2))]
    key='XTAL4' if case else 'XTAL2'
    register(key,ref,val,1,sh,pins,True)
    s.place(key,ref,val,x,y,pins,(x,y-6),(x,y-3.6))
    for i,(d,n) in enumerate([(-1,ln),(1,rn)]):
        xx=x+d*14;s.wire((x+4*d,y),(xx,y),(x+23*d,y));s.dot(xx,y)
        s.part('R'+str(r1+i),'0R',x+d*27,y)
        s.wire((x+31*d,y),(x+39*d,y));s.tag(x+39*d,y,n,d>0)
        s.part('C'+str(c1+i),cap,xx,y+9,'C',True)
        s.wire((xx,y),(xx,y+5));s.wire((xx,y+13),(xx,y+17),(x+d,y+17))
        if case:s.wire((x+d,y+5),(x+d,y+17));s.dot(x+d,y+17)
    s.wire((x-1,y+17),(x+1,y+17))
    s.wire((x+14,y+17),(x+20,y+17));s.tag(x+20,y+17,'GND');s.dot(x+14,y+17)
crystal(s,'X3','25 MHz',227,170,475,'6p8',440,'PHY_XI','PHY_XO')
s.notes(14,186,['Read PHY address and both delay straps after reset. Avoid adding a second delay in software.',
    'Hold MCU RX pads high impedance during strap sampling. Recheck LED bias without the jack.',
    'Verify thermal grade, clock load and the 1.05 V switch loop before layout.'])
def contacts(lst):return [(str(j+1),n) for j,n in enumerate(lst)]
def cm(s,r,x,y,pos,neg):
    f=s.block(r,'ECMF2-40A100N6',x,y,37,[('5','IN–'),('6','IN+'),('4','GND',V)],[('2','OUT–'),('1','OUT+'),('3','GND',V)],6)
    s.leads(f,{'1':pos+'_F','2':neg+'_F','3':'GND','4':'GND'})
    return f
s=page('09-camera','Camera and sensors','Two-lane CSI-2 and sensor controls    /    optical carrier',
       'MB1939 CN14    /    22 contacts plus two hold-downs    •    Check exact camera, adapter, orientation, voltage and clock source before connecting')
s.head(14,29,'CSI-2    /    100 ohm differential target');s.head(225,29,'J5    /    DK-compatible direction and pin order')
lanes=[('U5','T5','CSI_D0'),('U4','T4','CSI_D1'),('U3','T3','CSI_CK')]
lp=[]
for a,b,n in lanes:lp += [a+' input',b+' input',None,None,None]
ctrl=[('D5','TOF_LPN',O),('E5','TOF_INT',I),('E4','IMU_INT1',I),('E3','IMU_INT2',I),('D7','CAM_RST_N',O),('C12','CAM_EN',O),('D8','I2C1_SCL',B),('A9','I2C1_SDA',B)]
u=cpu(s,7,20,46,48,[],lp[:-2]+['P5 passive',None]+[b+' '+t+' '+n for b,n,t in ctrl],6)
for j,(a,b,n) in enumerate(lanes):
    f=cm(s,'F'+str(3+j),131,46+30*j,n+'_P',n+'_N')
    for k,ball,pol in [('5',a,'N'),('6',b,'P')]:
        x,y,_=u[ball];s.wire((x,y),f[k][:2]);s.tag(x+8,y,n+'_'+pol)
s.leads(u,{b:n for b,n,t in ctrl})
s.wire(u['P5'][:2],(98,124));s.part('R442','200R 1%',102,124);s.wire((106,124),(115,124));s.tag(115,124,'GND')
J5=contacts(['GND','CSI_D0_N_F','CSI_D0_P_F','GND','CSI_D1_N_F','CSI_D1_P_F','GND','CSI_CK_N_F','CSI_CK_P_F',
            'GND','TOF_LPN','TOF_INT','GND','IMU_INT1','IMU_INT2','GND','CAM_RST_N','CAM_EN','GND','I2C1_SCL','I2C1_SDA','CAM_3V3'])+[('S1','GND'),('S2','GND')]
connector(s,'J5','2-1734592-2',259,46,47,J5,6)
s.branch('R443','0R',152,139,'V3V3','CAM_3V3')
s.bank(201,133,'CAM_3V3',caps([477],'1u'))
for i,n in enumerate(['I2C1_SCL','I2C1_SDA','CAM_RST_N','CAM_EN']):
    s.branch('R'+str(444+i),'1k5' if i<2 else '10k',131+(i//2)*64,161+11*(i%2),'VDD_IO' if i<2 else 'CAM_3V3',n,dnp=i>=2)
s.notes(14,190,['Only the switched V3V3 link is proposed. Confirm current and off-state injection from VDD_IO. Do not parallel a second 3.3 V source.',
    'The 22-way cable has no MCLK contact. Verify local clock, translation and rails for IMX335, VL53L5CX and ISM330DLC.',
    'Check total pull-ups, interrupts, reset state and 7-bit addresses. Leave the two optional camera control pulls unpopulated.'])
s=page('10-indicators','Optical indicators','Front indication    /    three low-side channels',
       'Proposed GPIOs from deleted DK header functions    •    external optical board must provide a separate current limiter on each channel')
s.head(14,29,'MCU outputs    /    positive logic');s.head(228,29,'J6    /    common positive supply')
colors=['YELLOW','RED','GREEN'];gp=['PD0','PD5','PD7']
u=cpu(s,8,18,57,48,[],[b+' output '+n for b,n in zip(gp,colors)],44)
J6=contacts(['V3V3']+['LED_'+n+'_K' for n in colors]);connector(s,'J6','GH • 4-way',260,57,44,J6,9)
for j,n in enumerate(colors):
    y=57+44*j
    s.part('R'+str(448+j),'100R',95,y);s.wire((66,y),(91,y));s.wire((99,y),(123,y),(153,y));s.dot(123,y)
    s.part('R'+str(451+j),'100k',123,y+10,v=True);s.wire((123,y),(123,y+6));s.wire((123,y+14),(123,y+18),(160,y+18))
    mos(s,'Q'+str(1+j),'N-MOS / 3V3',160,y)
    s.wire((160,y+6),(160,y+18),(173,y+18));s.dot(160,y+18);s.tag(173,y+18,'GND')
    s.wire((160,y-6),(160,y-12),(173,y-12));s.tag(173,y-12,'LED_'+n+'_K')
s.notes(221,113,['Indicator only. No safety credit for color or blink.',
   'Confirm color order and display policy with Firmware.',
   'Provide an independent resistor or regulated driver per LED.',
   'Size for worst-case supply, LED voltage and required intensity.',
   'Confirm gate threshold, on-resistance, harness ESD and power.',
   'Review glare into the camera and ToF receiver.'])
s.head(221,151,'Local power and firmware status')
# The two small Main indicators remain inside the case.
u=cpu(s,9,218,178,35,[],['PB0 output RUN'])
s.lead(u['E15'],'RUN')
for i,(net,col) in enumerate([('V3V3','Power'),('RUN','Status')]):
    y=162+i*27
    s.wire((269,y),(275,y));s.tag(269,y,net,False)
    s.part('R'+str(477+i),'1k',279,y)
    s.wire((283,y),(291,y))
    s.part('D'+str(1+i),col,295,y,'LED')
    s.wire((299,y),(305,y));s.tag(305,y,'GND')
s.note(14,188,'Do not attach unballasted LEDs. The connector is for a matched optical assembly only.',1.46,True,'148 66 30')
s=page('11-sd','microSD','Removable storage    /    SDMMC2 four-bit',
      'MB1939 C-02    /    distinguish card power from the switchable I/O bank    •    confirm socket contact numbering before footprint assignment')
s.head(14,29,'Bus and card detect');s.head(125,29,'Protection at socket');s.head(239,29,'J3    /    internal service')
sd=[('PC0','SD_D2'),('PE4','SD_D3'),('PC3','SD_CMD'),('PC2','SD_CK'),('PC4','SD_D0'),('PC5','SD_D1'),('PN12','SD_DET'),('PO5','SD_SEL'),('PQ7','SD_EN')]
u=cpu(s,10,17,45,43,[],[a+' '+(I if b=='SD_DET' else O if b in ['SD_EN','SD_SEL','SD_CK'] else B)+' '+b for a,b in sd],6)
for a,n in sd:s.lead(u[byname[a]],n)
for j,nets in enumerate([['SD_D1','SD_D0','GND',None,None],['SD_CK','SD_CMD','GND','SD_D3','SD_D2']]):
    p=s.block('U'+str(30+j),'HSP051-4M10',136,45+36*j,38,[(str(i+1),'GND' if i==2 else 'I/O') for i in range(5)],
                 [(str(10-i),'GND' if i==2 else 'I/O') for i in range(5)],5)
    for i,n in enumerate(nets):s.leads(p,{i+1:n,10-i:n})
J3=contacts(['SD_D2','SD_D3','SD_CMD','VDD_SD','SD_CK','GND','SD_D0','SD_D1','GND','SD_DET','GND','GND','GND','GND'])
connector(s,'J3','PJS008-2003-1',256,45,44,J3,5)
for i,n in enumerate(['SD_D0','SD_D1','SD_D2','SD_D3','SD_CMD','SD_DET']):
    s.branch('R'+str(454+i),'47k' if i<4 else '10k',35+64*(i%3),112+10*(i//3),'SD_IO' if i<5 else 'V1V8',n)
s.line(14,131,316,131);s.head(14,138,'Controlled 3.3 V card supply');s.head(202,138,'VDDIO5 selection    /    PO5')
p=s.block('U12','TPS22919',43,152,37,[('1','VIN',V),('3','ON',I),('2','GND',V)],[('6','VOUT',W),('5','QOD'),('4','NC')],7)
s.leads(p,{1:'V3V3',3:'SD_ON',2:'GND',6:'VDD_SD',5:'SD_QOD',4:None})
for i,(r,v,a,b,k) in enumerate([('R460','10k','PWR_ON','SD_ON','R'),('D5','BAT60J','SD_ON','SD_EN','D'),('D6','BAT60J','SD_ON','NRST','D'),('R461','0R','SD_QOD','VDD_SD','R')]):
    s.branch(r,v,134,150+9*i,a,b,k)
s.bank(39,181,'V3V3',caps([478],'1u'))
s.bank(89,181,'VDD_SD',[('C479','10u'),('C480','4u7'),('C481','100n')])
p=s.block('U13','NX3L1T3157GM',223,152,39,[('1','Y1'),('3','Y0'),('6','S',I)],[('4','Z'),('5','VCC',V),('2','GND',V)],7)
s.leads(p,{1:'V1V8',3:'VDD_SD',4:'SD_IO',5:'VDD_IO',2:'GND',6:'SD_SEL'})
s.branch('R462','100k',212,181,'SD_SEL','GND');s.bank(267,179,'VDD_IO',caps([482],'100n'));flag(s,302,182,'SD_IO')
s.notes(171,198,['Verify select threshold from the 1.8 V GPIO. Check off-state currents and break-before-make.'])
s=page('12-boot','Boot and fixture','Oscillators, reset and factory fixture',
    'Internal keyed contact pattern    /    no standard debug cable    •    unpopulated switches    /    onboard probe variant awaits client approval')
s.head(14,29,'Clocks and boot mode');s.head(225,29,'J7    /    3.3 V target reference only')
io=[('A7','HSE_IN',I),('B7','HSE_OUT',O),('D1','LSE_IN',I),('C1','LSE_OUT',O),('G3','NRST',B),('G4','BOOT0',I),('P8','BOOT1',I),
    ('U6','SWDIO',B),('T6','SWCLK',I),('C11','UART_TX',O),('D11','UART_RX',I)]
u=cpu(s,11,14,45,51,[],[b+' '+t+' '+n if b not in ['G3','G4'] else b+' '+t for b,n,t in io],8)
s.leads(u,{b:n for b,n,t in io})
crystal(s,'X1','48 MHz',149,47,483,'8p2',463,'HSE_IN','HSE_OUT')
crystal(s,'X2','32.768 kHz',149,89,485,'3p3',465,'LSE_IN','LSE_OUT',False)
J7=contacts(['VDD_IO','SWDIO','GND','SWCLK','GND',None,'BOOT0','BOOT1','GND','NRST'])
J8=contacts(['GND','UART_TX','UART_RX',None])
connector(s,'J7','Pogo • SWD',259,45,46,J7,6)
s.head(225,117,'J8    /    target perspective')
connector(s,'J8','Pogo • console',259,133,46,J8,6)
s.head(14,140,'Default boot    /    0, 0 selects external NOR on port 2')
s.branch('C487','10n',40,155,'NRST','GND','C')
s.branch('SW1','Reset',40,171,'NRST','GND','SW',dnp=True)
tp(s,8,41,187,'NRST')
for i in range(2):
    n='BOOT'+str(i);x=102+60*i
    s.branch('R'+str(467+i),'10k',x,155,n,'GND')
    s.branch('SW'+str(2+i),'Assert',x,171,n,'FORCE'+str(i),'SW',dnp=True)
    s.branch('R'+str(469+i),'1k',x,187,'FORCE'+str(i),'VDD_IO',dnp=True)
s.notes(219,169,['Fixture samples VTref. Never source its supply.',
   'BOOT0 high with BOOT1 low requests serial boot.',
   'BOOT1 high requests development mode if permitted.',
   'Prove recovery without STLINK-V3EC or J2 power.',
   'Recalculate crystal loads with real parasitics.',
   'Approve the lifecycle policy before restricting debug.'])
s=page('13-usb','USB service','USB1 HS    /    self-powered service device',
      'One internal Type-C connector    •    fixed sink resistors    /    no host or PD role    /    VBUS presence detection only')
s.head(14,29,'MCU pins and differential protection');s.head(239,29,'J2    /    functional pin IDs')
u=cpu(s,12,18,46,52,[],['A5','B5','C6 passive','C3','A6','B6','B4 passive','C4 passive',None,'A3 passive','B3 passive','D6 passive','E6 passive',None,'P7 input VBUS_N'],7)
s.leads(u,{'C3':None,'A6':None,'B6':None,'B4':None,'C4':None,'A3':'GND','B3':'GND','D6':None,'E6':None,'P7':'VBUS_N'})
f=cm(s,'F2',140,46,'USB_DP','USB_DM')
s.wire((70,46),(140,46));s.tag(81,46,'USB_DM')
s.wire((70,53),(111,53),(111,52),(140,52));s.tag(81,53,'USB_DP')
s.wire((70,60),(96,60));s.part('R471','200R 1%',100,60);s.wire((104,60),(112,60));s.tag(112,60,'GND')
s.branch('R472','5k1 1%',144,77,'CC1','GND');s.branch('R473','5k1 1%',144,88,'CC2','GND')
usb=['GND',None,None,'VBUS','CC1','USB_DP_F','USB_DM_F',None,'VBUS',None,None,'GND']
J2=[(row+str(i+1),'CC2' if row=='B' and i==4 else n) for row in 'AB' for i,n in enumerate(usb)]+[('SH'+str(i),'GND') for i in range(1,5)]
connector(s,'J2','USB-C • HS',262,46,43,J2,5)
s.head(188,68,'Port transient protection')
s.branch('D8','ESDA7P120-1U1M',211,99,'VBUS','GND','TVS')
for j in (0,1):
    s.branch('D'+str(9+j),'ESDZV5-1BF4',211,77+11*j,'CC'+str(j+1),'GND','TVS_BI')
s.head(97,108,'Presence only    /    input to PA9')
s.part('R474','10k',124,141);s.wire((120,141),(110,141));s.tag(110,141,'VBUS',False)
s.wire((128,141),(142,141),(164,141));s.dot(142,141);mos(s,'Q5','2N7002',171,141)
s.part('R475','100k',142,151,v=True);s.wire((142,141),(142,147));s.wire((142,155),(142,159),(171,159))
s.wire((171,147),(171,159),(180,159));s.tag(180,159,'GND');s.dot(171,159)
s.part('R476','47k',171,123,v=True);s.wire((171,119),(171,115),(180,115));s.tag(180,115,'VDD_IO')
s.wire((171,127),(171,131),(171,135));s.dot(171,131);s.wire((171,131),(187,131));s.tag(187,131,'VBUS_N')
s.notes(14,177,['Use a regular GPIO input on PA9 with inverted polarity. Attach only when VBUS is valid. Test leakage, detach timing and recovery before relying on USB.',
   'B4 and C4 on U1 must float. Unused UCPD and USB2 tuning and ID pins stay open. Check unused USB2 grounding in mixed operation with ST.',
   'Place F2 and D8–D10 at J2 with short return paths. D8 cathode is pin 1 on VBUS. Validate clamp limits, ESD and 90 ohm differential routing.',
   'ES0620 section 2.15.1 rules out the dedicated VBUS balls. Prove GPIO attach and detach with target power absent, ramping and stable.',
   'Power down and withdraw the rear cartridge before using J2 on the upper edge. Keep J4 attached. VBUS never powers Main.'])
s=page('14-reserved','Unused balls','Unused GPIOs    /    deliberate open circuits',
      'Every VFBGA264 ball appears once across the U1 units    •    verify ROM behavior, firmware initialization and any future SKU before reassigning')
spare=sorted([b for b in mcu if b not in taken],key=lambda b:mcu[b]['pin'])
assert all(re.fullmatch(r'P[A-Q]\d+',mcu[b]['pin']) for b in spare),spare
s.head(14,29,'Released peripheral and header functions')
for j in range(0,len(spare),21):
    pins=spare[j:j+21]
    u=cpu(s,13+j//21,26+(j//21)*76,47,42,pins,[],6)
    for v in u.values():s.nc(v)
s.notes(14,182,['Keep PG10 free of external loads affecting ROM boot-failure or trace behavior. Review debug access even where external pads are omitted.',
   'Do not enable removed LCD, audio, expansion headers or USB host functions in the DK application. Confirm all unused pad modes at startup and sleep.',
   'Any future use requires rechecking I/O supply, drive strength, boot function, adjacent routing and power sequencing.'])
assert set(mcu)==taken and len(mcu)==264
write(out)
write_ports()
