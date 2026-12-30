from pathlib import Path
import numpy as np, json,sys
from PIL import Image,ImageFont,ImageDraw
from app import profiles,album_path,ROOT
from rytmus import Rhythm
from pero import Pen
def run(folder):
    data=[]
    im=Image.new('RGB',(1400,1550),'#f4f2ea')
    draw=ImageDraw.Draw(im)
    def label(x,y,t,size,color='#0f4e4b'):
        draw.text((x,y),t,font=ImageFont.truetype('segoeuib.ttf',size),fill=color)
    label(45,28,'Rytmus komiksového písma',38)
    label(45,97,'Pôvodné pero',24)
    label(725,97,'Medzery a dvojice z albumu',24)
    for k,key in enumerate(['loisel','valles']):
        p=profiles[key]
        for i in range(8):
            f=album_path(p,i);path=ROOT/'Pero'/f.name
            a=Pen(path,p['slant']);b=Rhythm(path,p['slant'],folder)
            text='Stará cesta nás vedie\ncez les až k rieke.'
            phrase='AÁÄBCČDĎEÉFGHIÍJKLĹĽMNŇOÓÔPQRŔSŠTŤUÚVWXYÝZŽ\n0123456789 „Kde sú?“'
            assert a.render(phrase,29).tobytes()!=b.render(phrase,29).tobytes()
            assert b.render(phrase,29).tobytes()==b.render(phrase,29).tobytes()
            for word in b.style['joined']:
                assert word in b.bank
                if len(word)==2:assert any(list(b.tokens(word,s,0,0,0,1))[0][0]==word for s in range(60))
            assert list(b.tokens('LÁ',1,0,0,0,1))[0][0]=='L'
            def count(seed):
                return sum(len(t)>1 for l,line in enumerate(text.split('\n')) for j,word in enumerate(line.upper().split()) for t,_ in b.tokens(word,seed,l,j,0,1))
            seed=max(range(1,21),key=count)
            samples=[]
            for phrase in ['Stará cesta nás vedie','Cez les až k rieke.', 'Mama má mapu!']:
                curves,(width,height)=b.compose(phrase,seed)
                samples.append([width,height,[np.round(a.astype('float64'),2).tolist() for a in curves]])
            data.append([p['author']+'   /   '+p['albums'][i]['name'],samples])
            pic=Image.new('RGB',(1320,150),'white')
            for x,engine in [(330,a),(990,b)]:
                t=engine.render(text,seed,30,40,'center')
                assert t.width<650 and t.height<150
                pic.paste(t,(x-t.width//2,75-t.height//2),t)
            pic.save(folder/(f.stem+'.png'))
            print(key,i,seed,count(seed))
            if i in (0,3,5):
                y=150+(3*k+[0,3,5].index(i))*231
                label(45,y,p['author']+'    /    '+p['albums'][i]['name'],21)
                im.paste(pic,(40,y+41))
                draw.line((700,y+50,700,y+180),fill='#cdd7cf',width=2)
    im.save(folder/'porovnanie.png')
    template=(ROOT/'pohyb.html').read_text('utf-8-sig').replace('Pohyb pera','Rytmus slov').replace('Čo sa stalo pri rieke?', 'Stará cesta nás vedie').replace('Vŕba šumí v daždi.', 'Cez les až k rieke.').replace(';setup();requestAnimationFrame(loop)',";$('book').selectedIndex=Math.max(0,Math.min(15,Number(location.hash.slice(1))||0));setup();requestAnimationFrame(loop)")
    (folder/'Rytmus.html').write_text(template.replace('/*DATA*/',json.dumps(data,ensure_ascii=False,separators=(',',':'))),'utf8')
    summary=json.loads((folder/'vysledky.json').read_text('utf8'))
    for key in ['loisel','valles']:
        group=np.array([v for k,v in summary.items() if k.startswith(key)])
        print(key,group.sum(0)[[0,1,5,8]],np.average(group[:,6:8],axis=0,weights=group[:,1]))
if __name__=='__main__':run(ROOT/'Rytmus')
