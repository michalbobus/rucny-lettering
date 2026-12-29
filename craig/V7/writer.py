from pathlib import Path
import cv2 as cv,numpy as np,math
data=dict(np.load(Path(__file__).with_name('writer.npz')))
names=data['names']
group={}
for i,k in enumerate(names):group.setdefault(str(k),[]).append(i)
def decode(i,z):
    a=(data['means'][i]+z@data['basis'][i]).reshape(-1,4)
    return np.split(a[:,:3].astype('float64'),np.where(a[1:,3]>.5)[0]+1)
def draw(buf,paths,scale,dx,dy,log=None):
    tick=log[-1][3]+3 if log else 0
    for p in paths:
        lens=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p[:,:2],axis=0),axis=1))]
        steps=np.linspace(0,lens[-1],max(2,round(lens[-1]*scale*.94)))
        for j,(x,y,r) in enumerate(zip(*(np.interp(steps,lens,u) for u in p.T))):
            X=(x+dx)*scale;Y=(y+dy)*scale
            radius=max(.44,min(r,1.8))*scale
            cv.circle(buf,(round(X*16),round(Y*16)),round(radius*16),255,-1,cv.LINE_AA,4)
            if log is not None:log.append([j==0,X,Y,tick,1,r,radius])
            tick+=.29
        tick+=4
if __name__=='__main__':
    out=np.zeros((math.ceil(len(names)/14)*70,14*88),'uint8')
    for i,k in enumerate(names):
        x=i%14*88;y=i//14*70
        draw(out,decode(i,np.zeros(12)),1.27,x/1.27+2,(y+38)/1.27)
        cv.putText(out,str(i)+k,(x,y+65),0,.41,150)
    cv.imwrite('mode7.png',255-out)
def path(points,radius=1.09):
    return np.array([[x,y,radius] for x,y in points],float)
def ends(lines):
    t=np.concatenate(lines)
    return (t[:,0]-t[:,2]).min(),(t[:,0]+t[:,2]).max()
def glyph(k,r,style,last):
    options=group[k]
    i=r.choices(options,weights=[data['counts'][n]**.42*(.22 if last.get(k)==n else 1.) for n in options])[0]
    last[k]=i
    z=.47*style+np.array([r.gauss(0,.84) for _ in range(12)])
    strokes=decode(i,z.clip(-2.1,2.1))
    for p in strokes:
        p[:,2]=np.clip(p[:,2],.54,1.58)
        if len(p)>6:
            # Remove pixel-scale tremor introduced by skeleton extraction.
            for _ in range(3):p[1:-1]=.215*p[2:]+.57*p[1:-1]+.215*p[:-2]
            for t in (p,p[::-1]):
                if t[0,2]<1.04:
                    u=t[0,:2]-t[3,:2]
                    t[0,:2]+=.64*u/max(.01,np.linalg.norm(u))
                    t[0,2]*=.74
    return strokes
def bridge(previous,current,r):
    # Candidate exits and entries must both point along the continuation.
    best=None
    for i,p in enumerate(previous):
        for j,q in enumerate(current):
            for a in (p,p[::-1]):
                for b in (q,q[::-1]):
                    d=b[0,:2]-a[-1,:2];length=np.linalg.norm(d)
                    if not .4<d[0] or length>7.55 or min(b[0,1],a[-1,1])< -20:continue
                    u=a[-1,:2]-a[max(0,len(a)-6),:2]
                    v=b[min(len(b)-1,5),:2]-b[0,:2]
                    u/=max(.001,np.linalg.norm(u));v/=max(.001,np.linalg.norm(v))
                    l=u@d/length;h=v@d/length
                    if min(l,h)<-.16 or l+h<.58:continue
                    score=length-1.6*(l+h)
                    if best is None or score<best[0]:best=(score,i,j,a,b,u,v,length)
    if not best:return False
    _,i,j,a,b,u,v,length=best
    t=np.linspace(0,1,12)[:,None]
    p=a[-1,:2];q=b[0,:2];c=p+.33*length*u;d=q-.33*length*v
    xy=(1-t)**3*p+3*t*(1-t)**2*c+3*t*t*(1-t)*d+t**3*q
    mid=np.column_stack([xy,.83+.14*np.cos(t*2*np.pi)])
    current[j]=np.vstack([a,mid[1:-1],b])
    previous.pop(i)
    return True
