"""A corrida inteira nos dois consoles, com os mesmos botoes no mesmo quadro da corrida (contador 0xBC do SNES = corrida.quadro).
Confere distancias, velocidades, pontos, turbos, camera e inclinacao em cada quadro e monta os pares.  FOTOS=1 guarda as fotos.  python mesmo_quadro.py  -> out/mesmo_quadro.txt/.png"""
import sys
from md import *
import numpy as np
z = dict(np.load(OUT/"corrida_snes.npz")); F, R, B = z["foto"], z["ram"].astype(int), z["botoes"]; w = lambda a: R[:, a].astype(int) | R[:, a + 1].astype(int) << 8
bc, fimS = w(0xBC), w(0xB0); de = {"X": "C"}
CAMPOS = "eu.vel eu.acel eu.teto eu.dist_b eu.dist_a eu.pista eu.sobe eu.desce ele.vel ele.acel ele.teto ele.dist_b ele.dist_a ele.pista ele.sobe ele.desce eu_antes eu_atras ele_antes ele_atras pontos turbos turbo solta pensa toque toque_antes dif dif_fim fim quadro".split()
VE = {"eu.dist_b": 0x51, "eu.dist_a": 0x53, "ele.dist_b": 0x76, "ele.dist_a": 0x78, "eu.pista": 0x4E, "ele.pista": 0x73, "eu.vel": 0x4A, "ele.vel": 0x6F, "turbos": 0x9A, "dif": 0x8E, "pontos": 0x69}
c = lambda n: u16(simb["corrida"] + 2 * CAMPOS.index(n)); qs = {}                                    # quadro da corrida -> quadro do SNES
for q in range(len(bc)):
    if bc[q] and bc[q] not in qs and not fimS[q]: qs[int(bc[q])] = q
ini = qs[min(qs)]; ult = max(qs); print("SNES: corrida do quadro", ini, "ate", qs[ult], "contador ate", ult)
md, inf, dif = [], [], {}; import testar; testar.est["grava"] = True; onde = []
def tira(): onde.append(len(testar.audio) // 4); a = np.zeros((224, 256, 3), np.uint8); f = np.asarray(foto().convert("RGB"))[:224, :256]; a[:f.shape[0], :f.shape[1]] = f; return a
while not (c("quadro") and var("quadros") > 50 and not c("fim")):
    roda(1); md.append(tira()); inf.append((0, var("horizonte"), var("quadros")))
    if len(md) > 700: sys.exit("a corrida nao comecou")
while not c("fim"):
    n = c("quadro"); s = qs.get(n)
    if s is not None:
        for k, a in VE.items():
            if c(k) != int(R[s, a] | R[s, a + 1] << 8): dif.setdefault(k, []).append((n, c(k), int(R[s, a] | R[s, a + 1] << 8)))
    p = qs.get(n + 1, None); bb = [de.get(x, x) for x in str(B[p]).split("+") if x] if p is not None else []; roda(1, *bb); md.append(tira()); inf.append((c("quadro"), var("horizonte"), var("quadros"), var("atrasos"), var("fim_anel"), var("fim_quadro")))
    if len(md) > 3600: break
fimM = len(md)
for k in range(1200): roda(1); md.append(tira()); inf.append((-1 - k, var("horizonte"), var("quadros")))
L = [f"quadros da corrida: SNES {ult}, Mega {inf[fimM-1][0]}; atrasos {var('atrasos')}; pior linha do anel {var('pior_anel')}", "diferencas: " + (", ".join(f"{k}: {len(v)} (primeira {v[0]})" for k, v in dif.items()) or "nenhuma")]
at = [(b[0], b[1], a[4:], b[4:]) for a, b in zip(inf, inf[1:]) if len(a) > 4 and len(b) > 4 and b[3] != a[3]]; L.append(f"onde atrasou (quadro da corrida, horizonte, fim do anel e do quadro antes e na hora): {at}"); an = [i for i in inf if len(i) > 4 and 205 < i[4] < 224]; L.append(f"anel depois da linha 205: {len(an)} quadros {[(i[0], i[1], i[4]) for i in an][:12]}")
# pares: o mesmo contador; a foto do SNES pode sair alguns quadros depois da conta
im = [k for k, i in enumerate(inf) if 40 < i[0] < ult - 10][::97]; nota = lambda d: np.mean([np.abs(F[qs[inf[k][0]] + d][60:200].astype(int) - md[k][60:200]).mean() for k in im]); ds = {d: round(float(nota(d)), 2) for d in range(-4, 6)}; d = min(ds, key=ds.get); L.append(f"atraso da foto {d} {ds}")
hz = np.array([i[1] for i in inf]); par = []                                                          # quadro do SNES para cada foto do Mega
i0 = next(k for k, i in enumerate(inf) if i[0] > 0)
for k, i in enumerate(inf): par.append(int(np.clip((qs[i[0]] + d) if i[0] in qs else (ini + d - (i0 - k) if k < i0 else qs[ult] + d + (k - fimM) + 1), 0, len(F) - 1)))
np.savez_compressed(OUT/"mesmo_quadro.npz", par=np.array(par), i0=i0, fim=fimM)
ks = [i0 + 30] + [k for q in (150, 380, 660, 1020, 1330, ult - 20) for k in [next((k for k, i in enumerate(inf) if i[0] == q), None)] if k] + [min(len(md) - 1, fimM + x) for x in (200, 420, 640, 900)] + [100]
J = lambda k: np.concatenate([F[par[k]], np.zeros((224, 8, 3), np.uint8), md[k]], 1); T = [J(k) for k in ks]; T += [T[-1] * 0] * (-len(T) % 3)
Image.fromarray(np.concatenate([np.concatenate([np.pad(t, ((0, 8), (0, 12), (0, 0))) for t in T[i:i+3]], 1) for i in range(0, len(T), 3)], 0)).save(OUT/"mesmo_quadro.png")
(OUT/"mesmo_quadro.txt").write_text("\n".join(L), encoding="utf-8"); print("\n".join(L)[:1500])
import os
if os.environ.get("FOTOS"): np.savez_compressed(OUT/"som_md.npz", x=np.frombuffer(bytes(testar.audio), np.int16).reshape(-1, 2), a=np.array(onde), taxa=44100); np.save(OUT/"md_fotos.npy", np.stack(md))
