"""Converte as musicas da ROM para o chip de som do Mega Drive (res/musica_NN.vgm, que o SGDK transforma em XGM2).
As notas, o andamento e os volumes saem da ROM; os timbres sao os de timbres.py; em VOZES fica quem toca cada voz."""
import json, math, os, struct, subprocess, sys, wave
import numpy as np
from pathlib import Path
from empacota import empacota, CASAS
from partitura import Musica
from timbres import ATAQUE, TIMBRES, AMOSTRA, GRAVADO, BATERIA, do_chip
def reduz_ef(*a):                               # import adiado: efeitos.py importa musica.py
    from efeitos import reduz; return reduz(*a)
# mar e gaivotas da musica 17: o filtro dos efeitos (pedido autor, 15/12/2026: tirava o metalico)
from amostras import nota, reduz, bytes8, realce, dados, instrumentos, brr, PERIODO, TAXA, queda_exata, numero, envelope
from rom import ROM

RAIZ = Path(__file__).resolve().parent.parent
QUADRO = 1 / 59.9228                            # segundos por quadro do Mega Drive (o original faz 60,0988)
TIQUE = 14.296e-3 * 88                          # segundos por tique vezes o andamento (medido na musica 30)
# voz do original -> canal: 0 a 4 = FM; "3a"/"3b" = metades do canal 3 (duas notas com 2 operadores). O canal 5 vira os 3 de som gravado.
VOZES = {15: {0: 0, 1: 1, 2: 3, 3: 4, 6: "3a", 7: "3b"},
         30: {0: 0, 1: 1, 2: 3, 3: 4, 4: "3a"},
         48: {0: 0, 5: 1, 2: 2, 3: 3, 7: 4},     # 1, 4 e 6 so na cama. Tambem existem p0 a p2 = canais de onda quadrada (p02 = a nota no 0 e a oitava dela no 2)
         24: {0: 0, 1: 1, 2: 2, 3: 3, 6: 4},
         1: {0: 0, 1: 1, 2: 4, 3: 3, 4: "3a", 5: "3b", 6: "3b"},      # 4, 5 e 6 sao as vozes 0, 1 e 2 repetidas 216 ms depois, a 40% (o eco escrito na partitura)
         6: {v: None for v in range(6)}}         # canal de cada trecho em TRECHOS
# canais que mudam no meio da musica: (tique em que comeca, {voz: canal}). Meio canal so para quem o ajusta_real.py mostra que cabe nele, e nunca voz de lado
TRECHOS = {6: [(0, {5: 0, 1: 1, 2: 3, 3: 4, 4: 2}), (576, {4: 0, 1: 1, 2: 3, 3: 4}), (1152, {0: 0, 1: 1, 4: 3, 3: 4, 2: 2}),
               (2304, {0: 2, 1: 1, 4: 0, 3: 4, 2: 3}), (3456, {0: 0, 1: 1, 4: 3, 3: 4, 2: "3a", 5: "3b"}),
               (5016, {0: "3b", 1: 1, 2: 3, 3: 4, 4: "3a", 5: 0}), (6144, {0: "3b", 1: 1, 2: 3, 3: 4, 4: 0, 5: "3a"})]}
ADIANTA = {6: 1, 48: 1, 24: 1}                                # quadros que o som gravado sai antes: o motor demora uns 20 ms para comecar a toca-lo, e o FM nao
REVEZA = {1: (5, 6)}                             # duas vozes no mesmo canal: cada nota acaba quando a outra voz entra (sinos, que a essa altura ja cairam 20 decibeis)
CAUDA = {1: ({0, 3, 4, 5, 6}, 15, 6), 6: ({0, 1, 2, 3, 4}, 15, 6), 24: ({0, 1, 2, 3, 6}, 15, 6)}            # eco curto (80 ms) feito com o fim da nota: vozes, quanto cai ao soltar (0,75 dB cada) e ritmo com que some
PCM_FORCA = {6: .76}                            # volume dos sons gravados contra o sintetizado
EQUILIBRIO = {1: {(0, 0x21): .71, (4, 0x21): .71, (1, 0x21): .73, (5, 0x21): .73, (2, 0x21): .85, (6, 0x21): .85, (3, 0x22): .60, (3, 0x20): .37},
              24: {(0, 0x20): 1.55, (0, 0x21): 1.14, (1, 0x22): .97, (2, 0x21): 1.25, (3, 0x21): 1.34, (6, 0x21): 1.04, (7, 0x23): 1.2, (4, 0x25): .95, (5, 0x24): .92},
              48: {(0, 0x21): 1.6, (1, 0x25): .66, (2, 0x25): .58, (1, 0x22): 1.3, (2, 0x22): 1.05, (3, 0x22): 1.08, (5, 0x20): .55, (7, 0x20): .55, (5, 0x23): .8, (6, 0x23): .8, (7, 0x23): .8, (7, 0x24): .92},
              6: {(0, 0x29): 1.14, (0, 0x21): .86, (0, 0x20): .77, (1, 0x23): 1.43, (1, 0x22): 1.4, (2, 0x22): 1.38, (2, 0x21): .9, (3, 0x22): 1.38, (3, 0x21): .68,
                  (4, 0x22): 1.31, (4, 0x21): .6, (5, 0x22): 1.09, (5, 0x21): .9, (5, 0x27): 1.4, (6, 0x22): .8, (7, 0x26): 1.25}}     # (voz, instrumento): acerto de volume, medido por comparar_vozes.py
AFINA = {1: {(3, 0x20): -15},
         24: {(0, 0x21): -10, (0, 0x20): 2, (1, 0x22): 7, (2, 0x21): -7, (3, 0x21): -9, (6, 0x21): -10},
         48: {(5, 0x20): -12, (7, 0x20): -12},
         6: {(0, 0x21): 29, (0, 0x20): 18, (1, 0x23): 26, (2, 0x21): 46, (3, 0x21): 46, (4, 0x21): 46, (5, 0x21): 46}}     # centesimos de semitom: o tom que a amostra
# tem de verdade enquanto a nota soa (o trecho que repete nao diz quantos ciclos tem). Medir na gravacao do SNES toda vez: sem isto os instrumentos desafinam entre si
PRATO = {6: (7, 0x26, 3.2)}                     # voz e instrumento que ganham o agudo acima de 6,5 kHz no ruido do chip
# som gravado com mistura: canal -> [(voz, instrumentos; "P" = bateria)]. Cada gravacao leva tudo o que ainda soa no canal
MISTURA = {48: {0: [(1, {0x25}), (2, {0x25})], 1: [(5, {0x23}), (6, {0x23}), (7, {0x23, 0x24})]},
           24: {0: [(4, {"P"})], 1: [(5, {0x24}), (7, {"P", 0x23})]},
           # no final, a voz 7 passa para o outro canal: separada da 5, as gravacoes se repetem e cabem no limite do motor (123)
           124: {0: [(4, {"P"}), (7, {"P"}, 10608, 10 ** 9)], 1: [(5, {0x24, 0x23}), (7, {"P"}, 0, 10608), (7, {0x23})]},
           6: {0: [(7, {"P"}), (0, {0x29})], 1: [(6, {"P", 0x22}), (5, {"P"})]}}
# PADRAO DE PALCO (14/12/2026): CAMA = acordes longos (cordas, coro) tocados pelas amostras da ROM, misturados numa gravacao so, com o eco exato do SNES. {canal: [(tique em que comeca,
# tique em que acaba, {(voz, instrumento): (parte seca, parte que vai para o eco)})]}. O FM fica com a melodia e com as vozes de lado, que a gravacao (no centro) nao abre
CAMA = {48: {0: [(960, 2496, {(0, 0x21): (0, 1), (1, 0x22): (1.12, 1), (2, 0x22): (.65, 1), (3, 0x22): (.6, 1), (4, 0x20): (1.08, 1), (5, 0x20): (.6, 1), (6, 0x20): (.95, 1), (7, 0x20): (.3, 1)})]}}
CAMA_FORCA = {48: .62}
# eco do SNES nas vozes do FM, em canais livres: musica -> [(voz, canal, quantas voltas de 80 ms, ate que tique)]; cada volta volta a 63% da anterior
VOLTAS = {48: [(0, 2, 1, 960), (0, 3, 2, 960), (0, 4, 3, 960)]}
MESTRE = {48: 192, 24: 168, 6: 200, 1: 255, 17: 255, 18: 255}                # volume com que o jogo toca cada uma (255 = todo)
LADO = {15: {1: 1, 2: -1}, 30: {2: 1, 3: -1}}                      # vozes abertas para os lados (-1 esquerda, 1 direita)
ECO = {15: {}, 30: {0: "b"}}                            # voz repetida, mais baixa, na metade do canal 3
SOLO = {15: {4: 0, 5: 1}, 30: {5: 0}}                             # voz com som gravado -> canal. No maximo 2 sons gravados por musica: com 3 o motor atrasa
PAR = {15: {}, 30: {(6, 7): (1, .35)}}                  # duas vozes numa gravacao so -> canal e segundos
SECAS = {15: (4, 5)}                            # vozes gravadas que no original nao tem eco
INTRO = {30: 0}                                 # trecho antes do laco tocado so por som gravado: vira uma gravacao unica neste canal
BASE = 9                                        # atenuacao da nota mais forte (0,75 dB cada)
CHEIO = 5445.0                                  # amplitude do original que vira o volume maximo
GAIVOTA = 17                                    # quadro da gravacao em que a musica 17 comeca
ONDA = .40                                      # volume das ondas gravadas
ESPUMA = 1.0                                    # atenuacao do agudo das ondas, feito com o ruido do chip
CHIADO = 32
SINO_FORCA = .37
QUADRADA = .33                                  # 1o harmonico da onda quadrada no maximo, contra o do FM
GANHO = 1.35                                    # poe as musicas no mesmo volume da 15 e da 30, ja aprovadas
ECO_S = {48: .080, 24: .080}                    # segundos do eco do SNES nos sons gravados (EDL = 5); as outras ficam nos 240 ms em que foram aprovadas
LENTA = {48}                                    # notas longas que somem devagar: o volume desce por nos, de 0,75 em 0,75 dB (o ritmo do chip e grosso demais)
ECOA = {48, 24}                                 # musicas em que a bateria tem eco
ECO_VOZ = {}                                    # receitas novas: musica -> (vozes que tem eco no SNES, volume do eco, quanto volta, segundos), lidos dos registradores
USA_RECEITA = set()                             # musicas que eram so gravadas e agora saem por receita.py
ESCALA = 10 ** (-BASE * .75 / 20) * 8191 / CHEIO / 64     # amplitude do original -> 8 bits, no mesmo nivel do FM

