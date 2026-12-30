"""Vstup pre Spustit.cmd aj pôvodné príkazy python app.py."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent/'Aplikacia'))
from Aplikacia.app import *

if __name__=='__main__':
    sys.exit(main())
