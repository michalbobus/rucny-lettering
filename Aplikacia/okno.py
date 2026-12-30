"""Spoločná identita okien knižnice, fontov a editora strán vo Windows."""
import sys
import tkinter as tk
from pathlib import Path

APP_ID='Lettering.Studio.RucnyLettering'
START=Path(__file__).resolve().parent/'Start'

def create_window(parent=None):
    if sys.platform=='win32':
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(ctypes.c_wchar_p(APP_ID))
    window=tk.Tk() if parent is None else tk.Toplevel(parent)
    icon=START/'Lettering.ico'
    if sys.platform!='win32' or not icon.exists():return window
    window.iconbitmap(default=str(icon))
    window.iconbitmap(str(icon))
    _native_icons(window,icon)
    return window

def _native_icons(window,icon):
    import ctypes
    from ctypes import wintypes as wt
    user=ctypes.WinDLL('user32',use_last_error=True)
    user.GetParent.argtypes=[wt.HWND]
    user.GetParent.restype=wt.HWND
    user.LoadImageW.argtypes=[wt.HINSTANCE,wt.LPCWSTR,wt.UINT,ctypes.c_int,ctypes.c_int,wt.UINT]
    user.LoadImageW.restype=wt.HANDLE
    user.SendMessageW.argtypes=[wt.HWND,wt.UINT,wt.WPARAM,wt.LPARAM]
    user.SendMessageW.restype=ctypes.c_ssize_t
    user.DestroyIcon.argtypes=[wt.HICON]
    handles=[]
    # SM_CXSMICON, SM_CXICON. Tk wraps its drawing area in a native top-level window.
    for metric in (49,11):
        size=user.GetSystemMetrics(metric)
        handles.append(user.LoadImageW(None,str(icon),1,size,size,0x0010))
    def apply(event=None):
        if event is not None and event.widget!=window:return
        hwnd=user.GetParent(window.winfo_id())
        if hwnd:
            for kind,handle in enumerate(handles):
                if handle:user.SendMessageW(hwnd,0x0080,kind,handle)
    def release(event):
        if event.widget==window:
            for handle in handles:
                if handle:user.DestroyIcon(handle)
            handles.clear()
    window.bind('<Map>',apply,add='+')
    window.bind('<Destroy>',release,add='+')
    apply()
