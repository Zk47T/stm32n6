#!/usr/bin/env python3
"""Read native Main PCB and KiCad schematic export. Write only this review directory."""
from pathlib import Path
from xml.etree import ElementTree as ET
from itertools import combinations
import argparse, csv, shutil, tempfile
import numpy as np
import pcbnew
from scipy.optimize import linear_sum_assignment

HERE=Path(__file__).resolve().parent
DESIGN=HERE.parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('xml',type=Path,help='KiCad 10 schematic export in kicadxml format')
args=parser.parse_args()
root=ET.parse(args.xml)
with (DESIGN/'placement.csv').open() as f:
    slots={r['ref']:r for r in csv.DictReader(f)}
assert 'R406' not in slots, 'Include the new R406 site in the NOR model'
nets={(p.get('ref'),p.get('pin')):net for net in root.findall('nets/net') for p in net.findall('node')}
with tempfile.TemporaryDirectory() as tmp:
    board=pcbnew.LoadBoard(str(shutil.copy(DESIGN/'TNK-Rev1.kicad_pcb',tmp)))
    origin=board.GetDesignSettings().GetGridOrigin()
    def mm(v):
        return (round(pcbnew.ToMM(v.x-origin.x),6),round(pcbnew.ToMM(v.y-origin.y),6))
    pads={}
    for n,size in enumerate([264,24,24,41],1):
        ref=f'U{n}'
        fp=board.FindFootprintByReference(ref)
        assert len(fp.Pads())==size and not fp.IsFlipped()
        assert mm(fp.GetPosition())==tuple(float(slots[ref][k]) for k in ['x_mm','y_mm'])
        for p in fp.Pads():
            pads[ref+'.'+p.GetNumber()]=mm(p.GetPosition())
assert nets['R131','2'] is nets['R406','1'] is nets['R410','2']

def end(net,ref):
    key,=[ref+'.'+p.get('pin') for p in net.findall('node') if p.get('ref')==ref]
    return key

def load(ids,peer):
    paths=[]
    for i in ids:
        r='R'+str(i)
        a=nets[r,'1']
        b=nets['R406' if i==131 else r,'2']
        sig=a.get('name').split('/')[-1].removesuffix('_IO')
        assert b.get('name').split('/')[-1]==sig+('_PHY' if peer=='U4' else '')
        u,v=end(a,'U1'),end(b,peer)
        q=slots[r]
        assert q['assembly']=='FIT' and q['face']=='T'
        paths.append((r,sig,u,v,pads[u],(float(q['x_mm']),float(q['y_mm'])),pads[v]))
    return paths

def optimize(paths,banks):
    # c[i,j,a,b] counts proper segment intersections for paths i,j via sites a,b.
    n=len(paths)
    idx=np.arange(n)
    X=np.array([row[4:] for row in paths])
    p,q,r=np.moveaxis(np.rint(X*1000).astype(np.int64),1,0)
    length=(np.linalg.norm(p[:,None]-q,axis=-1)+np.linalg.norm(r[:,None]-q,axis=-1))/1000
    def orientation(a,b,d):
        return np.sign((b[...,0]-a[...,0])*(d[...,1]-a[...,1])-
                       (b[...,1]-a[...,1])*(d[...,0]-a[...,0]))
    c=np.zeros((n,n,n,n),dtype=np.int8)
    for aa in (p,r):
        for bb in (p,r):
            a,b=aa[:,None,None,None,:],q[None,None,:,None,:]
            d,e=bb[None,:,None,None,:],q[None,None,None,:,:]
            c+=((orientation(a,b,d)*orientation(a,b,e)<0)&
                (orientation(d,e,a)*orientation(d,e,b)<0))
    valid=[idx]
    best_len=idx.copy()
    for i,j in banks:
        assert len({slots[paths[k][0]]['type'] for k in range(i,j)})==1
        best_len[i:j]=i+linear_sum_assignment(length[i:j,i:j])[1]
        for a,b in combinations(range(i,j),2):
            swap=idx.copy()
            swap[a],swap[b]=b,a
            valid.append(swap)
    swaps=np.array(valid)
    i,j=np.triu_indices(n,1)
    def score(perms):
        cuts=c[i,j,perms[:,i],perms[:,j]].sum(axis=1)
        lens=length[idx,perms].sum(axis=1)
        return cuts,lens
    def summary(perm):
        distances=length[idx,perm]
        return int(score(perm[None,:])[0][0]),distances.sum(),distances.max(),distances
    old=summary(idx)
    ans=idx
    best=old[:2]
    for seed in (idx,best_len):
        trial=seed
        for _ in range(100):
            possible=trial[swaps]
            cuts,lens=score(possible)
            k=np.lexsort((np.arange(len(lens)),np.round(lens,8),cuts,lens>old[1]+1e-8))[0]
            if not k:break
            trial=possible[k]
        res=summary(trial)
        if res[:2]<best:
            best=res[:2]
            ans=trial
    assert sorted(ans)==list(idx)
    return X,ans,old,summary(ans)

buses=[('PSRAM',load(range(101,121),'U2'),[(0,20)]),
       ('NOR',load(range(121,132),'U3'),[(0,11)]),
       ('RGMII + CLKOUT',load([*range(132,138),*range(157,164)],'U4'),[(0,6),(6,13)])]
