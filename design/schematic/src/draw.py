"""Small native KiCad writer for the TnK review sheets. Coordinates on a 50 mil grid.
Every part and wire is editable in Eeschema. The schematic is the design artifact.
"""
import json, math, uuid, re, csv
from collections import defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
PROJECT = 'TNK-Rev1'
SHEETS = []
LIB = defaultdict(dict)
META = {}
USED = set()
PORTS = defaultdict(set)
PINS = []
G = 1.27
def q(t): return json.dumps(str(t),ensure_ascii=False)
def uid(k): return str(uuid.uuid5(uuid.NAMESPACE_URL,'tnk/sch/r1/'+str(k)))
def mm(v): return f'{v*G:.5f}'.rstrip('0').rstrip('.')
def xy(x,y): return mm(x)+' '+mm(y)
def a(x,y,deg=0): return '(at '+xy(x,y)+' '+str(deg)+')'
def fx(s=1.27,align='',hide=False,bold=False,col=''):
    return f'(effects (font (size {s} {s})'+(' (bold yes)' if bold else '')+(' (color '+col+' 1)' if col else '')+')'+(' (justify '+align+')' if align else '')+(' (hide yes)' if hide else '')+')'
def prop(k,v,x,y,hide=False,align='',size=1.2):
    return f'(property {q(k)} {q(v)} {a(x,y)} {fx(size,align,hide)})'
def seg(*pts,stroke=.254,fill='none'):
    return '(polyline (pts '+' '.join('(xy '+xy(x,-y)+')' for x,y in pts)+f') (stroke (width {stroke})(type default))(fill (type {fill})))'
def rect(x1,y1,x2,y2,bg='background',w=.254):
    return f'(rectangle (start {xy(x1,-y1)})(end {xy(x2,-y2)})(stroke (width {w})(type default))(fill(type {bg})))'
def libpin(pin):
    num,name,typ,x,y,d,L=pin
    return f'(pin {typ} line {a(x,-y,d)} (length {mm(L)}) (name {q(name)} {fx(1.21)}) (number {q(num)} {fx(1.13)}))'
def symtext(text,x,y):
    return f'(text {q(text)} {a(x,-y)} {fx(1.38,bold=True)})'
def library(key,raw=False):
    pre,val,quiet=META[key]
    hide=' (hide yes)' if quiet else ''
    units='\n'.join(f'(symbol "{key}_{index}_1" {shapes})' for index,shapes in sorted(LIB[key].items()))
    return f'''(symbol "{'' if raw else 'TNK:'}{key}" (pin_numbers{hide}) (pin_names (offset 1.27){hide})
 (exclude_from_sim no) (in_bom yes) (on_board yes)
 {prop("Reference",pre,0,6)} {prop("Value",val,0,4)}
 {prop("Footprint","",0,0,True)} {prop("Datasheet","",0,0,True)}
 {units})'''
def register(key,ref,val,unit,shapes,pins,quiet=False):
    body='\n'.join(shapes+[libpin(p) for p in pins])
    assert LIB[key].get(unit,body)==body,key
    LIB[key][unit]=body
    META.setdefault(key,(re.sub('[0-9]+$','',ref),val if not quiet else key,quiet))
def oname(ref):
    return {'U1':'STM32N657X0H3Q','U4':'RTL8211F-CG'}.get(ref)
