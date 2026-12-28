"""Onde estao a ROM do usuario e o conversor de partitura do SGDK."""
import os
from pathlib import Path
R = Path(__file__).resolve().parents[2]
ROM = str(R / "dados_privados/rom.sfc")
_g = [Path(p) for p in (os.environ.get("GDK"), R / "ferramentas/SGDK-2.11", R.parent / "ferramentas/SGDK-2.11") if p]
XGM2TOOL = str(next((g / "bin/xgm2tool.jar" for g in _g if (g / "bin/xgm2tool.jar").exists()), "xgm2tool.jar"))
