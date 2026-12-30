from app import *
import numpy as np
from statistics import mean
scores=json.loads((ROOT/'Pero'/'zhoda.json').read_text('utf8'))
for key in ('loisel','valles'):
    p=profiles[key]
    for i in range(8):
        pen=renderer(p,i,True).__self__
        text='AÁÄBCČDĎEÉFGHIÍJKLĹĽMNŇOÓÔPQRŔSŠTŤUÚVWXYÝZŽ\n0123456789 „Kde sú?“'
        paths,(w,h)=pen.compose(text,32)
        q=np.concatenate(paths)
        assert np.isfinite(q).all() and min(q[:,2])>0
        assert np.all(q[:,:2]-q[:,2:]>=0) and np.all(q[:,:2]+q[:,2:]<=[w,h])
        assert all(len(s)>=2 for s in paths)
        a=pen.render(text,32)
        assert a.getbbox() and a.tobytes()==pen.render(text,32).tobytes() and a.tobytes()!=pen.render(text,33).tobytes()
        assert pen.render('Kde sú?',32,size=120).height>110
        t=scores[album_path(p,i).stem]
        assert min(t.values())>.80
    values=[v for k,d in scores.items() if k.startswith(key) for v in d.values()]
    print(key,len(values),round(mean(values),4),min(values),'OK')
