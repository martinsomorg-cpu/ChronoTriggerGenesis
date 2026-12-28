"""folha_snes.py saida pasta [de ate n colunas]: quadros de uma gravacao do SNES espalhados numa folha"""
import sys; from PIL import Image, ImageDraw; from pathlib import Path
s, d = sys.argv[1:3]; L = sorted(Path(d).glob('*.png')); de, ate, n, col = (list(map(int, sys.argv[3:])) + [0, len(L), 24, 6][len(sys.argv) - 3:])[:4]; ate = min(ate, len(L))
S = Image.new('RGB', (col * 258, (n + col - 1) // col * 226)); D = ImageDraw.Draw(S)
for i in range(n):
    f = L[min(ate - 1, de + i * (ate - de) // n)]; p = (i % col * 258, i // col * 226); im = Image.open(f).convert('RGB'); S.paste(im.resize((256, 224)), p); D.text((p[0] + 2, p[1] + 2), f.stem, fill=(255, 255, 0))
S.save(s); print(len(L), L[0].name, L[-1].name, im.size)
