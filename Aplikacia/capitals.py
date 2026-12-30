"""Samostatné verzálky z označených výrezov. Súradnice pera v jednotkách 1/30 výšky."""
import random, unicodedata as ud
import numpy as np
import cv2 as cv
from PIL import Image

paths={
'K':'2,1 1,29/18,1 2,16 19,29','W':'1,1 6,29 14,10 22,29 28,1',
'0':'10,1 4,4 1,16 3,26 9,29 16,26 19,14 17,4 10,1',
'1':'1,8 9,1 9,29','2':'1,7 6,2 14,1 18,6 16,12 1,28 19,28',
'3':'1,4 17,1 9,13 16,14 19,20 16,26 8,29 1,27',
'4':'12,1 1,19 21,18/16,10 16,29','5':'17,1 3,2 2,14 10,12 17,15 18,22 14,28 6,29 1,26',
'6':'16,1 8,4 2,13 1,22 5,28 13,29 18,24 17,16 11,13 2,17',
'7':'1,2 19,1 7,29/5,15 16,14','8':'10,14 2,8 4,3 10,1 17,4 17,9 3,19 2,25 9,29 17,27 19,21 10,14',
'9':'16,13 9,17 2,14 1,6 6,1 14,2 18,8 16,21 9,29',
'!':'4,1 2,19/1,27 1,28','.':'2,27 2,28',',':'4,26 1,32',':':'2,10 2,11/2,26 2,27',
';':'4,10 4,11/4,26 1,32','-':'1,16 13,15','–':'1,16 23,15','—':'1,16 32,15',
"'":'4,0 1,7','"':'4,0 1,6/12,0 9,6','„':'4,26 1,32/12,26 9,32',
'(':'9,0 3,7 1,16 3,24 9,31',')':'1,0 7,7 9,16 7,24 1,31',
'/':'1,30 14,1','+':'1,15 20,14/10,6 10,24','*':'1,6 15,6/4,1 12,12/11,1 4,12',
'=':'1,11 18,11/1,19 18,19','%':'1,29 21,1/4,2 1,5 4,9 7,5 4,2/18,21 15,25 18,28 21,25 18,21'}
marks={'\u0301':'-2,-4 5,-10','\u030c':'-6,-10 0,-4 6,-10','\u0302':'-6,-4 0,-10 6,-4',
       '\u0308':'-5,-6 -5,-7/5,-6 5,-7','\u0300':'-4,-10 3,-4','\u030a':'0,-4 -4,-7 0,-11 4,-7 0,-4','\u0327':'2,31 -2,36'}
def stroke(buf,s,x,y,r,t):
    for line in s.split('/'):
        pts=np.array([list(map(int,p.split(','))) for p in line.split()])
        pts=np.rint(pts+[x,y]+np.array([[r.uniform(-.6,.6) for _ in range(2)] for p in pts])).astype(np.int32)
        cv.polylines(buf,[pts],False,255,t,cv.LINE_AA)

def dot_profile(path):
    """Polomer, výška stredu a šírka krátkeho dotyku pri výške I 30 px."""
    from pathlib import Path
    p=Path(path)
    if p.stem.startswith('valles-'):
        return [(2.05,5.4,.35),(2.3,6.1,.4),(2.25,5.9,.45),(2.1,5.3,.55),
                (1.95,5.4,1.1),(1.85,5.8,1.6),(1.75,6.5,2.1),(2.05,5.4,1.45)][int(p.stem.split('-')[-1])]
    if p.name=='vzorky.npz':
        import json
        meta=p.parent/'pismo.json'
        if not meta.exists():meta=p.parent/'profil.json'
        if meta.exists() and json.loads(meta.read_text('utf-8-sig')).get('id')=='valles':
            return (2.05,5.4,.35)
    return None

def dot_shape(profile,k):
    radius,up,length=profile
    return radius+(0,.1,-.1,.06,-.05)[k%5],up+(0,.45,-.28,.6,-.15)[k%5],length

