"""Os 48 arquivos salvos de verdade (referencia/saves, 16 jogos de 3 vagas): abre cada um no nosso jogo, espera o jogo comecar, abre o menu e compara com o arquivo,
byte por byte, tudo o que o original guarda.  26/12/2026     python testes/juiz_arquivos.py [quais: 0-15]"""
import sys, ctypes as C
from pathlib import Path
J = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(J / "ferramentas")]
import testar as t
from testar import *
t.BOT.update(X=10); core.retro_set_controller_port_device(0, 0x201); S = simb
# (nome, onde na memoria do SNES, tamanho, onde no arquivo)
BL = [("itens", 0x2400, 0x200, 0), ("fichas", 0x2600, 0x280, 0x200), ("grupo", 0x2980, 9, 0x580), ("resto", 0x2989, 7, 0x589), ("config", 0x2990, 0x1D, 0x590), ("nomes", 0x2C23, 0x30, 0x5B0), ("ouro", 0x2C53, 3, 0x5E0),
      ("botoes", 0x408, 8, 0x5EB), ("lugar", 0x100, 5, 0x5F3), ("volta", 0x105, 5, 0x5F8), ("voo1", 0x27E, 2, 0x803), ("voo2", 0x290, 0x11, 0x805)]
def estado(): n = core.retro_serialize_size(); b = C.create_string_buffer(n); core.retro_serialize(b, n); return b
S_ = sorted((J.parent / "referencia/saves").glob("*.srm")); quais = range(16)
if len(sys.argv) > 1: a, b = map(int, sys.argv[1].split("-")); quais = range(a, b + 1)
p = core.retro_get_memory_data(0); poe = lambda d: C.memmove(p, bytes(v for b in d[:8192] for v in (b, b)), 16384)
def m(a):
    B = u32(S["menu_base"]) & 0xFFFF; P = u32(S["pagina"]) & 0xFFFF; g = u16(P + 2 * (a >> 8))
    if 0x2600 <= a < 0x2862: return u8(S["regras_fica"] + 610 - 1 - (a - 0x2600))
    if 0x27C <= a < 0x2A4 or 0x2860 <= a < 0x2880: return T(a)
    return u8((g - (a & 255)) & 0xFFFF) if g else u8(B - PF[a >> 4] - (a & 15)) if a >> 4 in PF else -1
import re                                                              # onde mora cada pedaco: menu_mapa.h (gerado)
R_ = [tuple(int(x, 16) if x.startswith("0x") else int(x) for x in q) for q in re.findall(r"\{(0x\w+|\d+), (0x\w+|\d+), (0x\w+|\d+), (\d)\}", (J / "src/menu_mapa.h").read_text("utf8"))]
def m(a):
    for i, f, pos, reg in R_:
        if i <= a <= f: return u8(((u32(S["menu_base"]) & 0xFFFF) if reg == 0 else S["menu_texto"] + TXT - 1 if reg == 1 else S["regras_fica"] + 610 - 1) - pos - (a - i))
    return -1
TXT = int(re.search(r"MENU_TEXTO\s+(\d+)", (J / "src/menu_mapa.h").read_text("utf8"))[1])
roda(700); e0 = estado(); ruins = 0
for k in quais:
    d = S_[k].read_bytes()
    for v in range(3):
        b = d[0xA00 * v:0xA00 * v + 0xA00]
        if d[0x1FF8 + 2 * v:0x1FFA + 2 * v] != b"\x1b\xe4": print("est", k, v, "vaga vazia"); continue
        core.retro_unserialize(e0, len(e0)); poe(d)
        for q in range(20):
            if var("menu_aberto", u8): break
            roda(3, "START"); roda(97)
        roda(150)
        for q in range(6):
            if m(0x54) == v: break
            roda(3, "DOWN"); roda(30)
        cur = m(0x54); F = [t.foto().convert("RGB")]; roda(3, "A"); roda(100); F.append(t.foto().convert("RGB")); roda(230); F.append(t.foto().convert("RGB")); cena = var("cena_atual"); f = []
        for q in range(9):
            if var("menu_aberto", u8): break
            roda(3, "X"); roda(130)
        if not var("menu_aberto", u8): print("est", k, v, "cena", hex(cena), "o menu nao abriu: sem_menu", u8(S["sem_menu"])); ruins += 1; continue
        if len(sys.argv) > 2: [q.save(f"{J}/out/juiz/arq_{k}_{v}_{i}.png") for i, q in enumerate(F)]
        for n, a, t_, o in BL:
            x = bytes(m(a + i) & 255 for i in range(t_)); y = b[o:o + t_]
            if n in ("lugar", "volta") and cena != (b[0x5F3] | b[0x5F4] << 8): continue           # lugar que esta ROM ainda nao tem: o jogo continua no mapa
            if n == "lugar": x, y = x[:4], y[:4]
            dif = [i for i in range(t_) if i < len(x) and x[i] != y[i]]
            if dif: f.append(f"{n}: {len(dif)} [{dif[0]:X}] SNES {y[dif[0]]:02X} nosso {x[dif[0]]:02X}")
        x = bytes(u8(S["mem"] + i) for i in range(0x1F0)); y = b[0x603:0x7F3]; dif = [i for i in range(0x1F0) if x[i] != y[i]]
        if dif: f.append(f"historia: {len(dif)} [{', '.join('%X' % i for i in dif[:6])}]")
        ruins += bool(f); print("est", k, v, "cursor", cur, "arquivo", hex(b[0x5F3] | b[0x5F4] << 8), "cena", hex(cena), "; ".join(f) or "igual", [hex(u32(S["menu_ruim"] + 4 * i)) for i in range(u8(S["menu_ruim_n"]))] or "")
print("est total ruins", ruins)
