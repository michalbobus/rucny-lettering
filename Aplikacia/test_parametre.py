import tempfile
from unittest.mock import patch
from font_editor import *
from porovnanie import SCENES

def verify():
    root=tk.Tk()
    root.withdraw()
    ui=Studio(root)
    ui.w.withdraw()
    root.update()
    ui.show()
    assert ui.proof and not ui.changed(),ui.info.get()
    baseline=build(ui.p)
    pixels=preview(baseline,'Á A Í Ó Ž B O 8',90)
    mass=lambda im:int((255-np.asarray(im)).sum())
    base=mass(pixels)
    original=copy.deepcopy(ui.p['glyphs'])
    for w in (-40,-15,15,40):
        ui.controls['weight'].set(w)
        ui.show()
        assert ui.views[1].bbox('all'),ui.info.get()
        data=build(ui.p)
        actual=mass(preview(data,'Á A Í Ó Ž B O 8',90))
        assert (actual-base)*w>0
        font=TTFont(io.BytesIO(data))
        for ch,n in zip('ABOÍ8',[2,3,2,2,3]):
            assert font['glyf'][key(ch)].numberOfContours==n
        print('weight',w,'ink',round(actual/base,3))
    for ch,v in dict(weight=14,width=91,slant=6,tracking=12).items():ui.controls[ch].set(v)
    ui.pitch.set(1220);ui.space.set(350)
    ui.pair.set('AV');ui.adjust.set(-52);ui.setpair()
    assert ui.changed() and ui.p['glyphs']==original
    for scene in SCENES:
        ui.scene.set(scene)
        ui.zoom.set(2)
        ui.show()
        assert ui.px.get()=='15,6' and ui.views[0].bbox('all') and len(ui.views[1].find_all())==3,ui.info.get()
        print(scene,ui.views[1].bbox('all'))
    ui.scene.set('Vlastný text')
    assert ui.px.get()=='32'
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'test.json'
        with patch.object(filedialog,'asksaveasfilename',return_value=str(path)):ui.store(True)
        ui.reset(path)
        assert not ui.changed()
        assert ui.controls['weight'].get()==14 and ui.controls['tracking'].get()==12
        ui.show()
        file=Path(tmp)/'uprava.ttf'
        with patch.object(filedialog,'asksaveasfilename',return_value=str(file)):ui.export()
        data=file.read_bytes()
        assert shape(data,'AV',kern=True)[0][1]-shape(data,'AV',kern=False)[0][1]==-47
        assert shape(data,'AAA')[0][0]!=shape(data,'AAA')[1][0]
        assert preview(data,'Á A Í Ó Ž B O 8',90).tobytes()==preview(build(ui.p),'Á A Í Ó Ž B O 8',90).tobytes()
        ui.restore()
        ui.show()
        assert preview(build(ui.p),'Á A Í Ó Ž B O 8',90).tobytes()==pixels.tobytes()
        assert ui.p['glyphs']==original
    ui.w.destroy()
    root.destroy()
    print('OK')
if __name__=='__main__':verify()
