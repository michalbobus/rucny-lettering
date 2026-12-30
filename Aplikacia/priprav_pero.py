from pathlib import Path
import sys,json
import numpy as np, cv2 as cv
from pero import trace,paint,Pen
from app import profiles,album_path
from overenie import model
cv.setNumThreads(1)
def build(out):
    out.mkdir(exist_ok=True,parents=True)
    records={}
    for key in ['loisel','valles']:
        p=profiles[key]
        for i in range(8):
            src=album_path(p,i);cap=model(p,src)
            data={};scores={}
            for ch,values in cap.bank.items():
                for j,a in enumerate(values):
                    k=ch+str(j)
                    curves=trace(a)
                    mask=np.zeros((a.shape[0]*4,a.shape[1]*4),np.uint8)
                    paint(mask,curves,4)
                    b=cv.resize(mask,a.shape[::-1],interpolation=cv.INTER_AREA)
                    scores[k]=round(float(np.sum((a>=127)&(b>=127))/np.sum((a>=127)|(b>=127))),4)
                    parts=[]
                    for s in curves:
                        t=np.zeros((len(s),4),'f');t[:,:3]=s*(30/a.shape[0]);t[0,3]=1
                        parts.append(t)
                    data[k]=np.vstack(parts)
            np.savez_compressed(out/src.name,**data)
            records[src.stem]=scores
            print(src.stem,len(data),round(np.mean(list(scores.values())),3),min(scores.values()),flush=True)
    (out/'zhoda.json').write_text(json.dumps(records,indent=1),'utf8')
if __name__=='__main__':build(Path(sys.argv[1]))
