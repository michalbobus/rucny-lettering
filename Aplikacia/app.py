from pathlib import Path
import json,sys,argparse,subprocess
from PIL import Image,ImageTk
import tkinter as tk
from tkinter import ttk,messagebox
from capitals import Capitals

ROOT=Path(__file__).resolve().parent
from okno import create_window
profiles={}
for directory in (ROOT.parent/'Komiksy').iterdir():
    path=directory/'pismo.json'
    if not path.is_file():path=directory/'profil.json'
    if not path.is_file():continue
    data=json.loads(path.read_text('utf-8-sig'))
    data['dir']=path.parent
    profiles[data['id']]=data
v7=profiles['craig']['dir']/'V7'
sys.path.insert(0,str(v7))

def album_path(p,n):
    if p['engine']!='caps' or not 0<=n<len(p['albums']):raise ValueError('Neplatný profil albumu.')
    return ROOT/'Atelier'/f"{p['id']}-{n:02}.npz"

def renderer(p,n=None,pen=False,rhythm=False):
    if rhythm:
        if n is None:raise ValueError('Pre rytmus vyberte album.')
        from rytmus import Rhythm
        return Rhythm(ROOT/'Pero'/album_path(p,n).name,p['slant'],ROOT/'Rytmus').render
    if pen:
        if n is None:raise ValueError('Pre pero vyberte album.')
        from pero import Pen
        return Pen(ROOT/'Pero'/album_path(p,n).name,p['slant']).render
    if n is not None:
        from overenie import model
        return model(p,album_path(p,n)).render
    if p['engine']=='v7':
        from lettering import render
        return render
    return Capitals(p['dir']/'vzorky.npz',p['slant']).render

dialogue=[([104,126,665,360],'Čuješ to?\nV tom kufri\nniečo tiká!'),([775,310,1345,540],'To sú len hodiny.\nAle kto ich\nnatiahol?')]

def edit_portable(p,n,custom=False,pen=False,rhythm=False,samples=False):
    import project,editor,efekty
    efekty.install(project,editor)
    project.render=renderer(p,n if custom else None,pen,rhythm)
    mode='Rytmus' if rhythm else 'Pero' if pen else 'Atelier' if custom else 'Zaklad'
    project.ROOT=editor.ROOT=ROOT.parent/'Praca'/p['id']/mode/str(n)
    original=editor.read_state
    def state(book):
        if book.file==project.BOOK and not editor.project_path(book).exists():
            blocks=[project.block(rect,text,seed=i+29,wrap=False,mask='keep',size=42,gap=47)
                    for i,(rect,text) in enumerate(dialogue)]
            return dict(source=str(book.file),index=0,pages={'0':blocks},dated=False)
        return original(book)
    editor.read_state=state
    root=create_window()
    app=editor.Editor(root)
    if p['engine']!='v7':
        combo=app.fields['joins']
        combo.configure(values=['Minimálna','Jemná','Prirodzená','Výrazná'])
        for widget in combo.master.winfo_children():
            if isinstance(widget,tk.Label) and widget.cget('text')=='Spájanie':widget.configure(text='Variabilita')
        for widget in app.top.winfo_children():
            if isinstance(widget,tk.Label):widget.configure(text=p['id'].upper())
    if custom:
        for widget in app.top.winfo_children():
            if isinstance(widget,tk.Label):widget.configure(text=('UKÁŽKY ' if samples else 'RYTMUS ' if rhythm else 'PERO ' if pen else '')+p['id'].upper()+' '+p['albums'][n]['name'][:2])
    if samples:app.load(project.BOOK)
    else:
        app.openbook()
        if not app.book:
            root.destroy()
            return
    root.mainloop()

def has_album(p,n):
    return 'file' in p['albums'][n] and source(p,n).is_file()

def source(p,n):
    return p['dir']/p['albums'][n]['file']

