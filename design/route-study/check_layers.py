#!/usr/bin/env python3
"""Measure DK signal routes directly from ST's MB1939C ODB++ package. Stdlib only.

From the project root run
    python3 design/route-study/check_layers.py --out /tmp/tnk-route-study
Read-only except for --out. See README.md for the scope and interpretation.
"""
import argparse
from collections import Counter, defaultdict
import csv
from decimal import Decimal
import hashlib
import io
import itertools
import math
from pathlib import Path
import tarfile
import zipfile

LAYERS = ['top_layer', 'l2_gnd', 'l3_sig', 'l4_vcc', 'l5_gnd', 'bottom_layer', 'drill']
STEP = 'odb/steps/pcb/'
SCALE = 10**9  # Nanoinches for exact orientation tests.
MM = 25.4 / SCALE

def units(value):
    scaled = Decimal(value) * SCALE
    if scaled != int(scaled):
        raise ValueError('unexpected coordinate precision in ODB++')
    return int(scaled)

def get_lines(tar, name):
    return tar.extractfile(STEP + name).read().decode('latin-1').splitlines()

def dataset(zip_path, selection_path):
    # The CSV tells us which net names to join across series components or filters.
    with selection_path.open(encoding='utf-8-sig', newline='') as f:
        selected = [r for r in csv.DictReader(f) if r['board'] == 'MB1939']
    routes = {}
    by_net = {}
    for row in selected:
        key = (row['group'],row['signal'])
        assert key not in routes
        routes[key] = row
        for net in row['nets'].split():
            assert net not in by_net, 'net repeated in route selection'
            by_net[net] = key
    assert len(routes) == 67, 'expected all 67 selected MB1939 paths'
    with zipfile.ZipFile(zip_path) as z:
        data = z.read('MB1939C/ODB++/MB1939C.tgz')
    with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as tar:
        netlist = get_lines(tar, 'eda/data')
        assert next(i for i in netlist if i.startswith('LYR ')).split()[1:] == LAYERS
        features = []
        for name in LAYERS:
            all_lines = get_lines(tar,'layers/'+name+'/features')
            assert not any(line.startswith('UNITS=MM') for line in all_lines)
            features.append([l.split() for l in all_lines if l.startswith(('L ','A ','P ','S ','T ','B '))])
    lengths = defaultdict(lambda: [0.0]*6)
    vias = Counter()
    segments = defaultdict(list)
    active = None
    kind = None
    seen_nets = set()
    for line in netlist:
        s = line.split()
        if not s:
            continue
        if s[0] == 'NET':
            active = by_net.get(s[1])
            net = s[1]
            kind = None
        if active is None:
            continue
        if s[0] == 'SNT':
            kind = s[1]
        if s[0] != 'FID':
            continue
        layer, fid = int(s[2]), int(s[3])
        if s[1] == 'H' and kind == 'VIA':
            assert layer == 6 and features[layer][fid][0] == 'P'
            vias[active] += 1
        if s[1] != 'C' or kind != 'TRC':
            continue
        f = features[layer][fid]
        assert layer < 6 and f[0] == 'L', 'a selected path contains an unsupported feature'
        x,y,u,v = [units(i) for i in f[1:5]]
        lengths[active][layer] += math.hypot(u-x,v-y)*MM
        segments[layer].append((active, net, fid, (x,y), (u,v)))
        seen_nets.add(net)
    assert seen_nets == set(by_net)
    # Cross-check the source extraction against the earlier CAD report.
    for key,row in routes.items():
        assert int(row['via_count']) == vias[key]
        assert abs(sum(lengths[key])-float(row['copper_xy_mm'])) < 0.0001
        for i,d in enumerate(lengths[key],1):
            assert abs(d-float(row['L%d_mm'%i])) < 0.0001
    return routes, lengths, vias, segments

def cross(a,b):
    return a[0]*b[1]-a[1]*b[0]

def delta(a,b):
    return (a[0]-b[0],a[1]-b[1])

