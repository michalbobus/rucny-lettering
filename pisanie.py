"""Priame písanie v knižnici. Tk spravuje vstup, renderer kreslí atrament."""
import tkinter as tk
from tkinter import ttk
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import unicodedata as ud
from PIL import Image,ImageTk

GREEN='#10675e'
PAPER='#f6f4ee'

def stops(line,spans,caps):
    # Preveďte zložené znaky, medzery a trojbodku na indexy vstupu.
    spans=iter(spans)
    cells=[]
    for ch in line:
        if ch.isspace() or ud.combining(ch):
            cells.append(None)
            continue
        count=len(ch.upper().replace('…','...')) if caps else 1
        part=[next(spans) for _ in range(count)]
        cells.append((part[0][0],part[-1][1]))
    coords=[None]*(len(line)+1)
    for i,c in enumerate(cells):
        if not c:continue
        coords[i]=c[0] if coords[i] is None else (coords[i]+c[0])/2
        coords[i+1]=c[1]
    known=[i for i,x in enumerate(coords) if x is not None]
    if not known:return [12*i for i in range(len(coords))]
    for a,b in zip(known,known[1:]):
        for i in range(a+1,b):coords[i]=coords[a]+(coords[b]-coords[a])*(i-a)/(b-a)
    for i in range(known[0]):coords[i]=coords[known[0]]-12*(known[0]-i)
    for i in range(known[-1]+1,len(coords)):coords[i]=coords[i-1]+12
    return coords

