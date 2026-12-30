"""Lokálne efekty pre šesť ukážkových strán. Súradnice sú v pixeloch skenu."""
import cv2 as cv,numpy as np,unicodedata as ud
import json,functools,random
from PIL import Image
from pero import paint
from capitals import paths,marks

forms={
'A':'1,30 7,12 13,0 16,13 19,29/5,20 17,17',
'H':'2,2 1,29/19,0 18,30/1,18 18,14',
'C':'19,4 16,1 11,1 6,4 2,10 1,18 2,25 6,29 12,29 19,25',
'K':'1,0 2,30/18,1 2,17 19,29',
'R':'2,30 1,6 5,3 12,1 17,2 19,5 18,10 13,14 3,17 12,20 19,29',
'P':'2,30 1,7 6,3 13,1 18,2 19,7 16,12 8,16 2,18',
'U':'2,1 1,14 2,23 5,28 9,30 14,27 18,18 19,0',
'Z':'1,6 7,2 15,0 19,2 17,6 1,28 6,26 20,25',
'M':'1,29 1,2 10,17 20,0 20,30',
'F':'3,30 1,4 18,0/2,17 16,14',
'V':'1,1 8,30 20,1',
'B':'2,29 1,3 10,0 15,1 17,6 15,11 4,15 15,13 19,17 20,22 17,27 2,29',
'E':'18,0 2,4 1,29 19,25/2,17 14,13',
'S':'19,5 13,1 6,3 2,8 3,12 16,16 19,20 17,25 11,29 4,28 1,25',
'T':'0,4 20,0/10,3 11,30',
'O':'10,1 5,4 2,10 1,20 4,27 9,29 15,26 19,18 19,8 16,2 10,1',
'L':'1,0 2,29 18,26',
'I':'4,0 4,30','!':'5,0 3,20/2,28 2,29',
'…':'1,26 1,28/10,25 10,27/19,24 19,26',
'D':'2,29 1,1 9,1 16,5 20,12 19,19 14,25 2,29',
'G':'18,4 14,1 8,3 2,10 1,23 5,29 12,27 18,21 18,14 10,17',
'J':'17,1 19,20 17,26 11,30 5,29 1,24',
'N':'1,29 2,1 19,29 18,1',
'X':'1,2 19,29/19,1 1,30',
'Y':'1,1 10,15 20,0/10,15 7,29',
'W':'0,0 4,30 11,12 16,30 21,0',
'Q':'10,1 3,5 0,17 3,26 9,29 17,25 20,10 16,2 10,1/12,22 21,31'}
forms={**paths,**forms}

def polygon(shape,coords):
    return cv.fillPoly(np.zeros(shape[:2],np.uint8),[np.int32(coords).reshape(-1,2)],255)

def sky(shape):
    a=polygon(shape,[5,12,633,12,624,82,617,104,609,114,596,127,585,133,575,146,571,161,572,181,579,200,586,213,542,247,508,307,5,307])
    a|=polygon(shape,[1008,266,1020,261,1038,258,1055,252,1068,224,1077,212,1086,174,1278,181,1278,318,1012,318])
    return a
