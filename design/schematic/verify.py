#!/usr/bin/env python3
"""Audit selected Rev 1 connectivity from KiCad 10's exported kicadxml netlist.

Usage: python3 design/schematic/verify.py /tmp/tnk.xml
Paths use physical pins, XML net codes and fitted two-terminal resistors.
Labels are checked separately against the proposed connector schedule.
Test points, DNP parts, capacitors and pull-ups never bridge a data path.
This is a design-specific regression check, not ERC, PCB parity or a safety test.
"""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from pathlib import Path
import re
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent


def require(ok, message):
    if not ok:
        raise ValueError(message)


def ohms(text):
    """Accept common schematic resistor values, e.g. 0R, 22, 4k7, 2.49k."""
    text = re.sub(r'\s+[±+/-]*\d+(?:\.\d+)?%$', '', text.strip())
    text = re.sub(r'(?i)ohms?|Ω|\s+', '', text).upper()
    match = re.fullmatch(r'(\d+(?:\.\d+)?)([RK]?)(\d*)', text)
    if not match:
        return None
    base, unit, fraction = match.groups()
    if fraction and '.' in base:
        return None
    return round(float(base + ('.'+fraction if fraction else '')) *
                 (1000 if unit == 'K' else 1), 6)


class Circuit:
    def __init__(self, root):
        self.members = defaultdict(set)
        self.net = {}
        self.names = {}
        self.nc = set()
        self.series = defaultdict(list)
        self.parts = {}
        self.pins = {}
        self.routes = {}
        for comp in root.findall('./components/comp'):
            ref = comp.attrib['ref']
            require(ref not in self.parts, f'Duplicate reference {ref}')
            self.parts[ref] = comp
            self.pins[ref] = [p.attrib['num'] for p in comp.findall('./units/unit/pins/pin')]
        for net in root.findall('./nets/net'):
            code = net.attrib['code']
            require(code not in self.names, f'Duplicate net code {code}')
            self.names[code] = net.attrib['name'].rsplit('/', 1)[-1]
            for node in net.findall('node'):
                key = node.attrib['ref']+'.'+node.attrib['pin']
                require(key not in self.net, f'Pin appears twice in XML nets: {key}')
                self.net[key] = code
                self.members[code].add(key)
                if 'no_connect' in node.get('pintype', '').split('+'):
                    self.nc.add(key)
        for ref, comp in self.parts.items():
            if not re.fullmatch(r'R\d+', ref) or self.is_dnp(comp):
                continue
            if sorted(self.pins[ref]) != ['1', '2']:
                continue
            value = ohms(comp.findtext('value', ''))
            if value is None:
                continue
            a, b = self.net[ref+'.1'], self.net[ref+'.2']
            if value in (0, 22):
                require(a != b, f'{ref}: shorted {value:g} ohm series pads')
            self.series[a].append((value, b, ref))
            self.series[b].append((value, a, ref))

    @staticmethod
    def is_dnp(comp):
        return any(p.get('name', '').lower() == 'dnp' and
                   p.get('value', 'yes').lower() not in ('false', 'no', '0')
                   for p in comp.findall('property'))

    def package(self, ref, expected):
        require(ref in self.parts, f'Missing {ref}')
        require(not self.is_dnp(self.parts[ref]), f'{ref} is DNP')
        actual = Counter(self.pins[ref])
        wanted = Counter(expected)
        missing, extra = sorted((wanted-actual).elements()), sorted((actual-wanted).elements())
        require(actual == wanted, f'{ref} missing {len(missing)} {missing[:6]}, '
                f'extra or duplicate {len(extra)} {extra[:6]}')
        exported = [item.split('.', 1)[1] for item in self.net if item.startswith(ref+'.')]
        require(Counter(exported) == wanted, f'{ref} XML nodes differ from physical pins')

    def tied(self, *pins):
        codes = {self.net[k] for k in pins}
        require(len(codes) == 1 and not self.nc.intersection(pins),
                'Expected one connected net for ' + ' '.join(pins))
        return self.net[pins[0]]

    def isolated(self, *pins):
        for pin in pins:
            require(pin in self.nc and self.members[self.net[pin]] == {pin},
                    f'{pin} must be explicitly NC and have no other endpoints')

    def path(self, a, b, choices):
        """Allow only specified resistor sequences. Reject shorts between buses."""
        require(not {a,b}.intersection(self.nc), f'{a} or {b} is NC')
        start, end = self.net[a], self.net[b]
        found = []
        for values in choices:
            paths = [(start, (start,), ())]
            for value in values:
                paths = [(nxt, nets+(nxt,), refs+(ref,))
                         for here, nets, refs in paths
                         for R, nxt, ref in self.series[here] if R == value and nxt not in nets]
            found.extend((nets, refs) for n, nets, refs in paths if n == end)
        require(len(found) == 1, f'{a} to {b}: expected one path via {choices}, got {found}')
        nets, refs = found[0]
        for n in nets:
            require(n not in self.routes, f'{a} to {b} merged with {self.routes.get(n)}')
            self.routes[n] = (a, b)
        return refs

    def resistor(self, a, b, value):
        """Check one fitted bias or power link without treating it as data."""
        start, end = self.net[a], self.net[b]
        candidates = [(r, ref) for r, node, ref in self.series[start] if node == end]
        require(start != end and len(candidates) == 1 and candidates[0][0] == value,
                f'{a} to {b}: expected {value:g} ohms, got {candidates}')

    def check_bridges(self, rail_codes):
        for code, pair in self.routes.items():
            require(code not in rail_codes, f'Signal joined to a supply or return: {pair}')
            for value, other, ref in self.series[code]:
                if value <= 100:
                    require(other not in rail_codes, f'Low-ohm link {ref} from {pair} to a rail')
                if value <= 100 and other in self.routes:
                    require(pair == self.routes[other], f'Low-ohm cross-link {ref} between '
                            f'{pair} and {self.routes[other]}')

    def check_ports(self, filename):
        with filename.open(encoding='utf-8-sig') as f:
            contacts = list(csv.DictReader(f))
        entries = {r['reference']+'.'+r['pad_id']: r['proposed_net'] for r in contacts}
        require(len(entries) == len(contacts), 'Repeated contact in interfaces.csv')
        expected = set()
        for number in range(4, 11):
            ref = f'J{number}'
            pads = [key.split('.')[1] for key in entries if key.startswith(ref+'.')]
            require(pads, f'{ref} absent from interfaces.csv')
            if ref == 'J9':
                pads.extend(['MP1', 'MP2'])
            self.package(ref, pads)
            expected.update(ref+'.'+pad for pad in pads if not pad.startswith('MP'))
        require(set(entries) == expected, 'Unexpected connector reference in interfaces.csv')
        for point, net in entries.items():
            if net == 'NC':
                self.isolated(point)
                continue
            code = self.net[point]
            require(point not in self.nc and len(self.members[code]) > 1,
                    f'{point}: no second endpoint for {net}')
            require(self.names[code] == net,
                    f'{point}: interfaces.csv expects {net}, XML has {self.names[code]}')
        print(f'J4–J10 connector labels and NCs match {len(entries)} proposed contacts.')


