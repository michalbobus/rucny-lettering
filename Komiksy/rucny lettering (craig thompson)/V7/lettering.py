from pathlib import Path
import cv2 as cv, numpy as np, json, random, math, unicodedata as ud
from PIL import Image
S=4
# Additional pen trajectories in upright scan coordinates, y measured from baseline.
pen={
'B':'2,-26 1,0/0,-24 9,-28 16,-27 19,-24 17,-19 6,-14 17,-15 21,-12 21,-7 16,-3 3,0',
'D':'2,-26 2,0/0,-26 9,-27 16,-25 21,-20 22,-13 18,-7 11,-3 2,0',
'G':'21,-21 18,-26 12,-27 6,-24 2,-17 1,-9 3,-3 9,0 16,-2 21,-8 21,-14 12,-12',
'J':'1,-8 3,-2 8,0 13,-3 15,-12 14,-27',
'K':'2,-27 1,0/21,-27 3,-12 12,-11 23,0',
'O':'13,-26 7,-25 2,-18 1,-10 4,-3 10,0 17,-2 21,-10 21,-19 17,-25 12,-26',
'Q':'13,-26 7,-25 2,-18 1,-10 4,-3 10,0 17,-2 21,-10 21,-19 17,-25 12,-26/13,-8 25,3',
'S':'19,-22 14,-27 7,-26 2,-22 3,-18 9,-15 17,-12 20,-8 18,-3 12,0 5,-1 1,-5',
'T':'0,-24 25,-28/13,-26 12,0',
'U':'2,-26 1,-9 3,-2 9,0 16,-4 21,-14 22,-27 21,-1',
'V':'1,-26 11,0 22,-28','Y':'0,-25 10,-12 22,-28/10,-12 10,0',
'Z':'0,-24 22,-27 1,0 24,-3',
'x':'1,-17 16,0/16,-18 0,-1','j':'8,-15 8,3 6,9 2,10 -2,8',
'0':'10,-24 4,-21 1,-12 2,-4 7,0 14,-2 18,-12 16,-22 10,-24',
'1':'0,-19 8,-25 8,0','2':'1,-18 5,-23 13,-25 17,-21 16,-16 2,0 20,-3',
'3':'1,-21 12,-25 17,-22 15,-17 8,-13 16,-13 19,-8 15,-2 8,0 2,-3',
'4':'12,-25 0,-8 20,-10/15,-21 14,0','5':'19,-25 4,-24 2,-13 11,-16 18,-13 18,-7 13,-1 6,0 1,-4',
'6':'16,-25 7,-20 2,-10 3,-3 9,0 16,-3 17,-10 12,-13 3,-9',
'7':'0,-23 19,-25 7,0/5,-11 17,-13','8':'10,-13 3,-17 3,-22 9,-25 16,-22 15,-17 3,-8 2,-3 9,0 17,-4 17,-9 10,-13',
'9':'15,-14 6,-11 2,-14 3,-21 10,-25 16,-22 16,-12 12,0',
'?':'0,-21 4,-26 11,-27 16,-23 15,-17 8,-11 7,-7/7,-1 7,0','!':'3,-27 2,-7/2,-1 2,0',
'.':'1,-2 1,0',',':'3,-2 0,5',':':'1,-14 1,-13/1,-2 1,-1',';':'2,-14 2,-13/3,-2 0,4',
'-':'0,-9 14,-11','–':'0,-9 24,-11','—':'0,-9 34,-11','…':'0,-2 0,0/9,-2 9,0/18,-2 18,0',
'„':'3,-3 0,3/9,-3 6,3','“':'4,-26 0,-21/11,-26 7,-21','”':'4,-26 0,-21/11,-26 7,-21',"'":'4,-26 1,-20',
'/':'0,3 13,-28','+':'0,-9 17,-11/8,-19 8,0','=':'0,-7 17,-8/0,-13 17,-14'}
pen['"']=pen['“']
pen['(']='9,-28 4,-23 1,-14 2,-6 8,2'
pen[')']='1,-28 7,-20 8,-11 6,-3 0,3'
pen['&']='23,-2 7,-17 6,-24 12,-26 16,-21 4,-11 2,-5 7,0 13,-1 22,-14'
pen['’']=pen["'"]
import re
from writer import decode,group,glyph,bridge,draw,ends,path
short=set('a i s so k ku v vo o z zo u na do bez od pre pri po za cez že sa si aj či som sme ste'.split())
patterns=[[18,20,16],[17,19,21],[16,18,16,19],[21,16,18]]
phrases={}
def tokens(word,r,join):
    i=0
    while i<len(word):
        for n in (3,2,1):
            k=word[i:i+n]
            if n==1 or (len(k)==n and k in group and r.random()<join):
                yield k
                i+=n
                break