TRECHO_AUTO, REVEZA_T = set(), {}             # receita com TRECHOS: nota que passa do corte acaba quando a outra voz entra no canal; revezamento so dentro do trecho
TIQUE_FATOR = {}
AJUSTE = {}                                     # musica -> ajustes achados por acerta.py: ganho, vol e lado por voz, brilho (TL dos moduladores), forma (chiado dos 8 bits)
# Musicas feitas pelo comando unico (receita.py N): as opcoes acima, achadas sozinhas, ficam em receitas/NN.json e valem no lugar das de mao
for f_ in sorted((RAIZ / "ferramentas/receitas").glob("*.json")):
    j_, k_ = json.loads(f_.read_text()), int(f_.stem); par = lambda q: {(int(a.split()[0]), int(a.split()[1], 16)): b for a, b in q.items()}
    if j_.get("usa") is False:                  # continua indo como som gravado (a 33): so os ajustes valem, e a ordem das musicas na ROM nao muda
        AJUSTE[k_] = json.loads(os.environ["AJUSTE"]) if os.environ.get("AJUSTE") and int(os.environ["AJUSTE_N"]) == k_ else j_.get("ajuste", {}); continue
    VOZES[k_] = {int(a): b for a, b in j_["vozes"].items()}; EQUILIBRIO[k_], AFINA[k_] = par(j_["equilibrio"]), par(j_["afina"]); MESTRE[k_] = j_["mestre"]; ADIANTA[k_] = 1; ECO_S[k_] = .080
    CAUDA[k_] = (set(j_["eco"]), 15, 6); REVEZA.pop(k_, 0); TRECHOS.pop(k_, 0); MISTURA.pop(k_, 0)
    if j_["reveza"]: REVEZA[k_] = tuple(j_["reveza"])
    if j_.get("trechos"): TRECHOS[k_] = [(a, {int(v): c for v, c in m_.items()}) for a, m_ in j_["trechos"]]; TRECHO_AUTO.add(k_); REVEZA_T[k_] = [tuple(q) for q in j_.get("reveza_trechos", [])]
    if "tique" in j_: TIQUE_FATOR[k_] = j_["tique"]
    if os.environ.get("AJUSTE") and int(os.environ["AJUSTE_N"]) == k_: j_["ajuste"] = json.loads(os.environ["AJUSTE"])      # acerta.py experimentando
    AJUSTE[k_] = j_.get("ajuste", {})
    if "tique" in AJUSTE[k_]: TIQUE_FATOR[k_] = AJUSTE[k_]["tique"]
    if j_.get("usa"): USA_RECEITA.add(k_)
    if j_.get("ecoa"): ECOA.add(k_); ECO_VOZ[k_] = (set(j_["ecoa"][0]), *j_["ecoa"][1:]); ECO_S[k_] = j_["ecoa"][3]
    if j_["grava"]: MISTURA[k_] = {int(a): [(v, {"P" if i == "P" else int(i, 16) for i in q}) for v, q in b] for a, b in j_["grava"].items()}      # bateria sem eco, como na Feira


class Nota(list):
    """[tique, duracao, hertz, instrumento, amplitude, pan, vibrato, semitom] e mais: ar e sr (envelope), bateria, ligada (sem novo ataque),
    rampa (volume que muda durante a nota: [(tique, amplitude)])."""


def notas(m, v):
    """O volume e o do original: volume da nota x volume da voz x volume com que o jogo toca a musica."""
    r, oit, tr, ins, vol, pan, vib, rampa, ar, sr, perc, liga, voz, vai, gira = [], 0, 0, 0, 0, 64, None, None, None, None, False, False, 128, None, None
    antigo = m.n in (15, 30); I = instrumentos(m.n)
    entre = lambda r, t: r[2] + (r[3] - r[2]) * min(1, (t - r[0]) / r[1])
    for e in m.vozes[v]:
        if e[1] == "cmd":
            c, x = e[2], e[3]
            if c in (0xC4, 0xC5):
                if rampa and not antigo: vol = entre(rampa, e[0])
                rampa = None
            if c in (0xC6, 0xC7):
                if vai: pan = entre(vai, e[0])
                vai = None
            if c == 0xD6: oit = x[0]
            elif c == 0xD7: oit += 1
            elif c == 0xD8: oit -= 1
            elif c == 0xD9: tr = x[0] - 256 if x[0] > 127 else x[0]      # com sinal: a 12 usa FF = meio tom abaixo
            elif c == 0xDA: tr += x[0] - 256 if x[0] > 127 else x[0]
            elif c == 0xDC: ins, ar, sr = x[0], None, None
            elif c == 0xC4: vol = x[0]
            elif c == 0xC5: rampa = (e[0], x[0], vol, x[1])
            elif c == 0xC6: pan = x[0]
            elif c == 0xC7: vai = (e[0], x[0], pan, x[1])
            elif c == 0xC9: vib = x
            elif c == 0xCA: vib = None
            elif c == 0xCD: gira = (e[0], x[0], x[1])
            elif c == 0xCE: gira = None
            elif c == 0xDD: ar = x[0]
            elif c == 0xE0: sr = x[0]
            elif c == 0xE1: ar = sr = None
            elif c == 0xE4: liga = True
            elif c == 0xE5: liga = False
            elif c in (0xFB, 0xFC): perc = c == 0xFB
            elif c == 0xFD: voz = x[0]
        elif e[1] == "nota":
            n, i, lado = oit * 12 + e[2] + tr, ins, pan
            if rampa: vol = entre(rampa, e[0])
            if vai: lado = entre(vai, e[0])
            if gira:                            # vai e volta entre os lados; medido na musica 48
                f = (e[0] - gira[0] + gira[1] / 3) / (2 * gira[1]) % 1; lado = 64 + gira[2] * .46 * (1 - abs(4 * f - 2))
            if perc: i, n, lado = BATERIA[m.n][e[2]] if m.n in BATERIA else ROM[0x71871 + 36 * m.n + 3 * e[2]:][:3]      # tabela da ROM: 12 notas por musica (instrumento, semitom, lado)
            if antigo: (passo, ciclos, h1), k = AMOSTRA[m.n][i], .34
            else: (passo, ciclos, h1), k = dados(numero(I, i)), voz * MESTRE[m.n] / 65536 * GANHO * EQUILIBRIO.get(m.n, {}).get((v, i), 1) * AJUSTE.get(m.n, {}).get("ganho", 1) * AJUSTE.get(m.n, {}).get("vol", {}).get(str(v), 1)
            hz = 32000 * 2 ** ((n + passo + AFINA.get(m.n, {}).get((v, i), 0) / 100) / 12) / 4096 * ciclos
            perde = (3.5 if v == 0 else 1.5) * GANHO * EQUILIBRIO.get(m.n, {}).get((v, i), 1) / k if m.n in LENTA and (rampa or vol < 60 and v < 3) else 0      # com o volume em rampa, as contas inteiras do SNES perdem 1,5 unidade (lido nos registradores); a voz 0, que anda de lado a lado, perde mais (medido)
            vale = lambda x: max(0, x - perde)
            z = Nota([e[0], e[3], hz, i, h1 * vale(vol) * k / 128, lado, vib, n])
            z.ar, z.sr, z.bateria, z.rampa, z.anda, z.v = ar, sr, perc, [], [], v
            z.ligada = liga and bool(r) and r[-1][0] + r[-1][1] == e[0] and r[-1][3] == i
            z.ganho, z.amostra = vale(vol) * k / 128, None if antigo else numero(I, i)
            r.append(z)
        elif e[1] == "liga" and r and r[-1][0] + r[-1][1] == e[0]:
            r[-1][1] += e[2]
        if e[1] in ("nota", "liga") and vai and r and m.n in CAMA:
            for t in range(e[0] + 12, min(e[0] + e[-1], vai[0] + vai[1] + 12), 12): r[-1].anda.append((t, entre(vai, t)))
        if e[1] in ("nota", "liga") and rampa and r and not antigo:
            for t in range(e[0] + 12, min(e[0] + e[-1], rampa[0] + rampa[1] + 12), 12): r[-1].rampa.append((t, h1 * max(0, entre(rampa, t) - (perde if e[1] == "nota" else 0)) * k / 128))
    return r