def edit(p,n,custom=False,pen=False,rhythm=False,samples=False):
    if not has_album(p,n):
        return edit_portable(p,n,custom,pen,rhythm,samples)
    if samples:
        if p['id'] not in ('loisel','valles') or n!=0:
            raise ValueError('Ukážky sú v prvom albume série.')
        custom=pen=rhythm=True
    import project,editor
    if samples:
        import efekty
        efekty.install(project,editor)
    if p['engine']!='v7':
        project.render=renderer(p,n if custom else None,pen,rhythm)
        project.ROOT=editor.ROOT=p['dir']/('Ukazky' if samples else 'Rytmus' if rhythm else 'Pero' if pen else 'Atelier' if custom else '.')
        original=editor.read_state
        def state(book):
            if editor.project_path(book).exists():
                current=original(book)
                if samples and book.file==source(p,0) and not current.get('verzia_efektov'):
                    template=json.loads((project.ROOT/'strany.json').read_text('utf8'))
                    for page,blocks in template['pages'].items():
                        old=current['pages'].setdefault(page,[])
                        if not any('efekt' in b for b in old):
                            old.extend(b for b in blocks if 'efekt' in b)
                    current['verzia_efektov']=1
                return current
            if samples and book.file==source(p,0):
                saved=json.loads((project.ROOT/'strany.json').read_text('utf8'))
                saved['source']=str(book.file)
                return saved
            if book.file==source(p,0):
                b=project.block(**p['demo'])
                return dict(source=str(book.file),index=10,pages={'10':[b]},dated=False)
            return dict(source=str(book.file),index=0,pages={},dated=False)
        editor.read_state=state
    root=create_window()
    app=editor.Editor(root)
    if p['engine']!='v7':
        combo=app.fields['joins']
        combo.configure(values=['Minimálna','Jemná','Prirodzená','Výrazná'])
        for widget in combo.master.winfo_children():
            if isinstance(widget,tk.Label) and widget.cget('text')=='Spájanie':widget.configure(text='Variabilita')
        for widget in app.top.winfo_children():
            if isinstance(widget,tk.Label):widget.configure(text=p['id'].upper())
    if custom:
        for widget in app.top.winfo_children():
            if isinstance(widget,tk.Label):widget.configure(text=('UKÁŽKY ' if samples else 'RYTMUS ' if rhythm else 'PERO ' if pen else '')+p['id'].upper()+' '+p['albums'][n]['name'][:2])
            if isinstance(widget,ttk.Button) and widget.cget('text')=='Otvoriť':
                widget.configure(text='Knižnica',command=lambda:messagebox.showinfo('Výber albumu','Ďalší album otvorte z hlavnej knižnice. Každý používa vlastné písmo.'))
    app.load(source(p,n))
    root.mainloop()

