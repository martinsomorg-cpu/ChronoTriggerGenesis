"""Grava o placar de um juiz para a trava.  grava(pasta do jogo, nome, {item: [passou, "o que deu"]}): fica preso a ROM que esta em out/rom.bin."""
import hashlib, json
from pathlib import Path


def grava(jogo, nome, itens, rom=None):
    O = Path(jogo) / "out"; (O / "placar").mkdir(parents=True, exist_ok=True)
    (O / "placar" / f"{nome}.json").write_text(json.dumps({"rom": hashlib.sha1(Path(rom or O / "rom.bin").read_bytes()).hexdigest(), "itens": {str(k): [bool(a), str(b)] for k, (a, b) in itens.items()}}, ensure_ascii=False), "utf8")
    print("placar", nome, sum(bool(a) for a, _ in itens.values()), "de", len(itens))
