"""Výber typických variantov podľa referenčných masiek, zvlášť pre každý album."""
from pathlib import Path
import os,json,argparse,sys
os.environ['OPENBLAS_NUM_THREADS']='1'
import cv2 as cv,numpy as np
from app import profiles
cv.setNumThreads(1)
alphabet='ABCDEFGHIJKLMNOPQRSTUVWXYZ?'
def normalize(a,ratio,slant=0):
    width=round(34*ratio)
    t=cv.resize(a,(width,34),interpolation=cv.INTER_CUBIC)
    if slant:t=cv.warpAffine(t,np.float32([[1,slant,0],[0,1,0]]),(width+18,34))
    x=np.where(t>110)[1]
    if not len(x):return t
    return t[:,x.min():x.max()+1]
def feature(t):
    small=cv.resize(t,(16,16),interpolation=cv.INTER_AREA)
    f=cv.GaussianBlur(small,(5,5),1.05).astype('f').ravel()
    return np.append(f/max(1,np.linalg.norm(f)),np.float32(.31*np.log(t.shape[1]/34)))
def anchors(p):
    with np.load(p['dir']/'vzorky.npz') as data:
        keys=['?' if k.startswith('question') else k[0] for k in data.files]
        return np.array(keys),np.stack([feature(normalize(a,a.shape[1]/a.shape[0])) for a in data.values()])
def train(key,i,cache,out,fix):
    p=profiles[key];slant=p['slant']
    f=cache/f'{key}-{i:02}.npz'
    with np.load(f) as z:
        m=z['meta'];tiles=z['tiles'];pages=len(z['pages'])
    h=m[:,5]*3200/m[:,1]
    # Každý siedmy sken ponecháme na kontrolu, obálky a tiráž vynecháme.
    train=(m[:,0]>=6)&(m[:,0]<=pages-3)&(m[:,0]%7!=0)
    if key=='loisel' and i==3:train&=m[:,0]<=48
    mode=int(np.bincount(h[train].round().astype(int)).argmax())
    ids=np.flatnonzero(train&(abs(h-mode)<=mode*.17))
    if not len(ids):raise ValueError(f'Chýbajú vzorky {f}')
    a=[normalize(tiles[j],m[j,4]/m[j,5],slant) for j in ids]
    F=np.array([feature(t) for t in a])
    labels,A=anchors(p)
    distances=np.maximum(0,(F*F).sum(1)[:,None]+(A*A).sum(1)-2*F@A.T)
    loss=np.stack([distances[:,labels==ch].min(1) if ch in labels else np.full(len(a),10.) for ch in alphabet],axis=1)
    pick=loss.argmin(1)
    best,second=np.partition(loss,1,axis=1)[:,:2].T
    good=(best<.24)&(second-best>.027)
    if key=='loisel':
        cv.setRNGSeed(123)
        _,groups,cent=cv.kmeans(F,100,None,(cv.TERM_CRITERIA_MAX_ITER,12,.001),1,cv.KMEANS_PP_CENTERS)
        grid=np.full((5*43,20*45),255,np.uint8)
        for k in range(100):
            j=int(np.argmin(((F-cent[k])**2).sum(1)))
            y=k//20*43;x=k%20*45
            t=a[j];b=min(43,round(t.shape[1]*.78))
            grid[y:y+26,x:x+b]=255-cv.resize(t,(b,26))
            cv.putText(grid,str(ids[j]),(x,y+39),0,.36,40)
        cv.imwrite(str(out/(f.stem+'-extra.jpg')),grid)
    choices={};origins={};counts={}
    for col,ch in enumerate(alphabet):
        eligible=np.flatnonzero(good&(pick==col))
        counts[ch]=len(eligible)
        if not len(eligible):continue
        eligible=eligible[np.argsort(best[eligible])[:max(5,int(len(eligible)*.65))]]
        centers=F[eligible]
        cost=((centers-centers.mean(0))**2).sum(1)+.4*best[eligible]
        selected=[]
        spread=np.ones(len(eligible))
        for _ in range(5):
            n=int((cost-.85*spread).argmin())
            if spread[n]<.004:break
            j=int(eligible[n]);selected.append(j)
            spread=np.minimum(spread,((centers-F[j])**2).sum(1))
            cost[spread<.004]=100
        for rank,j in enumerate(selected):
            name=ch+str(rank)
            choices[name]=j
    for ch,indices in fix.get(f.stem,{}).items():
        for rank in range(len(indices),5):choices.pop(ch+str(rank),None)
        for rank,v in enumerate(indices):
            name=ch+str(rank)
            if v is None:choices.pop(name,None)
            elif v>=0:choices[name]=int(np.where(ids==v)[0][0])
    bank={}
    for name,j in choices.items():
        field=name.replace('?','question')
        bank[field]=a[j]
        origins[field]=[int(ids[j]),*m[ids[j]].tolist()]
    missing=[ch for ch in alphabet if not any(n.startswith(ch) for n in choices)]
    report=dict(album=p['albums'][i]['name'],scans=pages,candidates=len(m),height=mode,filtered=len(ids),matches=int(good.sum()),counts=counts,selected=len(bank),missing=missing,origin=origins)
    (out/(f.stem+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=1),'utf8')
    np.savez_compressed(out/f.name,**bank)
    # Kontaktný hárok a nejednoznačné znaky na ručné doplnenie.
    sheet=np.full((27*35,5*43),255,np.uint8)
    for name,j in choices.items():
        x=int(name[1])*43;y=alphabet.index(name[0])*35
        t=a[j];b=min(41,round(t.shape[1]*.83))
        sheet[y:y+28,x:x+b]=255-cv.resize(t,(b,28))
    print(f.stem,mode,len(m),good.sum(),len(bank),''.join(missing),flush=True)
    return sheet
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('key',choices=['loisel','valles','both'])
    parser.add_argument('cache',type=Path);parser.add_argument('out',type=Path)
    parser.add_argument('--fix',type=Path,default=Path(__file__).with_name('korekcie.json'))
    args=parser.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    fix=json.loads(args.fix.read_text('utf-8-sig')) if args.fix.exists() else {}
    for key in (['loisel','valles'] if args.key=='both' else [args.key]):
        sheets=[train(key,i,args.cache,args.out,fix) for i in range(8)]
        for start in [0,4]:
            legend=np.full((945,32),255,np.uint8)
            for i,ch in enumerate(alphabet):cv.putText(legend,ch,(1,i*35+24),0,.7,50)
            grid=np.hstack([legend]+[np.pad(t,((0,0),(2,0)),constant_values=191) for t in sheets[start:start+4]])
            cv.imwrite(str(args.out/f'{key}{start}.jpg'),grid)
if __name__=='__main__':main()