def library():
    root=create_window()
    root.title('Ručný lettering a vektorové fonty')
    root.configure(bg='#f6f4ee')
    root.geometry(f'{min(1150,root.winfo_screenwidth()-40)}x{min(830,root.winfo_screenheight()-95)}')
    root.minsize(1000,650)
    dark='#192e32';green='#10675e';paper='#f6f4ee'
    def label(parent,text,size,bold=False,**kw):
        return tk.Label(parent,text=text,font=('Segoe UI',size,'bold' if bold else 'normal'),anchor='w',justify='left',bg=kw.get('bg',paper),fg=kw.get('fg',dark))
    header=tk.Frame(root,bg=dark,padx=16)
    header.pack(fill='x')
    content=tk.Frame(root,bg=paper,padx=28,pady=14)
    fonts=tk.Frame(root,bg=paper)
    pages=(content,fonts)
    navigation=[]
    studio=None
    active=None
    focus=[None,None]
    def switch(index):
        nonlocal studio,active
        if active==index:return 'break'
        if index==1 and studio is None:
            try:
                from font_editor import Studio
                studio=Studio(root,host=fonts)
            except Exception as exc:
                for child in fonts.winfo_children():child.destroy()
                messagebox.showerror('Vektorové fonty',str(exc),parent=root)
                return 'break'
        if active is not None:
            widget=root.focus_get()
            if widget and str(widget).startswith(str(pages[active])+'.'):
                focus[active]=widget
            pages[active].pack_forget()
        active=index
        pages[index].pack(fill='both',expand=True)
        for i,(button,line) in enumerate(navigation):
            button.config(bg=green if i==index else dark,fg='white' if i==index else '#cadbd8')
            line.config(bg='#8ce2c8' if i==index else dark)
        target=focus[index]
        if target and target.winfo_exists():target.focus_set()
        else:navigation[index][0].focus_set()
        return 'break'
    for i,name in enumerate(('Ručný lettering','Vektorové fonty')):
        holder=tk.Frame(header,bg=dark)
        holder.pack(side='left',padx=2)
        b=tk.Button(holder,text=name,command=lambda n=i:switch(n),font=('Segoe UI',12,'bold'),
                    relief='flat',bd=0,padx=24,pady=9,activebackground=green,activeforeground='white',cursor='hand2')
        b.pack(fill='x')
        line=tk.Frame(holder,height=3)
        line.pack(fill='x')
        navigation.append((b,line))
        root.bind(f'<Control-Key-{i+1}>',lambda e,n=i:switch(n))
    label(header,'Ctrl+1   /   Ctrl+2',10,bg=dark,fg='#b4c9c7').pack(side='right',padx=8)
    def save_font(event):
        if active==1 and studio:
            from font_import import safe
            safe(studio.store)()
            return 'break'
    def close():
        if studio:
            try:
                if not studio.leave():return
            except ValueError:
                switch(1)
                if not messagebox.askyesno('Neplatné hodnoty','Niektoré hodnoty nie sú platné. Zavrieť bez uloženia?',parent=root):return
        root.destroy()
    root.bind('<Control-s>',save_font)
    root.protocol('WM_DELETE_WINDOW',close)
    switch(0)
    keys=sorted(profiles,key=lambda k:profiles[k]['order'])
    tabs=tk.Frame(content,bg=paper);tabs.pack(fill='x',pady=(0,12))
    buttons=[]
    title=label(content,'',17,True);title.pack(fill='x')
    info=label(content,'',10);info.pack(fill='x',pady=(4,9))
    albums=ttk.Combobox(content,state='readonly',font=('Segoe UI',11));albums.pack(fill='x',ipady=4)
    detail=label(content,'',10,fg=green);detail.pack(fill='x',pady=6)
    custom=tk.BooleanVar(value=True)
    pen=tk.BooleanVar(value=False)
    rhythm=tk.BooleanVar(value=False)
    options=tk.Frame(content,bg=paper);options.pack(fill='x',pady=(0,8))
    def toggle_custom():
        if not custom.get():pen.set(False)
        select_album()
    opt=ttk.Checkbutton(options,text='Písmo podľa albumu   ·   samostatné uložené projekty',variable=custom,command=toggle_custom)
    opt.pack(side='left')
    check=ttk.Checkbutton(options,text='Simulácia pera',variable=pen,command=lambda:select_album())
    check.pack(side='left',padx=14)
    rhythm_check=ttk.Checkbutton(options,text='Rytmus slov',variable=rhythm,command=lambda:select_album())
    rhythm_check.pack(side='left')
    def replay():
        import webbrowser
        if rhythm.get():
            index=(8 if current['id']=='valles' else 0)+albums.current()
            webbrowser.open((ROOT/'Rytmus'/'Rytmus.html').as_uri()+'#'+str(index))
        else:webbrowser.open((ROOT/'Pero'/'Pohyb-pera.html').as_uri())
    ttk.Button(options,text='Prehrať ťahy',command=replay).pack(side='right')
    from pisanie import Writing
    def engine(key,index,ink,tempo):
        return renderer(profiles[key],index,ink,tempo)
    panel=tk.Frame(content,bg=paper)
    panel.pack(fill='both',expand=True)
    caption=label(content,'',10);caption.pack(fill='x',pady=(8,0))
    writing=Writing(panel,caption,engine)
    bar=tk.Frame(content,bg=paper);bar.pack(fill='x',pady=(10,0))
    def select_album(event=None):
        if not pen.get():rhythm.set(False)
        rhythm_check.configure(state='normal' if pen.get() else 'disabled')
        check.configure(state='normal' if current['engine']=='caps' and custom.get() else 'disabled')
        a=current['albums'][albums.current()]
        detail.config(text=a['credit'])
        caption.config(text=current['note'] if albums.current()==0 else 'Na tomto albume používate skúšobné písmo z prvého albumu projektu. Porovnajte ho s originálom.')
        path=current['dir']/'ukazka.png'
        if current['engine']=='caps' and custom.get():
            path=album_path(current,albums.current()).with_suffix('.png')
            report=json.loads(path.with_suffix('.json').read_text('utf8')) if path.with_suffix('.json').exists() else {'selected':0}
            caption.config(text=f"Vľavo je originál, vpravo slovenská skúška. Počet tvarov z albumu je {report['selected']}.")
            if pen.get():
                path=ROOT/'Pero'/path.name
                caption.config(text='Vľavo je sadzba z výrezov, vpravo simulované ťahy. Režim pera ukladá strany osobitne.')
                if rhythm.get():
                    path=ROOT/'Rytmus'/path.name
                    caption.config(text='Vľavo je pôvodné pero, vpravo rytmus slov a dvojice z albumu. Strany sa ukladajú osobitne.')
        if not path.is_file():
            path=ROOT.parent/'ukazky'/'rukopisy.png'
            caption.config(text='Tri rukopisy a rovnaká slovenská veta.')
        portable=not has_album(current,albums.current())
        demo_btn.configure(text='Vyskúšať na bublinách' if portable else '3 ukážkové strany',
                           state='normal' if portable or current['id']!='craig' else 'disabled')
        with Image.open(path) as im:
            index=albums.current() if current['engine']=='caps' and custom.get() else None
            writing.set((current['id'],index,pen.get(),rhythm.get()),im.copy(),caption.cget('text'))
    def choose(key):
        nonlocal current
        current=profiles[key]
        demo_btn.configure(state='normal' if key in ('loisel','valles') else 'disabled')
        if current['engine']=='v7':pen.set(False)
        for k,b in zip(keys,buttons):b.configure(bg=green if k==key else '#e4e6df',fg='white' if k==key else dark)
        title.config(text=current['title'])
        info.config(text=current['info'])
        albums['values']=[a['name'] for a in current['albums']]
        opt.configure(state='normal' if current['engine']=='caps' else 'disabled')
        albums.current(0);select_album()
    def launch(samples=False):
        subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'edit',current['id'],str(albums.current())]+(['--rytmus' if rhythm.get() else '--pero' if pen.get() else '--atelier'] if current['engine']=='caps' and custom.get() else [])+(['--ukazky'] if samples else []),cwd=ROOT)
    current=None
    for key in keys:
        b=tk.Button(tabs,text=profiles[key]['author'],command=lambda k=key:choose(k),relief='flat',bd=0,padx=18,pady=8,font=('Segoe UI',11,'bold'),cursor='hand2')
        b.pack(side='left',padx=(0,6));buttons.append(b)
    albums.bind('<<ComboboxSelected>>',select_album)
    tk.Button(bar,text='Otvoriť v editore  →',command=launch,bg=green,fg='white',relief='flat',padx=18,pady=8,font=('Segoe UI',11,'bold')).pack(side='right')
    def samples():
        if not has_album(current,albums.current()):return launch(True)
        subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'edit',current['id'],'0','--ukazky'],cwd=ROOT)
    demo_btn=ttk.Button(bar,text='3 ukážkové strany',command=samples)
    demo_btn.pack(side='left')
    def compare():
        import webbrowser
        webbrowser.open((ROOT/'Ukazky.html').as_uri())
    if (ROOT/'Ukazky.html').is_file():
        ttk.Button(bar,text='Porovnať FR / SK',command=compare).pack(side='left',padx=8)
    choose(keys[0]);root.mainloop()