def mark_paths(k,base,mark,a,r,index=0):
    allp=np.concatenate(a)
    x0,x1=ends(a)
    y0=np.min(allp[:,1]-allp[:,2])
    if k in 'ďťľĽ':
        edge=max(p[0]+p[2] for p in allp if p[1]<y0+10)
        h=r.uniform(7.7,8.7)
        x=edge+5.25
        return [np.array([[x,y0+1,1.09],[x,y0+h*.49,1.12],[x-h*.29,y0+h,.52]])]
    mid=(x0+x1)/2+r.uniform(-.75,.75)
    if base=='j':mid=x1-1.6
    top=min(y0-9,-36 if base.isupper() or base=='l' else -27)
    if mark=='\u0301':
        import sys
        root=str(Path(__file__).resolve().parents[3]/'Aplikacia')
        if root not in sys.path:sys.path.append(root)
        import dlzne
        if not dlzne.settings.get('legacy'):
            center=float(np.median(allp[:,0])) if base=='i' else (x0+x1)/2
            start,end=dlzne.axis('craig',base,index,center,top+5)
            bend=(start+end)/2+[.15,r.uniform(-.35,.35)]
            for _ in range(5):r.random()
            return [path([start,bend,end],r.uniform(.89,1.1))]
    if mark=='\u0301':ps=[(-4,5),(.1,3.2),(5,0)]
    elif mark=='\u030c':ps=[(-5,0),(-.45,5),(5.4,-.3)]
    elif mark=='\u0302':ps=[(-5,5),(0,0),(5,4.6)]
    elif mark=='\u0308':return [path([(mid+x,top+2),(mid+x+.35,top+2.7)],1.26) for x in (-4.2,4.2)]
    elif k in ('i','j'):ps=[(0,2),(.22,2.8)]
    elif mark:raise ValueError('Chýba znamienko '+k)
    else:return []
    return [path([(mid+x+r.uniform(-.35,.35),top+y) for x,y in ps],r.uniform(.89,1.1))]
def make_word(word,r,last,style,variant=None,log=None,details=None,joins=True,positions=None):
    r=random.Random(r.getrandbits(52)+(variant or 0))
    lean,stretch,track=style
    latent=np.array([r.gauss(0,1) for _ in range(12)])
    phase=r.random()*6.28
    tilt=r.uniform(-.014,.014)
    rate=r.uniform(.38,.67)*float(joins)
    size=r.uniform(.985,1.038)
    pressure=r.uniform(.966,1.025)
    x=0;letters=[];marks=[];i=0;pk='';streak=0
    for k in tokens(word,r,rate if joins else 0):
        base,*acc=ud.normalize('NFD',k) if len(k)==1 else [k]
        if base in group:
            a=glyph(base,r,latent,last)
            if len(k)>1 and details is not None:details.append(('pair',k))
        elif base in pen:
            a=[path([list(map(float,pt.split(','))) for pt in seg.split()]) for seg in pen[base].split('/')]
            for p in a:
                for t in p:t[:2]+=[r.uniform(-.45,.45),r.uniform(-.45,.45)]
                if len(p)>3:

                    for _ in range(2):
                        v=p.copy();p[1:-1,:2]=.105*v[:-2,:2]+.79*v[1:-1,:2]+.105*v[2:,:2]
        else:raise ValueError('Chýba znak '+k)
        if k in 'iíljĺľIÍ': 
            for p in a:
                if k not in ('j',):p[:,0]*=1.07
        beat=phase+i*1.36
        dx=stretch*r.uniform(.964,1.043)*(1+.045*math.sin(beat))
        dy=size*r.uniform(.966,1.042)
        off=r.uniform(-.59,.59)+.53*math.cos(beat*.69)
        for p in a:
            p[:,0]*=dx;p[:,1]*=dy
            p[:,2]*=pressure
        m=mark_paths(k,base,acc[0] if acc else '',a,r,last.get(base,0))
        l,u=ends(a)
        if k in 'ďťľĽ':u=max(u,ends(m)[1])
        if pk:
            gap=track+r.uniform(-.43,.68)
            if pk[-1] in 'tfrvwy' or k[0] in 'tfj':gap-=1.15
            if pk[-1] in 'ďťľĽ':gap+=.65
            x+=gap
            if k in "„“”":x+=1.2
        skew=lean+r.uniform(-.045,.045)+.042*math.sin(beat*.65)
        if acc and acc[0]=='\u0301':
            import dlzne
            if not dlzne.settings.get('legacy'):
                # Align to the top of the tilted body, without extrapolating across the gap.
                body_top=min(float(np.min(p[:,1]-p[:,2])) for p in a)
                m[0][:,0]-=skew*(body_top-m[0][0,1])
        for p in a+m:
            p[:,0]+=x-l-skew*p[:,1]
            p[:,1]+=off
        # Closest sampled centreline points govern optical spacing.
        if pk:
            prev=prevpts
            cur=np.concatenate(a+m)
            near=cur[cur[:,0]<prev[:,0].max()+3.8]
            if len(near):
                old=prev[prev[:,0]>near[:,0].min()-3.8]
                if len(old):
                    X=old[:,0,None]-near[:,0]
                    Y=old[:,1,None]-near[:,1]
                    sep=old[:,2,None]+near[:,2]+.74
                    active=(Y*Y<sep*sep)&(X<2.8)
                    if active.any():
                        adjust=np.clip((X[active]+np.sqrt((sep*sep-Y*Y)[active])).max(),0,3.8)
                        for p in a+m:p[:,0]+=adjust
                        x+=adjust
        if positions is not None:
            step=(u-l)/len(k)
            positions.extend((x+step*t,x+step*(t+1)) for t in range(len(k)))
        prevpts=np.concatenate(a+m)
        linked=False
        if joins and pk and pk[-1].islower() and k[0].islower() and pk[-1] not in 'ďťľ' and streak<2 and r.random()<rate*.86:
            linked=bridge(letters[-1],a,r)
            if linked and details is not None:details.append(('bridge',pk[-1]+k[0]))
        streak=streak+1 if linked else 0
        letters.append(a);marks.extend(m)
        x+=u-l;pk=k;i+=len(k)
    paths=[p for a in letters for p in a]+marks
    buf=np.zeros((76*S,round((x+55)*S)),np.uint8)
    draw(buf,paths,S,23,54,log)
    yy,xx=np.where(buf>110)
    z=xx+.32*(yy-54*S)
    return buf,z.min(),z.max(),tilt
