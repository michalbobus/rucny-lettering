"""Nastavenie dolného konca dĺžňa v lokálnych súradniciach písmena."""
import json, math
from pathlib import Path
import numpy as np
import threading
state=threading.local()

FILE=Path(__file__).with_name('dlzne.json')
settings=json.loads(FILE.read_text('utf8')) if FILE.exists() else {}
def save():
    tmp=FILE.with_suffix('.tmp')
    tmp.write_text(json.dumps(settings,ensure_ascii=False,indent=2),'utf8')
    tmp.replace(FILE)

def profile(path):
    p=Path(path)
    if p.stem!='vzorky':return p.stem
    meta=p.parent/'pismo.json'
    if not meta.exists():meta=p.parent/'profil.json'
    return json.loads(meta.read_text('utf-8-sig'))['id']

def axis(key,base,index,x,y):
    state.last_index=index
    # Korekcia pre konkrétny variant má prednosť pred všeobecnou.
    defaults=[0,0,8,39] if key=='craig' else [0,0,9,43]
    for name in (key,key+'/'+base,key+'/'+base+'/'+str(index)):
        defaults=settings.get(name,defaults)
    dx,dy,length,angle=defaults
    a=math.radians(angle)
    return np.array([[x+dx,y+dy],[x+dx+length*math.cos(a),y+dy-length*math.sin(a)]],dtype='f')
