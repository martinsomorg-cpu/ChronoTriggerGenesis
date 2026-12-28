"""Controle de 3 botoes e reinicio: CTMD_ROM=.. CTMD_SIMB=.. python testes/controle.py
No controle comum: C abre o menu, Start solto pausa e solta a pausa, Start + A = Y, Start + B = Select, Start + esquerda/direita = L/R. A + B + C + Start (e L + R + Select + Start no de 6) reiniciam."""
import sys, os; sys.path[:0] = ["ferramentas", "testes"]
from pula import *; from pula import entra, ate_o_quarto
import testar; testar.BOT.update(X=10, Y=9, Z=11, MODE=2)
seis = len(sys.argv) > 1 and sys.argv[1] == "6"; ate_o_quarto(); core.retro_set_controller_port_device(0, 513 if seis else 257); roda(4); entra(5, 43, 30, 0); roda(200); ruim = 0
def diz(nome, ok):
    global ruim; ruim += not ok; print("est", "ok  " if ok else "ERRO", nome, flush=True)
T = [k for k in simb if k == "tres"][0]; diz(f"controle reconhecido ({'6' if seis else '3'} botoes)", u8(simb[T]) == (0 if seis else 1))
bt = lambda: u16(simb["botoes"]); M = dict(A=0x40, B=0x10, C=0x20, START=0x80, X=0x400, Y=0x200, Z=0x100, MODE=0x800, LEFT=4, RIGHT=8)
if not seis:
    for ap, sai in ((("START", "A"), ("Y",)), (("START", "B"), ("MODE",)), (("START", "C"), ("Z", "C")), (("START", "LEFT"), ("Z",)), (("START", "RIGHT"), ("C",))):
        roda(1, "START"); roda(1, *ap); roda(1, *ap); v = bt(); roda(3); diz(f"{'+'.join(ap)} vira {'+'.join(sai)} ({v:03X})", v == sum(M[b] for b in sai)); roda(20)
        for _ in range(200):
            if not var("menu_aberto", u8): break
            roda(2, "B"); roda(8)
    q0 = u16(simb["quadros_jogo"] + 2); r0 = u16(simb["passos_rot"] + 2) if "passos_rot" in simb else 0
roda(3, "X" if seis else "C"); roda(90); diz("menu abre", var("menu_aberto", u8) == 1)
for _ in range(20):
    if not var("menu_aberto", u8): break
    roda(2, "B"); roda(20)
diz("menu fecha", var("menu_aberto", u8) == 0); roda(30); poke8(simb["mem"] + 5, 0x5A); a = u16(simb["quadros_jogo"] + 2)
roda(40, *(("Z", "C", "MODE", "START") if seis else ("A", "B", "C", "START"))); roda(30); b = u16(simb["quadros_jogo"] + 2); diz(f"reinicia ({a} -> {b})", b < a and u8(simb["mem"] + 5) != 0x5A)
roda(200); os.makedirs("out/juiz", exist_ok=True); foto().save("out/juiz/reinicio.png"); print("est", "tudo certo" if not ruim else f"{ruim} erros", flush=True); os._exit(ruim > 0)
