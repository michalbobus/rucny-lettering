from project import *
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import ImageTk
import hashlib,sys,time
DARK='#1f2c30'; TEAL='#076956'; PAPER='#f8f6f1'; INK='#14262c'
def recent_path():return ROOT/'Projekty'/'posledny.txt'
def project_path(book):
    ident=hashlib.sha256(str(book.file).casefold().encode()).hexdigest()[:10]
    return ROOT/'Projekty'/(book.file.stem[:36]+'-'+ident+'.json')
def atomic(path,s):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    tmp.write_text(s,encoding='utf-8')
    os.replace(tmp,path)
def read_state(book):
    dest=project_path(book)
    if dest.exists():
        state=json.loads(dest.read_text(encoding='utf8'))
        if Path(state['source'])!=book.file:raise ValueError('Nesúhlasí zdroj projektu.')
        # Keep the first known good version opened each day for manual recovery.
        backup=dest.parent/'Zalohy'/(dest.stem+time.strftime('-%Y-%m-%d.json'))
        if not backup.exists():atomic(backup,json.dumps(state,ensure_ascii=False,indent=2))
        return state
    demo=book.file==BOOK and len(book.files)>10 and book.files[10]=='010.jpg'
    return dict(source=str(book.file),index=10 if demo else 0,pages={'10':example()} if demo else {},dated=demo)
def launch():
    file=Path(sys.argv[1]) if len(sys.argv)>1 else BOOK
    if len(sys.argv)==1 and recent_path().exists():
        saved=Path(recent_path().read_text('utf8'))
        if saved.is_file():file=saved
    root=tk.Tk()
    app=Editor(root)
    if file.is_file():app.load(file)
    else:root.after(200,app.openbook)
    root.mainloop()
