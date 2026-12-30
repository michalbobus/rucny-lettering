"""Vytvorí kontrolnú kópiu modelu podľa ručne skontrolovaných súradníc."""
import sys,json,zipfile
import numpy as np
import cv2 as cv
from app import profiles,source
from project import Book
from pathlib import Path

def rebuild(key):
    p=profiles[key]
    book=Book(source(p,0))
    data=json.loads((p['dir']/'vyrezy.json').read_text('utf8'))
    mats={}
    for page in sorted({v[0] for v in data.values()}):
        with zipfile.ZipFile(book.file) as archive:
            a=cv.imdecode(np.frombuffer(archive.read(book.files[page-1]),np.uint8),1)
            a=cv.imdecode(cv.imencode(".png",a,[cv.IMWRITE_PNG_COMPRESSION,0])[1],0)
        for k,(n,x,y,b,d) in data.items():
            if n!=page:continue
            t=a[y:y+d,x:x+b]
            _,l,s,_=cv.connectedComponentsWithStats((t<148).astype('uint8'))
            mask=(l==(1+s[1:,4].argmax())).astype('uint8')
            t=np.clip((242.-t)*1.23,0,255).astype('uint8')*cv.dilate(mask,np.ones((3,3),np.uint8))
            if p['slant']:t=cv.warpAffine(t,np.float32([[1,p['slant'],0],[0,1,0]]),(b+16,d))
            yy,xx=np.where(t>90)
            mats[k]=t[:,xx.min():xx.max()+1]
    return {k:mats[k] for k in data}

if __name__=='__main__':
    with Path(sys.argv[2]).open('xb') as f:np.savez_compressed(f,**rebuild(sys.argv[1]))
