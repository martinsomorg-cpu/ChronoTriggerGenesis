"""As imagens de duas versoes da ROM, no mesmo passeio: cada imagem da nova tem de existir na antiga (na mesma hora ou alguns quadros antes ou depois, com a camera ate 4 pontos adiante ou atras: as duas nao perdem
as mesmas imagens). Uma copia feita na hora errada aparece como uma imagem com muitas celulas que a outra nunca mostrou.
python -B testes/juiz_igual.py ANTIGA NOVA CASOS.json PASTA      nomes em out/ (.bin e .txt); CASOS: [[cena, x, y, historia, "RIGHT+B" ou "-"], ...]; PASTA/igual.json e as piores em PASTA/*.png (antiga | nova)"""
import sys, os, json, subprocess; from pathlib import Path; import numpy as np
J = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(J / "ferramentas"), str(J / "testes")]; ANTES, Q = 30, 100
if len(sys.argv) > 5:
    rom, casos, P, k, K = sys.argv[1], json.loads(Path(sys.argv[2]).read_text()), Path(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
    from pula import *
    import testar as t, ctypes as C
    core.retro_set_controller_port_device(0, 0x201); S = simb; ate_o_quarto(); core.retro_serialize_size.restype = C.c_size_t; tam = core.retro_serialize_size(); limpo = C.create_string_buffer(tam); core.retro_serialize(limpo, C.c_size_t(tam))
    for i in range(k, len(casos), K):
        c, x, y, h, b = casos[i]; core.retro_unserialize(limpo, C.c_size_t(tam)); poke8(S["mem"], h); entra(c, x, y, 0); roda(ANTES); b = [] if b == "-" else b.split("+"); f = []
        if var("cena_atual") != c: continue
        for _ in range(Q): roda(1, *b); f.append(np.asarray(t.foto().convert("RGB").crop((0, 0, 256, 224)), np.uint8) >> 3 if var("cena_atual") == c and not u8(S["em_batalha"]) else np.zeros((224, 256, 3), np.uint8))
        f = np.stack(f).astype(np.uint16); np.save(P / f"{i}_{rom}.npy", f[..., 0] | f[..., 1] << 5 | f[..., 2] << 10)
    sys.stdout.flush(); os._exit(0)
A, B, L, P = sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4]).resolve(); P.mkdir(parents=True, exist_ok=True); casos = json.loads(Path(L).read_text())
def cel(d): return int(d[:d.shape[0] // 8 * 8, :d.shape[1] // 8 * 8].reshape(d.shape[0] // 8, 8, d.shape[1] // 8, 8).any((1, 3)).sum())
def compara(i):
    if not all((P / f"{i}_{r}.npy").exists() for r in (A, B)): return None
    a, b = (np.load(P / f"{i}_{r}.npy") for r in (A, B)); bt = casos[i][4]; v = range(-4, 5); des = [(0, 0)] + ([(s, 0) for s in v if s] if "LEFT" in bt or "RIGHT" in bt else [(0, s) for s in v if s] if bt != "-" else []); R = []
    for k in range(Q):
        if k and (b[k] == b[k - 1]).all(): R.append((R[-1][0], k)); continue
        m = 9999
        for j in sorted(range(max(0, k - 7), min(Q, k + 8)), key=lambda j: abs(j - k)):
            for dx, dy in des:
                u = a[j][8 + dy:216 + dy, 8 + dx:248 + dx]; w = b[k][8:216, 8:248]
                n = cel(u != w)
                if n < m: m = n; q = j
            if m <= 2: break
        R.append((m, k))
    pior = max(R); from PIL import Image
    if pior[0] > 60:
        f = lambda z: np.stack([(z & 31) << 3, (z >> 5 & 31) << 3, (z >> 10) << 3], -1).astype(np.uint8); Image.fromarray(np.hstack([f(a[min(pior[1], Q - 1)]), f(b[pior[1]])])).save(P / f"pior_{casos[i][0]}_{i}.png")
    [(P / f"{i}_{r}.npy").unlink() for r in (A, B)]
    return casos[i] + [pior[0], pior[1], sum(m > 60 for m, _ in R)]
if __name__ == "__main__":
    from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
    def vai(z): r, k = z; subprocess.run([sys.executable, "-B", __file__, r, L, str(P), str(k), "4"], cwd=J, env={**os.environ, "CTMD_ROM": str(J / f"out/{r}.bin"), "CTMD_SIMB": str(J / f"out/{r}.txt")}, capture_output=True)
    with ThreadPoolExecutor(8) as ex: list(ex.map(vai, [(r, k) for r in (A, B) for k in range(4)]))
    with ProcessPoolExecutor(8) as ex: T = sorted((q for q in ex.map(compara, range(len(casos))) if q), key=lambda q: -q[5])
    (P / "igual.json").write_text(json.dumps(T)); print(len(casos), "casos,", len(T), "medidos;", sum(q[5] <= 60 for q in T), "sem imagem estranha; piores [cena x y historia botao celulas quadro quantas]:", T[:25])