class Capitals:
    def __init__(self,path,slant):
        import dlzne
        self.key=dlzne.profile(path)
        self.slant=slant
        self.dot=dot_profile(path)
        self.bank={}
        with np.load(path,allow_pickle=False) as data:
            for k in data.files:
                self.bank.setdefault('?' if k.startswith('question') else k[0],[]).append(data[k])
    def render(self,text,seed=1,size=30,spacing=42,align='left',offsets=None,joins=1.,alternates=None,positions=None):
        text=ud.normalize('NFC',text).upper().translate(str.maketrans({'…':'...','’':"'",'‘':"'",'“':'"','”':'"','‑':'-','−':'-'}))
        lines=[]
        for i,line in enumerate(text.split('\n')):
            pieces=[]; spans=[]; cursor=0
            for j,word in enumerate(line.split()):
                r=random.Random(f'{seed}/{i}/{j}/{(alternates or {}).get((i,j),0)}')
                last={};swell=r.uniform(-.03,.03)*joins
                for letter in word:
                    base,*acc=ud.normalize('NFD',letter)
                    pad=16
                    buf=np.zeros((58,80),np.uint8)
                    if base in self.bank:
                        choices=self.bank[base]
                        k=r.choice([v for v in range(len(choices)) if last.get(base)!=v] or [0])
                        last[base]=k
                        a=choices[k];h,w=a.shape
                        w=round(w*30/h);buf[pad:pad+30,10:10+w]=cv.resize(a,(w,30),interpolation=cv.INTER_CUBIC)
                    elif base in paths:
                        stroke(buf,paths[base],10,pad,r,3 if not self.slant else 4)
                        w=max(np.where(buf>95)[1])-9
                    else:raise ValueError('Chýba znak '+letter)
                    if self.dot and base=='I' and not acc:
                        radius,up,length=dot_shape(self.dot,k)
                        cx=10+(w-1)/2-.6
                        cv.ellipse(buf,(round(cx*16),round((pad-up)*16)),
                                   (round((radius+length/2-.35)*16),round((radius-.35)*16)),
                                   -8,0,360,255,-1,cv.LINE_AA,4)
                    for m in acc:
                        if m not in marks:raise ValueError('Chýba diakritika '+letter)
                        import dlzne
                        if m=='\u0301' and not dlzne.settings.get('legacy'):
                            xs=np.where(buf>95)[1]
                            center=(xs.min()+xs.max())*.5
                            pts=dlzne.axis(self.key,base,last.get(base,0),center-5*self.slant,pad-5)
                            cv.polylines(buf,[np.rint(pts*16).astype(np.int32)],False,255,2 if not self.slant else 3,cv.LINE_AA,4)
                            for _ in range(4):r.random()
                            continue
                        stroke(buf,marks[m],10+w/2,pad,r,2 if not self.slant else 3)
                    theta=r.uniform(-2.6,2.6)*joins
                    mat=cv.getRotationMatrix2D((10+w/2,31),theta,1+swell+r.uniform(-.035,.035)*joins)
                    mat[1,2]+=r.uniform(-1.5,1.5)*joins
                    buf=cv.warpAffine(buf,mat,(80,58),flags=cv.INTER_CUBIC)
                    x=np.where(buf>75)[1]
                    pieces.append(buf[:,max(0,x.min()-1):x.max()+2])
                    pieces.append(np.zeros((58,r.randint(0,2) if self.slant else r.randint(0,1)),np.uint8))
                    if positions is not None:
                        spans.append((cursor,cursor+pieces[-2].shape[1]))
                        cursor+=pieces[-2].shape[1]+pieces[-1].shape[1]
                cursor+=12
                pieces.append(np.zeros((58,12),np.uint8))
            if positions is not None:positions.append(spans)
            a=np.hstack(pieces[:-1]) if pieces else np.zeros((58,1),np.uint8)
            lines.append(cv.warpAffine(a,np.float32([[1,-self.slant,58*self.slant],[0,1,0]]),(a.shape[1]+28,58)) if self.slant else a)
        pitch=max(round(spacing*30/27),44 if (self.dot and 'I' in text) or any(ud.combining(ch) for ch in ud.normalize('NFD',text)) else 36)
        width=max(a.shape[1] for a in lines)
        out=np.zeros((58+pitch*(len(lines)-1),width+8),np.uint8)
        for i,a in enumerate(lines):
            x=4+round((width-a.shape[1])*{'left':0,'center':.5,'right':1}[align])
            area=out[i*pitch:i*pitch+58,x:x+a.shape[1]]
            np.maximum(area,a,out=area)
        alpha=Image.fromarray(out)
        box=alpha.getbbox()
        if box:alpha=alpha.crop((box[0]-3,box[1]-3,box[2]+3,box[3]+3))
        if positions is not None and box:
            for i,spans in enumerate(positions):
                dx=4+round((width-lines[i].shape[1])*{'left':0,'center':.5,'right':1}[align])+27*self.slant-box[0]+3
                positions[i]=((i*pitch+34-box[1])*size/30,[((a+dx)*size/30,(b+dx)*size/30) for a,b in spans])
        im=Image.new('RGBA',alpha.size,(31,27,30,0))
        im.putalpha(alpha)
        return im.resize(tuple(max(1,round(n*size/30)) for n in im.size),Image.Resampling.LANCZOS)
