"""folha_gente.py SAIDA.png PASTA[,PASTA] [quantos=40] [pula=0]: os personagens com a cor mais errada, SNES em cima e nosso embaixo (um por cena e lugar)"""
import sys
from PIL import Image, ImageDraw
A = sys.argv; n = int(A[3]) if len(A) > 3 else 40; pula = int(A[4]) if len(A) > 4 else 0; L = []; V = set()
for P in A[2].split(","):
    for l in open(P + "/gente_cor.txt"):
        e, p, _, c, _, k = l.split(); L.append((float(e), p, *map(int, c.split(",")), k, P))
L.sort(reverse=True); S = []
for r in L:
    ch = (r[1].split("_")[0], r[0]) 
    if ch in V: continue
    V.add(ch); S.append(r)
S = S[pula:pula + n]; I = Image.new("RGB", (14 * 74, (len(S) + 13) // 14 * 150))
for i, (e, p, x, y, k, P) in enumerate(S):
    X, Y = i % 14 * 74, i // 14 * 150; q = (max(0, min(192, x - 32)), max(0, min(160, y - 32)))
    for j, l in enumerate("sm"): I.paste(Image.open(f"{P}/fotos/{p}_{l}{k}.png").convert("RGB").crop((*q, q[0] + 72, q[1] + 64)), (X, Y + 12 + j * 66))
    ImageDraw.Draw(I).text((X, Y), f"{p.split('_')[0]} {e:.0f}", fill=(255, 255, 0))
I.save(A[1]); print("est", len(L), len(S))
