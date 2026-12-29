"""Kontrola mapovania kurzora a nezmeneného atramentu."""
from app import renderer,profiles
from pisanie import stops

def test():
    text='\n  Išli sme…\n\nČaj či káva?  \n'
    for key,p in profiles.items():
        modes=[(None,False,False)]
        if p['engine']=='caps':
            modes.extend((i,ink,rhythm) for i in range(len(p['albums']))
                         for ink,rhythm in [(False,False),(True,False),(True,True)])
        for params in modes:
            draw=renderer(p,*params)
            pos=[]
            im=draw(text,29,30,42,'left',positions=pos)
            raw=draw(text,29,30,42,'left')
            assert im.size==raw.size and im.tobytes()==raw.tobytes()
            assert len(pos)==len(text.split('\n'))
            for line,(_,spans) in zip(text.split('\n'),pos):
                coords=stops(line,spans,key!='craig')
                assert len(coords)==len(line)+1
                assert coords==sorted(coords),(key,params,coords)
        print(key,len(modes),'OK',flush=True)

if __name__=='__main__':test()
