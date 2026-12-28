"""Corrida inteira lado a lado, no mesmo quadro e com os mesmos botoes: SNES a esquerda, Mega Drive a direita, com o som do Mega Drive.  -> out/corrida_lado.mp4
Antes: ref_corrida.py e FOTOS=1 mesmo_quadro.py. O .avi sai daqui; quem comprime em .mp4 e o proprio Windows (video.ps1)."""
import base, io, struct, subprocess
from base import *
import numpy as np
from PIL import Image, ImageDraw, ImageFont
M = np.load(OUT/"md_fotos.npy", mmap_mode="r"); F = np.load(OUT/"corrida_snes.npz")["foto"]; z = np.load(OUT/"mesmo_quadro.npz"); par, i0, fim = z["par"], int(z["i0"]), int(z["fim"]); S = np.load(OUT/"som_md.npz"); x, a = S["x"], S["a"]
k0 = next(k for k in range(1, len(M)) if np.asarray(M[k]).max() > 0) - 5; k1 = len(M) - 1; FPS = (60000, 1001); W, H = 1056, 496
import sys
PARTE = sys.argv[1] if len(sys.argv) > 1 and "F" in globals() and "par" in globals() and sys.argv[1] in ("largada", "vitoria") else ""      # python video.py largada | vitoria: so esse trecho
if PARTE == "largada": k1 = i0 + 60
if PARTE == "vitoria": k0 = fim - 60; k1 = next((k for k in range(fim + 200, len(M)) if np.asarray(M[k]).max() < 8), k1)
fonte = ImageFont.truetype("arial.ttf", 22); fundo = Image.new("RGB", (W, H), (24, 24, 28)); d = ImageDraw.Draw(fundo); d.text((190, 10), "Super Nintendo", (230, 230, 230), fonte); d.text((734, 4), "Mega Drive", (230, 230, 230), fonte)
import hashlib; d.text((640, 29), "ROM sha1 " + hashlib.sha1((OUT/"rom.bin").read_bytes()).hexdigest(), (150, 150, 158), ImageFont.truetype("arial.ttf", 12))      # de que ROM o video saiu
def jpg(k):
    q = fundo.copy(); [q.paste(Image.fromarray(np.asarray(im)).resize((512, 448), 0), (X, 44)) for im, X in ((F[par[k]], 8), (M[k], 536))]; b = io.BytesIO(); q.save(b, "JPEG", quality=92, subsampling=0); return b.getvalue()
def ck(t, b): return t + struct.pack("<I", len(b)) + b + b"\0" * (len(b) & 1)
n = k1 - k0; som = x[a[k0]:].astype("<i2"); por = 44100 * FPS[1] / FPS[0]
# o emulador anda a 59,92 quadros por segundo e o arquivo, a 59,94: diferenca de 1 quadro em 50 s, sem efeito no lado a lado
L = lambda t, *c: ck(b"LIST", t + b"".join(c))
avih = struct.pack("<14I", 16683, 0, 0, 0x110, n, 0, 2, 0, W, H, 0, 0, 0, 0)
sv = struct.pack("<4s4sIHHIIIIIIII4H", b"vids", b"MJPG", 0, 0, 0, 0, FPS[1], FPS[0], 0, n, 0, 0xFFFFFFFF, 0, 0, 0, W, H); fv = struct.pack("<IiiHH4sIiiII", 40, W, H, 1, 24, b"MJPG", W * H * 3, 0, 0, 0, 0)
sa = struct.pack("<4s4sIHHIIIIIIII4H", b"auds", b"\0\0\0\0", 0, 0, 0, 0, 1, 44100, 0, len(som), 0, 0xFFFFFFFF, 4, 0, 0, 0, 0); fa = struct.pack("<HHIIHH", 1, 2, 44100, 44100 * 4, 4, 16)
with open(OUT/((PARTE or "corrida") + "_lado.avi"), "wb") as f:
    f.write(b"RIFF\0\0\0\0AVI " + L(b"hdrl", ck(b"avih", avih), L(b"strl", ck(b"strh", sv), ck(b"strf", fv)), L(b"strl", ck(b"strh", sa), ck(b"strf", fa)))); ini = f.tell(); f.write(b"LIST\0\0\0\0movi"); idx = []
    for k in range(n):
        for t, b in ((b"00dc", jpg(k0 + k)), (b"01wb", som[int(k * por):int((k + 1) * por)].tobytes())): idx.append(t + struct.pack("<III", 16, f.tell() - ini - 8, len(b))); f.write(ck(t, b))
    fim_ = f.tell(); f.write(ck(b"idx1", b"".join(idx))); T = f.tell(); f.seek(4); f.write(struct.pack("<I", T - 8)); f.seek(ini + 4); f.write(struct.pack("<I", fim_ - ini - 8))
print("avi", n, "quadros", T // 1048576, "MB"); r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(M7/"ferramentas/video.ps1"), str(OUT/((PARTE or "corrida") + "_lado.avi")), str(OUT/((PARTE or "corrida") + "_lado.mp4"))], capture_output=True, text=True); print(r.stdout[-300:], r.stderr[-600:])
