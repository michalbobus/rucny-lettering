from app import profiles,source,renderer
from obnovit import rebuild
import project
import numpy as np
import sys
for key in ('craig','loisel','valles'):
    p=profiles[key]
    for i in range(len(p['albums'])):
        book=project.Book(source(p,i))
        assert book.files
    f=renderer(p)
    t='Žltý kôň, mäkké ľady!' if key=='craig' else 'AÁÄBCČDĎEÉFGHIÍJKLĹĽMNŇOÓÔPQRŔSŠTŤUÚVWXYÝZŽ\n0123456789 „Vŕba?!“'
    a=f(t,19)
    assert a.getbbox() and a.tobytes()==f(t,19).tobytes() and a.tobytes()!=f(t,20).tobytes()
    if key!='craig':
        project.render=f
        project.measure.cache_clear();project._layout.cache_clear()
        b=project.block(**p['demo'])
        im,lines,sz=project.layout(b)
        assert sz>=25 and im.getbbox()
        src=project.Book(source(p,0)).image(10)
        assert project.compose(src,[b],layer=True).getbbox()
        if '--rebuild' in sys.argv:
            mats=rebuild(key)
            with np.load(p['dir']/'vzorky.npz') as data:
                assert list(mats)==data.files and all(np.array_equal(mats[k],data[k]) for k in mats)
    print(key,len(p['albums']),'OK')
