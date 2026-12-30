from lettering import *
from PIL import ImageDraw, ImageFont
import sys
def date(page):
    # Preserve the original flourishes and numerals. Compress the hand-lettered MAR.
    orig=page.crop((580,110,688,175))
    mask=Image.new('L',orig.size)
    ImageDraw.Draw(mask).polygon([(0,0),(97,0),(97,26),(94,34),(108,59),(108,65),(0,65)],255)
    white=Image.new('RGB',orig.size,'white')
    white.paste(orig,mask=mask)
    ImageDraw.Draw(page).polygon([(582,108),(697,108),(705,116),(705,140),(701,174),(583,174),(583,142),(580,140)],'white')
    ImageDraw.Draw(white).polygon([(91,34),(108,34),(108,56),(101,51)],"white")
    ImageDraw.Draw(page).rectangle((590,174,686,176),"white")
    ImageDraw.Draw(white).rectangle((81,63,105,64),"white")
    page.paste(white.resize((82,65),Image.Resampling.LANCZOS),(580,110))
    layer=np.zeros((65*5,54*5),np.uint8)
    for path in [
      [(3,34,2),(11,31,3),(18,24,4),(20,18,4),(19,14,4),(15,13,4),(10,15,4),(5,23,5),(3,34,6),(4,43,6),(9,50,5),(14,51,4),(22,46,2)],
      [(44,20,2),(39,16,3),(34,16,4),(30,19,5),(26,26,6),(25,36,6),(27,44,6),(31,48,5),(37,48,4),(44,41,2)]]:
        p=np.array(path,dtype=float)
        for _ in range(3):p=np.vstack([p[0],np.stack([.75*p[:-1]+.25*p[1:],.25*p[:-1]+.75*p[1:]],1).reshape(-1,3),p[-1]])
        for (x,y,w),(u,v,t) in zip(p,p[1:]):cv.line(layer,(round(x*5),round(y*5)),(round(u*5),round(v*5)),255,round(w*5))
    page.paste((0,0,0),(657,112,711,177),Image.fromarray(layer).resize((54,65),Image.Resampling.LANCZOS))
def build(src,seed=29):
    root=Path(__file__).parent
    original=Image.open(src).convert('RGB')
    if original.size!=(1280,1829):raise ValueError('Použite sken 010.jpg v pôvodnom rozlíšení.')
    page=original.copy()
    date(page)
    d=ImageDraw.Draw(page)
    d.polygon([(163,198),(620,198),(620,698),(562,698),(562,745),(163,745)],'white')
    d.polygon([(695,192),(1190,192),(1190,688),(904,688),(904,719),(695,719)],'white')
    d.rectangle((1086,1456,1167,1494),fill='white')
    blocks=(root/'strana09.txt').read_text('utf-8-sig').strip().split('\n\n')
    for i,(block,x,y,w,h) in enumerate(zip(blocks,[178,704],[202,197],[436,461],[534,525])):
        indent=([8,10,7,3,7,4,9,10,3,6,0,3,4,1,3],[8,3,4,5,8,7,3,3,7,5,2,0,20,8,13])[i]
        im=render(block,seed+i,27,34,offsets=indent)
        print(i,im.size)
        im=im.resize((w,h),Image.Resampling.LANCZOS)
        im.putalpha(im.getchannel('A').point(lambda v: max(0,min(255,(v-128)*1.12+128))))
        page.paste(im,(x,y),im)
    im=render('KLIŠÉ',86,44,34)
    alpha=np.array(im.getchannel('A'))
    alpha=cv.warpAffine(alpha,np.float32([[1,.17,-4],[0,1,0]]),im.size)
    im.putalpha(Image.fromarray(cv.dilate(alpha,np.ones((2,2),np.uint8))))
    im=im.resize((70,27),Image.Resampling.LANCZOS)
    page.paste(im,(1090,1463),im)
    page.save(root/'09-SK.png')
    compare(original,Image.open(root/'09-V6.png').convert('RGB'),page,root)
def compare(original,v6,page,root):
    comp=Image.new('RGB',(3888,1913),'#dedcd7')
    detail=Image.new('RGB',(1140,3*646),'white')
    d=ImageDraw.Draw(comp);e=ImageDraw.Draw(detail)
    font=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',34)
    for i,(a,label) in enumerate(zip((original,v6,page),('Originál','V6','V7'))):
        x=i*1304
        d.rectangle((x,0,x+1279,83),'#242528')
        d.text((x+44,17),label,fill='white',font=font)
        comp.paste(a,(x,84))
        y=i*646
        e.rectangle((0,y,1140,y+56),'#242528')
        e.text((40,y+3),label,fill='white',font=font)
        detail.paste(a.crop((99,189,1239,743)),(0,y+65))
    comp.save(root/'09-porovnanie.png')
    comp.resize((1944,957),Image.Resampling.LANCZOS).save(root/'nahlad.png')
    detail.save(root/'detail.png')
if __name__=='__main__':build(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else 29)
