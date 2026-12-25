"""KiCad SVG review. Conservative visible stroke boxes for text and straight graphics."""
from pathlib import Path
from itertools import combinations
from xml.etree import ElementTree as ET
import re, sys

def bounds(points, pad):
    x,y = zip(*points)
    return min(x)-pad, min(y)-pad, max(x)+pad, max(y)+pad

def overlap(a,b):
    return min(a[2],b[2])>max(a[0],b[0]) and min(a[3],b[3])>max(a[1],b[1])

def coords(d):
    return [(float(x),float(y)) for x,y in re.findall(r'[ML] *([\d.-]+)[, ]+([\d.-]+)',d)]

def inspect(path):
    words, lines = set(), set()
    def visit(g, col='', width=.1524):
        st=g.get('style','')
        cm=re.search('stroke:(#[0-9a-fA-F]+)',st)
        if cm:col=cm[1]
        wm=re.search(r'stroke-width:([\d.]+)',st)
        if wm:width=float(wm[1])
        if g.get('class')=='stroked-text':
            points=[p for e in g for p in coords(e.get('d',''))]
            if points:words.add((bounds(points,width/2),g[0].text))
            return
        if g.tag.endswith('path'):
            pts=coords(g.get('d',''))
            for p,q in zip(pts,pts[1:]):
                if p[0]==q[0] or p[1]==q[1]:
                    lines.add((bounds([p,q],width/2),col))
        elif g.tag.endswith('rect'):
            x,y,w,h=map(float,(g.get(key) for key in ['x','y','width','height']))
            pts=[(x,y),(x+w,y),(x+w,y+h),(x,y+h),(x,y)]
            for p,q in zip(pts,pts[1:]):lines.add((bounds([p,q],width/2),col))
        for e in g:visit(e,col,width)
    visit(ET.parse(path).getroot())
    errs=[]
    for (a,t),(b,v) in combinations(sorted(words),2):
        if overlap(a,b):errs.append(f'{t!r} vs {v!r} at {a[0]:.1f},{a[1]:.1f}')
    for a,t in sorted(words):
        for b,col in lines:
            if overlap(a,b):
                errs.append(f'{t!r} vs {col} at {a[0]:.1f},{a[1]:.1f}')
    if errs:print(path.name, *sorted(set(errs)),sep='\n  ')
    return len(words),len(errs)

if __name__=='__main__':
    files=sorted(Path(sys.argv[1]).glob('TNK-Rev1*.svg'))
    assert len(files)==14
    counts=[inspect(p) for p in files]
    print(f'{len(files)} SVG sheets, {sum(n for n,e in counts)} visible text groups, {sum(e for n,e in counts)} overlap candidates')
    sys.exit(1 if any(e for n,e in counts) else 0)