def main():
    if len(sys.argv)==1:return library()
    if sys.stdout is not None:sys.stdout.reconfigure(encoding='utf8')
    parser=argparse.ArgumentParser()
    sub=parser.add_subparsers(dest='action',required=True)
    sub.add_parser('list')
    e=sub.add_parser('edit');e.add_argument('id',choices=profiles);e.add_argument('index',type=int,default=0,nargs='?')
    e.add_argument('--atelier',action='store_true')
    e.add_argument('--ukazky',action='store_true')
    e.add_argument('--rytmus',action='store_true')
    e.add_argument('--pero',action='store_true')
    b=sub.add_parser('batch');b.add_argument('input',type=Path);b.add_argument('out',type=Path)
    args=parser.parse_args()
    if args.action=='list':
        print(json.dumps({k:[a['name'] for a in p['albums']] for k,p in profiles.items()},ensure_ascii=False));return
    if args.action=='edit':return edit(profiles[args.id],args.index,(args.atelier or args.pero or args.rytmus) and args.id!="craig",(args.pero or args.rytmus) and args.id!="craig",args.rytmus and args.id!="craig",args.ukazky)
    jobs=json.loads(args.input.read_text('utf-8-sig'))
    args.out.mkdir(parents=True,exist_ok=True)
    engines={};failed=False;active=None
    import project
    for i,job in enumerate(jobs):
        try:
            k=job['id'];t=job['text'];seed=int(job.get('seed',29));size=int(job.get('size',30))
            if not t.strip() or len(t)>1400 or max(map(len,t.splitlines()))>260 or t.count('\n')>55 or not 8<=size<=140:raise ValueError('Skontrolujte dĺžku textu alebo veľkosť.')
            n=job.get('album')
            if n is not None and type(n) is not int:raise ValueError('Album musí byť index od nuly.')
            pen=job.get('pero',False)
            if type(pen) is not bool:raise ValueError('Pole pero musí byť true alebo false.')
            rhythm=job.get('rytmus',False)
            if type(rhythm) is not bool:raise ValueError('Pole rytmus musí byť true alebo false.')
            pen=pen or rhythm
            slot=(k,n,pen,rhythm)
            if slot not in engines:engines[slot]=renderer(profiles[k],n,pen,rhythm)
            if active!=slot:
                project.render=engines[slot]
                project.measure.cache_clear()
                project._layout.cache_clear()
                active=slot
            actual=size;lines=t
            if 'box' in job:
                w,h=map(int,job['box'])
                if not (8<=w<=10000 and 8<=h<=10000):raise ValueError('Skontrolujte rozmery box.')
                b=project.block([0,0,w,h],t,size=size,seed=seed,gap=40,wrap=job.get('wrap',True))
                im,lines,actual=project.layout(b)
            else:im=engines[slot](t,seed,size,40,'center')
            path=args.out/f'{i+1:04}-{k}.png'
            with path.open('xb') as f:im.save(f,'PNG')
            result=dict(index=i,id=k,album=n,pero=pen,rytmus=rhythm,seed=seed,px=im.size,file=str(path),size=actual,rows=lines.count('\n')+1,review=actual<size*.85)
        except Exception as exc:
            failed=True;result=dict(index=i,error=str(exc))
        print(json.dumps(result,ensure_ascii=False))
    return int(failed)

if __name__=='__main__':sys.exit(main())
