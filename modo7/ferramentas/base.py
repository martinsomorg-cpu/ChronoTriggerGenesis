"""Caminhos da bancada: usa as ferramentas que ja existem em jogo/ferramentas."""
import sys
from pathlib import Path
M7 = Path(__file__).resolve().parent.parent
import os
RAIZ = Path(os.environ.get("CTMD_RAIZ", M7.parent))   # pasta do projeto (ferramentas do jogo e a ROM original)
sys.path.insert(0, str(RAIZ / "jogo/ferramentas"))
OUT = M7 / "out"
SAVES = RAIZ / "referencia/saves"
import os
if os.environ.get("M7_LIDOS"):                      # gera_tudo.py: anota todo arquivo de dados lido fora da bancada
    def _olha(ev, a):
        if ev == "open" and isinstance(a[0], (str, bytes)) and not (isinstance(a[1], str) and set(a[1]) & set("wax")):
            p = os.path.abspath(os.fsdecode(a[0])).replace("\\", "/"); f = p.lower()
            if "ctmd" in f and not f.startswith(str(M7).replace("\\", "/").lower() + "/") and not f.endswith((".py", ".pyc", ".dll", ".pyd")): _ja.add(p) if p in _ja else (_ja.add(p), os.write(_fd, (p + "\n").encode()))
    _ja = set(); _fd = os.open(os.environ["M7_LIDOS"], os.O_WRONLY | os.O_APPEND); sys.addaudithook(_olha)
