import tempfile, json
from unittest.mock import patch
from font_editor import *
import profily
import porovnanie

def check():
    root=tk.Tk()
    root.withdraw()
    ui=Studio(root)
    ui.w.withdraw()
    root.update()
    with tempfile.TemporaryDirectory() as d:
        profily.LIBRARY=Path(d)/'Profily'/'test.json'
        ui.presets.recommended()
        assert ui.px.get()=='15,67' and ui.views[1].bbox('all'),ui.info.get()
        assert ui.controls['weight'].get()==5 and ui.p['advanceDelta']['I']==-45
        applied=build(ui.p)
        ttf=(OUT/'Odporucany'/'MP2-Komiks-Odporucany.ttf').read_bytes()
        for s in ['KŔDEĽ ŠŤASTNÝCH', 'THEY WERE ALL DEAD.', 'AA ĽĎŤ 123?!']:
            assert shape(ttf,s,calt=False)==shape(applied,s,calt=False)
            assert preview(ttf,s,15.67).tobytes()==preview(applied,s,15.67).tobytes()
        ui.scene.set('MP2 · Intro')
        ui.show()
        assert ui.px.get()=='15,67' and len(ui.views[1].find_all())==3,ui.info.get()
        ui.controls['weight'].set(9)
        with patch.object(profily.simpledialog,'askstring',return_value='Test Ž'):
            ui.presets.store()
        ui.restore()
        ui.sync()
        assert 'advanceDelta' not in ui.p
        ui.presets.box.set('Test Ž')
        ui.presets.use()
        assert ui.controls['weight'].get()==9 and ui.p['advanceDelta']['I']==-45
        with patch.object(messagebox,'askyesno',return_value=True):ui.presets.remove()
        assert profily.read()=={}
        print('OK',ui.info.get())
    ui.w.destroy()
    root.destroy()
if __name__=='__main__':check()
