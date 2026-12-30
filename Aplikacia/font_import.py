from vektory import *
import tkinter as tk
from tkinter import ttk,messagebox,filedialog
from PIL import ImageTk
import hashlib

def row(parent):
    f=ttk.Frame(parent)
    f.pack(fill='x',pady=4)
    return f
def label(f,s):
    ttk.Label(f,text=s).pack(side='left',padx=4)
def field(f,s,value,w=6,values=None):
    if s:label(f,s)
    v=tk.StringVar(f,str(value))
    widget=ttk.Entry(f,width=w,textvariable=v) if values is None else ttk.Combobox(f,textvariable=v,width=w,values=values,state='readonly')
    widget.pack(side='left',padx=3)
    return v
def safe(f):
    def go():
        try:return f()
        except Exception as e:messagebox.showerror('Vektorové fonty',str(e))
    return go
def btn(f,s,fn):
    ttk.Button(f,text=s,command=safe(fn)).pack(side='left',padx=3)
def flag(f,s,default=False):
    v=tk.BooleanVar(f,default)
    ttk.Checkbutton(f,text=s,variable=v).pack(side='left',padx=4)
    return v
def panel(parent,name):
    f=ttk.Frame(parent,padding=10)
    parent.add(f,text='  '+name+'  ')
    return f

class Import:
    def __init__(self,studio,t):
        self.studio=studio
        self.im=None
        self.boxes=[]
        f=row(t)
        btn(f,'Otvoriť obrázok…',self.open)
        self.mode=field(f,'Ťah','tmavé',8,['tmavé','svetlé','alfa'])
        self.threshold=field(f,'Prah',128,4)
        self.cols=field(f,'Stĺpce',0,4)
        self.rows=field(f,'Riadky',0,4)
        btn(f,'Nájsť výrezy',self.detect)
        self.count=ttk.Label(f)
        self.count.pack(side='left',padx=10)
        f=row(t)
        self.chars=field(f,'Poradie znakov','ABCDEFGHIJKLMNOPQRSTUVWXYZ',41)
        self.height=field(f,'Výška px',0)
        self.baseline=field(f,'Účiarie px',0)
        self.smooth=field(f,'Vyhladenie',1,4)
        f=row(t)
        btn(f,'Pridať do písma',self.add)
        btn(f,'Zmazať výrezy',self.clear)
        label(f,'Ťah myšou pridá rámček   •   klik rozdelí   •   Shift + klik spojí s ďalším   •   pravý klik odstráni')
        label(row(t),'Nuly zapnú automatiku. Účiarie sa meria od vrchu výrezu. Opakovanie znaku pridá variant. Medzery sa preskočia.')
        self.c=tk.Canvas(t,bg='#e9efed',highlightthickness=0)
        self.c.pack(fill='both',expand=True)
        self.c.bind('<Configure>',lambda e:self.draw())
        self.c.bind('<Button-1>',self.start)
        self.c.bind('<B1-Motion>',self.drag)
        self.c.bind('<ButtonRelease-1>',self.end)
        self.c.bind('<Button-3>',self.remove)
        self.chars.trace_add('write',lambda *_:self.draw())
    def open(self):
        path=filedialog.askopenfilename(parent=self.c)
        if path:self.read(path)
    def read(self,path):
        self.im=Image.open(path).convert('RGBA')
        self.name=hashlib.sha256(self.im.tobytes()+str(self.im.size).encode()).hexdigest()[:16]+'.png'
        self.detect()
    def binary(self):
        if self.im is None:raise ValueError('Najskôr otvorte obrázok.')
        return mask(self.im,self.mode.get(),int(self.threshold.get()))
    def detect(self):
        self.boxes=segment(self.binary(),int(self.cols.get()),int(self.rows.get()))
        self.draw()
    def clear(self):
        self.boxes=[]
        self.draw()
    def draw(self):
        if self.im is None:return
        c=self.c
        c.delete('all')
        self.s=min(max(1,c.winfo_width())/self.im.width,max(1,c.winfo_height())/self.im.height)
        im=self.im.resize(tuple(max(1,round(v*self.s)) for v in self.im.size))
        self.photo=ImageTk.PhotoImage(im)
        c.create_image(0,0,image=self.photo,anchor='nw')
        self.count.config(text=f'{len(self.boxes)} výrezov')
        seq=self.chars.get()
        for i,b in enumerate(self.boxes):
            x,y,r,d=[q*self.s for q in b]
            c.create_rectangle(x,y,r,d,outline='#00a994',width=2)
            c.create_text(x+2,y,anchor='nw',text=seq[i] if i<len(seq) else '?',fill='#db422a',font=('Arial',12,'bold'))
    def start(self,e):
        self.origin=e.x,e.y
    def drag(self,e):
        self.c.delete('rect')
        self.c.create_rectangle(*self.origin,e.x,e.y,outline='#e55a25',tags='rect')
    def find(self,e):
        return next((i for i,(l,t,r,b) in enumerate(self.boxes) if l<=e.x/self.s<r and t<=e.y/self.s<b),None)
    def remove(self,e):
        i=self.find(e)
        if i is not None:self.boxes.pop(i)
        self.draw()
    def end(self,e):
        if self.im is None:return
        x,y=self.origin
        i=self.find(e)
        if abs(x-e.x)>4 and abs(y-e.y)>4:
            a,b=sorted((x,e.x));c,d=sorted((y,e.y))
            box=[max(0,round(a/self.s)),max(0,round(c/self.s)),min(self.im.width,round(b/self.s)),min(self.im.height,round(d/self.s))]
            if box[2]>box[0] and box[3]>box[1]:self.boxes.append(box)
        elif i is not None:
            l,t,r,b=self.boxes[i]
            if e.state&1:
                if i+1<len(self.boxes):
                    L,T,R,B=self.boxes.pop(i+1)
                    self.boxes[i]=[min(l,L),min(t,T),max(r,R),max(b,B)]
            else:
                m=round(e.x/self.s)
                if l<m<r:self.boxes[i:i+1]=[[l,t,m,b],[m,t,r,b]]
        self.draw()
    def add(self):
        a=self.binary()
        seq=self.chars.get()
        if len(seq)!=len(self.boxes) or not seq.strip():raise ValueError('Počet znakov musí zodpovedať počtu výrezov.')
        entries=[]
        for ch,box in zip(seq,self.boxes):
            if ch.isspace():continue
            l,t,r,b=box
            try:g=trace(a[t:b,l:r],int(self.height.get()) or None,int(self.baseline.get()) or None,float(self.smooth.get()))
            except ValueError as ex:raise ValueError(ch+' — '+str(ex))
            g.update(source=self.name,box=box,mode=self.mode.get(),threshold=int(self.threshold.get()))
            entries.append((ch,g))
        self.studio.images[self.name]=self.im
        for ch,g in entries:insert(self.studio.p,ch,g)
        self.studio.refresh(entries[0][0])
        self.studio.tabs.select(1)
