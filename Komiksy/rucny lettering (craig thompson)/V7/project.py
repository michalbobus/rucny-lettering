from pathlib import Path
from PIL import Image,ImageDraw,ImageOps
import io,subprocess,zipfile,os,json,re,math,random,copy,functools,uuid
from lettering import render,ud
ROOT=Path(__file__).parent.resolve()
BOOK=ROOT.parents[2]/'ukazky'/'bubliny.png'
metadata=ROOT.parent/'pismo.json'
if metadata.is_file():
    local=json.loads(metadata.read_text('utf-8-sig'))['albums'][0].get('file')
    if local:BOOK=metadata.parent/local
RAR=Path(r'C:\Program Files\WinRAR\UnRAR.exe')
EXT=('.jpg','.jpeg','.png','.webp','.bmp','.tif','.tiff')
def unpack(book,*opts):
    if not RAR.is_file():raise ValueError('Chýba UnRAR.exe v C:\\Program Files\\WinRAR.')
    result=subprocess.run([str(RAR),opts[0],'-p-',*(['-inul'] if opts[0]=='p' else []),str(book),*opts[1:]],capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=45)
    if result.returncode:raise ValueError('Archív sa nepodarilo prečítať. Skontrolujte cestu a heslo.')
    return result.stdout
class Book:
    def __init__(self,file):
        self.file=Path(file).resolve()
        ext=self.file.suffix.lower()
        if not self.file.is_file():raise ValueError('Súbor sa nenašiel. '+str(file))
        self.archive=ext in ('.rar','.cbr','.cbz','.zip')
        self.zip=self.archive and zipfile.is_zipfile(self.file)
        if self.zip:
            with zipfile.ZipFile(self.file) as z:files=z.namelist()
        elif self.archive:files=unpack(self.file,'lb').decode('utf-8','replace').splitlines()
        else:files=[self.file.name]
        self.files=sorted([f for f in files if f.lower().endswith(EXT) and not f.startswith('__MACOSX')],key=lambda s:[(0,int(t)) if t.isdigit() else (1,t.lower()) for t in re.split(r'(\d+)',s)])
        if not self.files:raise ValueError('Chýbajú podporované strany.')
    @functools.lru_cache(maxsize=3)
    def image(self,i):
        name=self.files[i]
        if self.zip:
            with zipfile.ZipFile(self.file) as z:data=z.read(name)
        elif self.archive:
            if name.startswith(('-', '@')) or '*' in name or '?' in name:raise ValueError('Neplatný názov strany.')
            data=unpack(self.file,'p',name)
        else:data=self.file.read_bytes()
        with Image.open(io.BytesIO(data)) as img:return ImageOps.exif_transpose(img).convert('RGB')
def block(rect,text='',**opts):
    return dict(dict(rect=list(rect),text=text,seed=random.randint(1,999999),size=26,gap=36,align='center',angle=0,wrap=True,joins=1.,mask='white',changes={}),**opts)
def example():
    txt=(ROOT/'strana09.txt').read_text('utf-8-sig').strip().split('\n\n')
    return [block([178,202,614,736],txt[0],seed=29,size=27,gap=34,align='left',wrap=False,special=1),
            block([704,197,1165,722],txt[1],seed=30,size=27,gap=34,align='left',wrap=False,special=2),
            block([1090,1463,1160,1490],'KLIŠÉ',seed=86,size=15,wrap=False,special=3)]
@functools.lru_cache(maxsize=3000)
def measure(word):
    return max(3,render(word,417,27).width-10)
def wraptext(txt,width):
    result=[]
    for para in txt.split('\n'):
        words=para.split()
        n=len(words)
        if not n:result.append('');continue
        sizes=[measure(t) for t in words]
        cost=[1e16]*n+[0];end=[0]*n
        for i in range(n-1,-1,-1):
            line=0
            for j in range(i,n):
                line+=sizes[j]+(17 if j>i else 0)
                if line>width and j>i:break
                part=(max(0,width-line)/width)**2
                if j==n-1:part*=.46
                if j<n-1 and words[j].lower() in ('k','v','s','z','a','i','o','u','na','vo','zo','do','ku','so'):part+=.75
                score=part+cost[j+1]+.3
                if score<cost[i]:cost[i]=score;end[i]=j+1
        i=0
        while i<n:
            result.append(' '.join(words[i:end[i]]));i=end[i]
    return '\n'.join(result)
