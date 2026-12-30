from app import *
from PIL import ImageDraw,ImageFont
import unicodedata as ud
def sheet():
    out=Image.new('RGB',(1400,850),'white')
    d=ImageDraw.Draw(out)
    font=ImageFont.truetype('arial.ttf',18)
    modes=[('craig',None,0,0)]+[(s,*m) for s in ('loisel','valles') for m in ((None,0,0),(0,0,0),(0,1,0),(0,1,1))]
    for j,(s,n,p,r) in enumerate(modes):
        render=renderer(profiles[s],n,p,r)
        t='á í ó ý   Á Í Ó Ý   é ú ĺ ŕ   áá íí óó ýý'
        for i,seed in enumerate((7,29)):
            im=render(t,seed,32)
            assert im.tobytes()==render(ud.normalize('NFD',t),seed,32).tobytes()
            d.text((10+i*700,94*j+4),s+'  '+('Rytmus' if r else 'Pero' if p else 'Atelier' if n!=None else 'Základ')+'   /   '+str(seed),'#176058',font)
            im.thumbnail((680,64))
            out.paste(im,(10+i*700,94*j+30),im)
    return out
if __name__=='__main__':sheet().save(sys.argv[1])