def check(root, interfaces):
    c = Circuit(root)
    with (HERE/'data/mcu.csv').open(encoding='utf-8-sig') as f:
        balls = {r['ball']: r['pin'] for r in csv.DictReader(f)}
    expected = {a+str(i) for a in 'ABCDEFGHJKLMNPRTU' for i in range(1, 18)
                if not (a in 'GHJKL' and 7 <= i <= 11)}
    # The VFBGA264 package omits the central 5 x 5 sites.
    require(set(balls) == expected, 'Reference ledger differs from VFBGA264 array')
    c.package('U1', expected)
    memory = {a+str(i) for a in 'ABCDE' for i in range(1, 6)} - {'A1'}
    for ref in ('U2', 'U3'):
        c.package(ref, memory)
    c.package('U4', map(str, range(1, 42)))
    c.package('J4', map(str, range(1, 16)))
    c.package('J9', ['A1','A2','A3','B1','B2','B3','MP1','MP2'])
    j10_spare = [str(i) for i in range(11, 21)] + [f'P{i}' for i in range(1, 5)]
    c.package('J10', [str(i) for i in range(1, 11)] + j10_spare)
    for ref, value in [('J10','FX23L-20P-0.5SV12'), ('J9','Keyed 2x3 right-angle SMT')]:
        require(c.parts[ref].findtext('value') == value, f'Review transverse connector {ref}')
    c.package('J7', map(str, range(1, 11)))
    c.package('J8', map(str, range(1, 5)))
    print('Physical pin coverage passes for U1 (264), U2/U3 (24 each), U4 (41), J4, J7–J10.')

    c.isolated('U1.B4','U1.C4','U3.A2','U3.A3','U3.B1','U3.B5','U3.C5',
               'J9.MP1','J9.MP2', *('J10.'+pin for pin in j10_spare))
    def cpu(*functions):
        return ['U1.'+pad for pad, fn in balls.items() if fn in functions]
    gnd = c.tied('U1.A17', *cpu('VSS','VSSAPMU','VSSSMPS','VSSA','VSSAON','VREF-',
                               'VDDA18PMU','VDDSMPS'),
                 'J9.B1','J9.B2','J9.B3', *('J10.'+str(i) for i in range(2,11,2)),
                 *('J4.'+str(i) for i in [1,4,7,10,13,14,15]),
                 'U2.C1','U2.E5','U3.B3','U3.C1','U3.E5','U4.41')
    five = c.tied('J9.A1','J9.A2','J9.A3','TP1.1')
    floating = {'U1.G2'} | {'U1.J'+str(i) for i in range(1,7)}
    require(c.members[c.tied(*floating)] == floating,
            'VFBSMPS and VLXSMPS must form one isolated group')
    io = c.tied(*cpu('VDD', 'VDDIO4', 'VBAT'), 'U9.1')
    core = c.tied(*cpu('VDDCORE', 'VDDCSI'))
    aon = c.tied('U1.A1','U1.F6','U10.1')
    switched = c.tied(*cpu('VDDIO2','VDDIO3','VDDA18CSI','VDDA18PLL','VDDA18USB',
                           'VDDA18ADC','VREF+'), 'U8.1', 'U8.2', 'U8.4')
    peripheral = c.tied('U8.7','U8.8','U1.A4','J6.1')
    ram = c.tied('U2.D1', 'U2.E4')
    nor = c.tied('U3.B4', 'U3.D1', 'U3.E4')
    c.resistor('U8.1', 'U2.D1', 0)
    c.resistor('U8.1', 'U3.D1', 0)
    rails = [gnd, five, core, io, aon, switched, ram, nor, peripheral,
             c.tied('U4.28', 'U4.29'), c.tied('U4.11', 'U4.40'),
             c.tied('U4.3', 'U4.8', 'U4.38'), c.tied('U4.21')]
    require(len(set(rails)) == len(rails), 'Shorted supply nets')
    c.resistor('U8.3', 'U1.A17', 0)
    c.resistor('U8.6', 'U1.E2', 0)
    c.tied('U6.B1', 'TP17.1')
    c.tied('U3.C2', 'R406.2')
    c.tied('U1.R17', 'R131.1')
    c.tied('R131.2', 'R406.1', 'R410.2')
    c.resistor('R406.1','U3.B4',10000)
    c.resistor('U4.12','R429.2',10000)
    c.resistor('R429.2','U8.7',0)
    c.tied('R429.2','FB1.1','FB2.1')
    c.tied('FB1.2','U4.11')
    c.tied('FB2.2','U4.28')
    c.tied('U4.30','L3.1')
    c.tied('L3.2','R430.1','R431.1')
    c.resistor('L3.2','U4.3',0)
    c.resistor('L3.2','U4.21',0)
    rails.extend([c.net[pin] for pin in ['R429.2','L3.1','L3.2','U8.3','U8.6','U1.E2','U1.L2']])
    require(len(rails)==len(set(rails)), 'Review PHY supplies, LCON, enable and VOS')
    for ref, value in [('FB1','100R@100M'), ('FB2','100R@100M'), ('L3','4u7 1A')]:
        require(c.parts[ref].findtext('value') == value and not c.is_dnp(c.parts[ref]), 'Review PHY '+ref)
    for pin in ('J5.20', 'J5.21'):
        c.resistor(pin,'U9.1',1500)
    print('External-SMPS grouping, required NCs, J9, LCON, NOR select, PHY feeds and camera pulls pass.')

    direct = [()]
    link = [(), (0,)]
    data = 'D3 D2 C4 D4 D5 E3 E2 E1 C2 B1 A2 A4 A5 B4 B5 C5'.split()
    wide = list(zip('G17 H16 J17 J16 H15 J14 G16 G15 L16 N14 N15 L15 J15 K14 L17 H17'.split(), data))
    wide += [('M17','A3'), ('N16','B2'), ('K17','C3'), ('M16','B3')]
    octal = list(zip('T17 R15 N17 R16 P16 T15 U15 U16'.split(), data[:8]))
    octal += [('R17','C2'), ('P15','B2'), ('P17','C3')]
    for device, mapping in (('U2', wide), ('U3', octal)):
        series = 0
        for ball, pad in mapping:
            allowed = link+[(0,0)] if (device, pad) == ('U3','C2') else link
            series += len(c.path('U1.'+ball, device+'.'+pad, allowed))
        print(f'{device}: {len(mapping)} MCU paths pass through {series} fitted zero-ohm links.')
    c.resistor('U2.A3', 'U2.D1', 10000)
    for pin in ['U3.A4', 'U3.A5']:
        c.resistor(pin, 'U3.D1', 10000)
    # DK BAT60J pin convention. Verify land numbering for the actual diode.
    c.tied('U3.A4', 'D4.1')
    c.tied('U4.12', 'D7.1')
    c.tied('U1.G3', 'D4.2', 'D7.2')
    require(len({c.net[p] for p in ['U1.G3','U3.A4','U4.12']}) == 3,
            'MCU, NOR and PHY reset lines must remain separate')

    for pin, ball in enumerate('P2 R1 R2 T1 P3 R3'.split(), 15):
        c.path('U1.'+ball, 'U4.'+str(pin), [(22,)])
    for pin, ball in enumerate('P1 N3 N1 N2 L4 M1'.split(), 22):
        c.path('U1.'+ball, 'U4.'+str(pin), [(22,)])
    for pin, ball in [(13, 'A14'), (14, 'C13'), (31, 'E13')]:
        c.path('U1.'+ball, 'U4.'+str(pin), direct)
        c.resistor('U4.'+str(pin), 'U4.29', 1500)
    c.path('U1.N4', 'U4.35', [(22,)])
    for phy, contact in zip([1,2,4,5,6,7,9,10], [2,3,5,6,8,9,11,12]):
        c.path(f'U4.{phy}', f'J4.{contact}', direct)
    for point in ['U1.P1', 'U1.N1', 'U1.N2', 'U4.32']:
        c.resistor(point, 'U4.29', 4700)
    for point in ['U1.N3', 'U1.L4', 'U1.M1', 'U4.33', 'U4.34']:
        c.resistor(point, 'U4.41', 4700)
    c.resistor('U4.39', 'U4.41', 2490)
    print('Twelve RGMII paths and CLKOUT at 22 ohms, PHY bias resistors, management and J4 MDI order pass.')

    # USB1 device data follows MB1939 U51 / CN18. Rev 1 has passive Rd
    # terminations and a detector in place of the DK's dual-role controller.
    usb = [f'J2.{side}{i}' for side in 'AB' for i in range(1,13)]
    shields = [f'J2.SH{i}' for i in range(1,5)]
    c.package('J2', [p.split('.')[1] for p in usb+shields])
    c.package('F2', map(str, range(1,7)))
    c.package('Q5', ['1','2','3'])
    c.tied('U1.A17', 'F2.3', 'F2.4', 'Q5.2', *shields,
           'J2.A1','J2.B1','J2.A12','J2.B12')
    c.isolated(*(f'J2.{side}{i}' for side in 'AB' for i in [2,3,8,10,11]))
    for ball, inp, out, contact in [('A5',5,2,7), ('B5',6,1,6)]:
        c.path('U1.'+ball, f'F2.{inp}', direct)
        c.path(f'F2.{out}', f'J2.A{contact}', direct)
        c.tied(f'J2.A{contact}', f'J2.B{contact}')
    c.resistor('U1.C6', 'U1.A17', 200)
    for cc in ('J2.A5', 'J2.B5'):
        c.resistor(cc, 'U1.A17', 5100)
    vbus_pads = {'J2.A4','J2.A9','J2.B4','J2.B9'}
    vbus = c.tied(*vbus_pads)
    # ESDZV5 is bidirectional. The ESDA7P120 cathode (pad 1) must face VBUS.
    for diode, part, signal in [('D8','ESDA7P120-1U1M','J2.A4'),
                               ('D9','ESDZV5-1BF4','J2.A5'), ('D10','ESDZV5-1BF4','J2.B5')]:
        c.package(diode, ['1','2'])
        require(c.parts[diode].findtext('value')==part, f'Review clamp change at {diode}')
        c.tied(signal,diode+'.1')
        c.tied('U1.A17',diode+'.2')
    require(c.members[vbus] == vbus_pads | {'D8.1','R474.1'},
            'VBUS must only feed the clamp and sensing resistor')
    for contact, resistor, clamp in [('A5','R472','D9'),('B5','R473','D10')]:
        point='J2.'+contact
        require(c.members[c.net[point]] == {point, resistor+'.1', clamp+'.1'}, 'Unexpected CC branch at '+point)
    c.isolated('U1.A6','U1.B6','U1.C3','U1.D6','U1.E6')
    c.tied('U1.A3','U1.B3','U1.A17')
    c.resistor('J2.A4', 'Q5.1', 10000)
    c.resistor('Q5.1', 'U1.A17', 100000)
    c.path('U1.P7', 'Q5.3', direct)
    c.resistor('Q5.3', 'U9.1', 47000)
    rails.extend([vbus, c.net['J2.A5'], c.net['J2.B5'], c.net['Q5.1']])
    print('J2 USB1 data and filter order, CC resistors, three TVS shunts and separate VBUS sensing pass.')

    # MB1939 U3/U4 protection arrays are shunts. Both pads of a channel
    # share a net. They do not act as serial links across two net codes.
    c.package('J3', map(str, range(1,15)))
    for ref in ('U30','U31'):
        c.package(ref, map(str, range(1,11)))
        c.tied(ref+'.3', ref+'.8', 'U1.A17')
    c.isolated('U30.4','U30.5','U30.6','U30.7','U12.4')
    c.tied('U1.A17', 'U12.2', 'U13.2', *(f'J3.{i}' for i in [6,9,11,12,13,14]))
    sd_bank = c.tied('U1.E9', 'U1.F9', 'U13.4')
    card = c.tied('J3.4', 'U12.6', 'U13.3')
    c.tied('U12.1', 'U8.7')
    c.tied('U13.1', 'U8.1')
    c.tied('U13.5', 'U9.1')
    c.path('U1.K15', 'U13.6', direct)
    c.resistor('U13.6', 'U1.A17', 100000)
    c.path('U1.G5', 'D5.2', direct)
    c.tied('U12.3', 'D5.1', 'D6.1')
    c.tied('U1.G3', 'D6.2')
    c.resistor('U1.E2', 'U12.3', 10000)
    c.resistor('U12.5', 'U12.6', 0)
    rails.extend([sd_bank, card])
    require(len(set(rails)) == len(rails), 'Short between power, USB sensing or SD voltage domains')
    for ball, contact, esd, pin in [('C10',1,'U31',5), ('D10',2,'U31',4), ('E10',3,'U31',2),
                                    ('D9',5,'U31',1), ('A10',7,'U30',2), ('B10',8,'U30',1)]:
        point = f'J3.{contact}'
        c.path('U1.'+ball, point, direct)
        c.tied(point, f'{esd}.{pin}', f'{esd}.{11-pin}')
        if contact != 5:
            c.resistor(point, 'U1.E9', 10000 if contact == 3 else 47000)
    c.path('U1.P14', 'J3.10', direct)
    c.resistor('J3.10', 'U8.1', 10000)
    require(c.members[sd_bank].issuperset({'C431.1','C432.1'}),'VDDIO5 bypass missing')
    print('J3 SDMMC2 bus, ESD taps, detect, card power and VDDIO5 selection pass.')

    # Test both sides of each EMI filter explicitly. Do not infer filter
    # transfer or MOSFET operation from the schematic's net names.
    c.tied('U1.A17', *('J5.'+pin for pin in '1 4 7 10 13 16 19 S1 S2'.split()))
    for filt, neg, pos, first in [('F3','U5','T5',2), ('F4','U4','T4',5), ('F5','U3','T3',8)]:
        c.package(filt, map(str, range(1, 7)))
        c.tied(filt+'.3', filt+'.4', 'U1.A17')
        c.path('U1.'+neg, filt+'.5', direct)
        c.path('U1.'+pos, filt+'.6', direct)
        c.path(filt+'.2', f'J5.{first}', direct)
        c.path(filt+'.1', f'J5.{first+1}', direct)
    for ball, contact in zip('D5 E5 E4 E3 D7 C12 D8 A9'.split(), [11,12,14,15,17,18,20,21]):
        c.path('U1.'+ball, f'J5.{contact}', direct)
    c.resistor('J5.22', 'U8.7', 0)
    c.resistor('U1.P5', 'U1.A17', 200)
    for channel, ball in enumerate(['D13', 'D14', 'E12'], 1):
        transistor = f'Q{channel}'
        c.package(transistor, ['1','2','3'])
        c.path('U1.'+ball, transistor+'.1', [(100,)])
        c.tied(transistor+'.2', 'U1.A17')
        c.resistor(transistor+'.1', transistor+'.2', 100000)
        c.path(transistor+'.3', f'J6.{channel+1}', direct)
    print('J5 camera polarity, control connections and J6 low-side channel assignments pass.')

    for i, (ball, value) in enumerate([('D12',0), ('R14',22), ('A12',22), ('T11',22), ('C2',0)]):
        c.path('U1.'+ball, 'J10.'+str(i*2+1), [(value,)])
    for pad, tp in [(1,13), (5,10), (7,12), (9,11)]:
        c.tied(f'J10.{pad}', f'TP{tp}.1')
    with (HERE.parent/'fixture.csv').open() as f:
        fixture = {r['ref']+'.'+r['pad']:r['proposed_signal'] for r in csv.DictReader(f)}
    require(len(fixture) == 14, 'Expected fourteen custom fixture contacts')
    pins = {'SWDIO':'U6', 'SWCLK':'T6', 'NRST':'G3', 'BOOT0':'G4', 'BOOT1':'P8',
            'UART_TX_target':'C11', 'UART_RX_target':'D11'}
    for point, signal in fixture.items():
        if signal == 'NC':
            c.isolated(point)
        elif signal in ('VTref','GND'):
            require(c.net[point] == (io if signal == 'VTref' else gnd),
                    f'{point} is not on {signal}')
        else:
            c.path('U1.'+pins[signal], point, link+[(22,), (33,)])
    c.check_bridges(rails)
    print('J10 STOP and SPI5, 14 open J10 contacts, four connector-side test taps and 14 J7/J8 fixture pins pass.')
    c.check_ports(interfaces)
    print('Selected XML topology only. No timing, operating voltage, PCB, OSSD or hardware claim.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('xml', type=Path, help='kicad-cli sch export netlist --format kicadxml output')
    parser.add_argument('--interfaces', type=Path, help='override the proposed J4–J10 pin schedule')
    args = parser.parse_args()
    interfaces = args.interfaces or HERE/'interfaces.csv'
    try:
        xml = args.xml.read_bytes()
        print('XML SHA-256', sha256(xml).hexdigest())
        check(ET.fromstring(xml), interfaces)
    except (ValueError, KeyError, OSError, ET.ParseError) as exc:
        raise SystemExit(f'FAIL: {exc}') from exc


if __name__ == '__main__':
    main()