pen.update({"«":"6,-15 0,-9 6,-3/13,-15 7,-9 13,-3","»":"0,-15 6,-9 0,-3/7,-15 13,-9 7,-3",
"€":"20,-21 15,-26 7,-23 3,-14 4,-6 9,-1 17,-2 21,-6/0,-14 15,-15/0,-9 14,-10",
"%":"1,0 23,-27/5,-26 1,-23 1,-17 6,-17 9,-23 6,-26 3,-25/19,-10 15,-7 16,-1 21,-1 23,-8 20,-10 17,-9",
"@":"18,-14 14,-17 9,-14 8,-7 12,-6 17,-13 18,-17 17,-7 22,-6 26,-12 25,-21 17,-26 7,-24 1,-17 1,-7 7,0 17,1",
"#":"6,-24 4,0/16,-24 14,0/0,-15 21,-16/0,-7 21,-8","*":"0,-20 16,-12/1,-12 15,-21/8,-24 8,-9",
"°":"6,-28 1,-25 1,-20 5,-18 10,-21 10,-26 6,-28 3,-27","_":"0,3 19,2","[":"9,-26 1,-26 1,1 9,0","]":"0,-27 8,-27 8,0 0,1",
"$":"18,-20 14,-24 5,-23 1,-18 7,-13 17,-11 18,-6 10,0 1,-3/10,-29 9,5","‘":pen["’"],"‚":pen[","],"−":pen["-"],"•":"0,-10 2,-10 1,-8 0,-10","×":pen['x']})
def make_line(line,r,last,j,collect=None,joins=1.,alternates=None,positions=None):
    tokens=re.findall(r'\S+',line)
    clean=[t.strip('.,?!()–') for t in tokens]
    pattern=patterns[j%len(patterns)] or [18]
    gaps=[];styles=[];i=0
    lean=r.uniform(.29,.375)
    while i<len(tokens):
        n=1;given=[]
        for count in (3,2):
            key=' '.join(clean[i:i+count])
            if i+count<=len(tokens) and key in phrases:
                n=count;given=phrases[key];break
        style=(lean+r.uniform(-.025,.025),r.uniform(.98,1.04),r.uniform(1.45,2.4))
        for t in range(n):
            pos=i+t
            if pos:
                prev=tokens[pos-1]
                gap=given[t-1] if t else .68*pattern[(pos-1)%len(pattern)]+.32*18
                if not t and prev.lower() in short:gap=min(15,gap)
                if prev[-1] in '.,?!':gap-=1
                if len(prev)>1 and clean[pos] in ('a','v','s','z'):gap+=1
                gaps.append(gap+r.uniform(-.9,.9))
            styles.append(style)
        i+=n
    spaces=re.findall(r'\s+',line.strip())
    x=24+(len(line)-len(line.lstrip()))*15;parts=[]
    slope=r.uniform(-.014,-.006);phase=r.random()*6
    for i,word in enumerate(tokens):
        if i:x+=gaps[i-1]+15*(len(spaces[i-1])-1)
        if collect is not None:collect.append((word,r.getstate(),last.copy(),styles[i]))
        spans=[] if positions is not None else None
        variant=(alternates or {}).get((j,i))
        if variant:
            alt=random.Random(0);alt.setstate(r.getstate());history=last.copy()
            make_word(word,r,last,styles[i],joins=joins)
            a,left,right,tilt=make_word(word,alt,history,styles[i],variant=variant,joins=joins,positions=spans)
        else:
            a,left,right,tilt=make_word(word,r,last,styles[i],joins=joins,positions=spans)
        width=(right-left)/S
        mid=x+.5*width
        y=r.uniform(-.60,.60)+.76*math.sin(phase+mid/72)+min(500,mid)*slope
        slope0=slope+tilt
        tr=np.float32([[1,0,0],[slope0,1,(6+y)*S-slope0*(left+right)*.5]])
        b=cv.warpAffine(a,tr,(a.shape[1],88*S))
        parts.append((round(x*S-left)+15*S,b))
        if positions is not None:
            origin=parts[-1][0]/S+27
            positions.extend(((origin+l)*S,(origin+r)*S) for l,r in spans)
        x+=width
    row=np.zeros((88*S,max([p+b.shape[1] for p,b in parts]+[60*S])),np.uint8)
    for p,b in parts:
        dst=row[:,p:p+b.shape[1]]
        np.maximum(dst,b,out=dst)
    return row

