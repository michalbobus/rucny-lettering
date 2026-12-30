"""Dve plochy s rovnakou mierkou a posunom. Ľavá strana zostáva referenciou."""
from vektory import *
from PIL import ImageTk
import tkinter as tk

SCENES={
    'MP2 · Intro':(1,(51,279,236,327),(66,290),'THEY WERE ALL DEAD.\nLOVE KILLS.'),
    'MP2 · Nemocnica':(2,(29,45,378,126),(49,57),"THE HOSPITAL BED WASN'T THE BEGINNING.\nIT WAS PAST THE POINT OF NO RETURN, THE\nFATAL CHOICE ALREADY MADE. AND IT\nWOULD GET WORSE BEFORE THE END."),
    'MP2 · Druhý sen':(3,(81,206,366,275),(96,219),"OR DO YOU CRAWL OUT, HELP YOUR\nLOVED ONES, MAKE SURE THE FIRE\nDOESN'T SPREAD, TRY TO FIX IT?")
}

def wrapped(data,text,limit):
    """Lom podľa pôvodného fontu, rovnaké riadky aj pri zmene šírky."""
    rows=[]
    for line in text.split('\n'):
        start=0
        for space in re.finditer(r' +\S+',line):
            part=line[start:space.end()]
            if space.start()>start and sum(g[1] for g in shape(data,part))>limit:
                rows.append(line[start:space.start()])
                start=space.start()+len(space.group())-len(space.group().lstrip())
        rows.append(line[start:])
    return '\n'.join(rows)

def compare(ui,data,txt,px,features):
    scene=ui.scene.get()
    zoom=int(ui.zoom.get())
    width=max(420,ui.views[0].winfo_width())
    ui.photos=[]
    for c in ui.views:c.delete('all')
    if scene in SCENES:
        num,(l,t,r,b),(x,y),txt=SCENES[scene]
        src=OUT/'Bubliny'/f'{num}-Original.png'
        if not src.is_file():raise ValueError('Chýba originál '+str(src))
        if getattr(ui,'bg_number',0)!=num:
            page=tk.PhotoImage(file=str(src),master=ui.w)
            crop=tk.PhotoImage(master=ui.w)
            crop.tk.call(str(crop),'copy',str(page),'-from',l,t,r,b)
            ui.bg_crop=crop
            ui.bg_number=num
        bg=ui.bg_crop.zoom(zoom)
        ui.photos.append(bg)
        for c in ui.views:c.create_image(10,12,image=bg,anchor='nw')
        left,right=ui.views
        right.create_rectangle(10+5*zoom,12+5*zoom,10+(r-l-5)*zoom,12+(b-t-5)*zoom,fill='#a5aead',outline='')
        mask=preview(data,txt,px,aligned=True,**features)
        ink=Image.new('RGBA',mask.size,(7,9,10,255))
        ink.putalpha(mask.point(lambda a:255-a))
        ui.proof=ImageTk.PhotoImage(ink.resize((mask.width*zoom,mask.height*zoom),Image.Resampling.NEAREST))
        right.create_image(10+round((x-l-.4*px)*zoom),12+round((y-t+10.4-1.25*px)*zoom),anchor='nw',image=ui.proof)
        ui.titles[0].config(text='ORIGINÁL   /   textúra Max Payne 2')
        ui.note.config(text='Odporúčaný profil MP2 používa 15,67 px / em.')
    else:
        base=ui.original
        if set(base['glyphs'])!=set(ui.p['glyphs']) or not base['glyphs']:
            base=dict(ui.p,**{k:ui.original[k] for k in ('pitch','space','kern')})
            base.pop('style',None)
            base.pop('advanceDelta',None)
            base.pop('exact_pitch',None)
            ref=build(base)
        else:
            if ui.base_data is None:ui.base_data=build(base)
            ref=ui.base_data
        txt=wrapped(ref,txt,max(1000,1000*(width-30-.8*px)/px))
        for c,source in zip(ui.views,(ref,data)):
            im=preview(source,txt,px,aligned=True,**features)
            if zoom>1:
                if im.width*im.height*zoom*zoom>18000000:raise ValueError('Zmenšite zväčšenie.')
                im=im.resize((im.width*zoom,im.height*zoom),Image.Resampling.NEAREST)
            ui.proof=ImageTk.PhotoImage(im)
            ui.photos.append(ui.proof)
            c.create_image(10,12,anchor='nw',image=ui.proof)
        ui.titles[0].config(text='ORIGINÁL   /   základné parametre')
        ui.note.config(text='Rovnaké zalomenie na oboch stranách.')
    ui.titles[1].config(text=f'UPRAVENÉ   /   {px:g} px   ·   {zoom}×')
    bounds=[c.bbox('all') for c in ui.views]
    rect=(min(0,*[a[0] for a in bounds]),min(0,*[a[1] for a in bounds]),
          max(a[2] for a in bounds)+10,max(a[3] for a in bounds)+12)
    for c in ui.views:c.configure(scrollregion=rect)
    return txt