def clean(src,sp):
    a=np.asarray(src.crop(sp['zone'])).copy()
    h,w=a.shape[:2];key=sp['id'];gray=cv.cvtColor(a,cv.COLOR_RGB2GRAY)
    roi=polygon(a.shape,sp['polygon'])
    if sp['kind']=='laugh':
        area=sky(a.shape)&roi
        if key=='40a':area[65:230,5:14]=255
        # Vzorky oblohy z voľnej plochy toho istého panela.
        rng=np.random.default_rng(515)
        y,x=np.where(area>0)
        ref=a[14:77,222:373] if key=='40a' else a[90:175,1140:1275]
        edge=np.minimum(cv.distanceTransform(np.uint8(area>0),cv.DIST_L2,3)[y,x]/3,1)[:,None]
        color=ref[rng.integers(0,len(ref),len(x)),rng.integers(0,ref.shape[1],len(x))]
        tone=cv.GaussianBlur(a,(0,0),5)
        if key=='40b':
            color=color.astype(float)+tone[130,np.maximum(x,1150)].astype(float)-ref.mean((0,1))
        else:
            color=color.astype(float)+np.clip((x-260)/320,0,1)[:,None]*[7,2,2]
        edge=np.where(((gray[y,x]<155)|(a[y,x,0]>210))[:,None],1,edge)
        a[y,x]=np.clip(color*edge+a[y,x]*(1-edge),0,255)
    else:
        mask=np.uint8((gray<sp['threshold'])&(roi>0))*255
        mask=cv.dilate(mask,cv.getStructuringElement(cv.MORPH_ELLIPSE,(5,5)))
        if key=='29':
            mask|=polygon(mask.shape,[10,32,54,24,90,43,123,82,190,75,197,72,221,69,247,113,283,136,321,197,313,207,268,158,236,142,188,140,110,133,64,127,11,91])
            mask[:,:10]=0
            mask[polygon(mask.shape,[222,63,246,53,209,127,198,137])>0]=0
            a[18:103,6:11]=a[120:205,6:11]
        if key=='11':
            mask|=polygon(mask.shape,[12,35,346,32,329,56,253,86,209,112,151,117,86,145,35,157])
            mask[:32]=0
            a[7:26,122:286]=a[1:20,1:165]
            mask[32:54,15:342]=255
            mask[49:84,291:334]=255
            mask[32:44,334:350]=255
            a[26:32,115:310]=np.array([34,29,33],np.uint8)
        if key=='11':
            y,x=np.where(mask)
            patch=np.asarray(src.crop(sp['zone']))[149:185,17:136].astype(float)
            noise=patch-cv.GaussianBlur(patch,(0,0),4)
            t=np.minimum(x[:,None]/330,1)
            a[y,x]=np.clip(noise[y%36,x%119]+(1-t)*[240,186,79]+t*[194,132,67],0,255)
            base=cv.GaussianBlur(a,(0,0),6)
            a[y,x]=np.clip(noise[y%36,x%119]+base[np.maximum(46,y),x],0,255)
            return Image.fromarray(a)
        if key=='29':
            mask|=polygon(mask.shape,[11,24,55,9,92,42,112,64,165,73,186,75,222,68,207,104,224,98,251,119,259,142,201,146,78,129,11,101])
            mask[:,:11]=0
            y,x=np.where(mask)
            a[y,x]=a[20+y%70,256+x%74]
            cv.line(a,(223,66),(199,135),(39,34,37),4,cv.LINE_AA)
            cv.line(a,(199,135),(242,62),(39,34,37),3,cv.LINE_AA)
            return Image.fromarray(a)
        out=cv.inpaint(a,mask,5,cv.INPAINT_NS)
        noise=np.random.default_rng(7).normal(0,2.4,(h,w,1))
        a[mask>0]=np.clip(out+noise,0,255).astype('uint8')[mask>0]
    return Image.fromarray(a)
def large(a,sp,text):
    h,w=a.shape[:2];x0,x1=sp['line'][0][0],sp['line'][-1][0]
    xy=np.array(sp['line']).T
    rng=random.Random(12)
    shapes={'H':[(0,1),(3,0),(3,4),(7,4),(7,0),(10,0),(10,10),(7,10),(7,6),(3,6),(3,10),(0,10)],
    'A':[(0,10),(2.9,0),(7,0),(10,10),(6.6,10),(6,7.6),(3.8,7.6),(3.3,10)],
    'C':[(10,0),(10,3),(6,2.3),(3.5,3.8),(3,6.1),(5,7.6),(9.5,6.6),(9.5,9.3),(4,10),(0,8.5),(-.2,3.4),(3.5,.4)]}
    step=(x1-x0)/len(text)
    for i,c in enumerate(text):
        if c==' ':continue
        u=x0+step*i
        top,bot=[np.interp(u+.5*step,xy[0],arr) for arr in xy[1:]]
        H=bot-top;tilt=.245*step
        def convert(seq):
            return np.int32([[round((u+step*x*.081+tilt*(1-y/10))*3),round((top+H*y/10-H*.10*(x/10-.45)+rng.uniform(-1.3,1.3))*3)] for x,y in seq])
        if c not in shapes:raise ValueError('Pre farebný smiech použite písmená C, H, A.')
        cts=[convert(shapes[c])]
        if c=='A':cts.append(convert([(4.3,5.6),(5,2.75),(5.6,5.6)]))
        cv.fillPoly(a,cts,255)
    border=cv.dilate(a,cv.getStructuringElement(cv.MORPH_ELLIPSE,(23,23)))
    return border

