from font_import import *
from tvary import accents
import dlzne
import copy
from functools import partial

class Studio:
    def __init__(self,root,host=None):
        if host is None:
            from okno import create_window
            self.w=create_window(root)
            self.w.title('Ručný lettering   /   Vektorové fonty')
            self.w.geometry('1120x760')
            self.w.minsize(1000,660)
            self.w.protocol('WM_DELETE_WINDOW',safe(self.close))
            self.w.bind('<Control-s>',lambda e:safe(self.store)())
            host=self.w
        else:
            self.w=root
        f=tk.Frame(host,bg='#193337',pady=7,padx=12)
        f.pack(fill='x')
        if host is self.w:
            tk.Label(f,text='Vektorové fonty',bg='#193337',fg='white',font=('Segoe UI',15,'bold')).pack(side='left',padx=8)
        for s,fn in [('Nový',self.new),('Otvoriť…',self.open),('Uložiť',self.store),('Uložiť ako…',lambda:self.store(True)),('Export TTF…',self.export)]:
            btn(f,s,fn)
        self.info=tk.StringVar()
        ttk.Label(host,textvariable=self.info,padding=7).pack(side='bottom',fill='x')
        self.tabs=ttk.Notebook(host)
        self.tabs.pack(fill='both',expand=True,padx=12,pady=10)
        self.imp=Import(self,panel(self.tabs,'1   Predloha'))
        self.editor(panel(self.tabs,'2   Znaky a diakritika'))
        self.typeset(panel(self.tabs,'3   Hrúbka, porovnanie a export'))
        self.hand(panel(self.tabs,'Dĺžne a vzorky rukopisu'))
        default=PROJECTS/'MP2 Komiks'/'font.json'
        self.reset(default if default.exists() else None)
        self.tabs.select(2 if default.exists() else 0)
        self.tabs.bind('<<NotebookTabChanged>>',lambda e:self.schedule())
    def sync(self):
        self.p.update(name=self.name.get(),caps=self.caps.get(),space=int(self.space.get()),pitch=int(self.pitch.get()),text=self.text.get('1.0','end-1c'))
        style={k:v.get() for k,v in self.controls.items()}
        if style!=DEFAULT_STYLE:self.p['style']=style
        else:self.p.pop('style',None)
        if self.p['pitch']!=self.original['pitch']:self.p['exact_pitch']=True
        elif not self.original.get('exact_pitch'):self.p.pop('exact_pitch',None)
        if any(self.p[k]!=self.original[k] for k in ('kern','pitch','space')):
            self.p['originalMetrics']={k:copy.deepcopy(self.original[k]) for k in ('kern','pitch','space')}
        else:self.p.pop('originalMetrics',None)
    def changed(self):
        self.sync()
        return self.p!=self.snapshot
    def leave(self):
        return not self.changed() or messagebox.askyesno('Neuložené zmeny','Pokračovať bez uloženia?',parent=self.w)
    def close(self):
        if self.leave():self.w.destroy()
    def new(self):
        if self.leave():
            self.reset(None)
            self.tabs.select(0)
    def open(self):
        if not self.leave():return
        file=filedialog.askopenfilename(parent=self.w,initialdir=PROJECTS,filetypes=[('Projekt','*.json')])
        if file:self.reset(Path(file))
    def reset(self,path):
        self.p=load(path) if path else project()
        self.original=copy.deepcopy(self.p)
        self.original.pop('style',None)
        self.original.pop('advanceDelta',None)
        self.profile_px=None
        self.presets.reload()
        self.presets.status.config(text='')
        if 'originalMetrics' in self.original:
            self.original.update(self.original.pop('originalMetrics'))
            self.original.pop('exact_pitch',None)
        self.base_data=None
        self.scene.set('Vlastný text')
        self.px.set('32')
        self.calt.set(True)
        self.salt.set(0)
        for k,v in self.controls.items():v.set(self.p.get('style',{}).get(k,DEFAULT_STYLE[k]))
        self.path=path
        self.images={}
        self.imp.im=None
        self.imp.name=None
        self.imp.clear()
        self.imp.c.delete('all')
        self.name.set(self.p['name'])
        self.caps.set(self.p['caps'])
        self.space.set(self.p['space'])
        self.pitch.set(self.p['pitch'])
        self.text.delete('1.0','end')
        self.text.insert('1.0',self.p.get('text','AVATAR   AA   ÁÁ   TATRA'))
        self.sync()
        self.snapshot=copy.deepcopy(self.p)
        self.refresh()
        self.kerning()
    def store(self,ask=False):
        self.sync()
        path=self.path
        PROJECTS.mkdir(parents=True,exist_ok=True)
        if ask or not path:
            s=filedialog.asksaveasfilename(parent=self.w,initialdir=PROJECTS,initialfile='font.json',defaultextension='.json')
            if not s:return
            path=Path(s)
        for arr in self.p['glyphs'].values():
            for g in arr:
                if 'box' in g:
                    name=g['source']
                    image=self.image(name)
                    dst=path.parent/name
                    if dst.exists():
                        with Image.open(dst) as old:
                            if old.convert('RGBA').tobytes()!=image.convert('RGBA').tobytes():raise ValueError('Konflikt predlôh. Vyberte nový priečinok.')
                    else:image.save(dst)
        save(self.p,path)
        self.path=path
        self.snapshot=copy.deepcopy(self.p)
        self.info.set('Uložené   '+str(path))
    def image(self,name):
        if Path(name).name!=name:raise ValueError('Neplatná cesta obrázka')
        if name not in self.images:
            with Image.open(self.path.parent/name) as im:self.images[name]=im.convert('RGBA')
        return self.images[name]
    def export(self):
        self.sync()
        if not self.p['glyphs']:raise ValueError('Najskôr pridajte znaky.')
        OUT.mkdir(exist_ok=True,parents=True)
        suffix=' - upravené' if 'style' in self.p or 'originalMetrics' in self.p else ''
        dest=filedialog.asksaveasfilename(parent=self.w,initialdir=OUT,initialfile=self.name.get()+suffix+'.ttf',defaultextension='.ttf')
        if dest:
            data=build(self.p)
            TTFont(io.BytesIO(data))
            Path(dest).write_bytes(data)
            self.info.set('Exportované   '+dest)
    def editor(self,t):
        side=ttk.Frame(t)
        side.pack(side='left',fill='y')
        self.list=tk.Listbox(side,width=14,font=('Segoe UI',13),exportselection=False)
        sb=ttk.Scrollbar(side,command=self.list.yview)
        sb.pack(side='right',fill='y')
        self.list.config(yscrollcommand=sb.set)
        self.list.pack(fill='both',expand=True)
        self.list.bind('<<ListboxSelect>>',lambda e:self.choose())
        right=ttk.Frame(t,padding=8)
        right.pack(side='right',fill='y')
        label(row(right),'METRIKY   /   1000 jednotiek')
        self.width=field(row(right),'Šírka',650)
        self.ax=field(row(right),'Kotva X',325)
        self.ay=field(row(right),'Kotva Y',650)
        btn(row(right),'Použiť hodnoty',self.apply)
        btn(row(right),'Doplniť diakritiku',self.compose)
        btn(row(right),'Pridať kópiu ako variant',self.duplicate)
        btn(row(right),'Odstrániť posledný variant',self.delete)
        btn(row(right),'Vrátiť posun bodu',self.undo)
        self.overlay=flag(row(right),'Zobraziť predlohu',True)
        self.overlay.trace_add('write',lambda *_:self.draw())
        ttk.Label(right,text='Kruh  •  bod krivky\nŠtvorec  •  ovládací bod\nZelená  •  kotva\n\nPri zloženom znaku sú X a Y\nposuny voči kotve základu.\n\nŤahaním upravíte bod.\nZáklad upravujte samostatne.',justify='left').pack(anchor='w',pady=14)
        self.c=tk.Canvas(t,bg='white',highlightthickness=0)
        self.c.pack(fill='both',expand=True,padx=10)
        self.c.bind('<Configure>',lambda e:self.draw())
        self.c.bind('<Button-1>',self.pick)
        self.c.bind('<B1-Motion>',self.move)
    def refresh(self,ch=None):
        self.keys=[]
        self.list.delete(0,'end')
        for s,arr in self.p['glyphs'].items():
            for j,g in enumerate(arr):
                self.keys.append((s,j))
                self.list.insert('end',f'  {s}     {j+1}/{len(arr)}')
        if self.keys:
            n=self.keys.index((ch,len(self.p['glyphs'][ch])-1)) if ch in self.p['glyphs'] else 0
            self.list.selection_set(n)
            self.list.see(n)
        self.choose()
    def choose(self):
        self.history=[]
        self.g=None
        self.c.delete('all')
        if not self.list.curselection():
            self.info.set('Otvorte predlohu alebo pridajte vzorku rukopisu.')
            return
        self.ch,self.idx=self.keys[self.list.curselection()[0]]
        self.g=self.p['glyphs'][self.ch][self.idx]
        self.width.set(self.g['width'])
        self.ax.set(self.g['anchor'][0]);self.ay.set(self.g['anchor'][1])
        self.info.set(f"{self.ch}     U+{ord(self.ch):04X}     /     {self.g['source']}     /     {len(self.keys)} tvarov")
        self.draw()
    def apply(self):
        w=int(self.width.get())
        if not 1<=w<10000:raise ValueError('Neplatná šírka')
        self.g.update(width=w,anchor=[int(self.ax.get()),int(self.ay.get())])
        if 'base' not in self.g:
            for arr in self.p['glyphs'].values():
                for g in arr:
                    if g.get('base')==self.ch and g['index']==self.idx and not g.get('customWidth'):g['width']=w
        else:self.g['customWidth']=True
        self.draw()
    def compose(self):
        accents(self.p)
        self.refresh()
    def duplicate(self):
        insert(self.p,self.ch,copy.deepcopy(self.g))
        self.refresh(self.ch)
    def delete(self):
        a=self.p['glyphs'][self.ch]
        if self.idx!=len(a)-1:raise ValueError('Vyberte posledný variant.')
        for s,arr in self.p['glyphs'].items():
            if any(g.get('base')==self.ch and g.get('index')==self.idx for g in arr):raise ValueError('Najprv odstráňte závislý tvar '+s)
        if not messagebox.askyesno('Znak','Odstrániť vybraný tvar?',parent=self.w):return
        a.pop()
        if not a:del self.p['glyphs'][self.ch]
        self.refresh(self.ch)
    def draw(self):
        if not getattr(self,'g',None):return
        g=self.g;c=self.c
        c.delete('all')
        w,h=c.winfo_width(),c.winfo_height()
        if min(w,h)<10:return
        s=self.scale=min(h/1260,w/(max(g['width'],300)+300))
        x=(w-g['width']*s)/2;y=h*.82
        self.origin=x,y
        base=self.p['glyphs'][g['base']][g['index']] if 'base' in g else g
        if 'box' in base and self.overlay.get():
            im=self.image(base['source']).crop(base['box'])
            l,b,k,pad=base['transform']
            im=Image.fromarray(255-mask(im,base.get('mode','tmavé'),base.get('threshold',128))//4)
            self.bg=ImageTk.PhotoImage(im.resize(tuple(max(1,round(z*s*k)) for z in im.size)))
            c.create_image(x+(pad-l*k)*s,y-b*s*k,anchor='nw',image=self.bg)
        for v in (0,CAP):c.create_line(0,y-v*s,w,y-v*s,fill='#a2b3c9')
        for v in (0,g['width']):c.create_line(x+v*s,0,x+v*s,h,fill='#b4c3ce',dash=(4,4))
        dx,dy=base['anchor'] if base is not g else (0,0)
        ax,ay=g['anchor']
        cx=x+(ax+dx)*s;cy=y-(ay+dy)*s
        c.create_line(cx,0,cx,h,fill='#008778',dash=(4,3))
        c.create_line(cx-14,cy,cx+14,cy,fill='#008778',width=3)
        for curve in geometry(self.p,g):
            a=points(curve)*[s,-s]+[x,y]
            c.create_line(*np.vstack([a,a[0]]).ravel(),fill='#18394a',width=2)
        self.nodes=[]
        for curve in g['curves']:
            for j,pt in enumerate(curve):
                X=x+(pt[0]+dx)*s;Y=y-(pt[1]+dy)*s
                self.nodes.append((X,Y,pt))
                (c.create_rectangle if j%2 else c.create_oval)(X-3,Y-3,X+3,Y+3,fill='#dc742c' if j%2 else 'white',outline='#163649')
    def pick(self,e):
        self.drag=None
        if not self.g:return
        x,y,pt=min(self.nodes,key=lambda a:(a[0]-e.x)**2+(a[1]-e.y)**2)
        if (x-e.x)**2+(y-e.y)**2<100:
            self.history.append((pt,pt.copy()))
            self.drag=(pt,pt.copy(),e.x,e.y)
    def move(self,e):
        if self.drag:
            pt,old,x,y=self.drag
            pt[:]=[round(old[0]+(e.x-x)/self.scale),round(old[1]-(e.y-y)/self.scale)]
            self.draw()
    def undo(self):
        if self.history:
            pt,old=self.history.pop()
            pt[:]=old
            self.draw()
    def typeset(self,t):
        from profily import Presets
        self.presets=Presets(self,t)
        f=row(t)
        self.name=field(f,'Názov','',24)
        self.caps=flag(f,'Malé ako veľké')
        self.space=field(f,'Medzera',300)
        self.pitch=field(f,'Riadok',1120)
        self.px=field(f,'px / em',32)
        f=row(t)
        self.pair=field(f,'Dvojica','AV',4)
        self.adjust=field(f,'Kerning',0)
        self.pair.trace_add('write',lambda *_:self.kerning())
        btn(f,'Použiť pár',self.setpair)
        self.calt=flag(f,'Kontextové varianty',True)
        self.salt=field(f,'Alternatíva (0 = vyp.)',0,4)
        btn(f,'Aktualizovať',self.show)
        btn(f,'Export TTF…',self.export)
        self.controls={}
        sliders=row(t)
        for k,title,lo,hi in [('weight','Hrúbka  ± jednotky',-40,40),('width','Šírka  %',70,130),('slant','Sklon  ± °',-12,12),('tracking','Rozstup  ± jednotky',-45,100)]:
            col=ttk.Frame(sliders)
            col.pack(side='left',expand=True,fill='x',padx=5)
            v=self.controls[k]=tk.IntVar(self.w,DEFAULT_STYLE[k])
            ttk.Label(col,text=title).pack(anchor='w')
            tk.Scale(col,variable=v,from_=lo,to=hi,resolution=1,orient='horizontal',
                     highlightthickness=0,activebackground='#187865',troughcolor='#c4ddd7',sliderlength=19).pack(fill='x')
            v.trace_add('write',lambda *_:self.schedule())
        f=row(t)
        self.scene=field(f,'Porovnanie','Vlastný text',23,['Vlastný text']+([ 'MP2 · Intro','MP2 · Nemocnica','MP2 · Druhý sen'] if (OUT/'Bubliny'/'1-Original.png').exists() else []))
        self.zoom=field(f,'Zväčšenie',1,3,[1,2,3,4])
        self.scene.trace_add('write',self.scene_changed)
        btn(f,'Obnoviť parametre',self.restore)
        self.note=ttk.Label(f,foreground='#10675e')
        self.note.pack(side='left',padx=6)
        self.text=tk.Text(t,height=3,font=('Segoe UI',11),wrap='word')
        self.text.pack(fill='x',pady=6)
        self.text.bind('<KeyRelease>',lambda e:self.schedule())
        for v in (self.calt,self.salt,self.space,self.pitch,self.px,self.caps,self.scene,self.zoom):v.trace_add('write',lambda *_:self.schedule())
        self.views=[]
        self.titles=[]
        sb=ttk.Scrollbar(t,orient='horizontal',command=lambda *args:[c.xview(*args) for c in self.views])
        sb.pack(fill='x',side='bottom')
        sy=ttk.Scrollbar(t,command=lambda *args:[c.yview(*args) for c in self.views])
        sy.pack(fill='y',side='right')
        for j in range(2):
            col=ttk.Frame(t)
            col.pack(side='left',fill='both',expand=True,padx=3)
            title=tk.Label(col,anchor='w',bg=('#30444c','#10675e')[j],fg='white',padx=12,pady=6,font=('Segoe UI',10,'bold'))
            title.pack(fill='x')
            self.titles.append(title)
            c=tk.Canvas(col,bg='white',width=1,height=1,highlightthickness=0)
            c.pack(fill='both',expand=True)
            self.views.append(c)
            c.bind('<MouseWheel>',lambda e:[canvas.yview_scroll(-int(e.delta/120),'units') for canvas in self.views])
        self.views[0].config(xscrollcommand=sb.set,yscrollcommand=sy.set)
        self.views[0].bind('<Configure>',lambda e:self.schedule())
    def scene_changed(self,*args):
        if self.scene.get()=='Vlastný text':
            if hasattr(self,'text_px'):
                self.px.set(self.text_px)
                del self.text_px
            self.text.config(state='normal')
        elif not hasattr(self,'text_px'):
            self.text_px=self.px.get()
            self.px.set(getattr(self,'profile_px',None) or '15,6')
            self.text.config(state='disabled')
    def restore(self):
        self.p.pop('advanceDelta',None)
        self.profile_px=None
        self.presets.reload()
        self.presets.status.config(text='')
        self.calt.set(True)
        self.salt.set(0)
        self.px.set('32' if self.scene.get()=='Vlastný text' else '15,6')
        if hasattr(self,'text_px'):self.text_px='32'
        for k,v in self.controls.items():v.set(DEFAULT_STYLE[k])
        self.space.set(self.original['space'])
        self.pitch.set(self.original['pitch'])
        self.p['kern']=self.original['kern'].copy()
        self.kerning()
        self.schedule()
    def kerning(self):
        self.adjust.set(self.p['kern'].get(self.pair.get(),0))
    def setpair(self):
        pair=self.pair.get()
        if len(pair)!=2 or not all(c in self.p['glyphs'] for c in pair):raise ValueError('Zadajte dva existujúce znaky.')
        self.p['kern'][pair]=int(self.adjust.get())
        self.show()
    def schedule(self):
        if getattr(self,'timer',None):self.w.after_cancel(self.timer)
        if self.tabs.index('current')==2:self.timer=self.w.after(160,self.show)
    def show(self):
        try:
            self.sync()
            from porovnanie import compare
            px=float(self.px.get().replace(',','.'))
            if not 5<=px<=200:raise ValueError('Zvoľte veľkosť 5 až 200.')
            data=build(self.p)
            txt=self.p['text']
            if len(txt)>1200:raise ValueError('Skráťte text náhľadu.')
            txt=compare(self,data,txt,px,dict(calt=self.calt.get(),salt=int(self.salt.get())))
            cmap=TTFont(io.BytesIO(data)).getBestCmap()
            missing=''.join(sorted(set(x for x in ud.normalize('NFC',txt) if ord(x) not in cmap and not x.isspace())))
            family=TTFont(io.BytesIO(data))['name'].getDebugName(1)
            self.info.set('Chýbajú znaky    '+missing if missing else 'Export TTF   /   '+family+'     •     1 jednotka = 1/1000 em')
        except Exception as e:
            for c in self.views:c.delete('all')
            self.info.set(str(e))
    def hand(self,t):
        f=row(t)
        self.profile=field(f,'Profil','craig',10,['craig','loisel','valles'])
        self.mode=field(f,'Režim','Základ',10,['Základ','Ateliér','Pero','Rytmus'])
        self.album=field(f,'Album 0–7',0,4)
        self.seed=field(f,'Seed',7,5)
        self.letter=field(f,'Písmeno','a',4)
        btn(f,'Ukázať vzorku',self.renderhand)
        btn(f,'Pridať variant',self.capture)
        label(row(t),'Korekcie dĺžňa sa ukladajú zvlášť. Po uložení znovu otvorte knižnicu a editor letteringu.')
        f=row(t)
        self.scope=field(f,'Platí pre','profil',10,['profil','znak','variant'])
        self.values=[field(f,n,v) for n,v in zip(['X','Y','Dĺžka','Uhol °'],[0,0,8,39])]
        self.old=flag(f,'Pôvodné dĺžne',dlzne.settings.get('legacy',False))
        f=row(t)
        btn(f,'Načítať hodnoty',self.readhand)
        btn(f,'Vyskúšať',self.tryhand)
        btn(f,'Uložiť nastavenie',partial(self.tryhand,True))
        self.hint=ttk.Label(f)
        self.hint.pack(side='left')
        self.hc=tk.Canvas(t,bg='white')
        self.hc.pack(fill='both',expand=True)
    def engine(self):
        from app import profiles,renderer
        key=self.profile.get()
        mode=self.mode.get()
        if key=='craig' and mode!='Základ':raise ValueError('Pre Craig vyberte Základ.')
        return renderer(profiles[key],None if mode=='Základ' else int(self.album.get()),mode=='Pero',mode=='Rytmus')
    def handkey(self):
        key=self.profile.get()
        if self.mode.get()!='Základ':key+='-%02d'%int(self.album.get())
        base=ud.normalize('NFD',self.letter.get())[0]
        if key!='craig':base=base.upper()
        letter=ud.normalize('NFC',base+'\u0301')
        if len(letter)!=1:raise ValueError('Vyberte písmeno s dĺžňom.')
        engine=self.engine()
        legacy=dlzne.settings.get('legacy',False)
        try:
            dlzne.settings['legacy']=False
            engine(letter,int(self.seed.get()),70)
        finally:
            dlzne.settings['legacy']=legacy
        idx=getattr(dlzne.state,'last_index',0)
        self.hint.config(text=f'   {key}   /   {base}   /   variant {idx}')
        return [key,key+'/'+base,key+'/'+base+'/'+str(idx)][['profil','znak','variant'].index(self.scope.get())],engine,letter
    def readhand(self):
        key,_,_=self.handkey()
        v=[0,0,8,39] if key.startswith('craig') else [0,0,9,43]
        parts=key.split('/')
        for i in range(len(parts)):v=dlzne.settings.get('/'.join(parts[:i+1]),v)
        for field_,value in zip(self.values,v):field_.set(value)
    def tryhand(self,persist=False):
        original=dlzne.settings.copy()
        try:
            dlzne.settings['legacy']=False
            key,_,_=self.handkey()
            v=[float(x.get()) for x in self.values]
            if not (-6<=v[0]<=6 and -2<=v[1]<=2 and 3<=v[2]<=10 and 15<=v[3]<=70):raise ValueError('X ±6, Y ±2, dĺžka 3–10, uhol 15–70°')
            dlzne.settings[key]=v
            dlzne.settings['legacy']=self.old.get()
            self.renderhand()
            if persist:
                dlzne.save()
                original=dlzne.settings.copy()
                self.info.set('Nastavenie dĺžňov uložené.')
        finally:dlzne.settings=original
    def renderhand(self):
        base=self.letter.get()
        if len(base)!=1:raise ValueError('Vyberte jedno písmeno.')
        letter=ud.normalize('NFC',ud.normalize('NFD',base)[0]+'\u0301')
        engine=self.engine()
        c=self.hc;c.delete('all')
        self.photos=[]
        for i,txt in enumerate((base,letter if len(letter)==1 else base,'á í ó ý   Á Í Ó Ý')):
            im=engine(txt,int(self.seed.get()),120 if i<2 else 58)
            self.photos.append(ImageTk.PhotoImage(im))
            x=120+230*i if i<2 else 430
            y=130 if i<2 else 335
            c.create_image(x,y,image=self.photos[-1])
            if i<2:
                alpha=np.asarray(im.getchannel('A'))
                ys,xs=np.where(alpha>110)
                body=xs[ys>=ys.min()+.35*(ys.max()-ys.min())]
                guide=x+(body.min()+body.max()-im.width)/2
                c.create_line(guide,24,guide,235,fill='#009679',dash=(4,4))
    def capture(self):
        ch=self.letter.get()
        if self.profile.get()!='craig':ch=ch.upper()
        im=self.engine()(ch,int(self.seed.get()),140)
        a=np.array(im.getchannel('A'))
        g=trace(a)
        name='rukopis-'+hashlib.sha256(a.tobytes()).hexdigest()[:14]+'.png'
        g.update(source=name,box=[0,0,*im.size],mode='alfa',origin=[self.profile.get(),self.mode.get(),self.album.get(),self.seed.get()])
        insert(self.p,ch,g)
        self.images[name]=im
        self.refresh(ch)
        self.tabs.select(1)
if __name__=='__main__':
    root=tk.Tk()
    root.withdraw()
    s=Studio(root)
    root.wait_window(s.w)