class Writing:
    def __init__(self,parent,caption,engine):
        self.caption=caption
        self.engine=lru_cache(3)(engine)
        self.pool=ThreadPoolExecutor(1)
        self.ticket=0
        self.future=self.job=self.key=None
        self.preview=None
        self.result=None
        self.seed=29
        self.frame=tk.Frame(parent,bg=PAPER)
        self.frame.pack(fill='both',expand=True)
        bar=tk.Frame(self.frame,bg=PAPER)
        bar.pack(fill='x',pady=(0,5))
        self.compare=ttk.Button(bar,text='Porovnanie',command=self.show_comparison)
        self.compare.pack(side='left')
        self.actions=tk.Frame(bar,bg=PAPER)
        self.actions.pack(side='right')
        ttk.Button(self.actions,text='Iný variant',command=self.variant).pack(side='left',padx=4)
        ttk.Button(self.actions,text='Vymazať',command=self.clear).pack(side='left')
        self.canvas=c=tk.Canvas(self.frame,bg='white',height=1,width=1,highlightthickness=1,highlightbackground='#d4ddd9')
        c.pack(fill='both',expand=True)
        self.box=t=tk.Text(self.frame,undo=True,maxundo=150,wrap='none',width=1,height=1,exportselection=False,font=('Segoe UI',13))
        t.place(x=0,y=0,width=1,height=1)
        t.lower()
        t.insert('1.0','Vidíš, ako sa mení písmo?\nSkús si to aj ty!')
        t.edit_reset();t.edit_modified(False)
        t.bind('<<Modified>>',self.modified)
        t.bind('<KeyRelease>',self.caret)
        t.bind('<<Selection>>',self.caret)
        t.bind('<FocusIn>',self.caret)
        t.bind('<FocusOut>',self.caret)
        t.bind('<Tab>',lambda e:(self.compare.focus_set(),'break')[1])
        t.bind('<Control-a>',self.select_all)
        t.bind('<Control-A>',self.select_all)
        c.bind('<Configure>',self.paint)
        c.bind('<Button-1>',self.press)
        c.bind('<B1-Motion>',self.drag)
        self.anchor=None
        self.screen=[]
        self.frame.bind('<Destroy>',self.close)
        self.error=None
    def close(self,e):
        if self.job:self.frame.after_cancel(self.job)
        self.pool.shutdown(wait=False,cancel_futures=True)
    def set(self,key,picture,note):
        self.key=key
        self.picture=picture
        self.note=note
        if self.preview is not None and self.preview.winfo_exists():
            self.update_comparison()
        self.caption.configure(text='Pripravujem písmo…',fg=GREEN)
        self.schedule()
    def show_comparison(self):
        if self.preview is None or not self.preview.winfo_exists():
            win=self.preview=tk.Toplevel(self.frame)
            win.title('Porovnanie písma')
            win.configure(bg=PAPER)
            self.sample=tk.Label(win,bg='white')
            self.sample.pack(padx=14,pady=14)
            self.detail=tk.Label(win,bg=PAPER,fg=GREEN,justify='left')
            self.detail.pack(padx=14,pady=(0,12))
            win.bind('<Escape>',lambda e:win.destroy())
        self.update_comparison()
        self.preview.deiconify()
        self.preview.lift()
        self.preview.focus_set()
    def update_comparison(self):
        win=self.preview
        im=self.picture.copy()
        im.thumbnail((int(win.winfo_screenwidth()*.8),int(win.winfo_screenheight()*.7)),Image.Resampling.LANCZOS)
        self.sample.photo=ImageTk.PhotoImage(im)
        self.sample.configure(image=self.sample.photo)
        self.detail.configure(text=self.note,wraplength=max(320,im.width))
    def select_all(self,e):
        self.box.tag_add('sel','1.0','end-1c')
        self.box.mark_set('insert','end-1c')
        self.caret()
        return 'break'
    def clear(self):
        self.box.edit_separator()
        self.box.delete('1.0','end')
        self.box.focus_set()
    def variant(self):
        self.seed+=1
        self.box.focus_set()
        self.schedule()
    def modified(self,event):
        if self.box.edit_modified():
            self.box.edit_modified(False)
            self.schedule()
    def schedule(self):
        self.ticket+=1
        if self.job:self.frame.after_cancel(self.job)
        self.job=self.frame.after(48,self.run)
    def run(self):
        self.job=None
        if self.future and not self.future.done():
            self.job=self.frame.after(20,self.run)
            return
        text=self.box.get('1.0','end-1c')
        self.future=self.pool.submit(self.render,self.key,text,self.seed)
        self.check(self.ticket)
    def render(self,key,text,seed):
        lines=text.split('\n')
        if len(text)>1400 or len(lines)>56 or max(map(len,lines))>260:
            raise ValueError('Najviac 1 400 znakov, 260 na riadok a 56 riadkov.')
        pos=[]
        im=None
        caps=key[0]!='craig'
        if text.strip():
            im=self.engine(*key)(text.replace('\t',' '),seed,30,42,'left',positions=pos)
        else:pos=[(i*47,[]) for i in range(len(lines))]
        rows=[(y,stops(line,spans,caps)) for line,(y,spans) in zip(lines,pos)]
        return im,rows
    def check(self,ticket):
        if ticket!=self.ticket:return
        if not self.future.done():
            self.job=self.frame.after(16,self.check,ticket)
            return
        self.job=None
        try:
            self.result=self.future.result()
            self.error=None
        except Exception as exc:
            self.result=None
            self.error=str(exc) or 'Skontrolujte znaky.'
        self.paint()
    def paint(self,event=None):
        if not self.key:return
        c=self.canvas
        c.delete('all')
        self.screen=[]
        w,h=max(10,c.winfo_width()),max(10,c.winfo_height())
        if not self.result:
            if self.error:
                self.box.place_configure(x=c.winfo_x()+3,y=c.winfo_y()+3,width=max(1,w-6),height=max(1,h-6))
                self.box.lift()
                self.caption.configure(text=self.error+'  ·  Opravte text a rukopis sa obnoví.',fg='#943721')
            return
        self.box.place_configure(width=1,height=1,x=0,y=0)
        self.box.lower()
        c.configure(cursor='xterm')
        self.caption.configure(text='Kliknite do textu a píšte. Enter pridá riadok. Ctrl+A označí všetko. Ctrl+Z vráti úpravu.',fg=GREEN)
        im,rows=self.result
        left=min(0,min(min(xs) for y,xs in rows))
        right=max(im.width if im else 0,max(max(xs) for y,xs in rows))
        top=min(0,rows[0][0]-23)
        bottom=max(im.height if im else 0,rows[-1][0]+23)
        s=max(.001,min(1.65,(w-42)/max(1,right-left),(h-18)/(bottom-top)))
        x=20-left*s
        y=(h-(bottom-top)*s)/2-top*s
        if im:
            self.photo=ImageTk.PhotoImage(im.resize((max(1,round(im.width*s)),max(1,round(im.height*s))),Image.Resampling.LANCZOS))
            c.create_image(x,y,image=self.photo,anchor='nw')
        self.screen=[(y+cy*s,[x+v*s for v in xs]) for cy,xs in rows]
        self.radius=max(3,21*s)
        self.caret()
    def caret(self,event=None):
        if not self.screen:return
        c=self.canvas
        c.delete('mark')
        c.configure(highlightbackground=GREEN if self.box.focus_get()==self.box else '#d4ddd9')
        if self.box.focus_get()!=self.box:return
        r=self.radius
        def point(idx):return tuple(map(int,self.box.index(idx).split('.')))
        if self.box.tag_ranges('sel'):
            a,b=point('sel.first'),point('sel.last')
            for n,(y,xs) in enumerate(self.screen,1):
                if a[0]<=n<=b[0]:
                    l=a[1] if a[0]==n else 0
                    u=b[1] if b[0]==n else len(xs)-1
                    if l<u and u<len(xs):
                        item=c.create_rectangle(xs[l],y-r,xs[u],y+r,outline='',fill='#b8e4da',tags='mark')
                        c.tag_lower(item)
        n,i=point('insert')
        if n<=len(self.screen):
            y,xs=self.screen[n-1]
            x=xs[min(i,len(xs)-1)]
            c.create_line(x,y-r,x,y+r,width=2,fill=GREEN,tags='mark')
    def index(self,e):
        n=min(range(len(self.screen)),key=lambda i:abs(self.screen[i][0]-e.y))
        xs=self.screen[n][1]
        return f'{n+1}.{min(range(len(xs)),key=lambda i:abs(xs[i]-e.x))}'
    def press(self,e):
        self.anchor=None
        self.box.focus_set()
        if not self.screen:return
        self.anchor=self.index(e)
        self.box.tag_remove('sel','1.0','end')
        self.box.edit_separator()
        self.box.mark_set('insert',self.anchor)
        self.caret()
    def drag(self,e):
        if not self.anchor or not self.screen:return
        b=self.index(e);a=self.anchor
        self.box.mark_set('insert',b)
        self.box.tag_remove('sel','1.0','end')
        if self.box.compare(a,'>',b):a,b=b,a
        self.box.tag_add('sel',a,b)
        self.caret()

