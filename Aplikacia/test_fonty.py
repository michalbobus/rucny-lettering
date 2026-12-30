from maxpayne import *
from font_editor import Studio,tk
import tempfile
import dlzne
from kontrola_dlznov import sheet

def check():
    p=load(PROJECTS/NAME/'font.json')
    data=(OUT/'MP2-Komiks.ttf').read_bytes()
    f=TTFont(io.BytesIO(data))
    chars=SOURCE+ACC+'0123456789;…–()/&%+„“‚‘" '
    m=f.getBestCmap()
    assert f['head'].unitsPerEm==1000
    assert not set(''.join(chars+chars.lower()))-set(map(chr,m))
    for ch in chars:
        assert m[ord(ch)]==m[ord(ch.lower())]
        if ch!=' ':
            g=f['glyf'][m[ord(ch)]]
            assert g.numberOfContours>0 and any(v&1==0 for v in g.flags)
            assert g.yMax<=f['hhea'].ascent and g.yMin>=f['hhea'].descent
    assert shape(data,SENTENCE)==shape(data,ud.normalize('NFD',SENTENCE))
    for pair in PAIRS.split():
        a=shape(data,pair,kern=True)[0][1]
        b=shape(data,pair,kern=False)[0][1]
        assert a-b==p['kern'][pair]!=0,(pair,a,b)
    for c in 'AÁÄRŔŘEÉĚ':
        a=shape(data,c*3,calt=True)
        assert a[0][0]!=a[1][0] and a[2][0]==a[0][0]
        assert shape(data,c,salt=1)[0][0]==a[1][0]
        assert len(set(g[0] for g in shape(data,c*3,calt=False)))==1
    assert preview(data,SENTENCE).tobytes()==preview(build(p),SENTENCE).tobytes()
    print(len(m),'Unicode,',len(f.getGlyphOrder()),'glyfov,',len(p['kern']),'párov', {k:p['kern'][k] for k in PAIRS.split()})
    root=tk.Tk();root.withdraw()
    s=Studio(root);s.w.withdraw()
    root.update()
    s.c.configure(width=570,height=530)
    s.show()
    assert hasattr(s,'proof'),s.info.get()
    for profile,mode in [('craig','Základ'),('valles','Ateliér'),('loisel','Pero'),('valles','Rytmus')]:
        s.profile.set(profile);s.mode.set(mode);s.scope.set('variant')
        s.readhand();s.tryhand();s.capture()
    with tempfile.TemporaryDirectory() as tmp:
        s.reset(None)
        a=np.zeros((100,200,4),np.uint8)
        cv.rectangle(a,(20,15),(60,85),(0,0,0,255),-1)
        cv.circle(a,(150,50),37,(0,0,0,255),10)
        file=Path(tmp)/'input.png'
        Image.fromarray(a).save(file)
        s.imp.mode.set('alfa');s.imp.read(file)
        assert len(s.imp.boxes)==2
        s.imp.cols.set(2);s.imp.rows.set(1);s.imp.detect()
        s.imp.chars.set('IO');s.imp.add();s.compose()
        s.refresh('I');s.width.set(543);s.apply()
        s.g['curves'][0][0][0]+=5
        s.path=Path(tmp)/'font.json';s.store()
        expected=s.p;s.reset(s.path)
        assert s.p==expected and s.p['glyphs']['Í'][0]['width']==543
        assert shape(build(s.p),'ÍO')[0][0]>0
    s.w.destroy();root.destroy()
    print('Import, UI, korekcie, ukladanie, varianty, export OK')
if __name__=='__main__':check()
