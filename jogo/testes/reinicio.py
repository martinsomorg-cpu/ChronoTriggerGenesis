"""O botao Reset no meio do jogo: depois dele, o jogo tem de ser igual a um que acabou de ligar?
Aperta o Reset do console (reinicio sem desligar: a memoria, o video e os bancos do cartucho ficam como estavam) em varios momentos da demonstracao e do jogo, e compara as imagens
e o som dos 20 segundos seguintes com os de um jogo que acabou de ligar. Os saves tem de ficar como estavam.
Uso: python testes/reinicio.py [parte de 0 a 3]        (sem numero: tudo, uns 4 minutos; com numero, uns 80 segundos)"""
import sys; PARTE = int(sys.argv[1]) if len(sys.argv) > 1 else None; sys.path.insert(0, 'ferramentas')
import hashlib, os
import numpy as np
from pula import *
import testar as t
N, PASSO, FOLGA = 1200, 40, 6
core.retro_serialize_size.restype = C.c_size_t; TAM_ = core.retro_serialize_size()


def guarda(): b = C.create_string_buffer(TAM_); core.retro_serialize(b, C.c_size_t(TAM_)); return b
def volta(b): core.retro_unserialize(b, C.c_size_t(TAM_))
def imagem(): d, w, h, p = t.est['img']; return hashlib.md5(b''.join(d[l * p:l * p + w * 2] for l in range(h))).digest() + bytes([w >> 8])


ligou, SOM = [], []                       # a imagem e o som de cada quadro de um jogo que acabou de ligar
def anda(imagens, sons):
    t.audio.clear(); t.est['grava'] = True; roda(1); t.est['grava'] = False
    imagens.append(imagem()); a = np.frombuffer(bytes(t.audio), np.int16).astype(float); sons.append(float((a ** 2).mean()) if len(a) else 0.)
TELA = 180 if any('sem_licenca' in k for k in simb) else 0      # a primeira tela (sem_licenca.h) so aparece ao ligar, nunca no Reset: o resto e igual, 180 quadros depois
for _ in range(N + 60 + TELA): anda(ligou, SOM)
del ligou[:TELA], SOM[:TELA]
def volume(x): return 10 * np.log10(np.add.reduceat(np.array(x[:N]), range(0, N, 60)) / 60 + 100)          # um numero por segundo, em dB
core.retro_get_memory_data.restype = C.c_void_p
def saves(): return C.string_at(core.retro_get_memory_data(0), 16384)


def confere(nome):
    """Aperta o Reset e ve se cada imagem existe no jogo que acabou de ligar, no mesmo momento (ou uns quadros antes ou depois), se o som tem o mesmo volume e se os saves ficaram."""
    antes = saves(); core.retro_reset(); im, so = [], []
    for _ in range(N): anda(im, so)
    olha = range(PASSO, N, PASSO); certas = sum(any(im[q] == ligou[k] for k in range(max(0, q - FOLGA), q + 60)) for q in olha); d = float(np.abs(volume(so)[2:] - volume(SOM)[2:]).mean())
    ok = certas >= len(olha) - 1 and d < 1.5 and saves() == antes
    print(f"{'certo ' if ok else 'ERRADO'} {nome}: {certas} de {len(olha)} imagens iguais as de quem acabou de ligar; volume {d:.1f} dB de diferenca; saves {'iguais' if saves() == antes else 'MUDARAM'}", flush=True)
    return ok


ruins = feitos = 0
so = os.environ.get('SO')                   # testes: so os momentos com esta palavra no nome
def prova(nome):
    global ruins, feitos
    feitos += 1
    if PARTE is not None and feitos % 4 != PARTE or so and so not in nome: return
    e = guarda(); ruins += not confere(nome); volta(e)


for q in range(N + 60, 1300 if so else 21000):              # a demonstracao inteira: titulo, Feira, lutas, cortinas, creditos, trocas de cena com a tela preta
    roda(1)
    if q % 700 == 0: prova(f"demonstracao, quadro {q}, cena {var('cena_atual')}{', luta' * bool(var('em_batalha', u8))}")
core.retro_reset(); ate_o_quarto(); poke8(simb['mem'], 3); quarto = guarda(); prova('quarto do Crono')
for c, x, y, nome in ((5, 24, 45, 'Feira'), (464, 33, 18, 'Fim dos Tempos'), (280, 25, 13, 'festa, com a caixa de fala')): volta(quarto); entra(c, x, y); roda(200); prova(nome)
volta(quarto); entra(5, 24, 45); d = simb['destino']; poke16(d, 280); poke8(d + 4, 25); poke8(d + 5, 13); poke8(simb['saindo'], 1); roda(14); prova('no meio da troca de cena')
volta(quarto); entra(MUNDO, 40, 40); roda(120); prova(f"mapa-mundi, cena {var('cena_atual')}")
for n, nome in ((0, 'corrida de motos'), (0x81, 'tunel do tempo'), (0x2A, 'voo do Epoch'), (0x9B, 'portal')):     # as telas de Mode 7
    volta(quarto); d = simb['destino']; poke16(d, 5); poke8(d + 4, 24); poke8(d + 5, 45); v = var('m7_vezes'); poke8(simb['tunel'], n + 1); poke8(simb['saindo'], 1); roda(300)
    prova(f"Mode 7, {nome}{'' if var('m7_vezes') == v else ' (JA TINHA ACABADO)'}")
core.retro_reset(); t.BOT.update(X=10); core.retro_set_controller_port_device(0, 0x201); ate_o_quarto(); roda(300); solto = guarda()
for _ in range(20):
    roda(4, 'X'); roda(80)
    if u8(simb['menu_aberto']): break
    roda(4, 'A'); roda(30)
prova(f"menu {'aberto' if u8(simb['menu_aberto']) else 'NAO ABRIU'}")
volta(solto); entra(MUNDO, 40, 40); roda(200); antes = saves()              # no mapa: salva de verdade (menu, ultima figura, primeira vaga) e reinicia
for b in ('X', *['RIGHT'] * 5, 'A', 'A'): roda(4, b); roda(130)
prova('depois de salvar' if saves() != antes else 'depois de salvar (NAO SALVOU: esta ROM nao tem memoria neste emulador)')
core.retro_set_controller_port_device(0, 1)
print(f'FALHOU em {ruins}' if ruins else 'reinicio limpo'); sys.stdout.flush(); os._exit(bool(ruins))
