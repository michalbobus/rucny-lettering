"""Rytmus riadka a ručne overené dvojice zo skenov."""
import json,random,unicodedata as ud
import numpy as np
from pero import Pen

def profiles(q):
    # Obálka atramentu pred aplikáciou jednotného sklonu.
    y=np.arange(-14,42,dtype='f')[:,None]
    radius=q[:,2]+.32
    dx=radius**2-(q[:,1]-y)**2
    extent=np.where(dx>=0,np.sqrt(np.maximum(dx,0)),-10000)
    return (q[:,0]-extent).min(1),(q[:,0]+extent).max(1)

class Rhythm(Pen):
    def __init__(self,path,slant,folder):
        super().__init__(path,slant)
        src=folder/path.name
        self.style=json.loads(src.with_suffix('.json').read_text('utf8'))
        with np.load(src,allow_pickle=False) as data:
            for k in data.files:
                a=data[k]
                self.bank[k]=[np.split(a[:,:3],np.flatnonzero(a[1:,3])+1)]
    def tokens(self,word,seed,i,j,variant,joins):
        rng=random.Random(f'rytmus/{seed}/{i}/{j}/{variant}')
        pos=0
        while pos<len(word):
            pair=word[pos:pos+2]
            if len(pair)==2 and pair in self.bank and rng.random()<min(.84,joins*(.34 if self.slant else .56)):
                yield pair,[];pos+=2
            else:
                base,*acc=ud.normalize('NFD',word[pos])
                yield base,acc;pos+=1
    def track(self,prev,base,q,rng,joins):
        left,right=profiles(q)
        if prev is not None:
            ch,end=prev
            gap=self.style['gap']
            if ch.isalpha() and base[0].isalpha():
                gap=self.style['pairs'].get(ch+base[0],[0,gap])[1]
            else:gap=2.3
            gap=min(7,max(-6,gap))+rng.uniform(-.62,.62)*joins
            # Nikdy nevytvárať náhodný spoj pri prekryve rámčekov.
            shift=max(float(np.max(end-left))+.92,float(np.max(end)-np.min(left))+gap)
            q[:,0]+=shift;right+=shift
            right=np.maximum(right,end)
        return base[-1],right

