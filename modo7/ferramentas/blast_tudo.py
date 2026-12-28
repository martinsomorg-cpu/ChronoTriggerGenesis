"""No BlastEm (tempo mais fiel que o do Genesis Plus GX): a corrida inteira sem apertar nada, da largada a volta da vitoria, e depois cada cena. Resultado em out/blast_tudo.txt e fotos em out/blast_tudo.png."""
import runpy, time, sys
import base
from base import *
import blastem_ram as B
from PIL import Image
B.RAIZ = M7; U = B.BlastEm.u32
def acha(self):
    sig = bytes([0x37, 0x4D, 0x37, 0x4D, 0xE1, 0xC7, 0xB2, 0xA5]); a = 0; m = B.MBI(); c = []
    while B.k32.VirtualQueryEx(self.h, a, B.C.byref(m), B.C.sizeof(m)):
        if m.State == 0x1000 and m.Protect in (4, 0x40) and m.Size >= 0x10000 and (b := self._le(m.Base, m.Size)) and (i := b.find(sig)) >= 0: c.append(m.Base + i - self.simb["aqui"])
        a = (m.Base or 0) + m.Size
    for x in c:
        v = self._u16(x, self.simb["vtimer"] + 2); time.sleep(.2)
        if self._u16(x, self.simb["vtimer"] + 2) != v: return x
B.BlastEm._acha_ram = acha; antes = set(B.FOTOS.glob("*.ppm")); L = []; ordem = []
def diz(*a): L.append(" ".join(map(str, a))); print(L[-1], flush=True); (OUT/"blast_tudo.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
def foto(n):
    b.aperta("FOTO"); time.sleep(.5); ordem.append(n)
    for h in B.outras_janelas(b.p.pid, b.hw): B.u32.PostMessageW(h, 0x111, 2, 0); B.u32.PostMessageW(h, 0x111, 1, 0)
b = B.BlastEm(OUT/"rom.bin")
try:
    b.quadros(100); foto("largada"); v0 = b.var("vtimer", U); q0 = b.var("quadros"); a0 = b.var("atrasos"); g = []; ult = None; pior = 0
    b.tecla("B", True)                                     # turbo sempre que houver: ganha a corrida e mostra a volta da vitoria
    while b.var("vtimer", U) - v0 < 3400:                  # anda a corrida: anota cada troca de imagem do giro e o progresso do anel
        gi, qd, at = b.var("giro_imagens"), b.var("quadros"), b.var("atrasos"); t = b.var("vtimer", U) - v0
        if ult is None or gi // 20 != ult[0] // 20 or qd // 600 != ult[1] // 600: g.append((t, gi, qd, at)); ult = (gi, qd)
        if qd > 1000 and "corrida" not in ordem: foto("corrida")
        if ult[1] > 1500 and gi > 40 and gi < 90 and "vitoria" not in ordem: foto("vitoria")
        time.sleep(.05)
    b.tecla("B", False); diz("corrida: (quadro da TV, imagens do giro, quadros do anel, atrasos)", g)
    for nome, t in (("2E", "A"), ("tunel", "B"), ("relogio", "C"), ("24", "C"), ("2B", "UP"), ("26", "DOWN"), ("2A", "LEFT"), ("23", "RIGHT"), ("07", "RIGHT"), ("2D", "RIGHT")):
        b.tecla(t, True); b.tecla("START", True); time.sleep(.3); b.tecla("START", False); b.quadros(90); b.tecla(t, False); b.quadros({"2A": 1700, "23": 150, "07": 200}.get(nome, 60))
        i0, v0 = b.var("giro_imagens"), b.var("vtimer", U); foto(nome); b.quadros(600); dv = b.var("vtimer", U) - v0
        diz(nome, "quadros da TV", dv, "imagens do giro", (b.var("giro_imagens") - i0) & 0xFFFF, "fim do intervalo", b.var("fim_vint"))
finally: b.fecha()
time.sleep(2); novas = sorted(set(B.FOTOS.glob("*.ppm")) - antes, key=lambda f: f.stat().st_mtime); fs = [Image.open(f).convert("RGB") for f in novas if f.stat().st_size > 1000]; [f.unlink() for f in novas]
if fs:
    w = Image.new("RGB", (fs[0].width * 3, fs[0].height * ((len(fs) + 2) // 3))); [w.paste(f, (k % 3 * f.width, k // 3 * f.height)) for k, f in enumerate(fs)]; w.save(OUT/"blast_tudo.png"); diz("fotos", ordem, len(fs), w.size)
