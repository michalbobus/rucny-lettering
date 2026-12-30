from pathlib import Path
import json,sys
from PIL import Image,ImageDraw,ImageFont
from app import profiles,album_path
from overenie import model
from pero import Pen
import numpy as np
def generate(folder):
    data=[]
    proof=Image.new('RGB',(1400,1020),'#f5f2eb')
    d=ImageDraw.Draw(proof)
    def title(x,y,t,size=21,bold=False,color='#17363b'):
        d.text((x,y),t,font=ImageFont.truetype('segoeui'+('b' if bold else '')+'.ttf',size),fill=color)
    title(40,24,'Ako sa mení stopa pera',40,True)
    title(40,92,'Výrezy zo skenu',23,True)
    title(725,92,'Simulované ťahy',23,True)
    for k,key in enumerate(['loisel','valles']):
        p=profiles[key]
        for i in range(8):
            f=album_path(p,i);cap=model(p,f);pen=Pen(folder/f.name,p['slant'])
            samples=[]
            for text in ['Čo sa stalo pri rieke?', 'Vŕba šumí v daždi.', 'Mama má mapu!']:
                curves,(width,height)=pen.compose(text,17)
                samples.append([width,height,[np.round(a.astype('float64'),2).tolist() for a in curves]])
            data.append([p['author']+'   /   '+p['albums'][i]['name'],samples])
            text='Čo sa stalo pri rieke?'+chr(10)+'Vráťme sa ešte dnes.'
            pic=pen.render(text,17,30,40,'center')
            ref=cap.render(text,17,30,40,'center')
            preview=Image.new('RGB',(1320,150),'white')
            for x,im in [(330,ref),(990,pic)]:preview.paste(im,(x-im.width//2,75-im.height//2),im)
            preview.save(folder/(f.stem+'.png'))
            if i in (0,5):
                y=144+(k*2+(i==5))*216
                title(40,y,data[-1][0],20,True,'#10695e')
                proof.paste(preview,(40,y+38))
                d.line((700,y+54,700,y+172),fill='#e0ddd7',width=2)
    proof.save(folder/'porovnanie.png')
    template=Path(__file__).with_name('pohyb.html').read_text('utf-8-sig')
    (folder/'Pohyb-pera.html').write_text(template.replace('/*DATA*/',json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')),'utf8')
if __name__=='__main__':generate(Path(sys.argv[1]))