def render(text,seed=1,size=28,spacing=38,align='left',offsets=None,joins=1.,alternates=None,positions=None):
    r=random.Random(seed)
    last={}
    rows=[]
    for j,line in enumerate(ud.normalize('NFC',text).expandtabs(3).split('\n')):
        spans=[] if positions is not None else None
        row=make_line(line,r,last,j,joins=joins,alternates=alternates,positions=spans)
        if positions is not None:positions.append(spans)
        if offsets:row=np.pad(row,((0,0),(S*offsets[j],0)))
        rows.append(row)
    width=max(b.shape[1] for b in rows)
    if width*(88+spacing*len(rows))*S*max(1,(size/(27*S))**2)>76000000:
        raise ValueError('Príliš veľká plocha. Rozdeľte text na menšie bloky.')
    out=np.zeros(((88+spacing*len(rows))*S,width),np.uint8)
    y=0
    for i,b in enumerate(rows):
        x=round((width-b.shape[1])*{'left':0,'center':.5,'right':1}[align])
        while True:
            if y+len(b)>len(out):out=np.pad(out,((0,20*S),(0,0)))
            dst=out[y:y+len(b),x:x+b.shape[1]]
            if not np.any((cv.dilate(dst,np.ones((19,15),np.uint8))>90)&(b>90)):break
            y+=S
        if positions is not None:
            dx=x+(offsets[i]*S if offsets else 0)
            positions[i]=(y+48*S,[(a+dx,b+dx) for a,b in positions[i]])
        np.maximum(dst,b,out=dst)
        y+=spacing*S
    x,y,w,h=cv.boundingRect(out)
    if not w:raise ValueError('Zadaj text.')
    out=np.pad(out[y:y+h,x:x+w],5*S)
    scale=size/(27*S)
    if positions is not None:
        positions[:]=[((cy-y+5*S)*scale,[((a-x+5*S)*scale,(b-x+5*S)*scale) for a,b in spans]) for cy,spans in positions]
    out=cv.addWeighted(out,.62,cv.erode(out,np.ones((3,3),np.uint8)),.38,0)
    alpha=cv.resize(cv.GaussianBlur(out,(3,3),.65),None,fx=scale,fy=scale,interpolation=cv.INTER_AREA if scale<1 else cv.INTER_CUBIC)
    alpha=np.clip(alpha.astype(float)*1.18-19,0,255).astype(np.uint8)
    im=Image.new('RGBA',(alpha.shape[1],alpha.shape[0]),(8,7,6,0))
    im.putalpha(Image.fromarray(alpha))
    return im