def ink(sp,text,seed):
    x,y,X,Y=sp['zone'];w=X-x;h=Y-y
    buf=np.zeros((3*h,3*w),np.uint8)
    kind=sp['kind'];rng=random.Random(seed)
    t=ud.normalize('NFC',text).upper().replace('...','…').replace('\n',' ')
    if kind=='laugh':
        border=large(buf,sp,t)
        alpha=cv.resize(border,(w,h),interpolation=cv.INTER_AREA)&sky((h,w))
        fill=cv.resize(buf,(w,h),interpolation=cv.INTER_AREA).astype(float)/255
        f=np.minimum(np.arange(w)/650,1.)[None,:,None]
        color=(1-f)*[232,29,57]+f*[255,182,119]
        rgb=np.clip((1-fill[...,None])*[32,28,34]+fill[...,None]*(color+np.random.default_rng(12).normal(0,4,(h,w,1))),0,255).astype('uint8')
    else:
        line=np.array(sp['line']).T
        widths=np.array([.48 if c in '!I.' else .72 if c==' ' else 1 for c in t])
        edges=line[0,0]+(line[0,-1]-line[0,0])*np.r_[0,np.cumsum(widths)]/sum(widths)
        curves=[]
        for i,c in enumerate(t):
            if c==' ':continue
            base,*acc=ud.normalize('NFD',c)
            if base not in forms:raise ValueError('Chýba znak '+c)
            lo,hi=edges[i:i+2];u=(lo+hi)/2
            top,bot=[np.interp(u,line[0],v) for v in line[1:]]
            height=bot-top;thick=min(height*.065,(hi-lo)*.125)*sp['weight']/.1
            if kind=='yawn':thick=min(height*.076,(hi-lo)*.145)
            width=(hi-lo)*(.74 if kind=='yawn' else .78)
            lean=sp['lean']+rng.uniform(-.082,.082)
            for path in [forms[base]]+[marks[m] for m in acc]:
                for seq in path.split('/'):
                    pts=np.array([list(map(float,p.split(','))) for p in seq.split()])
                    if path!=forms[base]:pts[:,0]+=10;pts[:,1]*=.56
                    pts[:,0]=(pts[:,0]-(4 if base in 'I!' else 10))/20*width
                    points=[]
                    for k,(dx,v) in enumerate(pts):
                        b=v/30
                        xx=u+dx+(0.5-b)*lean*height+rng.uniform(-.04,.04)*width
                        yy=top+b*height-dx*.22+rng.uniform(-.025,.025)*height
                        radius=thick*rng.uniform(.86,1.1)*(.76 if path!=forms[base] else 1)
                        if k in [0,len(pts)-1] and len(pts)>2:radius*=.8
                        points.append([xx,yy,radius])
                    curves.append(np.array(points))
        paint(buf,curves,3)
        alpha=cv.resize(buf,(w,h),interpolation=cv.INTER_AREA)
        if sp['id']=='29':
            alpha[polygon(alpha.shape,[221,65,248,53,202,138,197,136])>0]=0
        rgb=np.full((h,w,3),[34,28,33],np.uint8)
    return Image.fromarray(np.dstack((rgb,alpha)))

def install(project,editor=None):
    original=project.compose; normal=project.layout
    @functools.lru_cache(maxsize=60)
    def draw(serial):
        b=json.loads(serial);sp=b['efekt'];text=b['text'].strip()
        if not text:return None,'',0
        if len(text)>50:raise ValueError('Efekt môže mať najviac 50 znakov.')
        im=ink(sp,text,b['seed'])
        x,y,X,Y=b['rect']
        im=im.resize((X-x,Y-y),Image.Resampling.LANCZOS)
        if b['angle']:
            im=im.rotate(b['angle'],Image.Resampling.BICUBIC,expand=True)
            im.thumbnail((X-x,Y-y),Image.Resampling.LANCZOS)
        return im,text,b['size']
    def layout(b):
        if 'efekt' not in b:return normal(b)
        return draw(json.dumps(b,ensure_ascii=False))
    def compose(src,blocks,dated=False,layer=False):
        effects=[b['efekt'] for b in blocks if b.get('efekt') and b['text'].strip()]
        if not effects or layer:return original(src,blocks,dated,layer)
        base=src.copy()
        for sp in effects:
            base.paste(clean(base,sp),tuple(sp['zone'][:2]))
        return original(base,blocks,dated,layer)
    project.layout=layout;project.compose=compose
    if editor:editor.layout=layout;editor.compose=compose