def crossing(a,b,c,d):
    # Only strict, transverse interior-interior crossings. Parallel segments, overlaps
    # and endpoint contacts are excluded, so the count is not a clearance check.
    if any(max(a[i],b[i]) < min(c[i],d[i]) or max(c[i],d[i]) < min(a[i],b[i]) for i in (0,1)):
        return None
    r = delta(b,a)
    s = delta(d,c)
    den = cross(r,s)
    if not den:
        return None
    num = cross(delta(c,a),s)
    other = cross(delta(c,a),r)
    if not (min(0,den) < num < max(0,den) and min(0,den) < other < max(0,den)):
        return None
    return tuple((a[i]+r[i]*num/den)*MM for i in (0,1))

def dump(path, header, rows):
    with path.open('w', encoding='utf-8',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)

def run(root,out):
    zip_path = root/'reference/CAD-design-files/mb1939-manufacturing.zip'
    selection_path = Path(__file__).resolve().with_name('selection.csv')
    routes, lengths, vias, segments = dataset(zip_path,selection_path)
    out.mkdir(parents=True,exist_ok=True)
    for p in (zip_path,selection_path):
        print('SHA-256',hashlib.sha256(p.read_bytes()).hexdigest(),p.name)
    print('Checked',len(routes),'MB1939 routes against the selection CSV including via count and XY length per layer')
    print('All lengths are planar sums including branches. They are not propagation delays or design targets.')
    fmt = lambda d: '%.6f'%d
    cols = ['L%d_mm'%i for i in range(1,7)]
    dump(out/'paths.csv',['group','signal','net_names','includes_branches','via_count',*cols,'sum_xy_mm'],
         [(*k,r['nets'],r['includes_branches'],vias[k],*map(fmt,lengths[k]),fmt(sum(lengths[k]))) for k,r in routes.items()])
    buses=[]
    for grp in dict.fromkeys(k[0] for k in routes):
        keys = [k for k in routes if k[0] == grp]
        dist = [sum(lengths[k][i] for k in keys) for i in range(6)]
        buses.append([grp,len(keys),sum(vias[k] for k in keys),*map(fmt,dist),fmt(sum(dist)),fmt(100*dist[2]/sum(dist))])
    dump(out/'buses.csv',['group','paths','vias',*cols,'sum_xy_mm','L3_percent'],buses)
    details=[]
    combined=[]
    for target in (0,5):
        pair_counts=Counter()
        for (key,n,f,a,b),(key2,n2,f2,c,d) in itertools.product(segments[2],segments[target]):
            if key == key2:
                continue
            point = crossing(a,b,c,d)
            if point is None:
                continue
            pair_counts[key,key2]+=1
            details.append(('L%d'%(target+1),*key,n,f,*key2,n2,f2,*map(fmt,point)))
        all_groups=sorted(set((k[0],j[0]) for k,j in pair_counts))
        for group,other in all_groups + [('ALL','ALL')]:
            pairs = {k:n for k,n in pair_counts.items() if group=='ALL' or (k[0][0],k[1][0]) == (group,other)}
            combined.append(('L%d'%(target+1),group,other,sum(pairs.values()),len(pairs),len({i[0] for i in pairs})))
        print('L3 -> L%d: %d projected interior crossings, %d unique ordered route pairs'%(target+1,sum(pair_counts.values()),len(pair_counts)))
    dump(out/'crossings.csv',['target_layer','L3_group','L3_signal','L3_net','L3_feature_id','target_group','target_signal','target_net','target_feature_id','odb_x_mm','odb_y_mm'],sorted(details))
    dump(out/'summary.csv',['target_layer','L3_group','target_group','interior_crossings','unique_ordered_route_pairs','distinct_L3_routes'],combined)

    impact = []
    for key in sorted(k for k in routes if lengths[k][2]):
        counts = [sum(d[0]==target and d[1:3]==key for d in details) for target in ('L1','L6')]
        impact.append([*key,fmt(lengths[key][2]),*counts,'yes' if all(counts) else 'no'])
    dump(out/'impact.csv',['L3_group','L3_signal','L3_mm','crossings_if_moved_to_L1','crossings_if_moved_to_L6','crossings_on_both_options'],impact)
    print('L3 paths with strict crossings on both options:',sum(row[-1]=='yes' for row in impact),'of',len(impact))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path.cwd(),help='STM32N6 project root')
    parser.add_argument('--out',type=Path,default=Path(__file__).resolve().parent/'results',help='folder for CSV reports')
    args=parser.parse_args()
    run(args.root,args.out)
