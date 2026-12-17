"""Apoio aos testes: leva o jogo direto para uma cena (so no emulador, mexendo na memoria) e anda por ela."""
from testar import *
MUNDO = 0x1F0
A, TAM = simb["obj"], 0
def poke8(a, v): C.c_uint8.from_address(ram + (a ^ 1)).value = v & 255
def poke16(a, v): poke8(a, v >> 8); poke8(a + 1, v)
def local(n): return u8(simb["mem"] + 0x200 + 2 * n)
def lider(): return A + var("lider", u8) * var("tam_obj")
def onde():
    if var("cena_atual") in (MUNDO, MUNDO + 1): return var("mundo_x"), var("mundo_y")
    p = lider(); return s16(p) >> 4, s16(p + 2) >> 4
def entra(cena, x, y, direcao=0, desvio=0):
    while var("saindo", u8): roda(1)
    d = simb["destino"]; poke16(d, cena); poke8(d + 2, direcao); poke8(d + 3, desvio); poke8(d + 4, x); poke8(d + 5, y); poke8(simb["saindo"], 1); roda(2)
    while var("cena_atual") != cena or var("saindo", u8) or not var("quadros_jogo", u32): roda(1)
def vai(x, y, corre=False, m=600):
    """Anda ate o ponto, em linha reta; devolve True se chegou."""
    c0, parado = var("cena_atual"), 0
    for _ in range(m):
        px, py = onde(); f = int(corre)
        b = (["LEFT"] if px > x + f else ["RIGHT"] if px < x - f else []) + (["UP"] if py > y + f else ["DOWN"] if py < y - f else [])
        if not b or var("cena_atual") != c0: return True
        roda(1, *b, *(["B"] if corre else [])); parado = parado + 1 if onde() == (px, py) else 0
        if parado > 40: return False
    return False
def estado(): return f"cena {var('cena_atual')} em {onde()} camera {s16(simb['cam_x'])},{s16(simb['cam_y'])} atrasos {var('atrasos')} pior {var('pior_linha')} fala {var('fala_estado', u8)} explora {var('explora', u8)}"
def folha(fs, arq, col=3, k=2):
    w, h = fs[0].size; o = Image.new("RGB", (w * col, h * -(-len(fs) // col)))
    for i, f in enumerate(fs): o.paste(f, (i % col * w, i // col * h))
    o.resize((o.width * k, o.height * k), 0).save(arq)
