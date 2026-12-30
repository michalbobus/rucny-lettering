"""Vektorové písmo z osí a lokálnej hrúbky ťahov. Bez závislosti od GUI."""
from pathlib import Path
import math,random,unicodedata as ud
import numpy as np
import cv2 as cv
from PIL import Image
from capitals import paths,marks,dot_profile,dot_shape

def trace(tile):
    # Polpixelové súradnice v systéme pôvodnej masky.
    scale=4
    a=np.pad(cv.resize(tile,None,fx=scale,fy=scale,interpolation=cv.INTER_CUBIC),8)
    ink=np.uint8(a>=127)*255
    dist=cv.distanceTransform(ink,cv.DIST_L2,5)
    sk=cv.ximgproc.thinning(ink,thinningType=cv.ximgproc.THINNING_GUOHALL)
    w=sk.shape[1];nodes=set(map(int,np.flatnonzero(sk)))
    graph={}
    for i in nodes:
        graph[i]={i+k for k in (-1,1,-w,w) if i+k in nodes}
        for dx in (-1,1):
            for dy in (-w,w):
                if i+dx not in nodes and i+dy not in nodes and i+dx+dy in nodes:
                    graph[i].add(i+dx+dy)
    def xy(i):return (i%w,i//w)
    def order(i):return (len(graph[i])!=1,i//w+.35*(i%w),i)
    result=[]
    while any(graph.values()):
        start=min((i for i in graph if graph[i]),key=order)
        chain=[start]
        while graph[chain[-1]]:
            p=chain[-1];x,y=xy(p)
            def cost(j):
                if len(chain)==1:return (j,)
                u,v=xy(chain[max(0,len(chain)-8)])
                last=p;q=j
                for _ in range(6):
                    if len(graph[q])!=2:break
                    q,last=next(iter(graph[q]-{last})),q
                X,Y=xy(q)
                return (-((x-u)*(X-x)+(y-v)*(Y-y))/max(.01,math.hypot(X-x,Y-y)),j)
            j=min(graph[p],key=cost)
            graph[p].remove(j);graph[j].remove(p);chain.append(j)
        if len(chain)<3:continue
        points=np.array([[*xy(i),max(1.5,dist.flat[i]-.4)] for i in chain],dtype='f')
        points[:,:2]-=7.5
        points=cv.GaussianBlur(points[:,None,:],(1,9),1.6,borderType=cv.BORDER_REPLICATE)[:,0]/scale
        if len(points)>7:points=points[np.r_[np.arange(0,len(points)-1,3),len(points)-1]]
        result.append(points)
    if not result:raise ValueError('Prázdna os znaku')
    return result

def paint(buf,curves,scale,dx=0.,dy=0.):
    for curve in curves:
        x,y,r=curve[0]
        px=(float(x)+dx)*scale;py=(float(y)+dy)*scale;pr=float(r)*scale
        for x,y,r in curve[1:]:
            qx=(float(x)+dx)*scale;qy=(float(y)+dy)*scale;qr=float(r)*scale
            steps=max(1,math.ceil(math.hypot(qx-px,qy-py)/max(1,min(pr,qr)*.56)))
            for j in range(steps):
                f=j/steps
                cv.circle(buf,(round((px+(qx-px)*f)*16),round((py+(qy-py)*f)*16)),max(1,round((pr+(qr-pr)*f-.36)*16)),255,-1,cv.LINE_AA,4)
            px,py,pr=qx,qy,qr
        cv.circle(buf,(round(px*16),round(py*16)),max(1,round((pr-.36)*16)),255,-1,cv.LINE_AA,4)

def manual(formula,radius,dx=0):
    return [np.array([[float(x)+dx,float(y),radius] for x,y in (pair.split(',') for pair in line.split())],dtype='f') for line in formula.split('/')]

class Pen:
    def __init__(self,path,slant):
        import dlzne
        self.key=dlzne.profile(path)
        self.slant=slant
        self.dot=dot_profile(path)
        self.bank={}
        with np.load(path,allow_pickle=False) as z:
            for k in z.files:
                a=z[k]
                self.bank.setdefault(k[0],[]).append(np.split(a[:,:3],np.flatnonzero(a[1:,3])+1))
    def compose(self,text,seed=1,spacing=40,align='center',joins=1.,alternates=None,positions=None):
        text=ud.normalize('NFC',text).upper().translate(str.maketrans({'…':'...','’':"'",'‘':"'",'“':'"','”':'"','‑':'-','−':'-'}))
        pitch=max(spacing*30/27,45 if (self.dot and 'I' in text) or any(ud.combining(ch) for ch in ud.normalize('NFD',text)) else 36)
        rows=[]
        for i,line in enumerate(text.split('\n')):
            x=0.;row=[];spans=[]
            for j,word in enumerate(line.split()):
                rng=random.Random(f'{seed}/{i}/{j}/{(alternates or {}).get((i,j),0)}')
                last={};swell=rng.uniform(-.03,.03)*joins
                hand=random.Random(f'pen/{seed}/{i}/{j}/{(alternates or {}).get((i,j),0)}')
                weight=hand.uniform(-.046,.046)*joins
                tilt=hand.uniform(-.028,.028)*joins
                rhythm=hasattr(self,'style')
                prev=None
                if rhythm:
                    pace=random.Random(f'tempo/{seed}/{i}/{j}/{(alternates or {}).get((i,j),0)}')
                    drift=pace.uniform(-1,1)*joins
                    tokens=self.tokens(word,seed,i,j,(alternates or {}).get((i,j),0),joins)
                else:
                    tokens=((s[0],s[1:]) for s in (ud.normalize('NFD',letter) for letter in word))
                for base,acc in tokens:
                    if base in self.bank:
                        choices=self.bank[base]
                        k=rng.choice([v for v in range(len(choices)) if last.get(base)!=v] or [0])
                        last[base]=k
                        strokes=list(choices[k])
                    elif base in paths:strokes=manual(paths[base],2.1 if self.slant else 1.8)
                    else:raise ValueError('Chýba znak '+base)
                    pts=np.concatenate(strokes)
                    center=(min(pts[:,0]-pts[:,2])+max(pts[:,0]+pts[:,2]))*.5
                    if self.dot and 'I' in base and not acc:
                        radius,up,length=dot_shape(self.dot,k)
                        # Bodka sa pohybuje s I aj v spoločnej maske IS alebo TI.
                        cx=float(center)
                        if len(base)>1:
                            edge=pts[:,0].min() if base[0]=='I' else pts[:,0].max()
                            cx=float(edge)+(1. if base[0]=='I' else -1.)
                        cx-=.6
                        strokes.append(np.array([[cx-length/2,-up+.14,radius],
                                                 [cx+length/2,-up-.14,radius*.98]],dtype='f'))
                    if base=='?':
                        tip=pts[np.argmax(pts[:,1])]
                        strokes=[s*np.array([1.,.75,1.],dtype='f') for s in strokes]
                        strokes+=manual('0,27 0,28',2.05 if self.slant else 1.85,float(tip[0]))
                    for m in acc:
                        if m not in marks:raise ValueError('Chýba diakritika '+base)
                        import dlzne
                        if m=='\u0301' and not dlzne.settings.get('legacy'):
                            line=dlzne.axis(self.key,base,last.get(base,0),center-5*self.slant,-5)
                            strokes.append(np.column_stack((line,[1.45 if self.slant else 1.32]*2)))
                            continue
                        strokes+=manual(marks[m],1.45 if self.slant else 1.32,center)
                    theta=math.radians(rng.uniform(-2.6,2.6)*joins)
                    scale=1+swell+rng.uniform(-.035,.035)*joins
                    shift=rng.uniform(-1.5,1.5)*joins
                    if rhythm:
                        drift=max(-1.7,min(1.7,drift*.68+pace.uniform(-1,1)*self.style['step']*joins))
                        shift=drift+shift*.34
                    phase=hand.uniform(0,6.28)
                    # Spoločné hladké pole chráni styky vetiev aj uzavreté slučky.
                    q=np.concatenate(strokes).astype('f')
                    u=q[:,0]-center;v=q[:,1]-15
                    q[:,0]=scale*(u+(theta-tilt)*v)+joins*.38*np.sin(.18*v+phase)
                    q[:,1]=15+shift+scale*(v-theta*u)+joins*.28*np.sin(.22*u+phase)
                    q[:,2]*=scale*(1+weight+joins*.048*np.cos(.17*v+.09*u+phase))
                    if rhythm:
                        q[:,0]-=min(q[:,0]-q[:,2])
                        prev=self.track(prev,base,q,pace,joins)
                        q[:,0]+=x
                    else:q[:,0]+=x-min(q[:,0]-q[:,2])
                    if not rhythm:x=float(max(q[:,0]+q[:,2]))+1.35+(rng.randint(0,2) if self.slant else rng.randint(0,1))
                    q[:,0]+=(30-q[:,1])*self.slant
                    if positions is not None:
                        lo,hi=float(min(q[:,0]-q[:,2])),float(max(q[:,0]+q[:,2]))
                        step=(hi-lo)/len(base)
                        spans.extend((lo+step*k,lo+step*(k+1)) for k in range(len(base)))
                    q[:,1]+=i*pitch
                    row.extend(np.split(q,np.cumsum([len(s) for s in strokes])[:-1]))
                if rhythm:
                    x+=float(max(prev[1]))+self.style['word']+pace.uniform(-1.2,1.2)*joins
                else:x+=12
            if positions is not None:positions.append((i*pitch+15,spans))
            if row:
                q=np.concatenate(row)
                rows.append((row,float(min(q[:,0]-q[:,2])),float(max(q[:,0]+q[:,2]))))
        if not rows:return [],(1,1)
        width=max(b-a for _,a,b in rows)
        curves=[]
        if positions is not None:active=iter(spans for y,spans in positions if spans)
        for row,a,b in rows:
            offset=(width-(b-a))*{'center':.5,'left':0,'right':1}[align]-a+3
            if positions is not None:
                spans=next(active)
                spans[:]=[(l+offset,r+offset) for l,r in spans]
            for s in row:s[:,0]+=offset
            curves.extend(row)
        q=np.concatenate(curves)
        top=float(min(q[:,1]-q[:,2]))-3
        if positions is not None:positions[:]=[(y-top,spans) for y,spans in positions]
        for s in curves:s[:,1]-=top
        return curves,(math.ceil(width+6),math.ceil(float(max(q[:,1]+q[:,2]))-top+3))
    def render(self,text,seed=1,size=30,spacing=42,align='left',offsets=None,joins=1.,alternates=None,positions=None):
        curves,(w,h)=self.compose(text,seed,spacing,align,joins,alternates,positions)
        if positions is not None:positions[:]=[(y*size/30,[(a*size/30,b*size/30) for a,b in spans]) for y,spans in positions]
        target=(max(1,round(w*size/30)),max(1,round(h*size/30)))
        if target[0]*target[1]>48000000:raise ValueError('Rozdeľte veľký blok.')
        scale=max(3,math.ceil(size/30))
        if w*h*scale**2>64000000:scale=max(1,math.ceil(size/30))
        buf=np.zeros((h*scale,w*scale),np.uint8)
        paint(buf,curves,scale)
        im=Image.new('RGBA',target,(31,27,30,0))
        im.putalpha(Image.fromarray(buf).resize(target,Image.Resampling.LANCZOS))
        return im

