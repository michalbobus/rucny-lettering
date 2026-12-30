from pathlib import Path
import numpy as np, cv2 as cv,sys,json
from collections import defaultdict
from app import profiles
from trening import normalize
from pero import trace,paint

def fit(cache,measure,out):
    out.mkdir(exist_ok=True,parents=True)
    labels=json.loads(Path(__file__).with_name('dvojice.json').read_text('utf-8-sig'))
    grid=np.full((16*55,1450),255,np.uint8)
    summary={}
    for line,stem in enumerate(sorted(labels)):
        p=profiles[stem.split('-')[0]];sl=p['slant']
        z=np.load(cache/(stem+'.npz'));m=z['meta'];tiles=z['tiles']
        pairs=json.loads((measure/(stem+'.json')).read_text())
        groups=defaultdict(list);spaces=[];inside=[];steps=[];check=[]
        for n,k,g,dy,left,right in pairs:
            if n%7==0:
                if g<=8:check.append((k,g))
                continue
            if g<=8:
                groups[k].append(g);inside.append(g);steps.append(dy)
            if 10<=g<=21:spaces.append(g)
        avg=float(np.median(inside))
        word=float(np.median(spaces))
        values={k:[len(v),round(float((np.median(v)*len(v)+avg*3)/(len(v)+3)),3)] for k,v in groups.items() if len(v)>=3}
        baseline=2.35 if sl else 1.85
        # Pri veľmi malom počte meraní ponecháme rozstup pera.
        if len(inside)<200:avg=baseline;values={}
        def gap(k):return max(-6,min(7,values.get(k,[0,avg])[1]))
        report=dict(training=len(inside),spaces=len(spaces),test=len(check),gap=round(avg,3),word=round(word,3),
            step=round(float(np.median(np.abs(steps))),3),
            fixed_mae=round(float(np.mean([abs(g-baseline) for k,g in check])),3),
            fitted_mae=round(float(np.mean([abs(g-gap(k)) for k,g in check])),3),pairs=values,joined={})
        strokes={}
        for col,(k,idx) in enumerate(labels[stem].items()):
            n,W,x,y,b,d=m[idx]
            assert n%7
            t=normalize(tiles[idx],b/d,sl)
            s=trace(t)
            pts=[]
            for a in s:
                u=np.zeros((len(a),4),'f');u[:,:3]=a*(30/34);u[0,3]=1;pts.append(u)
            strokes[k]=np.vstack(pts)
            report['joined'][k]=[idx,int(n),int(x),int(y),int(b),int(d)]
            X=col*53+64;Y=line*55
            mask=np.zeros((36,56),np.uint8);paint(mask,s,1,1,1)
            grid[Y:Y+36,X:X+52]=255-mask[:,:52]
            cv.putText(grid,k,(X,Y+51),0,.46,60)
        cv.putText(grid,stem[:1]+stem[-1],(0,line*55+23),0,.56,70)
        np.savez_compressed(out/(stem+'.npz'),**strokes)
        (out/(stem+'.json')).write_text(json.dumps(report,indent=1),'utf8')
        summary[stem]=[len(inside),len(check),avg,word,report['step'],len(values),report['fixed_mae'],report['fitted_mae'],len(strokes)]
        print(stem,summary[stem])
    cv.imwrite(str(out/'kontrola.png'),grid)
    (out/'vysledky.json').write_text(json.dumps(summary,indent=1),'utf8')
if __name__=='__main__':fit(*map(Path,sys.argv[1:]))
