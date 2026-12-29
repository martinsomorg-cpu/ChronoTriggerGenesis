"""As musicas do cartucho contra o SNES, do jeito que se ouve. python testes/juiz_ouvido.py ROM.bin SIMB.txt PASTA segundos [musicas...]
Para cada musica, em faixas de 1/3 de oitava a cada 10 ms (efeitos_md.carater): forca (dB de diferenca media), falta/sobra de agudo (4 kHz para cima), tom a mais (o SNES sopra e o nosso apita) e
chiado a mais (o SNES canta e o nosso chia). A media geral esconde apito e chiado: por isso saem separados. Resultado em PASTA/notas.json; sons em PASTA/NN_s.npy e NN_m.npy (32 kHz)"""
import sys, os, json, subprocess, numpy as np; from pathlib import Path
J = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(J / "ferramentas"), str(J / "ferramentas/som"), str(J / "testes")]
def grava(P, seg, L):
    import testar as t
    t.roda(120, 'B'); t.roda(30); at = 1
    for n in L:
        while at < n: t.roda(3, 'RIGHT'); t.roda(3); at += 1
        t.est['grava'] = False; t.roda(3, 'B'); t.roda(20); t.audio.clear(); t.est['grava'] = True; t.roda(3, 'A'); t.roda(int(seg * 60) + 30); x = np.frombuffer(bytes(t.audio), np.int16).reshape(-1, 2).astype(float).mean(1); f = 44100
        np.save(f"{P}/{n:02d}_m.npy", np.interp(np.arange(int(len(x) * 32000 / f)) * f / 32000, np.arange(len(x)), x).astype(np.float32))
    sys.stdout.flush(); os._exit(0)
def nota(a):
    P, n, seg = a; from efeitos_md import carater; q = f"{P}/{n:02d}_s.npy"
    if not os.path.exists(q):
        from spc import toca; from dsp import som; from efeito_exato import R; np.save(q, som(R, toca(R, musica=n, segundos=seg), n, seg).mean(1).astype(np.float32))
    x, y = np.load(q).astype(float), np.load(f"{P}/{n:02d}_m.npy").astype(float); (E0, T0), (E1, T1) = carater(x, 32000), carater(y, 32000); s0, s1 = E0.clip(20).sum(1), E1.clip(20).sum(1); m = min(len(s0), len(s1)) - 100
    d = max(range(-30, 90), key=lambda d: np.corrcoef(s0[30:m], s1[30 + d:m + d])[0, 1] if s0[30:m].std() and s1[30 + d:m + d].std() else -1); E0, T0, E1, T1 = E0[30:m], T0[30:m], E1[30 + d:m + d], T1[30 + d:m + d]
    piso = E0.max() - 45; e0, e1 = np.maximum(E0, piso), np.maximum(E1, piso); alto = e0 > piso + 15; g = float(np.median((e0 - e1)[alto])) if alto.any() else 0; e1 = np.maximum(E1 + g, piso); w = np.maximum(e0, e1) - piso; W = w.sum() + 1e-9
    D = T1 - T0; ag = w[:, 16:]; sec = [round(float((w[i:i + 100] * (abs(e0 - e1) + .5 * np.minimum(abs(D), 25))[i:i + 100]).sum() / (w[i:i + 100].sum() + 1e-9)), 1) for i in range(0, len(w) - 99, 100)]
    return n, dict(forca=round(float((w * abs(e0 - e1)).sum() / W), 2), agudo=round(float((ag * (e1 - e0)[:, 16:]).sum() / (ag.sum() + 1e-9)), 2), tom=round(float((w * np.clip(D, 0, 25)).sum() / W), 2), chia=round(float((w * np.clip(-D, 0, 25)).sum() / W), 2), geral=round(float((w * (abs(e0 - e1) + .5 * np.minimum(abs(D), 25))).sum() / W), 2), ganho=round(g, 1), seg=sec)
if __name__ == "__main__":
    if sys.argv[1] == "grava": grava(sys.argv[2], float(sys.argv[3]), [int(a) for a in sys.argv[4:]])
    from multiprocessing import Pool; rom, simb, P, seg = sys.argv[1:5]; L = [int(a) for a in sys.argv[5:]] or list(range(1, 83)); os.makedirs(P, exist_ok=True); e = dict(os.environ, CTMD_ROM=str(Path(rom).resolve()).replace("\\", "/"), CTMD_SIMB=str(Path(simb).resolve()).replace("\\", "/"))
    k = min(8, len(L)); pr = [] if os.environ.get('SO_NOTA') else [subprocess.Popen([sys.executable, "-B", __file__, "grava", P, seg, *map(str, sorted(L[i::k]))], env=e, cwd=J, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for i in range(k)]; [q.wait() for q in pr]
    with Pool(8) as p: r = dict(p.imap_unordered(nota, [(P, n, float(seg)) for n in L]))
    json.dump({str(n): r[n] for n in sorted(r)}, open(f"{P}/notas.json", "w")); print("media", {k: round(float(np.mean([v[k] if k != "agudo" else abs(v[k]) for v in r.values()])), 2) for k in ("geral", "forca", "agudo", "tom", "chia")})
