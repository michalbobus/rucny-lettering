"""Editovateľné kvadratické obrysy. Súradnice y rastú od základnej línie nahor."""
from pathlib import Path
import io,json,sys,re,unicodedata as ud
import numpy as np
import cv2 as cv
from PIL import Image,ImageFont,ImageDraw
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib import TTFont
ROOT=Path(__file__).resolve().parent
sys.path.append(str(ROOT/'_lib'))
import uharfbuzz as hb

HOME=ROOT.parent/'Fonty'
PROJECTS=HOME/'Projekty'
OUT=HOME/'Export'
CAP=650
def project(name='Moje písmo'):
    return dict(version=1,name=name,caps=False,glyphs={},kern={},space=300,pitch=1120)
def save(p,f):
    f=Path(f)
    f.parent.mkdir(parents=True,exist_ok=True)
    t=f.with_suffix('.tmp')
    t.write_text(json.dumps(p,ensure_ascii=False,separators=(',',':')),'utf8')
    t.replace(f)
def load(f):
    p=json.loads(Path(f).read_text('utf8'))
    if p.get('version')!=1:raise ValueError('Neznáma verzia projektu')
    return p

def mask(im,mode='tmavé',threshold=128):
    im=im.convert('RGBA')
    if mode=='alfa':a=np.asarray(im.getchannel('A'))
    else:
        bg=Image.new('RGB',im.size,'white' if mode=='tmavé' else 'black')
        bg.paste(im,mask=im.getchannel('A'))
        a=np.asarray(bg.convert('L'))
        if mode=='tmavé':a=255-a
    return np.uint8(a>=threshold)*255

def runs(v):
    return np.flatnonzero(np.diff(np.r_[0,np.int32(v),0])).reshape(-1,2).tolist()