class Editor:
    def __init__(self,root):
        self.r=root;self.book=None;self.index=None;self.drag=None;self.busy=False
        self.job=None;self.resizejob=None;self.undo=[];self.redo=[];self.scale=1;self.zoom=0
        self.poly=None;self.original=False;self.status=tk.StringVar(value='Otvorte komiks alebo obrázok.')
        self.pending=False;self.error=None;self.src=None;self.composite=None
        root.title('Ručný lettering   ·   V7');root.geometry(f'{min(1180,root.winfo_screenwidth()-20)}x{min(800,max(640,root.winfo_screenheight()-90))}');root.minsize(910,640)
        root.option_add('*Font',('Segoe UI',10))
        st=ttk.Style(root);st.theme_use('clam')
        st.configure('TButton',font=('Segoe UI',10),padding=(8,5),background='#e8e9e5',foreground=INK,borderwidth=0)
        st.map('TButton',background=[('active','#d5ddda')])
        st.configure('Accent.TButton',font=('Segoe UI',10,'bold'),background=TEAL,foreground='white',padding=(12,7))
        st.map('Accent.TButton',background=[('active','#075044')])
        st.configure('TCombobox',padding=3,arrowsize=13)
        self.top=tk.Frame(root,bg=DARK,pady=9,padx=12);self.top.pack(fill='x')
        def btn(parent,text,cmd,side='left',accent=False):
            b=ttk.Button(parent,text=text,command=cmd,style='Accent.TButton' if accent else 'TButton',width=0)
            b.pack(side=side,padx=3);return b
        self.btn=btn
        tk.Label(self.top,text='LETTERING   /   07',bg=DARK,fg='#f2cb8c',font=('Segoe UI',11,'bold')).pack(side='left',padx=(2,15))
        btn(self.top,'Otvoriť',self.openbook)
        btn(self.top,'‹',lambda:self.go(-1))
        self.pages=ttk.Combobox(self.top,width=16,state='readonly')
        self.pages.pack(side='left',padx=2);self.pages.bind('<<ComboboxSelected>>',lambda e:self.goto(self.pages.current()))
        btn(self.top,'›',lambda:self.go(1))
        self.switch=btn(self.top,'Originál',self.toggle)
        btn(self.top,'Export strany',lambda:self.export('page'),'right',True)
        btn(self.top,'Uložiť',self.save,'right')
        btn(self.top,'↷',lambda:self.history(True),'right');btn(self.top,'↶',self.history,'right')
        foot=tk.Frame(root,bg=DARK,padx=12,pady=6);foot.pack(side='bottom',fill='x')
        self.msg=tk.Label(foot,textvariable=self.status,anchor='w',bg=DARK,fg='#eff9f6',font=('Segoe UI',9))
        self.msg.pack(fill='x')
        right=tk.Frame(root,bg=PAPER,padx=13,pady=8,width=355);right.pack(side='right',fill='y');right.pack_propagate(False)
        def row(pad=3):
            f=tk.Frame(right,bg=PAPER);f.pack(fill='x',pady=pad);return f
        def label(parent,text):
            tk.Label(parent,text=text,bg=PAPER,fg=INK,font=('Segoe UI',9,'bold'),anchor='w').pack(side='left')
        bar=row();label(bar,'BLOKY');btn(bar,'Odstrániť',self.delete,'right');btn(bar,'+ Nový',self.new,'right')
        self.list=tk.Listbox(right,bg='white',height=4,borderwidth=0,highlightthickness=1,highlightbackground='#d0d5d3',selectbackground=TEAL,activestyle='none',exportselection=False)
        self.list.pack(fill='x');self.list.bind('<<ListboxSelect>>',self.fromlist)
        f=row();label(f,'SLOVENSKÝ TEXT')
        btn(f,'Iné slovo',self.word,'right');btn(f,'Iný variant',self.shuffle,'right')
        self.box=tk.Text(right,wrap='word',font=('Segoe UI',11),width=32,height=5,padx=7,pady=6,undo=True,relief='solid',bd=1,highlightthickness=0)
        self.box.pack(fill='both',expand=True);self.box.bind('<<Modified>>',self.modified)
        self.info=tk.StringVar(value='');tk.Label(right,textvariable=self.info,fg=TEAL,bg=PAPER,anchor='w',font=('Segoe UI',9)).pack(fill='x',pady=(4,0))
        self.fields={}
        def field(parent,title,key,width,opts=None):
            f=tk.Frame(parent,bg=PAPER);f.pack(side='left',fill='x',expand=True,padx=(0,4))
            tk.Label(f,text=title,bg=PAPER,fg=INK,anchor='w',font=('Segoe UI',9)).pack(fill='x')
            if opts:
                w=ttk.Combobox(f,values=opts,width=width,state='readonly');w.bind('<<ComboboxSelected>>',self.changed)
            else:
                w=ttk.Entry(f,width=width);w.bind('<KeyRelease>',self.changed)
            w.pack(fill='x');self.fields[key]=w
        f=row();field(f,'Výška px','size',6);field(f,'Rozstup','gap',6);field(f,'Uhol °','angle',5);field(f,'Variant','seed',8)
        f=row();field(f,'Zarovnanie','align',10,['Vľavo','Na stred','Vpravo']);field(f,'Spájanie','joins',12,['Vypnuté','Jemné','Prirodzené','Výrazné'])
        f=row();field(f,'Podklad','mask',16,['Biely obdĺžnik','Biela elipsa','Bez prekrytia','Vlastný obrys']);field(f,'Zalomenie','wrap',12,['Automatické','Iba Enter'])
        f=row();btn(f,'Upraviť riadky',self.breaks);btn(f,'Náhľad  Ctrl + Enter',self.save,'right',True)
        f=row();btn(f,'PNG bloku',lambda:self.export('block'));btn(f,'Vrstva PNG',lambda:self.export('layer'));btn(f,'Všetky',self.batch)
        tk.Label(right,bg=PAPER,fg='#405459',justify='left',anchor='w',font=('Segoe UI',9),text='Ťahom na strane označte oblasť.\nModrý roh zmení veľkosť. Koliesko priblíži.\nPravé tlačidlo posúva stranu.').pack(fill='x',pady=(6,0))
        left=tk.Frame(root,bg='#c8cfcd');left.pack(fill='both',expand=True)
        nav=tk.Frame(left,bg='#dee4e1',pady=4,padx=7);nav.pack(fill='x')
        btn(nav,'Strana',lambda:self.zoomto(0));btn(nav,'Šírka',lambda:self.zoomto(-1));btn(nav,'100 %',lambda:self.zoomto(1))
        btn(nav,'−',lambda:self.zoomin(.8));btn(nav,'+',lambda:self.zoomin(1.25))
        self.zoomlabel=tk.Label(nav,text='',bg='#dee4e1',fg=DARK);self.zoomlabel.pack(side='left',padx=4)
        btn(nav,'Návod',self.help,'right')
        self.pbutton=btn(nav,'Obkresliť',self.outline,'right')
        root.bind('<Return>',self.finishpoly)
        root.bind('<BackSpace>',self.backpoint)
        self.canvas=c=tk.Canvas(left,bg='#c8cfcd',highlightthickness=0,cursor='crosshair')
        v=ttk.Scrollbar(left,orient='vertical',command=c.yview);v.pack(side='right',fill='y')
        h=ttk.Scrollbar(left,orient='horizontal',command=c.xview);h.pack(side='bottom',fill='x')
        c.configure(yscrollcommand=v.set,xscrollcommand=h.set);c.pack(fill='both',expand=True)
        c.bind('<Configure>',self.resize);c.bind('<ButtonPress-1>',self.down);c.bind('<B1-Motion>',self.move);c.bind('<ButtonRelease-1>',self.up)
        c.bind('<ButtonPress-3>',lambda e:c.scan_mark(e.x,e.y));c.bind('<B3-Motion>',lambda e:c.scan_dragto(e.x,e.y,gain=1))
        c.bind('<MouseWheel>',lambda e:self.zoomin(1.2 if e.delta>0 else 1/1.2,e.x,e.y))
        for key,action in [('<Control-s>',self.save),('<Control-Return>',self.save),('<Control-o>',self.openbook),('<Control-e>',lambda:self.export('page')),('<Prior>',lambda:self.go(-1)),('<Next>',lambda:self.go(1)),('<F2>',self.toggle),('<Escape>',self.cancel),('<F1>',self.help)]:
            root.bind(key,lambda e,fn=action:(fn(),'break')[1])
        self.box.bind('<Control-Return>',lambda e:(self.save(),'break')[1])
        root.protocol('WM_DELETE_WINDOW',self.close)
    def cancel(self):
        if self.poly is None:return self.new()
        self.poly=None;self.original=False;self.refresh()
    def outline(self):
        if self.poly is not None:return self.finishpoly()
        if self.index is None:return self.notify('Najskôr vyberte alebo vytvorte textový blok.')
        if self.fields['mask'].current()==3 and not self.blocks[self.index].get('polygon'):
            self.fields['mask'].current(0)
        if not self.flush():return
        self.original=True;self.drag=None;self.poly=[];self.canvas.focus_set();self.draw()
        self.notify('Klikaním obkreslite pôvodný text. Enter dokončí obrys, Backspace vráti bod, Esc zruší.')
    def backpoint(self,e):
        if self.poly:self.poly.pop();self.draw()
    def finishpoly(self,e=None):
        if self.poly is None:return
        if len(set(map(tuple,self.poly)))<3:return self.notify('Označte aspoň tri rôzne body alebo stlačte Esc.')
        coords=self.poly;self.poly=None
        if not self.flush():self.poly=coords;return
        self.snap();b=self.blocks[self.index]
        b['polygon']=coords;b['mask']='polygon';self.poly=None;self.original=False
        self.select(self.index);self.refresh();self.persist()
    def drawpoly(self):
        c=self.canvas;c.delete('poly')
        coords=self.screen([v for pair in self.poly for v in pair])
        if len(coords)>=4:c.create_line(*coords,fill='#dc6928',width=2,tags='poly')
        if len(coords)>=6:c.create_line(*coords[-2:],*coords[:2],fill='#dc6928',dash=(4,3),tags='poly')
        for x,y in zip(coords[::2],coords[1::2]):c.create_oval(x-3,y-3,x+3,y+3,fill='#dc6928',outline='white',tags='poly')
    def help(self):
        messagebox.showinfo('Práca so stranou','Označte oblasť ťahom na strane a napíšte text. Náhľad aj projekt sa ukladajú automaticky. Vstupný komiks ostáva nezmenený.\n\nObkresliť vytvorí vlastnú bielu plochu. Klikajte okolo textu, potom stlačte Enter. Esc zruší obrys.\n\nIné slovo zmení rukopis slova pri kurzore. Upraviť riadky prenesie automatické zlomy priamo do textu. Po otočení skontrolujte podklad, ktorý ostáva vodorovný.\n\nF2 prepne originál. Page Up a Page Down menia sken. Ctrl+S uloží projekt, Ctrl+E exportuje stranu. Všetky vytvorí PNG upravených strán v novom priečinku. Vrstva PNG obsahuje len atrament bez bielych plôch.\n\nProjekty sa ukladajú do priečinka Projekty vedľa aplikácie. Súbor otvoríte znova výberom rovnakého komiksu.')
    def notify(self,s,error=False):
        self.status.set(s);self.msg.config(fg='#ffbe9d' if error else '#eff9f6')
    def openbook(self):
        f=filedialog.askopenfilename(filetypes=[('Komiks alebo obrázok','*.cbr *.cbz *.zip *.rar *.jpg *.jpeg *.png *.webp *.bmp *.tif *.tiff')])
        if f:self.load(f)
    def load(self,file):
        if self.book and not self.flush():return
        try:
            book=Book(file);state=read_state(book);idx=state['index'];src=book.image(idx)
            self.book=book;self.state=state;self.src=src;self.index=None
            self.path=project_path(book)
            self.pages['values']=[f'{i+1} / {len(book.files)}   {s.split("/")[-1]}' for i,s in enumerate(book.files)]
            self.r.title('Lettering V7   ·   '+book.file.name)
            self.goto(idx,True);atomic(recent_path(),str(book.file))
        except Exception as exc:messagebox.showerror('Otvorenie',str(exc))
    def goto(self,idx,initial=False):
        if not self.book or not 0<=idx<len(self.book.files):return
        if not initial and not self.flush():self.pages.current(self.state['index']);return
        try:self.src=self.book.image(idx)
        except Exception as exc:
            self.pages.current(self.state['index']);messagebox.showerror('Strana',str(exc));return
        self.state['index']=idx;self.key=str(idx);self.pages.current(idx);self.blocks=self.state['pages'].setdefault(self.key,[])
        self.undo=[];self.redo=[];self.index=None;self.original=False;self.zoom=0;self.drag=None
        self.canvas.yview_moveto(0);self.canvas.xview_moveto(0)
        self.select(0 if self.blocks else None);self.refresh();self.persist()
    def go(self,step):
        if self.book:self.goto(self.state['index']+step)
    def persist(self):
        try:
            atomic(self.path,json.dumps(self.state,ensure_ascii=False,indent=2));return True
        except Exception as e:self.notify('Chyba uloženia  '+str(e),True);return False
    def select(self,i):
        self.busy=True;self.index=i
        b=self.blocks[i] if i is not None else block([0,0,90,90])
        self.box.configure(state='normal');self.box.delete('1.0','end');self.box.insert('1.0',b['text']);self.box.edit_reset();self.box.edit_modified(False)
        if i is None:self.box.configure(state='disabled')
        for k,v in self.fields.items():
            val=b[k]
            if k in ('align','joins','mask','wrap'):
                vals={'align':['left','center','right'],'joins':[0,.55,1,1.5],'mask':['white','ellipse','keep','polygon'],'wrap':[True,False]}[k]
                v.current(vals.index(val))
            else:v.delete(0,'end');v.insert(0,str(val))
        self.busy=False;self.pending=False;self.filllist();self.describe()
    def filllist(self):
        self.list.delete(0,'end')
        for i,b in enumerate(self.blocks):self.list.insert('end',f'  {i+1:02d}    '+(' '.join(b['text'].split())[:39] or 'Nová oblasť'))
        if self.index is not None:self.list.selection_set(self.index);self.list.see(self.index)
    def describe(self):
        if self.index is None:self.info.set('Nový blok vytvoríte ťahom na strane.');return
        b=self.blocks[self.index];x,y,X,Y=b['rect']
        try:
            im,txt,sz=layout(b)
            self.info.set(f'{X-x} × {Y-y} px    ·    {len(txt.splitlines())} r.    ·    výška ≈ {sz:g} px'+('   ⚠' if 0<sz<12 else ''))
        except Exception:self.info.set('Skontrolujte znaky a rozmery.')
    def fromlist(self,event):
        sel=self.list.curselection()
        if not self.busy and sel and self.index!=sel[0] and self.flush():
            self.select(sel[0]);self.draw()
    def modified(self,event):
        if self.box.edit_modified():
            self.box.edit_modified(False);self.changed()
    def changed(self,event=None):
        if self.busy or self.index is None:return
        self.pending=True
        if self.job:self.r.after_cancel(self.job)
        self.job=self.r.after(650,self.flush)
    def snap(self):
        self.undo.append((copy.deepcopy(self.blocks),self.index));self.undo=self.undo[-80:];self.redo.clear()
    def history(self,forward=False):
        if not self.book or not self.flush():return
        src,dest=(self.redo,self.undo) if forward else (self.undo,self.redo)
        if not src:return
        dest.append((copy.deepcopy(self.blocks),self.index))
        old,i=src.pop();self.blocks[:]=old;self.select(i);self.refresh();self.persist()
    def flush(self):
        if self.poly is not None:
            self.notify('Dokončite obrys tlačidlom Potvrdiť alebo ho zrušte cez Esc.');return False
        if self.job:self.r.after_cancel(self.job);self.job=None
        if not self.book:return True
        if self.box.edit_modified():self.pending=True
        if self.pending and self.index is not None:
            b=copy.deepcopy(self.blocks[self.index])
            try:
                for k,v in self.fields.items():
                    if k in ('align','joins','mask','wrap'):
                        vals={'align':['left','center','right'],'joins':[0,.55,1,1.5],'mask':['white','ellipse','keep','polygon'],'wrap':[True,False]}[k]
                        b[k]=vals[v.current()]
                    elif k=='angle':b[k]=float(v.get().replace(',','.'))
                    else:b[k]=int(v.get())
                if b['mask']=='polygon' and not b.get('polygon'):raise ValueError('Použite tlačidlo Obkresliť.')
                text=self.box.get('1.0','end-1c')
                if text.split()!=b['text'].split():b['changes']={}
                b['text']=text
                if b!=self.blocks[self.index]:
                    layout(b);self.snap();self.blocks[self.index]=b;self.original=False
                    self.filllist();self.refresh();self.describe()
                self.pending=False
            except Exception as exc:self.notify('Skontrolujte blok   ·   '+str(exc),True);return False
        return self.persist()
    def save(self):
        if self.book and self.flush():self.notify('Uložené   ·   '+str(self.path.name))
    def new(self):
        if self.book and self.flush():
            self.select(None);self.draw();self.notify('Označte nový obdĺžnik myšou. Pre prekrytie starého bloku držte Shift.')
    def delete(self):
        if self.index is None or self.poly is not None or not self.flush():return
        self.snap();self.blocks.pop(self.index);self.select(None);self.refresh();self.persist()
    def shuffle(self):
        if self.index is None or not self.flush():return
        self.snap();b=self.blocks[self.index];b['seed']=random.randrange(10**6);b['changes']={}
        self.original=False;self.select(self.index);self.refresh();self.persist()
    def word(self):
        if self.index is None or not self.flush():return
        b=self.blocks[self.index];pos=len(self.box.get('1.0','insert'))
        words=list(re.finditer(r'\S+',b['text']))
        if not words:return
        i=next((i for i,m in enumerate(words) if pos<=m.end()),len(words)-1)
        self.snap();b['changes'][str(i)]=random.randint(1,10**7)
        self.original=False;self.refresh();self.describe();self.persist();self.notify('Nový variant   ·   '+words[i].group())
    def breaks(self):
        if self.index is None or not self.flush():return
        b=self.blocks[self.index];_,t,_=layout(b)
        self.snap();b['text']=t;b['wrap']=False;self.select(self.index);self.refresh();self.persist()
    def toggle(self):
        if self.book and self.flush():self.original=not self.original;self.draw()
    def refresh(self):
        try:
            self.composite=compose(self.src,self.blocks,self.state['dated'] and self.key=='10')
            self.error=None;self.notify(f'{self.book.files[int(self.key)]}   ·   {self.src.width} × {self.src.height} px   ·   F2 originál   ·   automatické ukladanie')
        except Exception as exc:self.composite=self.src;self.error=str(exc);self.notify(self.error,True)
        self.draw()
    def close(self):
        if self.poly is not None:self.cancel()
        if self.flush() or messagebox.askyesno('Zavrieť?','Poslednú úpravu sa nepodarilo uložiť. Zavrieť bez nej?'):self.r.destroy()
    def resize(self,event):
        if self.resizejob:self.r.after_cancel(self.resizejob)
        self.resizejob=self.r.after(90,self.draw)
    def zoomto(self,z):
        self.zoom=z;self.draw()
        self.canvas.xview_moveto(0);self.canvas.yview_moveto(0)
    def zoomin(self,factor,x=None,y=None):
        if self.src is None:return
        c=self.canvas
        if x is None:x,y=c.winfo_width()/2,c.winfo_height()/2
        u,v=self.point(x,y)
        self.zoom=max(.06,min(4,4200/max(self.src.size),self.scale*factor))
        self.draw()
        c.xview_moveto((u*self.scale+self.ox-x)/self.sw)
        c.yview_moveto((v*self.scale+self.oy-y)/self.sh)
    def draw(self):
        if self.src is None:return
        im=self.src if self.original else self.composite
        c=self.canvas;w=max(40,c.winfo_width());h=max(40,c.winfo_height())
        sx=(w-20)/im.width;sy=(h-20)/im.height
        self.scale=s=min(sx,sy) if self.zoom==0 else sx if self.zoom<0 else self.zoom
        a,b=max(1,round(im.width*s)),max(1,round(im.height*s))
        self.sw=max(w,a+20);self.sh=max(h,b+20)
        self.ox=(self.sw-a)//2;self.oy=(self.sh-b)//2
        c.delete('all');c.configure(scrollregion=(0,0,self.sw,self.sh))
        self.photo=ImageTk.PhotoImage(im.resize((a,b),Image.Resampling.LANCZOS))
        c.create_image(self.ox,self.oy,image=self.photo,anchor='nw')
        self.switch.configure(text='Preklad' if self.original else 'Originál')
        self.zoomlabel.configure(text=f'{s:.0%}')
        self.pbutton.configure(text='Potvrdiť' if self.poly is not None else 'Obkresliť')
        if self.poly is not None:return self.drawpoly()
        if self.original:return
        for i,bl in enumerate(self.blocks):
            x,y,X,Y=self.screen(bl['rect'])
            if i==self.index:
                c.create_rectangle(x,y,X,Y,outline='#0878cd',width=2)
                c.create_rectangle(X-5,Y-5,X+5,Y+5,fill='#0878cd',outline='white')
            else:c.create_rectangle(x,y,X,Y,outline=TEAL,dash=(4,4))
    def screen(self,rect):
        return [v*self.scale+(self.ox if i%2==0 else self.oy) for i,v in enumerate(rect)]
    def point(self,x,y):
        c=self.canvas
        return (max(0,min(self.src.width,round((c.canvasx(x)-self.ox)/self.scale))),
                max(0,min(self.src.height,round((c.canvasy(y)-self.oy)/self.scale))))
    def down(self,e):
        if self.poly is not None:
            self.poly.append(list(self.point(e.x,e.y)));self.drawpoly();return
        if not self.book or not self.flush():return
        x,y=self.point(e.x,e.y);self.drag=('new',x,y,None)
        if self.original or e.state & 1:return
        tol=8/self.scale
        for i in sorted(range(len(self.blocks)),key=lambda i:(i==self.index,i),reverse=True):
            rect=self.blocks[i]['rect'];u,v,U,V=rect
            corner=i==self.index and abs(x-U)<tol and abs(y-V)<tol
            if corner or u<=x<=U and v<=y<=V:
                self.drag=('size' if corner else 'move',x,y,rect)
                if self.index!=i:self.select(i);self.draw()
                return
    def region(self,e):
        action,a,b,rect=self.drag
        x,y=self.point(e.x,e.y)
        if action=='new':return [min(a,x),min(b,y),max(a,x),max(b,y)]
        u,v,U,V=rect
        if action=='size':return [u,v,x,y]
        dx=max(-u,min(x-a,self.src.width-U));dy=max(-v,min(y-b,self.src.height-V))
        return [u+dx,v+dy,U+dx,V+dy]
    def move(self,e):
        if self.drag:
            self.canvas.delete('temp')
            self.canvas.create_rectangle(*self.screen(self.region(e)),outline='#dc6928',width=2,tags='temp')
    def up(self,e):
        if not self.drag:return
        action,a,b,old=self.drag;rect=self.region(e);x,y,X,Y=rect
        self.drag=None;self.canvas.delete('temp')
        u,v=self.point(e.x,e.y)
        if X-x<14 or Y-y<12 or rect==old or max(abs(a-u),abs(b-v))*self.scale<3:return
        self.snap();self.original=False
        if action=='new':
            self.blocks.append(block(rect));self.select(len(self.blocks)-1);self.box.focus_set()
        else:
            bl=self.blocks[self.index];bl.pop('special',None);bl['rect']=rect;self.describe()
        self.refresh();self.persist()
    def export(self,kind):
        if not self.book or not self.flush() or self.error:return
        try:
            if kind=='block':
                if self.index is None:return self.notify('Vyberte blok.')
                im=layout(self.blocks[self.index])[0]
                if im is None:return self.notify('Doplňte text.')
            elif kind=='layer':im=compose(self.src,self.blocks,layer=True)
            else:im=self.composite
            folder=ROOT/'Export';folder.mkdir(exist_ok=True)
            tag={'page':'SK','layer':'vrstva','block':f'blok-{self.index}'}[kind]
            f=filedialog.asksaveasfilename(initialdir=str(folder),initialfile=f'{int(self.key)+1:03}-{tag}.png',defaultextension='.png',filetypes=[('PNG','*.png')])
            if not f:return
            p=Path(f)
            if p.suffix.lower()!='.png' or (p.exists() and p.samefile(self.book.file)):raise ValueError('Zvoľte nový súbor PNG.')
            im.save(p);self.notify('Exportované   ·   '+str(p))
        except Exception as exc:messagebox.showerror('Export',str(exc))
    def batch(self):
        if not self.book or not self.flush() or self.error:return
        try:
            folder=ROOT/'Export'/(time.strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:4])
            folder.mkdir(parents=True)
            count=0
            for key,blocks in self.state['pages'].items():
                if not any(normal(b['text']) for b in blocks):continue
                idx=int(key);self.notify('Exportujem   ·   '+self.book.files[idx]);self.r.update_idletasks()
                compose(self.book.image(idx),blocks,self.state['dated'] and key=='10').save(folder/f'{idx+1:03}-SK.png')
                count+=1
            self.notify(f'Exportované strany   ·   {count}   ·   {folder}')
        except Exception as exc:messagebox.showerror('Export',str(exc))
if __name__=='__main__':launch()