class Page:
    def __init__(self,name,title,subtitle):
        self.idx=len(SHEETS)+1; self.title=title
        self.filename=(name if SHEETS else PROJECT)+'.kicad_sch'
        self.id=uid('file-'+name); self.sheet=uid('sheet-'+name)
        self.path='/'+(SHEETS[0].id+'/'+self.sheet if SHEETS else self.id)
        self.obj=[]; self.k=set(); self.lbl=[]; self.junc=set(); self.wires=[]
        SHEETS.append(self)
        self.note(13,13,f'{self.idx:02}    /    '+title,2.5,True,'18 73 87')
        self.note(13,18,subtitle,1.37,False,'47 77 92')
        self.line(13,21,317,21,.4)
        self.note(13,213,'TnK    /    STM32N657X0H3Q     •     REV 1     /     ENGINEERING DRAFT',1.33,True,'18 73 87')
        self.note(13,217,'No fabrication release   •   Review provisional interfaces, supervision and PCB mapping.',1.16,False,'137 66 30')
    def add(self,s):
        self.obj.append(s.replace('@id',uid(self.filename+'-'+str(len(self.obj)))))
    def line(self,x,y,u,v,w=.22):
        self.add(f'(polyline (pts (xy {xy(x,y)})(xy {xy(u,v)}))(stroke(width {w})(type default)(color 98 134 144 1))(fill(type none))(uuid "@id"))')
    def note(self,x,y,t,size=1.27,bold=False,color='40 61 69'):
        self.add(f'(text {q(t)} (exclude_from_sim no) {a(x,y)} {fx(size,"left",False,bold,color)} (uuid "@id"))')
    def head(self,x,y,t):
        self.note(x,y,t,1.67,True,'0 102 98')
    def notes(self,x,y,lines):
        for i,t in enumerate(lines): self.note(x,y+4*i,t)
    def wire(self,*points):
        for p,r in zip(points,points[1:]):
            if p==r: continue
            assert p[0]==r[0] or p[1]==r[1], (p,r)
            self.wires.append((p,r))
            self.add(f'(wire (pts (xy {xy(*p)})(xy {xy(*r)}))(stroke(width 0)(type default))(uuid "@id"))')
    def dot(self,x,y):
        if (x,y) not in self.junc:
            self.add(f'(junction (at {xy(x,y)})(diameter 0)(color 0 0 0 0)(uuid "@id"))')
            self.junc.add((x,y))
    def tag(self,x,y,n,right=True):
        assert n and ' ' not in n,n
        self.lbl.append((x,y,n,right))
        PORTS[n].add(self.filename)
    def nc(self,p):
        self.add(f'(no_connect (at {xy(*p[:2])})(uuid "@id"))')
    def lead(self,p,n,l=6):
        if n is None: self.nc(p);return
        x,y,d=p; self.wire((x,y),(x+d*l,y));self.tag(x+d*l,y,n,d>0)
    def leads(self,pins,assignments):
        for i,n in assignments.items(): self.lead(pins[str(i)],n)
    def place(self,key,ref,val,x,y,pins,rpos,vpos,unit=1,dnp=False,align='',size=1.21,info=''):
        assert (ref,unit) not in USED,(ref,unit)
        self.k.add(key);USED.add((ref,unit))
        inst=f'{ref}-{unit}'
        fields=prop('Reference',ref,*rpos,False,align,size)+prop('Value',val,*vpos,False,align,size)+prop('Footprint','',x,y,True)+prop('Datasheet','',x,y,True)
        if info:fields+=prop('Review',info,x,y,True)
        pp=''
        res={}
        for num,name,typ,dx,dy,ang,L in pins:
            num=str(num)
            assert num not in res,(ref,num)
            res[num]=(x+dx,y+dy,1 if ang==180 else -1)
            PINS.append((ref,num,name,typ,self.idx,x+dx,y+dy))
            pp+=f'(pin {q(num)} (uuid "{uid(inst+"pin"+num)}"))\n'
        self.add(f'''(symbol (lib_id "TNK:{key}") {a(x,y)} (unit {unit}) (exclude_from_sim no)
 (in_bom yes) (on_board yes) (dnp {"yes" if dnp else "no"}) (uuid "{uid(inst)}")
 {fields} {pp} (instances (project "{PROJECT}" (path "{self.path}" (reference "{ref}") (unit {unit})))))''')
        return res
    def block(self,ref,val,x,y,w,left,right=(),step=5,unit=1,caption='',key=None,info='',dnp=False):
        """Pin rows are (identifier,name,type) tuples. None adds one empty row."""
        key=key or re.sub('[^0-9a-zA-Z_]','_',oname(ref) or (ref+'_'+val))
        pins=[]
        for items,xx,ang in [(left,0,0),(right,w,180)]:
            for i,it in enumerate(items):
                if it is None:continue
                pins.append((str(it[0]),it[1],it[2] if len(it)>2 else 'passive',xx,i*step,ang,4))
        h=(max(len(left),len(right))-1)*step
        shapes=[rect(4,-3.5,w-4,h+3.5)]
        if caption:shapes.append(symtext(caption,w/2,h/2))
        register(key,ref,val,unit,shapes,pins)
        return self.place(key,ref,val,x,y,pins,(x+w/2,y-8),(x+w/2,y-5.5),unit,dnp,info=info)
    def part(self,ref,val,x,y,kind='R',v=False,dnp=False,rev=False,info=''):
        # Coordinates in the horizontal frame. The reference and value stay upright.
        def rot(x,y):return (-y,x) if v else (x,y)
        def line(*ps,**kw):return seg(*(rot(*p) for p in ps),**kw)
        key=kind+('_V' if v else '_H')+('_R' if rev else '')
        p1,p2=('2','1') if rev else ('1','2')
        pins=[(n,'~','passive',*rot(u,0),(ang-90*v)%360,2) for n,u,ang in [(p1,-4,0),(p2,4,180)]]
        if kind in ('R','FB'):
            shapes=[rect(*rot(-2,-.78),*rot(2,.78))]
            if kind=='FB': shapes+=[line((-1.5,1.1),(-.4,-1.1)),line((-.4,1.1),(.7,-1.1))]
        elif kind=='C':
            shapes=[line((-2,0),(-.39,0)),line((.39,0),(2,0))]+[line((u,-1.25),(u,1.25),stroke=.38) for u in (-.39,.39)]
        elif kind=='L':
            shapes=[line(*[(-2+i/12,-.99*abs(math.sin(i*math.pi/12))) for i in range(49)])]
        elif kind=='SW':
            shapes=[line((-2,0),(-1.35,0),(1.4,-1.18)),line((1.4,0),(2,0)),line((0,-1.5),(0,-2.1))]
        elif kind=='TVS':
            # QFN-2L. Pin 1 on the left is the cathode, pin 2 is the anode.
            shapes=[line((-2,0),(2,0)),line((1.05,1.1),(1.05,-1.1),(-1.05,0),(1.05,1.1)),
                    line((-1.6,-1.1),(-1.05,-1.1),(-1.05,1.1),(-.5,1.1))]
        elif kind=='TVS_BI':
            shapes=[line((-2,0),(2,0)),line((-.5,-1.1),(0,-1.1),(0,1.1),(.5,1.1))]
            shapes+=[line((d,1.1),(d,-1.1),(0,0),(d,1.1)) for d in (-1.55,1.55)]
        elif kind in ('D','LED'):
            shapes=[line((-2,0),(2,0)),line((-1.15,1.25),(-1.15,-1.25),(1.15,0),(-1.15,1.25)),line((1.15,-1.28),(1.15,1.28))]
            if kind=='LED':shapes.extend([line((u,-1.3),(u+.9,-2.2),(u+.4,-2.2)) for u in (0,.9)])
        elif kind=='XTAL':
            shapes=[rect(*rot(-.68,-1.4),*rot(.68,1.4))]+[line((u,-1.55),(u,1.55)) for u in (-1.25,1.25)]+[line((-2,0),(-1.25,0)),line((2,0),(1.25,0))]
        else:raise ValueError(kind)
        register(key,ref,val,1,shapes,pins,True)
        r,t,al=((x+2.3,y-1.05),(x+2.3,y+1.05),'left') if v else ((x,y-(3.6 if kind=='LED' else 1.88)),(x,y+(2.35 if kind in ('D','LED','TVS','TVS_BI') else 1.88)),'')
        return self.place(key,ref,val,x,y,pins,r,t,dnp=dnp,align=al,size=1.10,info=info)
    def branch(self,ref,val,x,y,n1,n2,kind='R',span=12,**kw):
        self.part(ref,val,x,y,kind,**kw)
        self.wire((x-span,y),(x-4,y));self.tag(x-span,y,n1,False)
        self.wire((x+4,y),(x+span,y));self.tag(x+span,y,n2)
    def bank(self,x,y,rail,parts,dx=13,gnd='GND',kind='C'):
        """Parallel bank from labelled supply to return. y is the upper rail."""
        for i,(ref,val) in enumerate(parts):
            u=x+i*dx
            self.part(ref,val,u,y+8,kind,v=True)
            self.wire((u,y),(u,y+4));self.wire((u,y+12),(u,y+16))
            for j in (y,y+16):
                if i: self.wire((u-dx,j),(u,j))
                if i<len(parts)-1:self.dot(u,j)
        for j,n in ((y,rail),(y+16,gnd)):
            self.wire((x-5,j),(x,j));self.tag(x-5,j,n,False)
    def write(self,d):
        items=list(self.obj)
        for i,(x,y,n,right) in enumerate(self.lbl):
            glob=len(PORTS[n])>1
            k='global_label' if glob else 'label'
            shape='(shape bidirectional)' if glob else ''
            align=('left' if right else 'right')+('' if glob else ' bottom')
            items.append(f'({k} {q(n)} {shape} {a(x,y,0 if right else 180)} {fx(1.14,align)} (uuid "{uid(self.filename+"l"+str(i))}"))')
        if self.idx==1:
            for i,p in enumerate(SHEETS[1:]):
                x=14+(i%5)*61;y=156+(i//5)*16
                items.append(f'''(sheet (at {xy(x,y)})(size {xy(55,8)}) (exclude_from_sim no)(in_bom yes)(on_board yes)(dnp no)
 (stroke(width .254)(type solid))(fill(color 220 240 243 0.35))(uuid "{p.sheet}")
 {prop("Sheetname",f"{p.idx:02}   "+p.short,x+2,y+2.4,False,"left",1.31)}
 {prop("Sheetfile",p.filename,x+2,y+5.5,False,"left",1.08)}
 (instances(project "{PROJECT}" (path "{self.path}" (page "{p.idx}")))))''')
            items.append('(sheet_instances (path "/" (page "1")))')
        txt='\n'.join(items)
        libs='\n'.join(library(k) for k in sorted(self.k))
        (d/self.filename).write_text(f'''(kicad_sch (version 20250114)(generator "eeschema")(generator_version "9.0")
 (uuid "{self.id}")(paper "A3")
 (title_block (title {q(self.title)}) (rev "1 • draft") (company "TnK    /    Main Board") (comment 1 "Review only     •     Not for fabrication"))
 (lib_symbols {libs})
 {txt}
 (embedded_fonts no))
''')
def write(d):
    d.mkdir(parents=True,exist_ok=True)
    for p in SHEETS:p.write(d)
    lib='\n'.join(library(k,True) for k in sorted(LIB))
    (d/'TNK.kicad_sym').write_text('(kicad_symbol_lib (version 20241209)(generator "kicad_symbol_editor")\n'+lib+'\n)\n')
    (d/'sym-lib-table').write_text('(sym_lib_table (version 7)\n  (lib (name "TNK")(type "KiCad")(uri "${KIPRJMOD}/TNK.kicad_sym")(options "")(descr "TnK Rev 1 review symbols")))\n')
    (d/(PROJECT+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':PROJECT+'.kicad_pro','version':1}},indent=2)+'\n')
    assert len(PINS)==len({(r,n) for r,n,*_ in PINS}), 'duplicate physical pin'
    print(len(SHEETS),'sheets',len({r for r,_ in USED if not r.startswith('#')}),'components excluding flags',sum(not pin[0].startswith('#') for pin in PINS),'physical pins')
