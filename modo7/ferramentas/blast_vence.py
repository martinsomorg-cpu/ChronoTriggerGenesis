"""A corrida vencida no BlastEm, levada para perto da chegada, ate o fim da volta da vitoria -> out/blast_vence.txt e .png"""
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
def diz(*a): L.append(" ".join(map(str, a))); print(L[-1], flush=True); (OUT/"blast_vence.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
def foto(n):
    b.aperta("FOTO"); time.sleep(.5); ordem.append(n)
    for h in B.outras_janelas(b.p.pid, b.hw): B.u32.PostMessageW(h, 0x111, 2, 0); B.u32.PostMessageW(h, 0x111, 1, 0)
b = B.BlastEm(OUT/"rom.bin")
try:
    W_ = B.k32.OpenProcess(0x28, False, b.p.pid); en = lambda k, v: B.k32.WriteProcessMemory(W_, B.C.c_void_p(b.ram + b.simb["corrida"] + 2 * k), bytes([v & 255, v >> 8]), 2, None)      # a RAM do nosso proprio BlastEm
    q_ = lambda: b.u16(b.simb["corrida"] + 60); posto = False; t0 = time.time(); fim = 0; ult = 0; g = []
    while time.time() - t0 < 90:
        n = q_(); f = b.u16(b.simb["corrida"] + 58)
        if n: ult = n
        if n >= 1200 and not posto: posto = True; en(3, 0xD000); en(4, 7); en(11, 0x1000); en(12, 7)       # poe os dois perto da chegada, eu na frente (como o teste "vence" de confere_regras.py)
        if f and not fim: fim = b.var("vtimer", U); i0 = b.var("giro_imagens"); diz("fim =", f, "no quadro", ult, "atrasos", b.var("atrasos")); a0 = i0
        if fim and b.var("vtimer", U) - fim > 40 * (len(g) + 1): g.append((b.var("giro_imagens") - a0) & 0xFFFF); a0 = b.var("giro_imagens"); foto(f"s{len(g)}")
        if len(g) == 12: break
        time.sleep(.004)
    diz("volta da vitoria: imagens a cada 40 quadros", g, "atrasos", b.var("atrasos"), "fim do intervalo", b.var("fim_vint"))
finally: b.fecha()
time.sleep(2); novas = sorted(set(B.FOTOS.glob("*.ppm")) - antes, key=lambda f: f.stat().st_mtime); fs = [Image.open(f).convert("RGB") for f in novas if f.stat().st_size > 1000]; [f.unlink() for f in novas]
if fs:
    w = Image.new("RGB", (fs[0].width * 3, fs[0].height * ((len(fs) + 2) // 3))); [w.paste(f, (k % 3 * f.width, k // 3 * f.height)) for k, f in enumerate(fs)]; w.save(OUT/"blast_vence.png"); diz("fotos", ordem, len(fs), w.size)