def segment(a,cols=0,rows=0):
    h,w=a.shape
    if cols and rows:
        return [[w*i//cols,h*j//rows,w*(i+1)//cols,h*(j+1)//rows] for j in range(rows) for i in range(cols)]
    boxes=[]
    for y,b in runs(cv.morphologyEx(a.max(1)[:,None],cv.MORPH_CLOSE,np.ones((4,1),np.uint8)).ravel()>0):
        for x,r in runs(a[y:b].max(0)>0):
            if (r-x)*(b-y)>3:boxes.append([x,y,r,b])
    return boxes

def trace(a,height=None,baseline=None,smooth=1.0,side=32):
    if not a.any():raise ValueError('Prázdny výrez')
    y,x=np.nonzero(a)
    if height is None:height=y.max()-y.min()+1
    if baseline is None:baseline=y.max()+1
    if height<=0:raise ValueError('Výška musí byť kladná')
    s=CAP/height
    factor=max(1,min(10,round(250/height)))
    b=cv.resize(a,None,fx=factor,fy=factor,interpolation=cv.INTER_CUBIC)
    blur=max(.55,height*factor*.010*smooth)
    pad=int(blur*4+4)
    b=cv.GaussianBlur(np.pad(b,pad),(0,0),blur)
    cs,_=cv.findContours(np.uint8(b>=125),cv.RETR_TREE,cv.CHAIN_APPROX_NONE)
    contours=[]
    for c in cs:
        if cv.contourArea(c)<3:continue
        # Midpoints on the curve, polygon vertices as control points.
        pts=cv.approxPolyDP(c,max(.68,height*factor*.004*smooth),True)[:,0].astype(float)
        if len(pts)<3:continue
        pts=(pts-pad+.5)/factor
        pts[:,0]=(pts[:,0]-x.min())*s+side
        pts[:,1]=(baseline-pts[:,1])*s
        pts=pts[::-1]
        q=np.stack(((np.roll(pts,1,axis=0)+pts)*.5,pts),1).reshape(-1,2)
        contours.append(np.rint(q).astype(int).tolist())
    if not contours:raise ValueError('Bez obrysu, znížte vyhladenie')
    w=round((x.max()-x.min()+1)*s)
    return dict(curves=contours,width=w+2*side,anchor=[side+w//2,CAP],source='výrez',
                transform=[float(x.min()),float(baseline),float(s),side])

def translate(curves,x,y):
    return [[[round(a+x),round(b+y)] for a,b in c] for c in curves]
def points(c):
    p=np.asarray(c,float)
    a=p[::2];b=p[1::2]
    t=np.arange(10)[None,:,None]/10
    return ((1-t)**2*a[:,None]+2*t*(1-t)*b[:,None]+t*t*np.roll(a,-1,axis=0)[:,None]).reshape(-1,2)
def insert(p,ch,g):
    if len(ch)!=1 or ch.isspace():raise ValueError('Vyberte jeden znak')
    p['glyphs'].setdefault(ch,[]).append(g)
def geometry(p,g):
    if 'base' not in g:return g['curves']
    b=p['glyphs'][g['base']][g['index']]
    x,y=b['anchor']
    dx,dy=g['anchor']
    return b['curves']+translate(g['curves'],x+dx,y+dy)
def glyph(curves):
    pen=TTGlyphPen(None)
    for c in curves:
        pen.moveTo(tuple(c[0]))
        for j in range(1,len(c),2):pen.qCurveTo(tuple(c[j]),tuple(c[(j+1)%len(c)]))
        pen.closePath()
    return pen.glyph()
def key(ch,i=0):return 'uni%04X'%ord(ch)+('.alt%d'%i if i else '')
DEFAULT_STYLE=dict(weight=0,width=100,slant=0,tracking=0)

def styled(curves,style,ch):
    """Apply a true outline offset in em units, including counters and accents."""
    import math
    import pathops as sk
    from fontTools.pens.cu2quPen import Cu2QuPen
    from fontTools.pens.transformPen import TransformPen
    path=sk.Path()
    for c in curves:
        path.moveTo(*c[0])
        for j in range(1,len(c),2):
            path.quadTo(*c[j],*c[(j+1)%len(c)])
        path.close()
    w=style['weight']
    if w:
        outline=sk.Path()
        outline.addPath(path)
        outline.stroke(abs(w),sk.LineCap.ROUND_CAP,sk.LineJoin.ROUND_JOIN,4)
        outline.convertConicsToQuads(.25)
        path=sk.op(path,outline,sk.PathOp.UNION if w>0 else sk.PathOp.DIFFERENCE,clockwise=True)
        path.convertConicsToQuads(.25)
        if not path.verbs:raise ValueError(f'Znak {ch} zanikol. Zmenšite stenčenie.')
    pen=TTGlyphPen(None)
    sx=style['width']/100
    shear=math.tan(math.radians(style['slant']))
    path.draw(TransformPen(Cu2QuPen(pen,.6),(sx,0,shear,1,max(0,w)*sx/2,0)))
    return pen.glyph()

def build(p):
    style={**DEFAULT_STYLE,**p.get('style',{})}
    sx=style['width']/100
    extra=max(0,style['weight'])
    font=FontBuilder(1000,isTTF=True)
    gs={'.notdef':glyph([[[60,0],[60,300],[60,600],[250,600],[440,600],[440,300],[440,0],[250,0]],[[120,60],[250,60],[380,60],[380,300],[380,540],[250,540],[120,540],[120,300]]]),'space':glyph([])}
    metrics={'.notdef':(500,60),'space':(p['space'],0)}
    cmap={32:'space',160:'space'}
    salt=[];calt=[];kern=[]
    top=930;bottom=-180
    for ch,variants in p['glyphs'].items():
        name=key(ch)
        cmap[ord(ch)]=name
        if p['caps'] and len(ch.lower())==1:cmap[ord(ch.lower())]=name
        for i,g in enumerate(variants):
            curves=geometry(p,g)
            n=key(ch,i)
            gs[n]=glyph(curves) if style==DEFAULT_STYLE else styled(curves,style,ch)
            gs[n].recalcBounds(None)
            correction=p.get('advanceDelta',{}).get(g.get('base',ch),0)
            advance=round((g['width']+correction+extra)*sx+style['tracking'])
            if advance<1:raise ValueError(f'Zväčšite rozstup pri znaku {ch}.')
            metrics[n]=(advance,gs[n].xMin)
            top=max(top,gs[n].yMax+10)
            bottom=min(bottom,gs[n].yMin-10)
        if len(variants)>1:
            alts=' '.join(key(ch,i) for i in range(1,len(variants)))
            salt.append(f'sub {name} from [{alts}];')
            for i in range(len(variants)-1):
                calt.append(f"sub {key(ch,i)} {name}' by {key(ch,i+1)};")
    for pair,k in p['kern'].items():
        a,b=pair
        if a in p['glyphs'] and b in p['glyphs']:
            for i in range(len(p['glyphs'][a])):
                for j in range(len(p['glyphs'][b])):
                    kern.append(f'pos {key(a,i)} {key(b,j)} {round(k*sx)};')
    font.setupGlyphOrder(list(gs))
    font.setupCharacterMap(cmap)
    font.setupGlyf(gs)
    font.setupHorizontalMetrics(metrics)
    gap=p['pitch']-top+bottom
    if not p.get('exact_pitch'):gap=max(0,gap)
    if not 200<=p['pitch']<=5000:raise ValueError('Riadkovanie musí byť od 200 do 5000.')
    if not 1<=p['space']<=5000:raise ValueError('Medzera musí byť od 1 do 5000.')
    font.setupHorizontalHeader(ascent=top,descent=bottom,lineGap=gap)
    family=p['name'].strip() or 'Lettering'
    if style!=DEFAULT_STYLE:
        family+=' '+''.join(k+str(style[s]) for k,s in zip('WXST',DEFAULT_STYLE) if style[s]!=DEFAULT_STYLE[s])
    ps=re.sub('[^A-Za-z0-9-]','',ud.normalize('NFKD',family))[-48:] or 'Lettering'
    font.setupNameTable(dict(familyName=family,styleName='Regular',fullName=family+' Regular',
        psName=ps+'-Regular',uniqueFontIdentifier=ps+'-Regular-1.000',version='Version 1.000'))
    font.setupOS2(sTypoAscender=top,sTypoDescender=bottom,sTypoLineGap=gap,usWinAscent=top,usWinDescent=-bottom,sCapHeight=CAP,sxHeight=CAP if p['caps'] else 450)
    font.setupPost()
    fea='languagesystem DFLT dflt;\nlanguagesystem latn dflt;\n'
    for tag,lines in [('salt',salt),('calt',calt),('kern',kern)]:
        if lines:fea+='feature '+tag+' {\n'+'\n'.join(lines)+'\n} '+tag+';\n'
    addOpenTypeFeaturesFromString(font.font,fea)
    buf=io.BytesIO()
    font.save(buf)
    return buf.getvalue()

def shape(data,text,**features):
    buf=hb.Buffer()
    buf.add_str(ud.normalize('NFC',text))
    buf.guess_segment_properties()
    hb.shape(hb.Font(hb.Face(data)),buf,features)
    return [(g.codepoint,s.x_advance,s.x_offset,s.y_offset) for g,s in zip(buf.glyph_infos,buf.glyph_positions)]
def preview(data,text,px=45,*,aligned=False,**features):
    # Private mapping only in the temporary preview so FreeType draws the exact GSUB results.
    f=TTFont(io.BytesIO(data))
    mapping={0xe000+i:n for i,n in enumerate(f.getGlyphOrder())}
    for t in f['cmap'].tables:
        if t.isUnicode():t.cmap.update(mapping)
    stream=io.BytesIO()
    f.save(stream)
    scale=px*4/1000
    font=ImageFont.truetype(io.BytesIO(stream.getvalue()),round(px*4),layout_engine=ImageFont.Layout.BASIC)
    hh=f['hhea']
    pitch=round((hh.ascent-hh.descent+hh.lineGap)*scale)
    rows=[shape(data,row or ' ',**features) for row in text.split('\n')]
    pad=round(4*px)
    w=round(max(sum(x[1] for x in row) for row in rows)*scale)+2*pad
    if w*(pitch*len(rows)+8*px)>80000000:raise ValueError('Zmenšite veľkosť alebo rozsah náhľadu.')
    im=Image.new('L',(w,pitch*len(rows)+2*pad),255)
    d=ImageDraw.Draw(im)
    for j,row in enumerate(rows):
        x=pad
        for gid,adv,dx,dy in row:
            d.text((round(x+dx*scale),round(pad+j*pitch+(hh.ascent-dy)*scale)),chr(0xe000+gid),0,font,anchor='ls')
            x+=adv*scale
    box=im.point(lambda v:255-v).getbbox()
    if aligned:
        im=im.crop((pad-round(.1*pad),round(pad+(hh.ascent-1250)*scale),w-pad+round(.1*pad),round(pad+(len(rows)-1)*pitch+(hh.ascent+450)*scale)))
    elif box:im=im.crop(box)
    return im.resize((max(1,round(im.width/4)),max(1,round(im.height/4))),Image.Resampling.LANCZOS)
