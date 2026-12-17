"""Parte 12: folha de fotos de out/tec30/ROT (passo P quadros), em out/tec30_ROT_folha.png. python testes/folha30.py ROT [P] [q0] [q1]"""
import sys; from pathlib import Path; from PIL import Image, ImageDraw
R = sys.argv[1]; P = int(sys.argv[2]) if len(sys.argv) > 2 else 8; a = int(sys.argv[3]) if len(sys.argv) > 3 else 0; b = int(sys.argv[4]) if len(sys.argv) > 4 else 340
fs = [f for f in sorted(Path(f'out/tec30/{R}').glob('*.png')) if a <= int(f.stem) <= b and int(f.stem) % P == 0]
C = 8; F = Image.new('RGB', (C * 256, ((len(fs) + C - 1) // C) * 236), 'black'); d = ImageDraw.Draw(F)
for i, f in enumerate(fs):
    x, y = i % C * 256, i // C * 236; F.paste(Image.open(f), (x, y + 12)); d.text((x + 2, y), f'q {int(f.stem)}', fill='yellow')
F.save(f'out/tec30_{R}_folha.png'); print(R, len(fs))
