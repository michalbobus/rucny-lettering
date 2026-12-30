import sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
if len(sys.argv)>1:sys.path.insert(0,sys.argv[1])
from app import *
import numpy as np,cv2 as cv
from PIL import ImageDraw,ImageFont
def test():
    for key in ['loisel','valles']:
        p=profiles[key]
        for i in range(8):
            engines=[renderer(p,i),renderer(p,i,True),renderer(p,i,True,True)]
            if i==0:engines.append(renderer(p))
            for render in engines:
                for seed in range(10):
                    im=render('i',seed,30)
                    assert im.tobytes()==render('I',seed,30).tobytes()
                    a=np.array(im.getchannel('A'))
                    n,l,s,_=cv.connectedComponentsWithStats(np.uint8(a>120))
                    if key=='valles':
                        assert n==3,(key,i,seed,n,render)
                        assert s[1,4]>=6 and s[1,1]+s[1,3]<s[2,1]
                        accented=np.uint8(np.array(render('Í',seed,30).getchannel('A'))>120)
                        assert cv.connectedComponents(accented)[0]==3
                    else:assert n==2,(key,i,seed,n)
            if key=='valles' and i<2:
                engine=engines[2].__self__
                pair=['IS','TI'][i]
                seed=next(s for s in range(100) if list(engine.tokens(pair,s,0,0,0,1))[0][0]==pair)
                curves,_=engine.compose(pair,seed)
                assert len(curves)==len(engine.bank[pair][0])+1
    print('OK')
if __name__=='__main__':test()

