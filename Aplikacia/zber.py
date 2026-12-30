"""Zber izolovaných znakov vo vodorovných riadkoch. Vstupné CBZ iba číta."""
from pathlib import Path
import os,sys,zipfile,argparse,json
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np, cv2 as cv
from scipy.spatial import cKDTree
from concurrent.futures import ThreadPoolExecutor
from app import profiles,source
from project import Book
cv.setNumThreads(1)
def collect(a):
    H,W=a.shape
    scale=W/3200
    n,l,s,_=cv.connectedComponentsWithStats((a<148).astype('uint8'),connectivity=8)
    x,y,w,h,m=s.T
    valid=np.where((h>=17*scale)&(h<=58*scale)&(w>=3*scale)&(w<=h*1.52)&(m>41*scale**2)&(x>5)&(y>5)&(x+w<W-6)&(y+h<H-6))[0]
    pos=np.column_stack(((x[valid]+w[valid]/2)/(180*scale),(y[valid]+h[valid]/2)/(7*scale),np.log(h[valid])/.28))
    counts=cKDTree(pos).query_ball_point(pos,1,return_length=True)
    for k in valid[counts>=5]:
        X,Y,b,d,_=s[k]
        area=a[Y-4:Y+d+4,X-4:X+b+4]
        if np.mean(area>220)<.48:continue
        mask=cv.dilate(np.uint8(l[Y:Y+d,X:X+b]==k),np.ones((3,3),np.uint8))
        t=np.clip((242.-a[Y:Y+d,X:X+b])*1.23,0,255).astype('uint8')*mask
        yield [X,Y,b,d],cv.resize(t,(36,36),interpolation=cv.INTER_LINEAR)

def scan(job):
    key,i,out,step=job
    book=Book(source(profiles[key],i))
    name=out/f'{key}-{i:02}.npz'
    stamp=[book.file.stat().st_size,book.file.stat().st_mtime_ns,step]
    if name.exists():
        with np.load(name) as data:
            if data['stamp'].tolist()==stamp:return
    meta=[];tiles=[];pages=[]
    with zipfile.ZipFile(book.file) as z:
        for j in range(0 if step==1 else 10,len(book.files),step):
            a=cv.imdecode(np.frombuffer(z.read(book.files[j]),np.uint8),0)
            if a is None:raise ValueError(book.files[j])
            pages.append([j+1,*a.shape])
            for box,t in collect(a):
                meta.append([j+1,a.shape[1],*box]);tiles.append(t)
    tmp=name.with_suffix('.tmp')
    with tmp.open('wb') as f:np.savez(f,meta=np.int32(meta).reshape(-1,6),tiles=np.uint8(tiles).reshape(-1,36,36),stamp=stamp,pages=pages)
    tmp.replace(name)
    print(key,i,len(pages),len(meta),flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('key',choices=['loisel','valles','both'])
    ap.add_argument('out',type=Path)
    ap.add_argument('--step',type=int,default=1)
    ap.add_argument('--workers',type=int,default=3)
    args=ap.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    keys=['loisel','valles'] if args.key=='both' else [args.key]
    with ThreadPoolExecutor(args.workers) as pool:
        list(pool.map(scan,[(key,i,args.out,args.step) for i in range(8) for key in keys]))
