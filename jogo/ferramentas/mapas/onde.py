"""Onde esta cada coisa.  J: a pasta do jogo (com ferramentas/ e dados_privados/); AQ: esta pasta, com as escolhas (dados/); OUT: rascunho"""
import os,sys
from pathlib import Path
AQ=Path(__file__).resolve().parent
J=Path(os.environ["JOGO"]) if "JOGO" in os.environ else AQ.parent.parent if AQ.parent.name=="ferramentas" else AQ.parent.parent/"jogo_auditoria"
AQ,J=AQ.as_posix(),J.resolve().as_posix(); sys.dont_write_bytecode=True
for p in (J+"/ferramentas",AQ):
    if p in sys.path: sys.path.remove(p)
    sys.path.insert(0,p)
