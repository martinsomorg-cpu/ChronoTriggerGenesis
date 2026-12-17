"""Le as musicas direto da ROM: 83 sequencias, 8 vozes cada.
Uso: from partitura import Musica; m = Musica(30); m.vozes[0] = lista de eventos (tempo em tiques, ...)"""
from rom import ROM

DUR = ROM[0x74078:0x74078 + 14]                 # duracao das notas em tiques
ARGS = {0xC4: 1, 0xC5: 2, 0xC6: 1, 0xC7: 2, 0xC8: 2, 0xC9: 3, 0xCB: 3, 0xCD: 2, 0xCF: 1, 0xD6: 1, 0xD9: 1, 0xDA: 1, 0xDB: 1, 0xDC: 1, 0xDD: 1,
        0xDE: 1, 0xDF: 1, 0xE0: 1, 0xE2: 1, 0xE8: 1, 0xE9: 1, 0xEA: 1, 0xF0: 1, 0xF1: 2, 0xF2: 1, 0xF3: 2, 0xF4: 1, 0xF5: 3, 0xF6: 2, 0xF7: 2,
        0xF8: 2, 0xF9: 1, 0xFA: 3, 0xFD: 1}
NUMERO = 83
u16 = lambda b, a: b[a] | b[a + 1] << 8


class Musica:
    """vozes[v] = [(tique, tipo, valor...)]: ("nota", nota, duracao), ("liga", duracao), ("pausa", duracao), ("cmd", codigo, argumentos)."""

    def __init__(self, n, final=0):
        """final = k: o jogo manda a musica ir para o final, e ela sai do laco na k-esima vez que passa pela porta (comando FA). 0 = fica no laco."""
        self.n, self.final = n, final
        p = ROM[0x70D18 + 3 * n] | ROM[0x70D19 + 3 * n] << 8 | (ROM[0x70D1A + 3 * n] - 0xC0) << 16
        self.dados = d = ROM[p + 2:p + 2 + u16(ROM, p)]
        self.base = u16(d, 0) - 36
        self.vozes, self.volta = [], []
        for v in range(8):
            a = u16(d, 4 + 2 * v)
            ev, volta = self._voz(a - self.base & 0xFFFF) if a != u16(d, 2) else ([], None)
            self.vozes.append(ev)
            self.volta.append(volta)

    def _voz(self, p, limite=200000):
        """Segue os lacos; para quando volta para tras num salto sem fim. volta = (tique do comeco do laco, tique do fim)."""
        d, t, ev, pilha, visto = self.dados, 0, [], [], {}
        passos = portas = 0
        while t < limite:
            passos += 1
            if p >= len(d) or passos > 60000:
                return ev, None
            visto.setdefault(p, t) if not pilha else None
            b = d[p]
            if b < 0xC4:
                nota, dur = b // 14, DUR[b % 14]
                ev.append((t, "nota", nota, dur) if nota < 12 else (t, "liga" if nota == 12 else "pausa", dur))
                t += dur
                p += 1
                continue
            a = d[p + 1:p + 1 + (2 if b == 0xE8 and d[p + 1] == 2 else ARGS.get(b, 0))]      # E8 02 leva mais um byte: sem isto a 41 atrasava 6 vozes em 192 tiques (conferido nos registradores do SNES)
            p += 1 + len(a)
            if b == 0xE2:
                pilha.append([p, a[0] + 1, 1])     # comeco do laco: toca n + 1 vezes
            elif b == 0xE3:
                pilha[-1][1] -= 1
                if pilha[-1][1] > 0:
                    pilha[-1][2] += 1
                    p = pilha[-1][0]
                else:
                    pilha.pop()
            elif b == 0xF5:                         # na vez marcada, sai do laco
                if pilha and pilha[-1][2] == a[0]:
                    p = u16(a, 1) - self.base & 0xFFFF
                    pilha.pop()
            elif b == 0xF6:
                q = u16(a, 0) - self.base & 0xFFFF
                if q < p and q in visto and not self.final:
                    return ev, (visto[q], t)
                p = q
            elif b == 0xFA and self.final:
                portas += 1
                if portas == self.final: p = u16(a, 1) - self.base & 0xFFFF
            elif b in (0xEB, 0xEC, 0xED, 0xEE, 0xEF, 0xFE, 0xFF):
                return ev, None
            else:
                ev.append((t, "cmd", b, tuple(a)))
        return ev, None
