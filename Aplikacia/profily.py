"""Uložené parametre sadzby. Projekt a kresby znakov zostávajú samostatné."""
import json,webbrowser
from pathlib import Path
from tkinter import ttk,messagebox,simpledialog
from vektory import HOME,DEFAULT_STYLE,save
from font_import import row,label,btn

LIBRARY=HOME/'Profily'/'vlastne.json'
RECOMMENDED='MP2 Komiks · Odporúčaný'
PACKAGED=Path(__file__).with_name('mp2_profil.json')

def read():
    return json.loads(LIBRARY.read_text('utf8')) if LIBRARY.exists() else {}

def snapshot(ui):
    ui.sync()
    return dict(style={k:v.get() for k,v in ui.controls.items()},space=ui.p['space'],
                pitch=ui.p['pitch'],kern=ui.p['kern'].copy(),px=float(ui.px.get().replace(',','.')),
                advanceDelta=ui.p.get('advanceDelta',{}).copy(),salt=int(ui.salt.get()),calt=ui.calt.get())

class Presets:
    def __init__(self,ui,t):
        self.ui=ui
        f=row(t)
        label(f,'Profil')
        self.box=ttk.Combobox(f,width=29,state='readonly')
        self.box.pack(side='left',padx=3)
        self.reload()
        self.box.bind('<<ComboboxSelected>>',lambda _:self.use())
        btn(f,'Použiť',self.use)
        btn(f,'Uložiť profil…',self.store)
        btn(f,'Odstrániť',self.remove)
        btn(f,'MP2 · Odporúčaný',self.recommended)
        if (HOME/'Export'/'Odporucany'/'Porovnanie.html').is_file():
            btn(f,'Porovnať 3 strany',lambda:webbrowser.open((HOME/'Export'/'Odporucany'/'Porovnanie.html').as_uri()))
        self.status=ttk.Label(f,foreground='#10675e')
        self.status.pack(side='left',padx=6)
    def reload(self,name=''):
        self.box['values']=[RECOMMENDED]+sorted(read(),key=str.casefold)
        self.box.set(name)
    def recommended(self):
        self.box.set(RECOMMENDED)
        self.use()
    def use(self):
        name=self.box.get()
        if not name:return
        ui=self.ui
        if name==RECOMMENDED:
            if ui.p['name']!='MP2 Komiks' and not messagebox.askyesno('MP2 Komiks','Tento profil bol zmeraný pre MP2 Komiks. Použiť jeho nastavenia aj na aktuálny projekt?',parent=ui.w):return
            d=json.loads(PACKAGED.read_text('utf8'))
        else:d=read()[name]
        for k,v in ui.controls.items():v.set(d['style'][k])
        ui.space.set(d['space'])
        ui.pitch.set(d['pitch'])
        ui.p['kern']=d['kern'].copy()
        if d['advanceDelta']:ui.p['advanceDelta']=d['advanceDelta'].copy()
        else:ui.p.pop('advanceDelta',None)
        ui.kerning()
        ui.salt.set(d['salt'])
        ui.calt.set(d['calt'])
        ui.px.set(str(d['px']).replace('.',','))
        ui.profile_px=ui.px.get()
        if hasattr(ui,'text_px'):ui.text_px=ui.profile_px
        self.status.config(text='Použité')
        ui.show()
    def store(self):
        ui=self.ui
        data=snapshot(ui)
        if not (5<=data['px']<=200 and 0<data['space']<=5000 and 200<=data['pitch']<=5000 and data['salt']>=0):
            raise ValueError('Skontrolujte veľkosť, riadkovanie a medzery.')
        name=simpledialog.askstring('Uložiť profil','Názov profilu',parent=ui.w)
        if not name or not name.strip():return
        name=name.strip()
        if name.casefold()==RECOMMENDED.casefold():raise ValueError('Pre vlastnú kópiu vyberte iný názov.')
        profiles=read()
        if name in profiles and not messagebox.askyesno('Uložiť profil','Prepísať profil „'+name+'“?',parent=ui.w):return
        profiles[name]=data
        save(profiles,LIBRARY)
        self.reload(name)
        self.status.config(text='Uložené')
    def remove(self):
        name=self.box.get()
        if name==RECOMMENDED or not name:raise ValueError('Vyberte vlastný profil.')
        if messagebox.askyesno('Odstrániť','Odstrániť profil „'+name+'“?',parent=self.ui.w):
            profiles=read()
            profiles.pop(name,None)
            save(profiles,LIBRARY)
            self.reload()
            self.status.config(text='Odstránené')
