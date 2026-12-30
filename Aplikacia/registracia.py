"""Vytvorí zhodné odkazy v priečinku aplikácie a v ponuke Štart aktuálneho používateľa."""
from pathlib import Path
import os
import pythoncom
from win32com.propsys import propsys, pscon
from win32com.shell import shell, shellcon
from okno import APP_ID, START

ROOT = START.parent.parent
EXE = START / 'Lettering.exe'
ICON = START / 'Lettering.ico'
NAME = 'Ručný lettering.lnk'

def shortcut(path):
    link = pythoncom.CoCreateInstance(shell.CLSID_ShellLink, None,
                                      pythoncom.CLSCTX_INPROC_SERVER, shell.IID_IShellLink)
    persist = link.QueryInterface(pythoncom.IID_IPersistFile)
    event = shellcon.SHCNE_CREATE
    if path.exists():
        persist.Load(str(path), 2)  # STGM_READWRITE
        if Path(link.GetPath(0)[0]) != EXE:
            raise FileExistsError(f'Odkaz patrí inému programu: {path}')
        event = shellcon.SHCNE_UPDATEITEM
    link.SetPath(str(EXE))
    link.SetWorkingDirectory(str(ROOT))
    link.SetDescription('Ručný lettering a vektorové fonty')
    link.SetIconLocation(str(ICON), 0)
    props = link.QueryInterface(propsys.IID_IPropertyStore)
    props.SetValue(pscon.PKEY_AppUserModel_ID, propsys.PROPVARIANTType(APP_ID, pythoncom.VT_LPWSTR))
    props.Commit()
    persist.Save(str(path), 1)
    os.utime(path, None)
    shell.SHChangeNotify(event, shellcon.SHCNF_PATHW, str(path), None)
    print(path)

def register():
    for file in (EXE, ICON, START / 'Lettering.VisualElementsManifest.xml',
                 START / 'LetteringSmall.png', START / 'LetteringMedium.png'):
        if not file.is_file():
            raise FileNotFoundError(file)
    programs = Path(shell.SHGetFolderPath(0, shellcon.CSIDL_PROGRAMS, None, 0))
    shortcut(ROOT / NAME)
    shortcut(programs / NAME)

if __name__ == '__main__':
    register()
