"""Refaz todos os dados do modo 7 so com a ROM do SNES (e os saves de teste) e compila.  python gera_tudo.py [--sem-rom] [--de PASSO]
Cada linha de PASSOS roda depois da anterior; os da mesma linha rodam juntos (no maximo 4).  No fim diz que arquivos de fora foram lidos (tem de ser so a ROM original) em out/gera_tudo.txt.
As duas musicas e o efeito 64 sao do conversor de som do jogo: musica_27 e som_064 vem prontas de jogo/res; musica_44 sai de som/jogo (python ferramentas/receita.py 44 200)."""
import os, shutil, subprocess, sys, time
from pathlib import Path
M7 = Path(__file__).resolve().parent.parent; F = M7/"ferramentas"; D = M7/"dados"; D.mkdir(exist_ok=True); (M7/"out").mkdir(exist_ok=True)
PASSOS = [["pista", "ceu"], ["marcas"], ["motos"], ["giro_tex"], ["faixa", "objeto", "tunel", "casco"], ["apaga_cores"], ["som"],
          ["filme --final", "filme 26 3200 80", "filme_extra 2A 15800 63", "relogio_grava"],            # gravacoes do SNES: o conversor de filmes so le daqui
          ["telas_snes 07", "telas_snes 2D", "telas_snes 23"], ["telas_snes 161", "telas_snes 261", "telas_snes 361"], ["telas_snes 461", "telas_snes 561"],      # as telas que nao sao modo 7 (07, 23, 2D e as cinco paginas da 61)
          ["filme --final 2A", "filme --final 2B", "filme --final 2E", "relogio"], ["filme_md 26 2A 2B 2E 07 2D 23 161 261 361 461 561", "gate_grava"], ["filme_md 07 2D 23 161 261 361 461 561"], ["gate9b"]]
COPIAS = (("jogo/res/musica_27.xgc", "musica_27.xgc"), ("jogo/res/efeitos/064.bin", "som_064.bin"), ("modo7/som/jogo/res/musica_44.xgc", "musica_44.xgc"))
if __name__ == "__main__":
    lidos = M7/"out/lidos.txt"; lidos.write_text(""); L = []; t0 = time.time(); de = sys.argv[sys.argv.index("--de") + 1] if "--de" in sys.argv else None; RZ = Path(os.environ.get("CTMD_RAIZ", M7.parent))
    for o, d in COPIAS:
        if (RZ/o).exists(): shutil.copyfile(RZ/o, D/d)       # so para a ROM de bancada do Mode 7
    for linha in PASSOS:
        if de and not any(p.split()[0] == de for p in linha): continue
        de = None; P = []
        for p in linha:
            n, *a = p.split(); g = open(M7/f"out/gera_{p.replace(' ', '_')}.txt", "w+", encoding="utf-8"); P.append((p, time.time(), g, subprocess.Popen([sys.executable, str(F/f"{n}.py"), *a], env={**os.environ, "M7_LIDOS": str(lidos), "PYTHONIOENCODING": "utf-8"}, stdout=g, stderr=subprocess.STDOUT)))
        for p, t, g, q in P:
            q.wait(); L.append(f"{p}: {'ok' if not q.returncode else 'FALHOU'} em {time.time() - t:.0f} s"); print(L[-1], flush=True)
            if q.returncode: g.seek(0); print(g.read()[-1500:]); [k.kill() for _, _, _, k in P]; sys.exit(1)
    fora = sorted({l for l in lidos.read_text(encoding="utf-8").splitlines() if l}); L.append("lidos de fora da bancada: " + (", ".join(fora) or "nada"))
    if "--sem-rom" not in sys.argv: r = subprocess.run(["bash", str(M7/"monta.sh").replace("\\", "/")], capture_output=True, text=True); L.append("ROM: " + r.stdout.strip())
    L.append(f"total {time.time() - t0:.0f} s"); (M7/"out/gera_tudo.txt").write_text("\n".join(L) + "\n", encoding="utf-8"); print("\n".join(L[-3:]))
