import html
from PIL import Image, ImageDraw, ImageFont
S=1.5; W=1440; SB=210; PAD=22; GAP=16
F='/usr/share/fonts/opentype/inter/'
fonts={}
def font(sz,b=False):
    k=(sz,b)
    if k not in fonts: fonts[k]=ImageFont.truetype(F+('Inter-SemiBold.otf' if b else 'Inter-Regular.otf'),int(sz*S))
    return fonts[k]
class C:
    def __init__(s,h):
        s.h=h; s.im=Image.new('RGB',(int(W*S),int(h*S)),'#ffffff'); s.d=ImageDraw.Draw(s.im)
        s.v=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" font-family="Inter, Arial, sans-serif">',f'<rect width="{W}" height="{h}" fill="#fff"/>']
    def rect(s,x,y,w,h,fill=None,line='#9aa0a6',r=6,lw=1.2,name=None):
        s.d.rounded_rectangle([x*S,y*S,(x+w)*S,(y+h)*S],r*S,fill=fill,outline=line,width=max(1,int(lw*S)) if line else 0)
        s.v.append(f'<rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" rx="{r}" fill="{fill or "none"}" stroke="{line or "none"}" stroke-width="{lw}"'+(f' id="{html.escape(name,True)}"' if name else '')+'/>')
    def line(s,x1,y1,x2,y2,col='#b7bcc2',lw=1.2):
        s.d.line([x1*S,y1*S,x2*S,y2*S],fill=col,width=max(1,int(lw*S)))
        s.v.append(f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="{col}" stroke-width="{lw}"/>')
    def circ(s,x,y,r,fill='#e3e6e9',line='#9aa0a6'):
        s.d.ellipse([(x-r)*S,(y-r)*S,(x+r)*S,(y+r)*S],fill=fill,outline=line,width=2)
        s.v.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="{fill}" stroke="{line}"/>')
    def text(s,x,y,t,sz=13,b=False,col='#202124'):
        s.d.text((x*S,y*S),t,font=font(sz,b),fill=col)
        s.v.append(f'<text x="{x:.0f}" y="{y+sz*0.95:.0f}" font-size="{sz}" font-weight="{600 if b else 400}" fill="{col}">{html.escape(t)}</text>')
    def tw(s,t,sz,b=False): return font(sz,b).getlength(t)/S
    def wrap(s,t,sz,w):
        out=[];cur=''
        for word in t.split():
            n=(cur+' '+word).strip()
            if s.tw(n,sz)<=w or not cur: cur=n
            else: out.append(cur);cur=word
        return out+[cur]
    def save(s,name):
        s.v.append('</svg>'); open(f'/tmp/w/out/svg/{name}.svg','w').write('\n'.join(s.v)); s.im.save(f'/tmp/w/out/png/{name}.png'); return s.im
over=[]
def button(c,x,y,t):
    w=c.tw(t,12,True)+22; c.rect(x,y,w,26,'#ffffff','#5f6368',5,1.4); c.text(x+11,y+6,t,12,True,'#3c4043'); return w
def glyph(c,k,x,y,w,h):
    if h<26 or w<60: return
    if k in('chart','bars'):
        c.line(x,y,x,y+h); c.line(x,y+h,x+w,y+h)
        import math
        if k=='chart':
            p=[(x+w*i/24,y+h*(.55+.25*math.sin(i*.9)-(.45 if 15<i<18 else 0))) for i in range(25)]
            for a,b in zip(p,p[1:]): c.line(*a,*b,'#80868b',1.8)
        else:
            n=max(3,int(w//46))
            for i in range(n): hh=h*(.35+.5*((i*7)%5)/5); c.rect(x+8+i*(w-10)/n,y+h-hh,(w-10)/n*.6,hh,'#dfe2e5',None,2)
    elif k=='table':
        n=int(h//24)
        for i in range(n+1): c.line(x,y+i*24,x+w,y+i*24,'#dadce0')
        for i in range(n):
            for j,fr in enumerate((0,.3,.55,.8)): c.rect(x+6+fr*w,y+i*24+8,w*(.2 if j else .24)*.8,8,'#eceef0' if i else '#c4c8cc',None,3)
    elif k=='list':
        n=int(h//34)
        for i in range(n): c.circ(x+9,y+i*34+14,5); c.rect(x+24,y+i*34+5,(w-30)*.7,8,'#dfe2e5',None,3); c.rect(x+24,y+i*34+18,(w-30)*.45,7,'#eceef0',None,3)
    elif k in('graph','map','core'):
        cx,cy=x+w/2,y+h/2; r=min(w,h)/2
        P=[(-.36,-.3),(-.4,.28),(-.14,-.02),(.16,-.32),(.18,.3),(.4,.0)] if k!='core' else [(-.38,-.25),(-.3,.32),(.32,.3),(.38,-.25)]
        Q=[(cx+a*w,cy+b*h) for a,b in P]
        E=[(0,2),(1,2),(2,3),(2,4),(3,5),(4,5)] if k!='core' else []
        for a,b in E: c.line(*Q[a],*Q[b],'#80868b',1.6)
        if k=='core':
            for q in Q: c.line(cx,cy,*q,'#80868b',1.4)
            c.circ(cx,cy,r*.42,'#d2d6da')
            c.text(cx-c.tw('3D core',13,True)/2,cy-8,'3D core',13,True)
        for q,l in zip(Q,['Monitoring','Investigations','Fix and Approve','Proof and Admin'] if k=='core' else ['']*9):
            c.circ(*q,16 if k=='core' else 13,'#eceef0')
            if l: c.text(q[0]-c.tw(l,12)/2,q[1]+20,l,12)
    elif k=='form':
        n=max(1,int(h//52))
        for i in range(n): c.rect(x,y+i*52,min(w,520),38,'#fafbfb','#c4c8cc',5)
    elif k=='area': c.rect(x,y,w,h,'#fafbfb','#c4c8cc',6)
    elif k=='drop':
        c.rect(x,y,w,h,'#fafbfb','#80868b',8,1.6); t='Drop files or a folder here'; c.text(x+w/2-c.tw(t,14,True)/2,y+h/2-9,t,14,True,'#5f6368')
    elif k=='code':
        for i in range(int(h//18)): c.rect(x,y+i*18+4,w*(.3+.55*((i*5)%7)/7),7,'#dfe2e5',None,3)
def box(c,x,y,w,h,b):
    t,items,kind,btn=(list(b)+[None,None,None])[:4]
    c.rect(x,y,w,h,'#ffffff','#80868b',8,1.4,t); c.text(x+14,y+11,t,14.5,True)
    yy=y+35
    for it in items or []:
        for i,l in enumerate(c.wrap(it,12.2,w-42)):
            if i==0: c.circ(x+18,yy+8,1.8,'#5f6368','#5f6368')
            c.text(x+27,yy,l,12.2,False,'#3c4043'); yy+=17
    bh=0
    if btn:
        bx=x+14
        for q in btn: bx+=button(c,bx,y+h-38,q)+8
        assert bx<x+w+8,(t,'buttons'); bh=36
    if yy>y+h-bh-6: over.append((t,round(yy-(y+h-bh-6))))
    if kind: glyph(c,kind,x+16,yy+8,w-32,y+h-bh-14-yy-8)
D=['Command Center','Monitoring','Investigations','Fix and Approve','Proof and Admin']
T={1:['Server map','Live signals','Connections'],2:['Hand in','All incidents','One incident'],3:['Repair plans','Approvals'],4:['Benchmarks','Playbooks','People','Audit log']}
SUB=['War Room','Breakdown','Causal graph','Evidence','Replay']
def screen(name,d,tab,rows,note,sub=None,head=None):
    top=62+ (0 if d==0 else 44)+(74 if sub is not None else 0)+PAD
    h=int(top+sum(r[0]+GAP for r in rows)+34); h=max(h,620); c=C(h)
    c.rect(0,0,SB,h,'#f1f3f4',None,0); c.text(22,20,'SECANT',17,True); c.text(22,42,'Logo',11,False,'#80868b')
    for i,n in enumerate(D):
        y=84+i*46
        if i==d: c.rect(10,y-9,SB-20,38,'#ffffff','#5f6368',6,1.4)
        c.rect(22,y+1,16,16,'#dfe2e5','#9aa0a6',4,1); c.text(48,y+2,n,13.5,i==d)
    c.text(22,h-46,'Signed-in person, role',11.5,False,'#5f6368'); c.text(22,h-28,'Sign out',11.5,False,'#5f6368')
    c.line(SB,62,W,62); c.rect(SB+PAD,16,360,30,'#fafbfb','#c4c8cc',6); c.text(SB+PAD+12,23,'Search incidents',12.5,False,'#80868b')
    r=W-PAD
    for t in ('Bell','Light / dark','Account'):
        w=c.tw(t,12)+20; r-=w; c.rect(r,18,w,26,'#fff','#c4c8cc',5); c.text(r+10,24,t,12,False,'#5f6368'); r-=8
    w=c.tw('Start an investigation',12,True)+22; button(c,r-w,18,'Start an investigation')
    y=62
    if d:
        x=SB+PAD
        for i,t in enumerate(T[d]):
            w=c.tw(t,13.5,True); c.text(x,y+14,t,13.5,i==tab,'#202124' if i==tab else '#5f6368')
            if i==tab: c.line(x,y+42,x+w,y+42,'#202124',3)
            x+=w+30
        c.line(SB,y+44,W,y+44); y+=44
    if sub is not None:
        c.text(SB+PAD,y+10,'INC-2026-000001   Severity   Status   Owner   Version',12.5,True); x=SB+PAD
        for i,t in enumerate(SUB):
            w=c.tw(t,12.5,True)+24; c.rect(x,y+36,w,28,'#e3e6e9' if i==sub else '#fff','#80868b',14); c.text(x+12,y+42,t,12.5,i==sub); x+=w+8
        y+=74
    y+=PAD; CW=W-SB-2*PAD
    for rh,cells in rows:
        x=SB+PAD; assert sum(k[0] for k in cells)==12,(name,cells[0])
        for sp,b in cells:
            w=(CW-GAP*11)/12*sp+GAP*(sp-1)
            if isinstance(b,list):
                tot=sum(k[0] for k in b); yy=y
                for f,bb in b:
                    hh=(rh-GAP*(len(b)-1))*f/tot; box(c,x,yy,w,hh,bb); yy+=hh+GAP
            else: box(c,x,y,w,rh,b)
            x+=w+GAP
        y+=rh+GAP
    c.text(SB+PAD,h-26,note,11.5,False,'#80868b')
    im=c.save(name); PAGES.append((name,im)); return c
PAGES=[]
