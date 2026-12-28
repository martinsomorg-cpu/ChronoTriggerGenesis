"""Quanto cada cena convertida perde para o melhor que o Mega Drive faria com o mesmo numero de cores. Nao precisa de emulador.
python testes/juiz_imagem.py [pasta do jogo] [cenas]      le out/cores_N.png (esquerda = SNES pela regra da ROM, direita = a nossa) e escreve out/juiz_imagem.txt e out/placar/imagem.json
 As contas e o porque do limite: ferramentas/perda.py"""
import glob, hashlib, json, os, re, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
P = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent); sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ferramentas"))
from perda import VE, mede as conta


def mede(f):
    a = np.asarray(Image.open(f).convert("RGB")); w = a.shape[1] // 2; e, l, d = conta(a[:, :w], a[:, w:2 * w]); return int(re.findall(r"cores_(\d+)", f)[0]), e, l, d, e - l


if __name__ == "__main__":
    so = {int(x) for x in sys.argv[2:]}; F = [f for f in glob.glob(str(P / "out/cores_*.png")) if re.search(r"cores_\d+\.png$", f) and (not so or int(re.findall(r"(\d+)\.png", f)[0]) in so)]
    with ProcessPoolExecutor(int(os.environ.get("CTMD_PROCESSOS", 4))) as p: R = sorted(p.map(mede, F))
    passa = lambda r: r[4] <= VE and r[3] <= r[2] + VE
    t = [f"cena {n}: erro {e:.1f}, limite {l:.1f}, de longe {d:.1f} | {'passa' if passa((n, e, l, d, k)) else 'REPROVADA'}" for n, e, l, d, k in sorted(R, key=lambda r: -max(r[4], r[3] - r[2]))]
    (P / "out/juiz_imagem.txt").write_text("\n".join(t) + "\n", "utf8"); rom = P / "out/rom.bin"
    if not so and rom.exists():
        (P / "out/placar").mkdir(exist_ok=True); json.dump({"rom": hashlib.sha1(rom.read_bytes()).hexdigest(), "itens": {str(r[0]): [bool(passa(r)), f"erro {r[1]:.1f}, limite {r[2]:.1f}, de longe {r[3]:.1f}"] for r in R}}, open(P / "out/placar/imagem.json", "w"))
    if not R: print("nenhuma cena com a conta do conversor nesta pasta (out/perda*): nada a comparar"); sys.exit(0)
    k = np.array([r[4] for r in R]); print(f"{len(R)} cenas | passam {sum(map(passa, R))} | acima do limite: metade ate {np.median(k):.1f}, 90% ate {np.percentile(k, 90):.1f}, pior {k.max():.1f}"); print("\n".join(t[:12]))