results=[]
with (HERE/'ordering.csv').open('w',newline='') as f:
    out=csv.writer(f,lineterminator='\n')
    out.writerow('bus signal series mcu_pin mcu_x mcu_y peer_pin peer_x peer_y old_x old_y candidate_slot_of candidate_x candidate_y before_mm after_mm comment'.split())
    for name,paths,banks in buses:
        X,a,old,new=optimize(paths,banks)
        results.append((name,paths,X,a,old,new))
        print(name,old[:3],new[:3])
        for k,(ref,sig,u,v,p,q,r) in enumerate(paths):
            slot=paths[a[k]]
            out.writerow([name,sig,ref,u,*p,v,*r,*q,slot[0],*slot[5],f'{old[3][k]:.3f}',f'{new[3][k]:.3f}',
                          'R406 has no site. R131 only in both projections.' if ref=='R131' else ''])

# Both diagrams in a row share a scale and bounding box. X right, Y down.
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="1280" viewBox="0 0 1440 1280">',
     '<title>Rev 1 projected bus paths, existing versus candidate resistor positions</title>',
     '<rect width="1440" height="1280" fill="#fff"/>']
def text(x,y,t,size=17,col='#173344',weight=400,align='start'):
    svg.append(f'<text x="{x}" y="{y}" font-family="Lato, sans-serif" font-size="{size}" font-weight="{weight}" text-anchor="{align}" fill="{col}">{t}</text>')
def line(x,y,x2,y2,color='#c4d6d9',w=1.2):
    svg.append(f'<path d="M{x} {y} L{x2} {y2}" fill="none" stroke="{color}" stroke-width="{w}"/>')
text(48,44,'TnK     /     REV 1     •     SCHEMATIC TO PLACEMENT',18,'#106b64',700)
text(48,92,'Signal crossings at the series resistors',36,weight=700)
text(48,127,'Straight segments through available centres. Each row uses one scale. All distances are in millimetres.',19)
text(1392,45,'PROJECTION  /  NO COPPER',16,'#984e16',700,'end')
for x,t,col in [(48,'Current slots','#395a81'),(745,'Candidate order','#106b64')]:
    text(x,175,t,23,col,700)
for row,(name,paths,X,a,old,new) in enumerate(results):
    y=195+row*336
    line(48,y,1392,y)
    line(720,y+12,720,y+319)
    lo=X.min(axis=(0,1));hi=X.max(axis=(0,1))
    scale=min(604/(hi[0]-lo[0]),235/(hi[1]-lo[1]))
    for j,(perm,metrics,col) in enumerate([(np.arange(len(paths)),old,'#395a81'),(a,new,'#106b64')]):
        x=48+j*697
        text(x,y+34,name+'   /   '+str(len(paths)),19,weight=700)
        text(x+645,y+34,f'{metrics[0]} crossings    •    {metrics[1]:.2f} mm',19,col,700,'end')
        center=np.array([x+320,y+180])
        xy=(X-(lo+hi)/2)*scale+center
        for clocks in (False,True):
            for k,path in enumerate(paths):
                if ('CLK' in path[1] or 'DQS' in path[1])!=clocks:continue
                p,q,r=xy[k,0],xy[perm[k],1],xy[k,2]
                d=' '.join(f'{u:.2f},{v:.2f}' for u,v in [p,q,r])
                svg.append(f'<polyline points="{d}" fill="none" stroke="{"#b85517" if clocks else col}" stroke-width="{2.1 if clocks else 1.5}" opacity="{.94 if clocks else .73}"><title>{path[1]} via {path[0]}</title></polyline>')
        for k,path in enumerate(paths):
            for i in (0,2):
                u,v=xy[k,i]
                svg.append(f'<circle cx="{u:.2f}" cy="{v:.2f}" r="2.35" fill="#142f42" stroke="white" stroke-width=".55"><title>{path[2 if i==0 else 3]}</title></circle>')
            u,v=xy[perm[k],1]
            svg.append(f'<rect x="{u-3.1:.2f}" y="{v-2.35:.2f}" width="6.2" height="4.7" fill="white" stroke="{col}" stroke-width="1.4"><title>{path[0]}</title></rect>')
        text(x,y+316,'U1 to '+paths[0][3].split('.')[0]+'    /    '+('CS includes R131 only' if row==1 else '6 TX + 6 RX + 125 MHz' if row==2 else '16 data + 2 strobes + CLK + CE'),15,'#4f6576')
        text(x+645,y+316,f'Longest projection  {metrics[2]:.2f} mm',15,'#4f6576',align='end')
line(48,1204,1392,1204)
text(48,1244,'Dark dots   /   device pads',17,weight=700)
text(358,1244,'Open boxes   /   resistor centres',17,weight=700)
text(759,1244,'Orange   /   CLK and DQS',17,'#b85517',700)
text(1392,1244,'View from Main top',17,align='end')
svg.append('</svg>')
(HERE/'ordering.svg').write_text('\n'.join(svg)+'\n')
with (HERE/'summary.csv').open('w',newline='') as f:
    out=csv.writer(f,lineterminator='\n')
    out.writerow('bus signals current_crossings candidate_crossings current_sum_mm candidate_sum_mm current_max_mm candidate_max_mm'.split())
    for name,paths,X,a,old,new in results:
        out.writerow([name,len(paths),old[0],new[0],*[f'{k:.3f}' for k in (old[1],new[1],old[2],new[2])]])
