from pathlib import Path
import os,json,sys
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,cv2 as cv
from scipy.spatial import cKDTree
from app import profiles,album_path
from trening import normalize,feature
from collections import defaultdict
def gather(key,i,cache,out):
    p=profiles[key];f=album_path(p,i);sl=p['slant']
    height=json.loads(f.with_suffix('.json').read_text('utf8'))['height']
    with np.load(cache/f.name) as z:
        m=z['meta'];tiles=z['tiles'];pages=len(z['pages'])
    h=m[:,5]*3200/m[:,1]
    sel=(m[:,0]>=6)&(m[:,0]<=min(48 if key=='loisel' and i==3 else pages-3,pages-3))&(abs(h-height)<=height*.16)
    ids=np.flatnonzero(sel);m=m[ids].astype(float)
    ref=np.load(f);labels=np.array([k[0] for k in ref.files])
    A=np.stack([feature(t) for t in ref.values()])
    a=[normalize(tiles[idx],b/d,sl) for idx,(_,_,x,y,b,d) in zip(ids,m)]
    F=np.array([feature(t) for t in a])
    D=(F*F).sum(1)[:,None]+(A*A).sum(1)-2*F@A.T
    alphabet=sorted(set(labels))
    loss=np.stack([D[:,labels==ch].min(1) for ch in alphabet],axis=1)
    pick=np.array(alphabet)[loss.argmin(1)]
    best,second=np.partition(loss,1,axis=1)[:,:2].T
    good=(best<.145)&(second-best>.032)&(pick!='q')
    n,W,x,y,w,h=m.T;u=height*W/3200
    left=x+sl*h*.5;right=left+np.array([t.shape[1] for t in a])*h/34
    if not sl:right=x+w
    else:
        for j in range(len(m)):
            yy,xx=np.where(tiles[ids[j]]>110)
            if len(xx):
                X=x[j]+(xx+.5)*w[j]/36+sl*((yy+.5)/36-.5)*h[j]
                left[j]=X.min()-.5;right[j]=X.max()+.5
    mid=y+h*.5
    near=cKDTree(np.column_stack((n*10,x/u/2.1,mid/u/.26)))
    pairs=[]
    for j in np.flatnonzero(good):
        nb=near.query_ball_point([n[j]*10,x[j]/u[j]/2.1,mid[j]/u[j]/.26],1)
        k=min((k for k in nb if left[k]>left[j]+.06*u[j]),key=lambda k:left[k],default=None)
        if k is None or not good[k]:continue
        scale=30/u[j];gap=(left[k]-right[j]+sl*(mid[k]-mid[j]))*scale
        if not -12<gap<24:continue
        pairs.append([int(n[j]),pick[j]+pick[k],round(float(gap),2),round(float((mid[k]-mid[j])*scale),2),int(ids[j]),int(ids[k])])
    (out/(f.stem+'.json')).write_text(json.dumps(pairs),'utf8')
    g=np.array([r[2] for r in pairs if r[0]%7])
    print(f.stem,len(g),np.round(np.percentile(g,[10,25,50,75,90]),1),flush=True)
    # Odlišné široké komponenty z tréningových strán na ručné označenie.
    pool=np.flatnonzero((best>.13)&(n%7!=0)&(np.array([t.shape[1] for t in a])>=33))
    grid=np.full((5*48,20*54),255,np.uint8)
    if len(pool):
        cv.setRNGSeed(24)
        _,_,cent=cv.kmeans(F[pool],min(100,len(pool)),None,(cv.TERM_CRITERIA_MAX_ITER,8,.001),1,cv.KMEANS_PP_CENTERS)
        for l,c in enumerate(cent):
            j=pool[np.argmin(((F[pool]-c)**2).sum(1))]
            t=a[j];b=min(52,round(t.shape[1]*.86))
            X=l%20*54;Y=l//20*48
            grid[Y:Y+29,X:X+b]=255-cv.resize(t,(b,29))
            cv.putText(grid,str(ids[j]),(X,Y+43),0,.38,30)
    cv.imwrite(str(out/(f.stem+'.jpg')),grid)
if __name__=='__main__':
    cache,out=map(Path,sys.argv[1:]);out.mkdir(exist_ok=True,parents=True)
    for i in range(8):
        for key in ['loisel','valles']:gather(key,i,cache,out)
