#!/usr/bin/env python3
"""Usage: python3 plot_escape.py path/to/geometry.json > escape.svg"""
import json,sys
from pathlib import Path
d=json.loads(Path(sys.argv[1]).read_text())
vias={v['ball']:v for v in d['vias']}
core={p['ball'] for p in d['caps']}; gnd={p['gball'] for p in d['caps']}
letters='ABCDEFGHJKLMNPRTU'
w,h=1640,1150
start=['<svg xmlns="http://www.w3.org/2000/svg" width="1640" height="1150" viewBox="0 0 1640 1150">',
'<title>STM32N657X0H3Q local via and decoupling feasibility</title>',
'<desc>264 pads in a 14 by 14 mm package with 200 candidate centered vias and ten rear core capacitors. Opposite face is mirrored horizontally. No external routing.</desc>']
G=start.append
paper='#f4f6f7'; bg='#122734'; fg='#19364a'; muted='#49606c'; pale='#9db8c6'; blue='#55d7ca'; orange='#ffbc5b'; port='#86a5b6'; gold='#ecd29e'; ring='#426173'
def rect(x,y,w,h,color,r=0):G(f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" fill="{color}" rx="{r}"/>')
def circ(x,y,r,color):G(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{r}" fill="{color}"/>')
def line(x,y,u,v,width,color):G(f'<path d="M{x:.3f} {y:.3f}L{u:.3f} {v:.3f}" stroke-linecap="round" stroke="{color}" stroke-width="{width}"/>')
def txt(x,y,val,size=18,color=fg,wt=400,align='start',f='DejaVu Sans'):
 G(f'<text x="{x:.3f}" y="{y:.3f}" font-family="{f}" font-size="{size}" font-weight="{wt}" fill="{color}" text-anchor="{align}">{val}</text>')
def color(k,other):return orange if k in core else blue if k in gnd else other
rect(0,0,w,h,paper)
txt(48,42,'TnK    /    MAIN BOARD    /    LOCAL GEOMETRY',15,'#167773',700)
txt(48,92,'X0 fanout and rear decoupling',39,fg,700)
txt(1592,46,'STM32N657X0H3Q',21,fg,700,'end')
txt(1592,79,'VFBGA264    ·    14 × 14 mm    ·    0.8 mm pitch',17,muted,400,'end')
for i in range(2):
 x=48+782*i
 txt(x,148,['01    Top · BGA lands','02    Bottom · looking at the back'][i],24,fg,700)
 txt(x,178,['264 lands   /   200 interior stubs   /   64 perimeter lands open','10 × 1 µF   /   0201 body   /   each has a dedicated via pair'][i],17,muted)
 rect(x,202,762,760,bg,14)
 cx,cy=x+381,586
 scale=48
 X=lambda v:cx+scale*v*(1-2*i)
 Y=lambda v:cy+scale*v
 for j in range(17):
  txt(X((j-8)*.8),237,str(j+1),14,pale,500,'middle')
  txt(x+25,Y((j-8)*.8)+5,letters[j],14,pale,500,'middle')
 G(f'<rect x="{cx-336}" y="{cy-336}" width="672" height="672" fill="none" stroke="#58717f" stroke-width="1.2"/>')
 G(f'<path d="M{X(-6.93):.2f} {Y(-6.93):.2f}h{16*(1-2*i)}l{-16*(1-2*i)} 16Z" fill="#f4f6f7"/>')
 if i==0:
  for k,p in vias.items():line(X(p['bx']),Y(p['by']),X(p['x']),Y(p['y']),.1016*scale,color(k,port))
  for j in range(17):
   for l in range(17):
    if max(abs(j-8),abs(l-8))<=2: continue
    k=letters[l]+str(j+1)
    circ(X((j-8)*.8),Y((l-8)*.8),.2*scale,color(k,gold if k in vias else '#d2dee3'))
 else:
  for p in d['caps']:
   for k,a in [(p['ball'],'v'),(p['gball'],'g')]:
    line(X(p[a+'x']),Y(p[a+'y']),X(vias[k]['x']),Y(vias[k]['y']),.2*scale,color(k,port))
    rect(X(p[a+'x'])-.175*scale,Y(p[a+'y'])-.175*scale,.35*scale,.35*scale,color(k,port))
   rect(X(p['x'])-.15*scale,Y(p['y'])-.30*scale,.30*scale,.60*scale,'#e1e5e9',1.5)
   rect(X(p['x'])-.15*scale,Y(p['y'])-.17*scale,.30*scale,.34*scale,'#9b7752',1)
 for k,p in vias.items():
  circ(X(p['x']),Y(p['y']),.225*scale,color(k,port if not i else ring))
  circ(X(p['x']),Y(p['y']),.1*scale,bg)
for x,color0,name in [(60,orange,'VDDCORE'),(235,blue,'Paired GND'),(418,port,'Other vias'),(608,gold,'Interior lands')]:
 circ(x,1003,9,color0);txt(x+17,1009,name,17,fg,600)
txt(1592,1009,'Ø0.400 land   /   Ø0.450 via   /   Ø0.200 drill   /   mm',17,fg,600,'end')
line(48,1035,1592,1035,1,'#c2d0d7')
txt(48,1074,'Minimum nominal gaps',19,fg,700)
txt(320,1074,'Land to via  0.141 mm      ·      Via to via  0.350 mm      ·      Drill to drill  0.600 mm      ·      Rear pad to linked via  0.125 mm',17,muted)
txt(48,1117,'Placement study only. The via holes are shown through the tenting for clarity. Routing beyond the via field, planes and assembly tolerances are open.',17,muted)
G('</svg>')
print('\n'.join(start))