def paper(im):
    bg=Image.new('RGB',im.size,'white')
    bg.paste(im,mask=im.getchannel('A'))
    return bg
demo="""Keď som sa ráno zobudil,
v izbe už bolo svetlo.
Ľudia vonku sa smiali
a ja som mal chuť kresliť."""

def gui():
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    from PIL import ImageTk
    root=tk.Tk()
    root.title('Cestovný denník  7  /  Ručný lettering')
    root.geometry('955x680')
    root.minsize(790,480)
    main=ttk.Frame(root,padding=16)
    main.pack(fill='both',expand=True)
    bar=ttk.Frame(main)
    bar.pack(fill='x')
    ttk.Label(bar,text='Ručný lettering',font=('Segoe UI',17,'bold')).pack(side='left')
    status=tk.StringVar()
    ttk.Label(bar,textvariable=status).pack(side='right')
    box=tk.Text(main,height=6,font=('Segoe UI',12),undo=True,wrap='none',padx=8,pady=6)
    box.pack(fill='x',pady=10)
    box.insert('1.0',demo)
    ctrl=ttk.Frame(main)
    ctrl.pack(fill='x')
    variables=[]
    for name,value,width in [('Variant',random.randrange(10**6),9),('Výška v px',28,5),('Rozstup riadkov',38,4)]:
        ttk.Label(ctrl,text=name).pack(side='left')
        var=tk.StringVar(value=str(value))
        variables.append(var)
        ttk.Entry(ctrl,textvariable=var,width=width).pack(side='left',padx=(4,12))
    alignment=ttk.Combobox(ctrl,values=['Vľavo','Na stred','Vpravo'],width=10,state='readonly')
    alignment.current(0)
    alignment.pack(side='left')
    preview=tk.Label(main,bg='white')
    preview.pack(fill='both',expand=True,pady=12)
    buttons=ttk.Frame(main)
    buttons.pack(fill='x')
    def update(event=None):
        try:
            seed,size,gap=map(lambda v:int(v.get()),variables)
            if not (8<=size<=160 and 24<=gap<=100):raise ValueError('Výška 8 až 160 px, rozstup 24 až 100.')
            txt=box.get('1.0','end-1c')
            if len(txt)>1200 or max(map(len,txt.split('\n')))>120:raise ValueError('Najviac 120 znakov na riadok a 1200 na blok.')
            im=render(txt,seed,size,gap,['left','center','right'][alignment.current()])
            view=paper(im)
            view.thumbnail((max(700,preview.winfo_width()-24),max(190,preview.winfo_height()-12)),Image.Resampling.LANCZOS)
            preview.photo=ImageTk.PhotoImage(view)
            preview.configure(image=preview.photo)
            status.set(f'{im.width} × {im.height} px   /   variant {seed}')
            return im
        except Exception as exc:
            messagebox.showerror('Lettering',str(exc))
    def reroll():
        variables[0].set(str(random.randrange(10**6)))
        update()
    def save():
        im=update()
        if im is None:return
        dst=filedialog.asksaveasfilename(defaultextension='.png',filetypes=[('Priehľadné PNG','*.png')],initialfile='text_'+variables[0].get()+'.png')
        if dst:im.save(dst)
    ttk.Button(ctrl,text='Náhľad  Ctrl+Enter',command=update).pack(side='right')
    ttk.Label(buttons,text='Enter zalomí riadok. Číslo variantu zachová rukopis pri rovnakom texte.').pack(side='left')
    ttk.Button(buttons,text='Uložiť PNG',command=save).pack(side='right')
    ttk.Button(buttons,text='Iný rukopisný variant',command=reroll).pack(side='right',padx=8)
    root.bind('<Control-Return>',update)
    root.after(100,update)
    root.mainloop()

if __name__=='__main__':
    import sys,argparse
    if len(sys.argv)==1:gui()
    else:
        ap=argparse.ArgumentParser()
        ap.add_argument('text',type=Path)
        ap.add_argument('png',type=Path)
        ap.add_argument('--seed',type=int,default=random.randrange(10**6))
        ap.add_argument('--size',type=int,default=28)
        ap.add_argument('--spacing',type=int,default=38)
        ap.add_argument('--align',choices=['left','center','right'],default='left')
        args=ap.parse_args()
        im=render(args.text.read_text(encoding='utf-8-sig').rstrip(),args.seed,args.size,args.spacing,args.align)
        im.save(args.png)
        print(args.seed,im.size)