def fitlines(txt,w,h,size,gap,wrap):
    if not wrap:return txt
    best=(-1,txt)
    for sz in range(size,7,-1):
        cand=wraptext(txt,max(32,(w-5)*27/sz-7))
        lines=cand.split('\n')
        actual=min(sz,h*27/(gap*(len(lines)-1)+45),w*27/(max(sum(measure(t)+17 for t in l.split()) for l in lines)+1))
        if actual>best[0]:best=(actual,cand)
        if sz<=best[0]:break
    return best[1]
def normal(txt):
    return ud.normalize('NFC',txt).replace('\u00ad','').replace('\u00a0',' ').replace('‑','-').replace('‐','-').replace('\r','').strip()
def layout(b):
    t=normal(b['text'])
    if len(t)>1400 or max(map(len,t.split('\n')))>260:raise ValueError('Rozdeľte text na menšie bloky (do 1 400 znakov, 260 na riadok).')
    x,y,X,Y=b['rect']
    if t.count('\n')>55:raise ValueError('Rozdeľte text na menšie bloky.')
    # Coordinates are independent of location, so moving a block reuses the same lettering.
    key=dict(b,rect=[0,0,X-x,Y-y],text=t)
    return _layout(json.dumps(key,sort_keys=True,ensure_ascii=False))
@functools.lru_cache(maxsize=24)
def _layout(serial):
    b=json.loads(serial)
    t=b['text'];_,_,w,h=b['rect']
    if not t:return None,'',0
    size=int(b['size']);gap=int(b['gap']);angle=b['angle']
    if not (8<=size<=140 and 24<=gap<=90 and abs(angle)<=180):raise ValueError('Skontrolujte veľkosť, uhol a rozstup.')
    if abs(angle)%180>50 and abs(angle)%180<130:target=(h,w)
    else:target=(w,h)
    lines=fitlines(t,*target,size,gap,b['wrap'])
    changes={};num=0
    for j,line in enumerate(lines.split('\n')):
        for i,_ in enumerate(line.split()):
            changes[j,i]=b['changes'].get(str(num),0);num+=1
    extra=b.get('special')
    indent=None
    if extra in [1,2] and lines.count('\n')==14:
        indent=([8,10,7,3,7,4,9,10,3,6,0,3,4,1,3],[8,3,4,5,8,7,3,3,7,5,2,0,20,8,13])[extra-1]
    im=render(lines,b['seed'],44 if extra==3 else size,gap,b['align'],offsets=indent,joins=b['joins'],alternates=changes)
    if extra==3:
        import numpy as np, cv2 as cv
        im.putalpha(Image.fromarray(cv.dilate(cv.warpAffine(np.array(im.getchannel('A')),np.float32([[1,.17,-4],[0,1,0]]),im.size),np.ones((2,2),np.uint8))))
    if angle:im=im.rotate(angle,resample=Image.Resampling.BICUBIC,expand=True)
    ratio=min(1,w/im.width,h/im.height)
    dst=(w,h) if extra and not angle and (indent or extra==3) else (max(1,round(im.width*ratio)),max(1,round(im.height*ratio)))
    im=im.resize(dst,Image.Resampling.LANCZOS)
    if extra in [1,2]: im.putalpha(im.getchannel('A').point(lambda v:max(0,min(255,(v-128)*1.12+128))))
    return im,lines,round(size*ratio,1) if extra!=3 else 15
def compose(src,blocks,dated=False,layer=False):
    base=src.copy()
    if dated:
        from page import date
        date(base)
    d=ImageDraw.Draw(base)
    overlay=Image.new('RGBA',base.size,(0,0,0,0))
    for b in blocks:
        if not normal(b['text']) or b['mask']=='keep':continue
        rect=b['rect'];special=b.get('special')
        if b['mask']=='polygon':d.polygon([tuple(pt) for pt in b['polygon']],'white')
        elif b['mask']=='ellipse':d.ellipse(rect,'white')
        elif special==1:d.polygon([(163,198),(620,198),(620,698),(562,698),(562,745),(163,745)],'white')
        elif special==2:d.polygon([(695,192),(1190,192),(1190,688),(904,688),(904,719),(695,719)],'white')
        elif special==3:d.rectangle((1086,1456,1167,1494),fill='white')
        else:d.rectangle(rect,'white')
    for b in blocks:
        im,_,_=layout(b)
        if im is None:continue
        x,y,X,Y=b['rect']
        u=x+round((X-x-im.width)*{'left':0,'center':.5,'right':1}[b['align']])
        v=y+(Y-y-im.height)//2
        overlay.alpha_composite(im,(u,v))
    if layer:return overlay
    base.paste(overlay,mask=overlay.getchannel('A'))
    return base
