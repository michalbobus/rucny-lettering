from app import *
import numpy as np
from project import Book
for key in ('loisel','valles'):
    p=profiles[key]
    for n in range(8):
        path=album_path(p,n)
        report=json.loads(path.with_suffix('.json').read_text('utf8'))
        assert report['album']==p['albums'][n]['name']
        with np.load(path) as bank:
            assert len(bank.files)==report['selected']
            assert set(bank.files)==set(report['origin'])
            for k,coords in report['origin'].items():
                assert coords[1]%7 and bank[k].max()>150
        cap=renderer(p,n)
        text='AÁÄBCČDĎEÉFGHIÍJKLĹĽMNŇOÓÔPQRŔSŠTŤUÚVWXYÝZŽ\n0123456789 „Kde sú?“'
        a=cap(text,31)
        assert a.getbbox() and a.tobytes()==cap(text,31).tobytes() and a.tobytes()!=cap(text,32).tobytes()
        assert cap('Čo sa stalo pri rieke?\nVráťme sa ešte dnes.',17,30,40,'center').width<=650
        print(key,n,report['selected'],'OK')