class Chip:
    """Guarda o que ja foi escrito em cada quadro; so manda o que mudou."""
    ORDEM = (0, 2, 1, 3)                        # op1, op2, op3, op4 -> ordem dos registradores

    def __init__(self):
        self.q, self.saida, self.cache = 0, {}, {}

    def ym(self, porta, reg, val, sempre=False):
        if not sempre and self.cache.get((porta, reg)) == val:
            return
        self.cache[porta, reg] = val
        self.saida.setdefault(self.q, []).append(bytes((0x52 + porta, reg, val)))

    def psg(self, val):
        self.saida.setdefault(self.q, []).append(bytes((0x50, val)))

    def op(self, ch, o, base, val):
        self.ym(ch // 3, base + ch % 3 + 4 * self.ORDEM[o], val)

    def timbre(self, ch, t, ops=(0, 1, 2, 3)):
        if t.get("algo") is not None:
            self.ym(ch // 3, 0xB0 + ch % 3, t["fb"] << 3 | t["algo"])
        for o in ops:
            mul, dt, tl, ar, d1, d2, sl, rr = t["ops"][o]
            self.op(ch, o, 0x30, (dt if dt >= 0 else 4 - dt) << 4 | mul)
            self.op(ch, o, 0x50, ar)
            self.op(ch, o, 0x60, d1)
            self.op(ch, o, 0x70, d2)
            self.op(ch, o, 0x80, sl << 4 | rr)
            self.op(ch, o, 0x40, tl)

    @staticmethod
    def fnum(hz):
        b = 0
        while b < 7 and hz * 2 ** (21 - b) / 53267 >= 1240: b += 1
        return b << 11 | min(2047, round(hz * 2 ** (21 - b) / 53267))

    def freq(self, ch, hz):
        f = self.fnum(hz); p, c = ch // 3, ch % 3
        if self.cache.get(("f", ch)) != f:
            self.cache["f", ch] = f
            self.ym(p, 0xA4 + c, f >> 8, True); self.ym(p, 0xA0 + c, f & 255, True)

    def inteiro(self, ch, hz):                  # no canal 3 (modo especial) cada operador tem a sua frequencia
        if ch == 2:
            for o in range(4): self.freq3(o, hz)
        else: self.freq(ch, hz)

    def freq3(self, o, hz):                     # frequencia de um operador do canal 3 no modo especial
        f = self.fnum(hz); r = (0xA9, 0xAA, 0xA8, 0xA2)[o]
        if self.cache.get(("g", o)) != f:
            self.cache["g", o] = f
            self.ym(0, r + 4, f >> 8, True); self.ym(0, r, f & 255, True)

    def tecla(self, ch, ops): self.ym(0, 0x28, ops << 4 | (ch if ch < 3 else ch + 1), True)

    def pan(self, ch, p, pms=0): self.ym(ch // 3, 0xB4 + ch % 3, {-1: 0x80, 0: 0xC0, 1: 0x40}[p] | pms)


def volume(amp, t):                             # TL da portadora para a amplitude pedida
    return max(0, min(127, round(20 * math.log10(CHEIO * t["forca"] / max(amp, 1)) / .75) + BASE))


def tique(n, andamento):                         # o relogio do SNES anda de 1/8000 s: conferido em 88, 98 e 130
    # TIQUE_FATOR (receitas/NN.json, "tique"): o andamento medido na gravacao do SNES (out/acerta_tempo.py). A conta de cima erra ate 1% em algumas (22: 1,0% lenta; 8: 0,5% rapida) [CERTO: out/notas_jan.py]
    return (TIQUE / andamento if n in (15, 30) else math.ceil(10000 / andamento) / 8000) * TIQUE_FATOR.get(n, 1)


FINAIS = {124: (24, 3)}                         # a 24 como toca na demonstracao: sai do laco na 3a passagem pela porta e vai para o final, que so existe ai
USADAS = {44, 1, 2, 7, 8, 12, 16, 21, 22, 27, 28, 33, 36, 41, 42, 43, 46, 60, 61, 69}       # das musicas de receita.py, as que alguma cena ja toca: so elas entram na ROM
NO_FIM = set()                                  # entram na ROM, mas coladas depois de todas (cartucho.py): nao mudam o lugar das outras. Teste de 16/12/2026 (parte 5) com a 55: as outras ficam no mesmo lugar, mas o som do quarto ainda muda (um som 4 quadros antes em 44,5 s e 68,6 s; out/som_env.py). Sem ela, igual. Fica fora
NO_JOGO = {55}                                  # 55 fora (16/12/2026): na volta pela 113 o SNES a toca no tunel (out/mt113_s.txt), mas com ela na ROM o fim do som da demonstracao muda (quadros 11100 a 11180, out/igd_*.npz; sem ela fica igual) e a causa nao foi achada. Antes: def converte(n):


def converte(n):
    arq = n; n, final = FINAIS.get(n, (n, 0))
    m, c = Musica(n, final), Chip()
    tempo, segundos, rampa = 0, [0.0], None     # segundos[t] = instante do tique t (o andamento pode mudar aos poucos)
    ultimo = max(e[0] + (e[3] if e[1] == "nota" else e[2] if e[1] != "cmd" else 0) for z in m.vozes for e in z)
    ritmo = {e[0]: (e[2], e[3]) for e in m.vozes[0] if e[1] == "cmd" and e[2] in (0xF0, 0xF1)}
    for t in range(ultimo + 400):
        if t in ritmo:
            c_, x = ritmo[t]
            if c_ == 0xF0: agora, rampa = x[0], None
            else: rampa = (t, x[0], agora, x[1])
            tempo = tempo or agora
        if rampa: agora = rampa[2] + (rampa[3] - rampa[2]) * min(1, (t - rampa[0]) / rampa[1])
        segundos.append(segundos[-1] + tique(n, agora))
    seg = lambda t: segundos[int(t)] + (t - int(t)) * tique(n, tempo)
    quadro = lambda t: round(seg(max(0, t)) / QUADRO)
    volta = next((v for v in m.volta if v), None)
    fim = quadro(volta[1]) if volta else quadro(ultimo) + (0 if n in (15, 30) else 75)      # com folga: sem ela as ultimas notas ficavam repetindo baixinho para sempre
    laco = quadro(volta[0]) if volta else fim - 30      # a que nao repete fica dando voltas no silencio do fim
    ac = {}                                     # quadro -> [(prioridade, funcao)]
    def em(q, f, pri=1):
        if q < fim: ac.setdefault(q, []).append((pri, f))
    N = {v: notas(m, v) if str(v) in os.environ.get('VOZES', '01234567') else [] for v in range(8)}      # VOZES=13 gera so essas vozes, para conferir
    if n in REVEZA:
        ini = sorted(x[0] for v in REVEZA[n] for x in notas(m, v))
        for v in REVEZA[n]:
            for x in N[v]: x[1] = min([x[1]] + [t - x[0] for t in ini if t > x[0]])
    for a, b, vs in REVEZA_T.get(n, []):
        ini = sorted(x[0] for v in vs for x in N[v] if a <= x[0] < b)
        for v in vs:
            for x in N[v]:
                if a <= x[0] < b: x[1] = min([x[1]] + [t - x[0] for t in ini if t > x[0]])
    if n in TRECHO_AUTO:
        todas = {w: [y[0] for y in notas(m, w)] for w in range(8)}
        fisico = lambda c: 2 if str(c)[0] == "3" else c; junto = lambda c, d: c == d or (fisico(c) == fisico(d) and 2 in (c, d))
        for k in range(1, len(TRECHOS[n])):
            a, vz = TRECHOS[n][k]; va = TRECHOS[n][k - 1][1]
            for v, c in va.items():
                for x in N[v]:
                    if x[0] < a < x[0] + x[1]:
                        for w, d in vz.items():
                            ini = [t for t in todas[w] if t >= a] if w != v and junto(c, d) else []
                            if ini: x[1] = min(x[1], ini[0] - x[0])
    N_ = dict(N); GR = {}                       # vozes (ou partes delas) que viram som gravado saem do sintetizador
    for canal, lista in MISTURA.get(arq, MISTURA.get(n, {})).items():
        for v, quais, *faixa in lista:
            sai = lambda x: ("P" if x.bateria else x[3]) in quais and (not faixa or faixa[0] <= x[0] < faixa[1])
            GR.setdefault(canal, []).append([x for x in N[v] if sai(x)]); N[v] = [x for x in N[v] if not sai(x)]
    solto = lambda v: CAUDA[n][2] if n in CAUDA and v in CAUDA[n][0] else 11
    queda_ = lambda v: CAUDA[n][1] if n in CAUDA and v in CAUDA[n][0] else 0
    AJ = AJUSTE.get(n, {})
    def T_(x, modo, v=None):
        if n in TIMBRES: return TIMBRES[n][x[3]][modo]
        T = do_chip(x.amostra, modo, x.ar, x.sr, n, solto(v), x[2], n in LENTA and x[1] > 90); b = AJ.get("brilho", {}).get(str(v), 0)
        if b:                                   # menos (+) ou mais (-) modulacao: o que soa metalico ou abafado
            mod = (0,) if T["algo"] in (5, 6) else (0, 2)
            T = dict(T, ops=[(o[0], o[1], max(0, min(127, o[2] + b)), *o[3:]) if k in mod else o for k, o in enumerate(T["ops"])])
        return T
    def lado_(x, v):
        if n in LADO: return LADO[n].get(v, 0)
        if str(v) in AJ.get("lado", {}): return AJ["lado"][str(v)]
        return -1 if x[5] <= 40 else 1 if x[5] >= 88 else 0
    tl = {}
    antes = []
    if n in INTRO:
        antes = [x for v in VOZES[n] for x in N[v] if x[0] < volta[0]]
        assert all(x[3] in GRAVADO[n] for x in antes)
        for v in VOZES[n]: N[v] = [x for x in N[v] if x[0] >= volta[0]]
    def cai_(T, quadros):                       # volume que sobra depois de tantos quadros
        y = queda_exata(T["sr"]); return float(np.interp(quadros * QUADRO * 32000 / PERIODO[T["sr"]], np.arange(len(y)), y))

    def desce(T, a, b):                         # (quadro, volume) de cada degrau de 0,75 dB
        if not T.get("lenta"): return []
        r, ant = [], 0
        for q in range(a + 1, b):
            g = cai_(T, q - a); z = round(-20 * math.log10(max(g, 1e-5)) / .75)
            if z != ant: r.append((q, max(g, 1e-5))); ant = z
        return r

    def simples(v, ch, X):
        for k, x in enumerate(X):
            (t, d, hz, i, amp, pan, vib, _), T, lado = x, T_(x, "cheio", v), lado_(x, v)
            a, b = quadro(t), quadro(t + d - 2.4)
            onde_ = [lado]                      # lado em que a nota esta agora (pode andar)
            def forca(amp, hz=hz, T=T, onde_=onde_, mais=0):
                lado = onde_[0]
                vt = mais + volume(amp * (1.6 if lado else 1), T)      # de um lado so, o original toca mais forte naquele lado
                for o, r in T["port"]: c.op(ch, o, 0x40, max(0, min(127, vt + r - round(20 * math.log10(realce(hz * T["ops"][o][0])) / .75))))
            def liga(hz=hz, amp=amp, T=T, lado=lado, forca=forca, ligada=x.ligada):
                if not ligada: c.tecla(ch, 0); c.timbre(ch, T); c.pan(ch, lado, T.get("pms", 0))
                forca(amp); c.inteiro(ch, hz)
                if not ligada: c.tecla(ch, 15)
            em(a, liga)
            if not (k + 1 < len(X) and X[k + 1].ligada):
                fica = x.rampa[-1][1] if x.rampa else amp
                em(max(a + 1, b), lambda fica=fica, forca=forca: (c.tecla(ch, 0), queda_(v) and forca(fica, mais=queda_(v))), 0)
            for tr, am in x.rampa: em(quadro(tr), lambda am=am, forca=forca: forca(am), 2)
            for q, g in desce(T, a, b): em(q, lambda am=amp * g, forca=forca: forca(am), 2)
            ant = lado
            for tr, pa in x.anda:
                novo = -1 if pa <= 40 else 1 if pa >= 88 else 0
                if novo != ant and quadro(tr) < b:
                    em(quadro(tr), lambda novo=novo, onde_=onde_, forca=forca, T=T, am=amp * (cai_(T, quadro(tr) - a) if T.get("lenta") else 1): (onde_.__setitem__(0, novo), c.pan(ch, novo, T.get("pms", 0)), forca(am)), 3); ant = novo
            if T.get("lenta") and not (k + 1 < len(X) and X[k + 1].ligada): em(max(a + 1, b), lambda: c.tecla(ch, 0), 2)
            if vib:                             # vibrato do proprio chip (4 Hz), em dois degraus: nao pesa no processador de som
                ini = quadro(t + vib[0])
                for q, p in ((ini, 1), (ini + 33, 2)):
                    if q < b: em(q, lambda p=p, lado=lado: c.pan(ch, lado, p), 2)

    def meio(v, lado, X):                       # metade do canal 3
        ops, mask = ((0, 1), 3) if lado == "a" else ((2, 3), 12)
        for x in X:
            t, d, hz, i, amp, pan, vib, _ = x
            a, b, T = quadro(t), quadro(t + d - 2.4), T_(x, "meio" if n in TIMBRES else "meio_" + lado, v)
            def liga(hz=hz, amp=amp, T=T):
                tl["k"] = tl.get("k", 0) & ~mask
                c.tecla(2, tl["k"]); c.timbre(2, T, ops); c.pan(2, 0, T.get("pms", 0))
                if n in TRECHOS and lado == "b" and c.cache.get((0, 0xB2), 0) & 7 != 4: c.ym(0, 0xB2, 4)      # o canal inteiro usou outro algoritmo
                sobe = 0 if n in TIMBRES else round(20 * math.log10(realce(hz * T["ops"][ops[1]][0])) / .75)
                tl[lado] = max(0, volume(amp, T) - sobe); c.op(2, ops[1], 0x40, tl[lado])
                for o in ops: c.freq3(o, hz)
                tl["k"] |= mask; c.tecla(2, tl["k"])
            def solta():
                tl["k"] = tl.get("k", 0) & ~mask; c.tecla(2, tl["k"])
                if queda_(v): c.op(2, ops[1], 0x40, min(127, tl[lado] + queda_(v)))
            if vib and n in TRECHOS:
                for q, p in ((quadro(t + vib[0]), 1), (quadro(t + vib[0]) + 33, 2)):
                    if q < b: em(q, lambda p=p: c.pan(2, 0, p), 2)
            em(a, liga); em(max(a + 1, b), solta, 0)
            for q, g in desce(T, a, b): em(q, lambda g=g, amp=amp, T=T, hz=hz: c.op(2, ops[1], 0x40, max(0, volume(amp * g, T) - round(20 * math.log10(realce(hz * T["ops"][ops[1]][0])) / .75))), 2)

    def quadrada(v, k, oitava=None):                         # canal de onda quadrada: o volume de cada quadro e nosso
        for x in N[v]:
            for k_, hz, abaixo in ((k, x[2], 1), (oitava, 2 * x[2], .6)):      # a quadrada nao tem os harmonicos pares: a oitava, num segundo canal, traz o 2o e o 6o
                if k_ is None: continue
                t, d, _, i, amp, *_ = x; T = do_chip(x.amostra, "cheio", x.ar, x.sr); amp *= abaixo; lenta = n in LENTA and T["sr"]
                a, b = quadro(t), quadro(t + d - 2.4); per = round(3579545 / 32 / hz); assert 0 < per < 1024
                em(a, lambda per=per, k=k_: [c.psg(0x80 | k << 5 | per & 15), c.psg(per >> 4)])
                ant = None
                for q in range(a, b + 8):
                    s = (q - a) * QUADRO
                    y = amp * min(1, (s + QUADRO) / T["sobe"]) * (cai_(T, q - a) if lenta else 10 ** (-T["cai"] * s / 20)) * (1 if q < b else .6 ** (q - b + 1))
                    z = max(0, min(15, round((20 * math.log10(CHEIO * QUADRADA / max(y, 1)) + BASE * .75) / 2)))
                    if z != ant: em(q, lambda z=z, k=k_: c.psg(0x90 | k << 5 | z), 2); ant = z
                em(b + 8, lambda k=k_: c.psg(0x9F | k << 5), -1)

    def eco_fm(v, lado):                        # melodia repetida 240 ms depois, 10 dB abaixo, na metade livre do canal 3
        N["eco"] = [x for x in N[v] if "eco" in TIMBRES[n][x[3]]]
        ops, mask = ((0, 1), 3) if lado == "a" else ((2, 3), 12)
        for t, d, hz, i, amp, *_ in N["eco"]:
            a = quadro(t) + 14; b = quadro(t + d - 2.4) + 14; T = TIMBRES[n][i]["eco"]
            def liga(hz=hz, amp=amp, T=T):
                tl["k"] = tl.get("k", 0) & ~mask
                c.tecla(2, tl["k"]); c.timbre(2, dict(T, algo=None), ops)
                c.op(2, ops[1], 0x40, volume(amp * .3125, T))
                for o in ops: c.freq3(o, hz)
                tl["k"] |= mask; c.tecla(2, tl["k"])
            def solta():
                tl["k"] = tl.get("k", 0) & ~mask; c.tecla(2, tl["k"])
            em(a, liga); em(max(a + 1, b), solta, 0)

    banco, onde = bytearray(), {}               # som gravado: cada nota diferente entra uma vez so
    def grava(chave, partes, total, gate, espera=0, eco=.3125):
        if chave not in onde:
            y = 0
            for k, i, amp, *antes in partes:          # antes = (quando comecou, quanto durou)
                num, queda = GRAVADO[n][i]
                ini, g = antes or (0, gate)
                z = nota(num, 2 ** ((k + AMOSTRA[n][i][0]) / 12) / 4096, g, total - ini, queda, amp / AMOSTRA[n][i][2], eco)
                y = y + np.concatenate([np.zeros(max(0, int(total * 32000) - len(z))), z])[-int(total * 32000):]
            b = bytes8(np.concatenate([np.zeros(espera), reduz(y)]), ESCALA)
            onde[chave] = (len(banco), len(b)); banco.extend(b)
        return onde[chave]

    canais_pcm, canais_previstos, tocadas = [], [], []
    def pcm(q, canal, lugar):
        canais_previstos.append(canal)
        def f():
            c.saida.setdefault(c.q, []).append(b"\x93\0" + struct.pack("<I", lugar[0]) + b"\x01" + struct.pack("<I", lugar[1]))
            canais_pcm.append(canal); tocadas.append(lugar)
        em(q, f, 3)

    def gravada(v, canal):                      # uma voz inteira num canal: cada gravacao leva a cauda (eco) da nota anterior
        X = N[v]
        for k, (t, d, hz, i, amp, pan, vib, num) in enumerate(X):
            if v in SECAS.get(n, ()):
                g = round(seg(t + d) - seg(t), 2)
                pcm(quadro(t), canal, grava((num, i, round(amp / 100), g), [(num, i, amp)], g, g - .01, eco=0))
                continue
            a = X[k - 1]; passo = (t - a[0] if k else d) * TIQUE / tempo
            pcm(quadro(t), canal, grava((a[7], a[3], num, i, round(amp), d), [(a[7], a[3], a[4], -passo, a[1] * TIQUE / tempo - .02), (num, i, amp)],
                d * TIQUE / tempo + .03, d * TIQUE / tempo - .02))

    def juntas(va, vb, canal, total):           # duas vozes que batem juntas: uma gravacao so
        # a ferramenta do SGDK aceita uma nota gravada por quadro: esta sai um quadro antes, com 1 quadro de silencio no comeco
        A = {x[0]: x for x in N[va]}; B = {x[0]: x for x in N[vb]}
        for t in sorted(A.keys() | B.keys()):
            xs = [x for x in (A.get(t), B.get(t)) if x]; z = xs[-1]; g = min(z[1], 24)
            q = quadro(t); assert q > 0
            for q in {q - 1, fim - 1} if q == laco else {q - 1}: pcm(q, canal, grava(tuple((x[7], x[3], round(x[4])) for x in xs) + (g,), [(x[7], x[3], x[4]) for x in xs],
                total if g < 24 else 1.4, g * TIQUE / tempo if g < 24 else 1.3, round(TAXA * QUADRO)))

    def parecida(q, c, ja):
        """Gravacoes que podem servir no lugar de outra. Outra volta do laco cai em quadros arredondados de outro jeito: vale ate 1 quadro de diferenca no resto do que ja soava.
        No final (que nao cabia no limite de 123 gravacoes do motor), vale tambem: bateria ate 4,5 dB diferente, harpa ate 1,5 dB e, do que ja soava, so o grave."""
        solto = q >= quadro(10608) - 10
        def essencia(k): return [h for h in k[0] if h[0] <= 0 or h[1] == 8 or h[1] == 23 and len(k[0]) == 1] if solto else list(k[0])
        def igual(a, b):
            g = (3 if a[1] in (30, 36) else 1) if solto else 0
            return a[1:3] == b[1:3] and abs(a[3] - b[3]) <= g and a[5] == b[5] and abs(a[0] - b[0]) < (3.5 if solto else 2) and (abs(a[4] - b[4]) < 3 or solto and min(a[4], b[4]) < 9)
        x = essencia(c)
        for k in ja:
            y = essencia(k)
            if len(x) == len(y) and (abs(k[1] - c[1]) < 2.2 * QUADRO or solto and (len(x) == 1 or k[1] >= c[1])) and all(igual(*z) for z in zip(x, y)): return k
        return c

    iguais = {}
    ocupado = set()                             # quadros em que ja comeca um som gravado
    def mistura(canal, vozes):
        # os dois canais nao podem comecar no mesmo quadro (limite da ferramenta): o canal 1 comeca um quadro antes, com o resto do que soava
        hits = []                               # (quadro, amostra, semitom, ganho em decibeis, fim da nota, queda, voz)
        for vz, X in enumerate(vozes):
            for k, x in enumerate(X):
                cedo = lambda t: max(0, quadro(t) - ADIANTA.get(n, 0)); q = cedo(x[0]); prox = cedo(X[k + 1][0]) if k + 1 < len(X) else 10 ** 9
                solta = prox if x.bateria else min(prox, cedo(x[0] + x[1] - 2.4))
                queda = x.sr if x.sr is not None else envelope(x.amostra)[1] & 31
                amo = brr(x.amostra); passo = 2 ** ((x[7] + dados(x.amostra)[0]) / 12) / 4096
                dura = 1e9 if amo[1] < len(amo[0]) and amo[1] else len(amo[0]) / passo / 32000
                dura = min(dura, 3 if not queda else 4 * 256 * PERIODO[queda] / 32000)
                eco = 0 if n not in ECOA else .3125 if n not in ECO_VOZ else ECO_VOZ[n][1] if x.v in ECO_VOZ[n][0] else 0
                # quanto tempo a nota ainda vale a pena quando outra entra no mesmo canal: ate cair 18 decibeis
                w = np.array([amo[0][i:i + 160].std() for i in range(0, len(amo[0]) - 159, 160)] or [amo[0].std() + 1e-9]); forte = np.nonzero(w > w.max() / 8)[0].max() + 1
                resta = min((solta - q) * QUADRO, dura, forte * 160 / passo / 32000 if not amo[1] else dura / 2)
                hits.append((q, x.amostra, x[7], round(20 * math.log10(max(x.ganho, 1e-3)) / 1.5), min(solta - q, 600), queda, dura, eco, resta))
        hits.sort(key=lambda h: h[0])
        if volta: hits += [(h[0] + fim - laco, *h[1:]) for h in hits if h[0] == laco - ADIANTA.get(n, 0)]
        comeca = {}                             # quadro da nota -> quadro em que a gravacao comeca
        for q in sorted({h[0] for h in hits}):
            comeca[q] = next((a for a in ((q, q - 1, q + 1) if canal == 0 else (q - 1, q - 2, q, q + 1)) + (q - 3, q + 2, q - 4, q + 3) if a >= 0 and a not in ocupado), None)      # notas muito juntas (a 61): procura um pouco mais longe
            if comeca[q] is None: del comeca[q]; continue
            ocupado.add(comeca[q])
        vem = {a: q for q, a in comeca.items()}; comeca = sorted(vem)
        fila, maior = [], {}
        for j, q in enumerate(comeca):
            ate = comeca[j + 1] if j + 1 < len(comeca) else 10 ** 9
            soa = [h for h in hits if h[0] == vem[q] or h[0] < vem[q] and h[0] + h[8] / QUADRO > q + 2]
            soa = [h for h in soa if not (volta and q >= laco and h[0] < laco - ADIANTA.get(n, 0))]
            # nota cortada pela seguinte do mesmo canal nao precisa saber quando: a seguinte ja a interrompe
            soa = [h[:4] + (600 if h[0] + h[4] >= ate - 1 else h[4],) + h[5:] for h in soa]
            soa = [h[:6] + (min(h[6], h[4] * QUADRO) + (.5 if h[7] else .02),) + h[7:8] for h in soa]
            total = min((ate - q) * QUADRO + .004 if len(soa) > 1 else 9, max(h[0] * QUADRO + h[6] for h in soa) - q * QUADRO)
            chave = (tuple((q - h[0],) + h[1:] for h in soa), total if len(soa) > 1 else 0)
            if final: chave = parecida(q, chave, maior)
            maior[chave] = max(maior.get(chave, 0), min(total, (ate - q) * QUADRO + .004)); fila.append((q, chave, soa))
        for q, chave, soa in fila:
            if q >= fim: continue
            total = maior[chave]
            if chave not in onde:
                y = np.zeros(int(total * 32000) + 1)
                for h in soa:
                    at = (q - h[0]) * QUADRO; falta = max(0, -at)
                    z = nota(h[1], 2 ** ((h[2] + dados(h[1])[0]) / 12) / 4096, h[4] * QUADRO, at + total if at > 0 else total - falta, h[5], 10 ** (h[3] * 1.5 / 20), h[7], retorno=ECO_VOZ[n][2] if n in ECO_VOZ else .63, corta=False, atraso=ECO_S.get(n, .240), exata=n in LENTA)
                    z = z[int(max(0, at) * 32000):]; i0 = int(falta * 32000); z = z[:len(y) - i0]; y[i0:i0 + len(z)] += z
                f = min(len(y), 128); y[-f:] *= np.linspace(1, 0, f)
                b = bytes8(reduz(y), ESCALA * PCM_FORCA.get(n, 1), forma=AJUSTE.get(n, {}).get("forma", False), alto=n != 6)      # a 6 ja foi aprovada com o limite antigo
                if b not in iguais: iguais[b] = (len(banco), len(b)); banco.extend(b)      # a ferramenta descarta gravacoes repetidas
                onde[chave] = iguais[b]
            pcm(q, canal, onde[chave])

    def cama(canal, t0, t1, quais):
        """Toca as vozes pelas amostras da ROM numa gravacao so, de t0 a t1, com ataque, queda, afinacao e eco do SNES."""
        ini = seg(t0); tam = int((seg(t1) - ini + (.5 if not volta else 0)) * 32000); D, vozes = 2560, []
        for v in range(8):
            seco, manda = np.zeros(tam), np.zeros(tam)
            for x in N_[v]:
                f = quais.get((v, x[3]))
                if not f or x[0] >= t1 or x[0] + x[1] <= t0 - 24: continue
                sr = x.sr if x.sr is not None else envelope(x.amostra)[1] & 31; ar = envelope(x.amostra)[0] & 15 if x.ar is None else x.ar
                g = seg(x[0] + x[1] - 2.4) - seg(x[0]); forca = x.ganho / EQUILIBRIO.get(n, {}).get((v, x[3]), 1)
                z = nota(x.amostra, 2 ** ((x[7] + dados(x.amostra)[0]) / 12) / 4096, g, g + .02, sr, forca, 0, corta=False, exata=True)
                z = z * np.minimum(1, np.arange(1, len(z) + 1) / 32000 / max(ATAQUE[ar], 1e-4))
                if x.rampa:
                    z = z * np.interp(np.arange(len(z)) / 32000, [0] + [seg(a) - seg(x[0]) for a, _ in x.rampa], [1] + [b / max(x[4], 1e-9) for _, b in x.rampa])
                i = int((seg(x[0]) - ini) * 32000)
                if i < 0: z = z[-i:]; i = 0
                z = z[:tam - i]; seco[i:i + len(z)] += z * f[0]; manda[i:i + len(z)] += z * f[1]
            laco_ = manda.copy()
            for i in range(D, tam, D): k = min(D, tam - i); laco_[i:i + k] += .63 * laco_[i - D:i - D + k]
            seco[D:] += .3125 * laco_[:-D]
            if seco.any(): vozes.append(seco)
        # inverter vozes inteiras nao muda o que se ouve, mas evita que os picos se somem e estourem os 8 bits (zumbido do titulo, 14/12/2026)
        sinais = min(([1] + [1 - 2 * (k >> i & 1) for i in range(len(vozes) - 1)] for k in range(1 << len(vozes) - 1)), key=lambda w: abs(sum(a * y[::7] for a, y in zip(w, vozes))).max()) if vozes else []
        seco = sum((a * y for a, y in zip(sinais, vozes)), np.zeros(tam)); seco[-128:] *= np.linspace(1, 0, 128)
        b = bytes8(reduz(seco), ESCALA * CAMA_FORCA[n], forma=True)
        if b not in iguais: iguais[b] = (len(banco), len(b)); banco.extend(b)
        q = max(0, quadro(t0) - ADIANTA.get(n, 0))
        while q in ocupado: q -= 1
        ocupado.add(q); pcm(q, canal, iguais[b]); onde["cama", canal, t0] = iguais[b]

    def voltas(v, ch, k, ate):                  # a k-esima volta do eco, num canal livre
        for x in N[v]:
            if x[0] >= ate: continue
            T = T_(x, "cheio", v); atraso = round(k * .080 / QUADRO); a, b = quadro(x[0]) + atraso, quadro(x[0] + x[1] - 2.4) + atraso; lado = -1 if x[5] <= 50 else 1 if x[5] >= 78 else 0; fator = .3125 * .63 ** (k - 1)
            if b >= quadro(ate): b = quadro(ate) - 1
            if a >= b: continue
            def liga(x=x, T=T, lado=lado):
                c.tecla(ch, 0); c.timbre(ch, T); c.pan(ch, lado, 0); vt = volume(x[4] * fator * (1.6 if lado else 1), T)
                for o, r in T["port"]: c.op(ch, o, 0x40, max(0, min(127, vt + r - round(20 * math.log10(realce(x[2] * T["ops"][o][0])) / .75))))
                c.inteiro(ch, x[2]); c.tecla(ch, 15)
            em(a, liga); em(b, lambda: c.tecla(ch, 0), 0)

    ca = VOZES[n]
    partes_ = [(v, ch, N[v]) for v, ch in ca.items()]
    if n in TRECHOS:
        T0 = [a for a, _ in TRECHOS[n]] + [10 ** 9]; partes_ = [(v, ch, [x for x in N[v] if T0[k] <= x[0] < T0[k + 1]]) for k, (_, m_) in enumerate(TRECHOS[n]) for v, ch in m_.items()]
        assert sum(len(X) for *_, X in partes_) == sum(len(N[v]) for v in ca), "nota sem canal"
        for ch in {ch for _, ch, _ in partes_}:     # duas vozes nunca no mesmo canal ao mesmo tempo
            Y = sorted((x[0], x[0] + x[1]) for _, c_, X in partes_ if c_ == ch for x in X); assert all(a[1] <= b[0] for a, b in zip(Y, Y[1:])), ("choque no canal", ch, [(a, b) for a, b in zip(Y, Y[1:]) if a[1] > b[0]][:4])
    for v, ch, X in partes_:
        if isinstance(ch, int): simples(v, ch, X)
        elif ch[0] == "p": quadrada(v, int(ch[1]), int(ch[2]) if len(ch) > 2 else None)
        else: meio(v, ch[1], X)
    if n in PRATO and N_[PRATO[n][0]]:
        prato(n, c, N_[PRATO[n][0]], em, quadro)
    for canal, partes in CAMA.get(n, {}).items():
        for p in partes: cama(canal, *p)
    for p in VOLTAS.get(n, []): voltas(*p)
    for canal, vozes in sorted(GR.items()): mistura(canal, vozes)
    for v, lado in ECO.get(n, {}).items(): eco_fm(v, lado)
    if n in INTRO:
        partes = [(x[7], x[3], x[4], x[0] * TIQUE / tempo, x[1] * TIQUE / tempo - .02) for x in antes]
        pcm(0, INTRO[n], grava("intro", partes, volta[0] * TIQUE / tempo + .03, 0))
    for v, canal in SOLO.get(n, {}).items(): gravada(v, canal)
    for (va, vb), (canal, total) in PAR.get(n, {}).items(): juntas(va, vb, canal, total)

    def inicio():
        c.cache.clear()
        c.ym(0, 0x22, 0x08); c.ym(0, 0x27, 0x40); c.ym(0, 0x2B, 0 if 5 in ca.values() else 0x80); c.pan(5, 0)      # sem som gravado, o canal 5 tambem e do sintetizador
        if n not in TIMBRES: c.ym(0, 0xB2, 6 << 3 | 4)
    em(0, inicio, -2); em(laco, inicio, -2)
    em(0, lambda: [c.psg(0x9F | k << 5) for k in range(4)], -2)
    if len(onde) > 120 or '-v' in sys.argv: print('musica %d: %d gravacoes, %d KB' % (n, len(onde), len(banco) // 1024), {k: len([1 for a in canais_previstos if a == k]) for k in (0, 1, 2)})
    finaliza(arq, c, ac, banco or bytearray(256), onde, canais_pcm, tocadas, laco, fim)


def prato(n, c, X, em, quadro):
    """Agudo dos pratos, acima do que o som gravado alcanca: ruido do chip no ritmo do canal de onda quadrada 3, quadro a quadro."""
    _, instr, forca = PRATO[n]; Q = {}
    for x in X:
        if x[3] != instr: continue
        for k, db in enumerate((0, 1, 3, 5, 8, 11, 15, 20, 28)): Q[quadro(x[0]) + k] = x[4] * forca * 10 ** (-db / 20)
    ant = 15; em(0, lambda: (c.psg(0xC1), c.psg(0), c.psg(0xE7)), -1)
    for q in sorted(Q.keys() | {q + 1 for q in Q}):
        z = max(0, min(15, round(10 * math.log10(CHEIO / max(Q.get(q, 1e-3), 1e-3)))))
        if z != ant: em(q, lambda z=z: c.psg(0xF0 | z), 2); ant = z


def poupa(n, saida, banco):
    """O motor tem lugar para 119 sons gravados por musica. Passou disso, os menos tocados viram o mais parecido (antes os ultimos saiam da tabela sem aviso)."""
    usa = {}
    for q in saida:
        for i, w in enumerate(saida[q]):
            if w[:2] == b"\x93\0": usa.setdefault((*struct.unpack("<I", w[2:6]), *struct.unpack("<I", w[7:11])), []).append((q, i))
    sobra = len(usa) - len(CASAS)
    if sobra <= 0: return banco
    onda = {k: np.frombuffer(bytes(banco[k[0]:k[0] + k[1]]), np.int8).astype(float) for k in usa}
    def longe(a, b): m = min(len(a), len(b)); return ((a[:m] - b[:m]) ** 2).sum() + (a[m:] ** 2).sum() + (b[m:] ** 2).sum()
    saem = sorted(usa, key=lambda k: (len(usa[k]), (onda[k] ** 2).sum()))[:sobra]; troca = {k: min((j for j in usa if j not in saem), key=lambda j: longe(onda[k], onda[j])) for k in saem}
    novo, b = {}, bytearray()
    for k in sorted(set(usa) - set(saem)): novo[k] = (len(b), k[1]); b += banco[k[0]:k[0] + k[1]]
    for k, l in usa.items():
        for q, i in l: x = novo[troca.get(k, k)]; saida[q][i] = b"\x93\0" + struct.pack("<I", x[0]) + b"\x01" + struct.pack("<I", x[1])
    print("musica %d: %d sons gravados para %d lugares; %d toques trocados pelo som mais parecido" % (n, len(usa), len(CASAS), sum(len(usa[k]) for k in saem)))
    return b


def finaliza(n, c, ac, banco, onde, canais_pcm, tocadas, laco, fim):
    """Monta o arquivo VGM, passa pela ferramenta do SGDK e poe cada som gravado no seu canal."""
    for q in sorted(ac):
        c.q = q
        for _, f in sorted(ac[q], key=lambda x: x[0]): f()
    banco = poupa(n, c.saida, banco)
    d = bytearray(b"\x67\x66\0" + struct.pack("<I", len(banco)) + banco + b"\x90\0\x02\0\x2A\x91\0\0\x01\0\x92\0" + struct.pack("<I", 13300))
    pos = ant = 0
    for q in sorted(c.saida.keys() | {laco, fim}):
        esp = (q - ant) * 735
        while esp: k = min(esp, 65535); d += b"\x61" + struct.pack("<H", k); esp -= k
        ant = q
        if q == laco: pos = len(d)
        for w in c.saida.get(q, []): d += w
    d += b"\x66"
    h = bytearray(0x40)
    struct.pack_into("<4sIIII", h, 0, b"Vgm ", 0x40 + len(d) - 4, 0x150, 3579545, 0)
    struct.pack_into("<IIII", h, 0x18, fim * 735, 0x40 + pos - 0x1C, (fim - laco) * 735, 60)
    struct.pack_into("<HBBII", h, 0x28, 9, 16, 0, 7670454, 0)
    struct.pack_into("<I", h, 0x34, 0x0C)
    (RAIZ / "res").mkdir(exist_ok=True)
    def sgdk(de, para):
        r = subprocess.run(["java", "-jar", str(RAIZ.parent / "ferramentas/SGDK-2.11/bin/xgm2tool.jar"), str(de), str(para), "-s"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
        assert r.returncode == 0, r.stdout + r.stderr
    vgm, solto, xgc = *([Path(os.environ["SAIDA"] + e) for e in (".vgm", ".xgm", ".xgc")] if "SAIDA" in os.environ else (RAIZ / ("out/musica_%02d.vgm" % n), RAIZ / ("out/musica_%02d.xgm" % n), RAIZ / ("res/musica_%02d.xgc" % n))),
    vgm.write_bytes(h + d)
    print("musica %d: %d gravacoes, %d KB" % (n, len(onde), len(banco) // 1024)) if os.environ.get("VER") else None; sgdk(vgm, solto)
    x = bytearray(solto.read_bytes())
    reparte(x, canais_pcm)
    if len(x) < x.index(b"XGM2") + 4 + 0x100 + len(banco): print("musica %d: a ferramenta tirou gravacoes que nao tocam (o reparte confere as que tocam)" % n)
    x = empacota(bytes(x)); xgc.write_bytes(x)
    xgc.with_suffix(".laco").write_text("%d\n" % (laco if fim - laco == 30 else 0))      # a que nao repete: quadros ate acabar (som.c, EC 14 e EE)
    print("musica %d: %.1f s, laco em %.1f s, %d notas gravadas (%d KB), arquivo de %d KB" % (n, fim / 60, laco / 60, len(onde), len(banco) // 1024, len(x) // 1024))


def inicio(c):
    c.cache.clear()
    c.ym(0, 0x22, 0x08); c.ym(0, 0x27, 0x40); c.ym(0, 0x2B, 0x80); c.pan(5, 0); c.ym(0, 0xB2, 6 << 3 | 4)


PARCIAIS = (1089.5, 1619.5, 2237.5, 2944.2, 3730.1, 4583)      # Hz dos parciais da amostra 39 (sino) a 32000 Hz; nao sao multiplos uns dos outros

# quanto o eco de 80 ms do SNES reforca ou apaga cada parcial, em cada voz: medido na gravacao (out/snes_18.wav), porque depende da fase e o calculo erra
ECO_SINO = ((.97, 4.68, 2.69, .68, .54, .73), (1.03, .72, .85, 3.22, .6, .76), (.76, 2.26, 1.28, 1.04, .88, .73), (4.22, 1.26, .75, 5.91, 5.65, 2.25))


def sino():
    """Musica 18: o sino de Leene, quatro vozes quase juntas a cada 3 segundos. Cada parcial do sino e uma senoide do chip: sem os 8 bits, que punham um apito agudo em cima dele.
    Um canal so da frequencias multiplas da mesma base: os parciais das quatro vozes sao repartidos entre os canais do jeito que menos desafina; o canal 3 aceita quatro livres."""
    from itertools import combinations
    m = Musica(18); s, s0 = instrumentos(18)[0], tique(18, 120); volta = 288 * s0; P = []
    for v in range(4):
        x = notas(m, v)[0]; passo = 2 ** ((x[7] + dados(s)[0]) / 12) / 4096
        z = nota(s, passo, 1e9, volta + .1, envelope(s)[1] & 31, x.ganho * SINO_FORCA, 0, corta=False, exata=True)
        onde_ = round((x[0] % 288) * s0 / QUADRO); t = np.arange(len(z)) / 32000
        for p, eco in zip(PARCIAIS, ECO_SINO[v]):      # volume do parcial em cada quadro da volta
            f = p * passo; y = np.cumsum(z * np.exp(-2j * np.pi * f * t)); W = 640; i = ((np.arange(round(volta / QUADRO)) - onde_) * QUADRO * 32000).astype(int)
            A = np.array([2 * abs(y[min(len(y) - 1, k + W)] - y[max(0, k - W)]) / (min(len(y) - 1, k + W) - max(0, k - W)) if 0 <= k < len(y) - W else 0 for k in i]) * eco
            P.append((f, A.max(), A))
    P = sorted(P, key=lambda p: -p[1])[:20]
    def caber(g):                               # (erro em centesimos, base, multiplos)
        r = (1e9, 0, ())
        for f in g:
            for k in range(1, 16):
                b = P[f][0] / k; mu = [round(P[j][0] / b) for j in g]
                if min(mu) < 1 or max(mu) > 15: continue
                b = float(np.mean([P[j][0] / u for j, u in zip(g, mu)])); e = max(abs(1200 * math.log2(P[j][0] / b / u)) for j, u in zip(g, mu)); r = min(r, (e, b, tuple(mu)))
        return r
    T = sorted((caber(g), g) for g in combinations(range(20), 4)); T = [t for t in T if t[0][0] < 25]; melhor = [99, None]
    def busca(i, usados, escolha):              # quatro grupos sem parcial repetido, com o menor erro maximo
        if len(escolha) == 4: melhor[:] = [escolha[-1][0][0], list(escolha)]; return
        for j in range(i, len(T)):
            if T[j][0][0] >= melhor[0]: return
            if not usados & set(T[j][1]): busca(j + 1, usados | set(T[j][1]), escolha + [T[j]])
    busca(0, set(), []); grupos = melhor[1]; livres = [j for j in range(20) if not any(j in g for _, g in grupos)]
    print("sino: maior desafinacao %.1f centesimos" % melhor[0])
    c, fim, ac = Chip(), round(volta / QUADRO), {0: [(-2, lambda: (inicio(c), [c.psg(0x9F | k << 5) for k in range(4)]))]}
    for ch, (base, mult, g) in [(ch, (t[0][1], t[0][2], t[1])) for ch, t in zip((0, 1, 3, 4), grupos)] + [(2, (0, (1,) * 4, livres))]:
        def arma(ch=ch, base=base, mult=mult, g=g):
            c.tecla(ch, 0); c.ym(ch // 3, 0xB0 + ch % 3, 7); c.pan(ch, 0)
            for o, (u, j) in enumerate(zip(mult, g)):
                c.op(ch, o, 0x30, u); c.op(ch, o, 0x50, 31); c.op(ch, o, 0x60, 0); c.op(ch, o, 0x70, 0); c.op(ch, o, 0x80, 15); c.op(ch, o, 0x40, 127)
                if ch == 2: c.freq3(o, P[j][0])
            if ch != 2: c.freq(ch, base)
            c.tecla(ch, 15)
        ac[0].append((0, arma))
        for o, j in enumerate(g):               # todos soam desde o comeco, mudos: quem toca o sino e o volume, quadro a quadro
            ant = 127
            for q, y in enumerate(P[j][2]):
                z = max(0, min(127, round(20 * math.log10(CHEIO / max(y, 1e-3) / realce(P[j][0])) / .75) + BASE))
                if z > 80: z = 127
                if z != ant and (q % 2 == ch % 2 or z < ant - 3 or z == 127): ac.setdefault(q, []).append((3, lambda ch=ch, o=o, z=z: c.op(ch, o, 0x40, z))); ant = z
    finaliza(18, c, ac, bytearray(256), {}, [], [], 0, fim)


def abertura():
    """Musica 17: gaivotas (gravadas do original, so na primeira volta) e ondas (ruido do SNES refeito na mesma conta, com o agudo no ruido do chip)."""
    m, c = Musica(17), Chip(); s0 = tique(17, 70); volta = 1080 * s0
    w = wave.open(str(RAIZ / "dados_privados/som/abertura_gaivotas.wav")); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(float)
    x = x[int(GAIVOTA / 60.0988 * 32040):]; dois = x; x = x.mean(1) * 2
    forte = np.array([x[i:i + 534].std() for i in range(0, len(x) - 533, 534)]) > 24
    laco, fim = round(volta / QUADRO), round(2 * volta / QUADRO); ac, banco, onde, canais, tocadas, q = {}, bytearray(), {}, [], [], 0
    em = lambda q, f, pri=1: ac.setdefault(q, []).append((pri, f)) if q < fim else None
    # ondas: voz 4 = ruido com ataque de 0,62 s e queda de 19 decibeis por segundo; voz 5 = chiado mais agudo, de 10 em 10 segundos
    clock, notas4, t = 26, [], 0
    def seca(y):                                # a onda gravada sobrava 4 a 6 decibeis abaixo de 300 Hz
        F, g = np.fft.rfft(y), np.fft.rfftfreq(len(y), 1 / 32000); return np.fft.irfft(F * np.interp(g, [0, 60, 250, 500], [.2, .28, .55, 1]), len(y))
    for e in m.vozes[4]:
        if e[1] == "cmd" and e[2] == 0xCF: clock = e[3][0]
        if e[1] == "nota": notas4.append((e[0], clock))
    def forca(a): return min(1, a / .62) * 10 ** (-max(0, a - .62) * 19 / 20) if 0 <= a < 2 else 0
    grava = {}
    for f in (26, 24):
        N, r, y = 64000, 0x4000, np.zeros(64000); passo = {26: 6, 24: 10}[f]       # o ruido do SNES muda a cada 6 ou 10 amostras de 32 kHz
        for k in range(0, N, passo): r = ((r << 14 ^ r << 13) & 0x4000) ^ r >> 1; y[k:k + passo] = (r ^ 0x4000) - 0x4000
        b = bytes8(reduz_ef(seca(y) * [forca(k / 32000) for k in range(N)]), ESCALA * ONDA); grava[f] = (len(banco), len(b)); banco += b
    onda = sorted((round((t + k * 1080) * s0 / QUADRO), f) for k in range(2) for t, f in notas4)
    # palco: o canal gravado inteiro vai para o lado em que a gaivota esta, enquanto nenhuma onda soa (a onda fica no centro)
    W = 534; nq = len(forte); E = np.array([(dois[k * W:(k + 1) * W] ** 2).mean(0) for k in range(nq)]); E = np.stack([np.convolve(E[:, l], np.ones(9) / 9, "same") for l in (0, 1)], 1)
    onda_ = np.array([max(forca((k - o) * QUADRO) for o, _ in onda) for k in range(nq)]) > .03
    lado = np.where(onda_ | (E.sum(1) < 100), 0, np.where(E[:, 0] > 4 * E[:, 1], -1, np.where(E[:, 1] > 4 * E[:, 0], 1, 0)))
    for k in range(1, nq):                      # trechos de menos de 6 quadros ficam como estavam
        if lado[k] != lado[k - 1] and not (lado[k:k + 6] == lado[k]).all(): lado[k] = lado[k - 1]
    if onda_.any(): lado[onda_] = 0
    for k in range(nq):
        if k == 0 or lado[k] != lado[k - 1]: em(k, lambda p=int(lado[k]): c.pan(5, p), 2)
    peso = np.repeat(np.array([{-1: (2, 0), 0: (1, 1), 1: (0, 2)}[v] for v in lado], float), W, 0); peso = np.stack([np.convolve(peso[:, l], np.ones(267) / 267, "same") for l in (0, 1)], 1)
    x = (dois[:len(peso)] * peso).sum(1); q = 0
    while q < len(forte):
        if not forte[q]: q += 1; continue
        f = q
        while f < len(forte) and f - q < 220 and forte[f:f + 8].any(): f += 1
        b = bytes8(reduz_ef(np.append(x[q * 534:f * 534] * np.minimum(1, np.arange((f - q) * 534)[::-1] / 300), np.zeros(16))), ESCALA)
        lugar = onde[q] = (len(banco), len(b)); banco += b
        def toca(lugar=lugar):
            c.saida.setdefault(c.q, []).append(b"\x93\0" + struct.pack("<I", lugar[0]) + b"\x01" + struct.pack("<I", lugar[1])); canais.append(0); tocadas.append(lugar)
        em(q, toca, 3); q = f
    for q, f in onda:
        q += q in onde
        def toca(lugar=grava[f]):
            c.saida.setdefault(c.q, []).append(b"\x93\0" + struct.pack("<I", lugar[0]) + b"\x01" + struct.pack("<I", lugar[1])); canais.append(1); tocadas.append(lugar)
        em(q, toca, 3)
    for q in range(fim):
        y = max(forca((q - o) * QUADRO) for o, _ in onda); z = max(0, min(15, round(20 * math.log10(ESPUMA / max(y, 1e-3)) / 2)))
        def poe(z=z):
            for v in (0xC5, 0, 0xF0 | z):
                k = v >> 4 if v & 128 else 0
                if c.cache.get(("psg", k)) != v: c.cache["psg", k] = v; c.psg(v)
        em(q, poe)
    T = dict(algo=5, fb=7, ops=[(15, 0, 0, 31, 0, 0, 0, 5), (13, 1, 0, 6, 0, 4, 0, 5), (15, -2, 0, 6, 0, 4, 0, 5), (11, 3, 0, 6, 0, 4, 0, 5)])
    for k in range(4):
        a = round((48 + 560 * k) * s0 / QUADRO); b = a + round(3.2 / QUADRO)
        def liga():
            c.timbre(0, T); c.pan(0, 0); c.freq(0, 3000)
            for o in (1, 2, 3): c.op(0, o, 0x40, CHIADO)
            c.tecla(0, 0); c.tecla(0, 15)
        em(a, liga); em(b, lambda: c.tecla(0, 0))
    em(0, lambda: (inicio(c), [c.psg(0x9F | k << 5) for k in range(4)], c.psg(0xE7)), -2); em(laco, lambda: inicio(c), -2)
    finaliza(17, c, ac, banco, onde, canais, tocadas, laco, fim)


def gravada(n):
    """Musica que vai inteira como gravacao do SNES (out/snes_NN.wav, de gravar_original.py), com o filtro dos efeitos: entrada ate o laco e o laco.
    Para as que so usam instrumentos dos efeitos (vento, tunel) e para as que a receita nao reproduz bem (69, batalha: notas 0,43 na receita).
    O laco e o mais longo entre as vozes; onde as vozes repetem em tempos diferentes a emenda cai numa nota sustentada [SUPOSICAO: nao se ouve]."""
    m, c = Musica(n), Chip(); ritmo = next(e[3][0] for e in m.vozes[0] if e[1] == "cmd" and e[2] == 0xF0); s0 = tique(n, ritmo)
    V = [v for v in m.volta if v]; ini = max(a for a, b in V); per = max(b - a for a, b in V)
    if n == 55: ini, per = 192, 960                 # vozes de 192 e 240 tiques: o laco certo tem 960
    arq = RAIZ / ("out/snes_%02d.wav" % n)
    if not arq.exists(): subprocess.run([sys.executable, str(RAIZ / "ferramentas/gravar_original.py"), str(n), str(int((ini + per) * s0) + 3)], check=True, cwd=RAIZ)
    w = wave.open(str(arq)); r = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(float)
    t0 = int(np.argmax(np.abs(x).max(1) > 40)); aj = AJUSTE.get(n, {}); x = x[t0:].mean(1) * 2 * aj.get("ganho", 1)
    if aj.get("agudo"):                             # o som gravado perde agudo: sobe o que fica acima de 2,5 kHz
        F_, g_ = np.fft.rfft(x), np.fft.rfftfreq(len(x), 1 / r); x = np.fft.irfft(F_ * (1 + (10 ** (aj["agudo"] / 20) - 1) / (1 + np.exp((2500 - g_) / 500))), len(x))
            # do primeiro som em diante (a gravacao comeca calada)
    a, b = round(ini * s0 * r), round((ini + per) * s0 * r); assert len(x) >= b, "gravar de novo com mais segundos"
    laco, fim = round(ini * s0 / QUADRO), round((ini + per) * s0 / QUADRO); ac, banco, onde, canais, tocadas = {}, bytearray(), {}, [], []
    em = lambda q, f, pri=1: ac.setdefault(q, []).append((pri, f)) if q < fim else None
    for q, (de, ate) in ((0, (0, a)), (laco, (a, b))):
        y = bytes8(reduz_ef(x[de:ate] * 32000 / r), ESCALA * MESTRE.get(n, 255) / 255); lugar = onde[q] = (len(banco), len(y)); banco += y
        def toca(lugar=lugar):
            c.saida.setdefault(c.q, []).append(b"\x93\0" + struct.pack("<I", lugar[0]) + b"\x01" + struct.pack("<I", lugar[1])); canais.append(0); tocadas.append(lugar)
        em(q, toca, 3)
    em(0, lambda: inicio(c), -2); em(laco, lambda: inicio(c), -2)
    finaliza(n, c, ac, banco, onde, canais, tocadas, laco, fim)


ESPECIAIS = {17: abertura, 18: sino, **{n: (lambda n=n: gravada(n)) for n in (33, 55, 69)}}   # 27 gravada nao serve: o som gravado (8 bits) sai a 0,28 do volume do SNES e notas 0,025 (padrao.py, 16/12/2026); musica alta nao cabe assim


def reparte(x, canais):
    """A ferramenta do SGDK poe todo som gravado no canal 0: aqui cada um vai para o seu canal, na ordem em que toca."""
    x0 = 4 if x[:4] == b"XGM2" else 0
    u = lambda a: x[x0 + a] | x[x0 + a + 1] << 8
    p = x0 + 0x100 + u(2) * 256; fim = p + u(4) * 256; k = 0
    tam = {2: 31, 3: 3, 8: 3, 9: 2, 10: 2, 11: 2, 12: 2, 13: 2}
    while p < fim and x[p] != 0xFF:
        a = x[p] >> 4
        if a == 1 and x[p + 1]: x[p] = x[p] & 0xFC | canais[k]; k += 1
        p += 2 if a == 1 or x[p] in (0x0F, 0xF8, 0xF9) else 1 + 2 * ((x[p] & 7) + 1) if a == 14 else tam.get(a, 1)
    assert k == len(canais), ("notas gravadas perdidas", k, len(canais))


if __name__ == "__main__":
    TODAS = list(dict.fromkeys([*VOZES, *FINAIS, *ESPECIAIS]))
    for n in [int(a) for a in sys.argv[1:] if a != '-v'] or TODAS: (ESPECIAIS.get(n) if n in ESPECIAIS and n not in USA_RECEITA else lambda: converte(n))()
    if 'SAIDA' in os.environ: sys.exit()
    def poe(p, s):
        if not p.exists() or p.read_text() != s: p.write_text(s)
    TODAS = [n for n in TODAS if n not in NO_JOGO and (n in USADAS or not (RAIZ / ("ferramentas/receitas/%02d.json" % n)).exists())] + sorted(NO_FIM); poe(RAIZ / "res/musicas.txt", " ".join("%02d" % n for n in TODAS) + "\n")        # a ordem em que ferramentas/cartucho.py cola na ROM
    poe(RAIZ / "src/lista_musicas.h", "// gerado por ferramentas/musica.py\n#include \"cartucho.h\"\n#define LISTA_MUSICAS " + ", ".join("{%d, ROM_MUSICA_%02d, %d}" % (n, n, int((RAIZ / ("res/musica_%02d.laco" % n)).read_text()) if (RAIZ / ("res/musica_%02d.laco" % n)).exists() else 0) for n in sorted(TODAS)) + "\n")
