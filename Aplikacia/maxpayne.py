from tvary import *
import shutil
NAME='MP2 Komiks'
SOURCE="ABCDEFGHIJKLMNOPQRSTUVWXYZ.,:!?'-"
SENTENCE='KŔDEĽ ŠŤASTNÝCH ĎATĽOV UČÍ PRI ÚSTÍ VÁHU MĹKVEHO KOŇA OBHRÝZAŤ KÔRU A ŽRAŤ ČERSTVÉ MÄSO.'
PAIRS='AV AT TA LT ĽT VA YA PA TO'
def generate(folder):
    folder=Path(folder)
    p=project(NAME)
    p.update(caps=True,space=310,pitch=1030)
    src=folder/'01_pismena.png'
    a=mask(Image.open(src))
    for j,ch in enumerate(SOURCE):
        x=j%7*290+10;y=j//7*300+75
        box=[x,y,x+285,y+241]
        b=a[y:y+241,x:x+285]
        g=trace(b,164,209,1.85 if ch in 'QZ:' else 1.24,22)
        g.update(source=src.name,box=box)
        insert(p,ch,g)
    sample=folder/'02_ukazky_textu.png'
    a=mask(Image.open(sample),threshold=155)
    for ch,l,r in [('A',104,152),('R',152,190),('E',190,230)]:
        g=trace(a[42:97,l:r],41,49,2.1,22)
        g.update(source=sample.name,box=[l,42,r,97])
        insert(p,ch,g)
    for ch,path in DESIGNS.items():
        insert(p,ch,strokes(path,92 if ch=='%' else 122))
    for ch,items in p['glyphs'].items():
        for g in items:
            if ch.isalpha():
                g['anchor'][0]+=52
                if ch=='L':g['anchor'][0]=170
                if ch=='A':g['anchor'][0]+=34
            if ch=='I':g['width']+=45
    accents(p)
    p['kern']={'AV':-44,'AT':-94,'TA':-78,'LT':-80,'ĽT':-40,'VA':-82,'YA':-87,'PA':-57,'TO':-35,
               'AY':-81,'FA':-50,'WA':-55,'LV':-72,'LY':-85,'VO':-30,'YO':-43,'LA':16,'AA':22}
    # Measure ink separation at each height, including every alternate.
    edges={}
    for ch,items in p['glyphs'].items():
        left=np.full(1250,3000)
        right=np.full(1250,-3000)
        for g in items:
            ink=np.zeros((1250,1500),np.uint8)
            cv.fillPoly(ink,[np.int32(points(c)+[180,220]) for c in geometry(p,g)],1)
            y,x=np.nonzero(ink)
            np.minimum.at(left,y,x)
            np.maximum.at(right,y,x-g['width'])
        edges[ch]=left,right
    for a,(_,right) in edges.items():
        for b,(left,_) in edges.items():
            limit=int((right-left).max()+34)
            pair=a+b
            k=p['kern'].get(pair,0)
            if limit>k:p['kern'][pair]=limit or 1
    p['text']=SENTENCE.replace('VÁHU ','VÁHU\n')
    return p

def proof(data):
    out=Image.new('RGB',(1690,1140),'#faf9f5')
    d=ImageDraw.Draw(out)
    def label(x,y,msg,size=20,color='#15645e'):
        d.text((x,y),msg,color,ImageFont.truetype('arial.ttf',size))
    label(52,30,'MP2   /   KOMIKS                                        TRUE TYPE     •     1000 UPM                                      SK  +  CZ',25)
    for j,(title,line,px) in enumerate([('ABECEDA','ABCDEFGHIJKLMNOPQRSTUVWXYZ',77),('DIAKRITIKA',ACC,76),
        ('ČÍSLICE A INTERPUNKCIA','0123456789  . , : ; ! ? … - – ( ) / & % + „ “ ‚ ‘ \' "',66),('KERNING',PAIRS,72),
        ('SKÚŠOBNÁ SADZBA',SENTENCE.replace('VÁHU ','VÁHU\n'),53),('TEXTÚRA   /   ZVÄČŠENIE 4×','ARE YOU CRAZY? SHE’S JUST AS\nBAD AS THE RUSSIAN! SHE’S PART\nOF THE SAME FUCKING CREW.',55)]):
        y=[100,243,396,540,695,870][j]
        d.line((52,y,1638,y),fill='#b5c3c0')
        label(52,y+13,title)
        im=preview(data,line,px)
        im.thumbnail((1580,168))
        out.paste(im,(52,y+48),Image.eval(im,lambda x:255-x))
    out.save(OUT/'Vzorkovnik.png')
def compare(folder,data):
    refs=[((66,287,223,318),'THEY WERE ALL DEAD.\nLOVE KILLS.','VŠETCI BOLI MŔTVI.\nLÁSKA ZABÍJA.'),
          ((48,14,164,26),'A FALSE START.','ZLÝ ŠTART.'),
          ((46,22,319,51),'YOU COME TO AMIDST THE WRECKAGE\nOF YOUR OWN MAKING.','PREBERÁŠ SA V TROSKÁCH,\nKTORÉ SI SÁM SPÔSOBIL.')]
    for j,(src,(box,en,sk)) in enumerate(zip(sorted((folder/'strany').glob('*.png')),refs)):
        im=Image.open(src).convert('RGB')
        x,y,r,b=box
        out=Image.new('RGB',(1024,716),'#172b31')
        out.paste(im)
        d=ImageDraw.Draw(out)
        d.rectangle((x-3,y-3,r+3,b+3),outline='#19e6b6')
        for k,line in enumerate([None,en,sk]):
            sample=im.crop(box) if not line else preview(data,line,16)
            tile=Image.new('RGB',(332,45),'#a6b0ae')
            if line:tile.paste('black',(10,8,10+sample.width,8+sample.height),Image.eval(sample,lambda z:255-z))
            else:tile.paste(sample,(10,8))
            out.paste(tile,(6+k*339,557))
            out.paste(tile.resize((664,90)).crop((0,0,332,90)),(6+k*339,610))
            d.text((14+k*339,525),['PREDLOHA','TTF   /   EN','TTF   /   SK'][k],'white',ImageFont.truetype('arial.ttf',16))
        out.save(OUT/f'Strana-{j+1}.png')
def main(folder):
    folder=Path(folder)
    proj=PROJECTS/NAME
    proj.mkdir(exist_ok=True,parents=True)
    OUT.mkdir(exist_ok=True,parents=True)
    p=generate(folder)
    shutil.copy2(folder/'01_pismena.png',proj/'01_pismena.png')
    shutil.copy2(folder/'02_ukazky_textu.png',proj/'02_ukazky_textu.png')
    save(p,proj/'font.json')
    data=build(load(proj/'font.json'))
    (OUT/'MP2-Komiks.ttf').write_bytes(data)
    proof(data)
    compare(folder,data)
if __name__=='__main__':main(sys.argv[1])
