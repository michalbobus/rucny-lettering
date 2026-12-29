from pathlib import Path
import json,sys,argparse,subprocess
from PIL import Image,ImageTk
import tkinter as tk
from tkinter import ttk,messagebox
from capitals import Capitals

ROOT=Path(__file__).resolve().parent
profiles={}
for path in ROOT.glob('*/pismo.json'):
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
        font=Capitals(album_path(p,n),p['slant'])
        for ch,values in Capitals(p['dir']/'vzorky.npz',p['slant']).bank.items():
            font.bank.setdefault(ch,values)
        return font.render
    if p['engine']=='v7':
        from lettering import render
        return render
    return Capitals(p['dir']/'vzorky.npz',p['slant']).render

dialogue=[([104,126,665,360],'Čuješ to?\nV tom kufri\nniečo tiká!'),([775,310,1345,540],'To sú len hodiny.\nAle kto ich\nnatiahol?')]

def edit(p,n,custom=False,pen=False,rhythm=False,samples=False):
    import project,editor,efekty
    efekty.install(project,editor)
    project.render=renderer(p,n if custom else None,pen,rhythm)
    mode='Rytmus' if rhythm else 'Pero' if pen else 'Atelier' if custom else 'Zaklad'
    project.ROOT=editor.ROOT=ROOT/'Praca'/p['id']/mode/str(n)
    original=editor.read_state
    def state(book):
        if book.file==project.BOOK and not editor.project_path(book).exists():
            blocks=[project.block(rect,text,seed=i+29,wrap=False,mask='keep',size=42,gap=47)
                    for i,(rect,text) in enumerate(dialogue)]
            return dict(source=str(book.file),index=0,pages={'0':blocks},dated=False)
        return original(book)
    editor.read_state=state
    root=tk.Tk()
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

def library():
    root=tk.Tk()
    root.title('Ručný lettering   ·   Knižnica písiem')
    root.configure(bg='#f6f4ee')
    root.geometry('960x740');root.minsize(790,600)
    dark='#192e32';green='#10675e';paper='#f6f4ee'
    def label(parent,text,size,bold=False,**kw):
        return tk.Label(parent,text=text,font=('Segoe UI',size,'bold' if bold else 'normal'),anchor='w',justify='left',bg=kw.get('bg',paper),fg=kw.get('fg',dark))
    label(root,'    Ručný lettering',19,True,bg=dark,fg='white').pack(fill='x',ipady=14)
    content=tk.Frame(root,bg=paper);content.pack(fill='both',expand=True,padx=28,pady=16)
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
        caption.config(text='Tri rukopisy a rovnaká slovenská veta. Každý riadok vykreslil iný model.')
        with Image.open(ROOT/'ukazky'/'rukopisy.png') as im:
            index=albums.current() if current['engine']=='caps' and custom.get() else None
            writing.set((current['id'],index,pen.get(),rhythm.get()),im.copy(),caption.cget('text'))
    def choose(key):
        nonlocal current
        current=profiles[key]
        if current['engine']=='v7':pen.set(False)
        for k,b in zip(keys,buttons):b.configure(bg=green if k==key else '#e4e6df',fg='white' if k==key else dark)
        title.config(text=current['title'])
        info.config(text=current['info'])
        albums['values']=[a['name'] for a in current['albums']]
        opt.configure(state='normal' if current['engine']=='caps' else 'disabled')
        albums.current(0);select_album()
    def launch(samples=False):
        args=[sys.executable,str(Path(__file__).resolve()),'edit',current['id'],str(albums.current())]
        if current['engine']=='caps' and custom.get():
            args.append('--rytmus' if rhythm.get() else '--pero' if pen.get() else '--atelier')
        if samples:args.append('--ukazky')
        subprocess.Popen(args,cwd=ROOT)
    current=None
    for key in keys:
        b=tk.Button(tabs,text=profiles[key]['author'],command=lambda k=key:choose(k),relief='flat',bd=0,padx=18,pady=8,font=('Segoe UI',11,'bold'),cursor='hand2')
        b.pack(side='left',padx=(0,6));buttons.append(b)
    albums.bind('<<ComboboxSelected>>',select_album)
    tk.Button(bar,text='Otvoriť v editore  →',command=launch,bg=green,fg='white',relief='flat',padx=18,pady=8,font=('Segoe UI',11,'bold')).pack(side='right')
    ttk.Button(bar,text='Vyskúšať na bublinách',command=lambda:launch(True)).pack(side='left')
    choose(keys[0]);root.mainloop()

def main():
    if len(sys.argv)==1:return library()
    sys.stdout.reconfigure(encoding='utf8')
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


