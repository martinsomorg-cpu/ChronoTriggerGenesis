"""Roda a ROM da bancada no Genesis Plus GX, com as ferramentas do jogo (testar.py). from md import *"""
import base, os
from base import *
os.environ.setdefault("CTMD_ROM", str(OUT/"rom.bin")); os.environ.setdefault("CTMD_SIMB", str(OUT/"symbol.txt"))
from testar import *
