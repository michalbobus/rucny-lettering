"""Porovnanie so skenmi, z ktorých sa nevyberali nové masky."""
from pathlib import Path
import json,sys
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from app import profiles,source
from project import Book
from capitals import Capitals
def model(p,path):
    caps=Capitals(path,p['slant'])
    base=Capitals(p['dir']/'vzorky.npz',p['slant'])
    for ch,values in base.bank.items():caps.bank.setdefault(ch,values)
    return caps
def run(key,cache,out):
    p=profiles[key]
    font=lambda n,b=False:ImageFont.truetype('segoeui'+('b' if b else '')+'.ttf',n)
    page=Image.new('RGB',(1400,1660),'#f4f3ef')
    d=ImageDraw.Draw(page)
    d.text((32,18),p['author']+'    /    '+p['title'].split(' /')[0],font=font(30,True),fill='#193337')
    for x,txt in [(32,'Kontrolný výrez zo skenu'),(720,'Slovenská skúška')]:
        d.text((x,72),txt,font=font(21),fill='#0a695c')
    for i,album in enumerate(p['albums']):
        stem=f'{key}-{i:02}'
        report=json.loads((out/(stem+'.json')).read_text('utf8'))
        m=np.load(cache/(stem+'.npz'))['meta']
        m=m[(m[:,0]%7==0)&(m[:,0]>=14)&(m[:,0]<=49)]
        m=m[abs(m[:,5]*3200/m[:,1]-report['height'])<4]
        from scipy.spatial import cKDTree
        pos=np.column_stack([m[:,0]*10,m[:,2]/m[:,1]*12,m[:,3]/m[:,1]*55])
        idx=cKDTree(pos).query_ball_point(pos,1,return_length=True).argmax()
        n,W,x,y,b,h=map(int,m[idx])
        book=Book(source(p,i))
        a=book.image(n-1)
        scale=report['height']*W/3200/30
        left=round(x-315*scale);top=round(y-41*scale)
        cut=a.crop((left,top,left+round(650*scale),top+round(120*scale))).resize((650,120),Image.Resampling.LANCZOS)
        cap=model(p,out/(stem+'.npz'))
        sample=cap.render('Čo sa stalo pri rieke?\nVráťme sa ešte dnes.',17,30,40,'center')
        y0=114+190*i
        d.text((32,y0),album['name']+f'    /    sken {n}',font=font(19,True),fill='#183435')
        d.text((720,y0),str(report['selected'])+' vybraných tvarov',font=font(18),fill='#08685a')
        page.paste(cut,(32,y0+37))
        d.rectangle((720,y0+37,1370,y0+157),fill='white')
        page.paste(sample,(1045-sample.width//2,y0+97-sample.height//2),sample)
        preview=Image.new('RGB',(1318,120),'white')
        preview.paste(cut,(0,0));preview.paste(sample,(993-sample.width//2,60-sample.height//2),sample)
        preview.save(out/(stem+'.png'))
    page.save(out/(key+'.png'))
    page.thumbnail((850,1080));page.save(out/(key+'.jpg'),quality=92)
if __name__=='__main__':
    for key in ['loisel','valles']:run(key,Path(sys.argv[1]),Path(sys.argv[2]))
