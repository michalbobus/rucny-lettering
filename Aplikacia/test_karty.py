"""Kontrola hlavného okna bez ukladania údajov do používateľských projektov."""
from pathlib import Path
from unittest.mock import patch
import tkinter as tk
from tkinter import ttk
import sys
import app,okno,font_editor

def walk(parent):
    for w in parent.winfo_children():
        yield w
        yield from walk(w)

def verify():
    errors=[]
    instances=[]
    original=font_editor.Studio
    def factory(*args,**kwargs):
        studio=original(*args,**kwargs)
        instances.append(studio)
        return studio
    def create():
        root=okno.create_window()
        root.attributes('-alpha',0)
        root.report_callback_exception=lambda t,e,b:errors.append(e)
        return root
    def test(root):
        root.update()
        buttons={w.cget('text'):w for w in walk(root) if isinstance(w,tk.Button)}
        writing=next(w for w in walk(root) if isinstance(w,tk.Text))
        album=next(w for w in walk(root) if isinstance(w,ttk.Combobox))
        if len(album['values'])>1:
            album.current(1)
            album.event_generate('<<ComboboxSelected>>')
        chosen=album.get()
        writing.insert('end',' Skúška zmien.')
        txt=writing.get('1.0','end-1c')
        buttons['Vektorové fonty'].invoke()
        root.update()
        studio=instances[0]
        assert studio.w is root and studio.tabs.winfo_ismapped()
        assert not any(isinstance(w,tk.Toplevel) for w in walk(root))
        studio.controls['weight'].set(19)
        studio.text.insert('end',' TEST')
        studio.tabs.select(1)
        root.update()
        for i in range(4):
            buttons['Ručný lettering'].invoke()
            root.update()
            assert writing.winfo_ismapped() and not studio.tabs.winfo_ismapped()
            assert album.get()==chosen and writing.get('1.0','end-1c')==txt
            buttons['Vektorové fonty'].invoke()
            root.update()
            assert studio.tabs.index('current')==1 and studio.controls['weight'].get()==19
            assert studio.text.get('1.0','end-1c').endswith(' TEST')
        assert len(instances)==1 and studio.changed()
        assert root.bind('<Control-Key-1>') and root.bind('<Control-Key-2>')
        with patch.object(studio,'store') as store:
            root.focus_force()
            root.update()
            root.event_generate('<Control-Key-1>')
            root.update()
            assert not studio.tabs.winfo_ismapped()
            root.event_generate('<Control-s>')
            assert not store.called
            root.event_generate('<Control-Key-2>')
            root.update()
            assert studio.tabs.winfo_ismapped()
            root.event_generate('<Control-s>')
            store.assert_called_once()
        with patch.object(app.messagebox,'askyesno',return_value=False) as prompt:
            buttons['Ručný lettering'].invoke()
            root.tk.call(root.protocol('WM_DELETE_WINDOW'))
            assert root.winfo_exists() and prompt.called
        if sys.platform=='win32' and (app.ROOT.parent/'Ručný lettering.lnk').exists():
            import win32gui as g
            from win32com.shell import shell,shellcon
            from win32com.propsys import propsys,pscon
            link=app.ROOT.parent/'Ručný lettering.lnk'
            props=propsys.SHGetPropertyStoreFromParsingName(str(link),None,shellcon.GPS_DEFAULT,propsys.IID_IPropertyStore)
            assert shell.GetCurrentProcessExplicitAppUserModelID()==props.GetValue(pscon.PKEY_AppUserModel_ID).GetValue()==okno.APP_ID
            h=g.GetParent(root.winfo_id())
            print('Windows',okno.APP_ID)
            for k in (0,1):
                icon=g.SendMessage(h,0x7f,k,0)
                assert icon
                _,_,_,mask,color=g.GetIconInfo(icon)
                print('WM_GETICON',k,g.GetObject(color).bmWidth)
                g.DeleteObject(mask)
                g.DeleteObject(color)
        root.destroy()
        assert not errors,errors
        print('Karty, zmeny, skratky, zatvorenie OK')
    with patch.object(app,'create_window',create),patch.object(tk.Tk,'mainloop',test),patch.object(font_editor,'Studio',factory):
        app.library()

if __name__=='__main__':verify()
