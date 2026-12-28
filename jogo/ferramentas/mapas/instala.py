"""Os 8 mapas-mundi, o Select, o seletor de epocas e a vista em perspectiva: tudo sai da ROM do jogo que esta em dados_privados/.
uso: python instala.py [pasta do jogo] -> src/mundo_rom.s, src/mundo_dados.s, src/mundo_dados.h e out/mundo/*.bin (sao do jogo: nunca vao para o GitHub)"""
import os, re, subprocess, sys
from pathlib import Path
AQ = Path(__file__).resolve().parent


def instala(jogo):
    jogo = Path(jogo).resolve(); amb = dict(os.environ, JOGO=str(jogo), BANCA=str(jogo), OUT_REGRAS=str(jogo / "out/regras_mapa")); (jogo / "out").mkdir(exist_ok=True)
    for p in (["mundo_regras.py"], ["mundo_jogo.py", str(jogo)]):
        r = subprocess.run([sys.executable, str(AQ / p[0]), *p[1:]], env=amb, capture_output=True, text=True, encoding="utf8", errors="replace")
        (jogo / f"out/{p[0][:-3]}.txt").write_text(r.stdout + r.stderr, "utf8")
        if r.returncode: sys.exit(f"mapas: {p[0]} parou\n" + (r.stdout + r.stderr)[-1500:])
    banco = int(re.search(r"#define MUNDO_BANCO (\d+)", (jogo / "src/mundo_dados.h").read_text("utf8"))[1]); f = jogo / "src/mundo_rom.s"      # o motor traduzido mora no banco dos mapas, fora da parte fixa
    s = f.read_text("latin1"); s = re.sub(r"^\t(\.text|\.section\t\.rodata.*)$", f'\t.section .banco{banco}c,"ax"', s, flags=re.M); f.write_text(s, "latin1", newline="\n")
    print("mapas-mundi:", (jogo / "out/mundo_jogo.txt").read_text("utf8").strip().splitlines()[-1])


if __name__ == "__main__": instala(sys.argv[1] if len(sys.argv) > 1 else AQ.parent.parent)
