"""Perder a luta: cena 132, todos com 1 de vida e os inimigos sempre prontos, nos dois consoles; depois um botao e ate onde o jogo volta.  26/12/2026
python testes/juiz_derrota.py [s|m]  -> out/juiz/derrota.png (SNES | nosso, um quadro a cada 60) e derrota.txt"""
import sys, json, subprocess, ctypes as C
from pathlib import Path
J = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(J / "ferramentas"), str(J / "testes"), str(J.parent / "jogo/testes/juizes")]; P = J / "out/juiz"; N, PASSO = 32, 60
if len(sys.argv) > 1:
    l = sys.argv[1]; fic = P / "go_ini.json"
    if l == "s":
        from entra_snes import entra
        o = entra(132, 8, 61, (0, 1, 2)); le = o.u8; poe = lambda e, v: setattr(C.c_uint8.from_address(o.ram + e), "value", v & 255); roda, foto = o.roda, o.foto
        for h in range(7): poe(0x2830 + h, 2); poe(0x2837 + h, 0xE0)
        fic.write_text(json.dumps([le(0x2600 + i) for i in range(610)])) if not fic.exists() else None
    else:
        sys.argv = ["x", "nada"]; import luta as Lu; from luta import t, s8, sp, simb, poke8, u8, var, roda, entra, ate_o_quarto
        ate_o_quarto()
        for i, k in enumerate((0, 1, 2)): poke8(simb["grupo"] + i, k)
        for i, v in enumerate(json.loads(fic.read_text())): poke8(simb["regras_fica"] + 609 - i, v)
        entra(132, 8, 61, 0); roda(60); le, poe, foto = s8, sp, t.foto
    for k in range(900):
        roda(1, "UP")
        if (l == "s" or var("em_batalha", u8)) and le(0x96F5) == 1 and le(0x96F8) == 1: break
    fim = None
    for q in range(3000):
        if l == "m" and var("fase", u8) == 3 if l == "m" and "fase" in simb else False: fim = q; break
        vivos = 0
        for k in range(3):
            v = le(0x5E30 + 0x80 * k) | le(0x5E31 + 0x80 * k) << 8; vivos += v > 0
            if v > 1: poe(0x5E30 + 0x80 * k, 1); poe(0x5E31 + 0x80 * k, 0)
            poe(0xAFAB + k, 250)
        if not vivos: fim = q; break
        for k in range(3, 7):
            if le(0xAFAB + k) > 3: poe(0xAFAB + k, 1)
        roda(1)
    R = [fim]
    def tira(k): foto().convert("RGB").crop((0, 0, 256, 224)).save(P / f"der_{k}_{l}.png")
    for k in range(N):
        tira(k)
        if k == 20: roda(3, "START"); roda(PASSO - 3)
        else: roda(PASSO)
    (P / f"derrota_{l}.json").write_text(json.dumps(R)); print("est", l, R); sys.exit()
from PIL import Image
pr = [subprocess.Popen([sys.executable, "-B", __file__, l], stdout=subprocess.DEVNULL, stderr=open(P / f"erros_derrota_{l}.txt", "w"), cwd=J) for l in "sm"]
for x in pr: x.wait(280)
im = Image.new("RGB", (4 * 520, 8 * 230))
for k in range(N):
    for j, l in enumerate("sm"): im.paste(Image.open(P / f"der_{k}_{l}.png"), (k % 4 * 520 + j * 258, k // 4 * 230))
im.save(P / "derrota.png"); print("est", [json.loads((P / f"derrota_{l}.json").read_text()) for l in "sm"])
