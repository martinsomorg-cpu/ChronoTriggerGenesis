"""Padrao unico de som: diz se uma musica convertida cumpre as regras, antes de ir para o ouvido do autor.
Uso: python ferramentas/padrao.py N   (precisa de out/snes_NN.wav e .npy, de gravar_original.py). Uma linha por regra; sai com erro se alguma falhar."""
import sys
import numpy as np
from comparar_som import le, inicio, filtro, mega, espectro, cromas, FAIXAS
import musica as M
from partitura import Musica


def sem_eco(n):
    """Vozes que no SNES tem eco e aqui sairiam secas (o defeito do titulo reprovado em 14/12/2026: 'pobre, sem palco, sem profundidade')."""
    if n in M.ESPECIAIS and n not in M.USA_RECEITA: return []              # 17 e 18 sao montadas a parte: a gravacao delas ja leva o eco do SNES
    t = np.load("out/snes_%02d.npy" % n); ult = t[min(len(t) - 1, 600)]; eon = int(ult[0x4D]) if ult[0x2C] else 0; m = Musica(n); seca = []
    for v in range(8):
        if not eon >> v & 1: continue
        for x in M.notas(m, v):
            i = "P" if x.bateria else x[3]
            tem = v in getattr(M, "CAUDA", {}).get(n, ((),))[0] or n in M.ECOA and (n not in M.ECO_VOZ or v in M.ECO_VOZ[n][0]) and any(a == v and i in q for l in M.MISTURA.get(n, {}).values() for a, q in l) \
                or any(p[1] > x[0] >= p[0] and (v, i) in p[2] for l in getattr(M, "CAMA", {}).get(n, {}).values() for p in l) or any(a == v and x[0] < f for a, _, _, f in getattr(M, "VOLTAS", {}).get(n, []))
            if not tem: seca.append((v, i if i == "P" else hex(i)))
    return sorted(set(seca))


def confere(n, arquivo=None):
    a, fa = le("out/snes_%02d.wav" % n); a = a[inicio(a, fa):]; som = np.nonzero(abs(a).max(1) > 40)[0][-1] / fa; d = min(som, 60)
    cru = mega(n, d + 1, arquivo); b = filtro(cru); b = b[inicio(b, 44100):]; a, b = a[:int(d * fa)], b[:int(d * 44100)]
    lado = lambda z: np.std(z[:, 0] - z[:, 1]) / 2 / max(1, np.std(z.mean(1)))
    X, Y = espectro(a, fa), espectro(b, 44100); faixa = [10 * np.log10((v / Y.sum() + 1e-9) / (u / X.sum() + 1e-9)) for u, v in zip(X, Y)][:7]
    faixa = [0 if max(u / X.sum(), v / Y.sum()) < 10 ** -3 else z for z, u, v in zip(faixa, X, Y)]      # 30 decibeis abaixo do total nos dois: nao se ouve
    A, B = cromas(a, fa), cromas(b, 44100); r = []
    J = 300 if d >= 9 else max(50, int((d - 1) * 50))     # musica curta (a 36, o orgao: 4 s) cabe numa janela so; antes nao havia janela e a conta quebrava
    for t in (range(1, int(d) - 7, 4) if d >= 9 else [0]):
        p = A[t * 50:t * 50 + J]; r.append(max(float((p * B[t * 50 + k:t * 50 + k + J]).sum() / np.sqrt((p ** 2).sum() * (B[t * 50 + k:t * 50 + k + J] ** 2).sum() + 1e-9)) for k in range(-40, 41) if 0 <= t * 50 + k and t * 50 + k + J <= len(B)))
    seca, vol, la, lb, pico = sem_eco(n), b.mean(1).std() / a.mean(1).std(), lado(a), lado(b), abs(cru).max()
    quadradas = [v for v, c in M.VOZES.get(n, {}).items() if str(c).startswith("p")]
    regras = [("profundidade: toda voz com eco no SNES tem eco aqui", not seca, seca or "todas"), ("palco: abertura para os lados entre 0,7 e 1,5 vez a do SNES", .7 * la - .02 <= lb <= 1.5 * la + .02, "%.2f contra %.2f" % (lb, la)),
              ("corpo: nenhuma voz em onda quadrada", not quadradas, quadradas or "nenhuma"), ("volume entre 1,4 e 1,85 vez o do SNES", 1.4 <= vol <= 1.85, "%.2f" % vol),
              ("grave a agudo (ate 5 kHz) a no maximo 4 decibeis do SNES", max(map(abs, faixa)) <= 4, " ".join("%+.1f" % x for x in faixa)), ("notas: semelhanca media de 0,85 ou mais (a Feira aprovada tem 0,864)", np.mean(r) >= .85, "%.3f, minima %.3f" % (np.mean(r), min(r))),
              ("sem estourar", pico < 32000, "pico %d" % pico)]
    print("== musica", n)
    for q, ok, x in regras: print("  ", "ok   " if ok else "FALHA", q, "|", x)
    return all(ok for _, ok, _ in regras)


if __name__ == "__main__": sys.exit(not confere(int(sys.argv[1]), *sys.argv[2:3]))
