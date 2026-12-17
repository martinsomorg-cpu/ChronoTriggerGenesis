"""Le um mapa-mundi da ROM original: blocos, colisao, saidas, musica e nomes dos lugares.
Uso: python ferramentas/mundo_rom.py [mundo] -> lista as saidas"""
import sys
import numpy as np
from rom import ROM, u16, ponteiro, descomprime, rgb5, tiles

GRAF, PAL, MONT12, MAPA, MONT3, PROP, MUS, SAI, ROT = (0x06FE20, 0x06FEA0, 0x06FF00, 0x06FF20, 0x06FF40, 0x06FF80, 0x06FFA0, 0x06FFC0, 0x06FFE0)
L, A = 96, 64                                                   # blocos de 16 pontos


class Mundo:
    def __init__(self, n):
        self.ficha = h = ROM[0x060000 + u16(0x06FD00 + 2 * n):][:23]
        d = lambda tab, i: descomprime(ponteiro(tab, i))
        m = np.frombuffer(d(MAPA, h[17]), np.uint8).reshape(2, A, L).astype(int)
        self.camada = [m[0], m[1] + 256]
        self.m12 = np.frombuffer(d(MONT12, h[16]), "<u2").reshape(-1, 4).astype(int)
        self.m3 = np.frombuffer(d(MONT3, h[20]), "<u2").reshape(-1, 4).astype(int)
        p = np.frombuffer(d(PROP, h[18]), "<u2").astype(int)
        self.chao = np.zeros((A * 2, L * 2), int)               # por pedaco de 8, pela camada de baixo: 1 a 3 = nao anda, 4 = entrada
        for q in range(4):
            self.chao[q >> 1::2, 1 - (q & 1)::2] = p[m[1]] >> 4 * q & 15
        s = self.bruto = d(SAI, h[21])
        self.saidas = [tuple(s[1 + i * 7:][:7]) for i in range(s[0])]
        self.roteiro = d(ROT, h[22])

    def livre(self, cx, cy):
        """Pode parar com os pes em (cx*8, cy*8)? O original olha os dois pedacos acima do ponto."""
        return not (self.chao[(cy - 1) % (A * 2), (cx - 1) % (L * 2)] & 3 or self.chao[(cy - 1) % (A * 2), cx % (L * 2)] & 3)

    def entrada(self, cx, cy):
        return bool(self.chao[(cy - 1) % (A * 2), (cx - 1) % (L * 2)] & 4 and self.chao[(cy - 1) % (A * 2), cx % (L * 2)] & 4)

    def caminho(self, de, para):
        """Passos (dx, dy) do ponto 'de' ao 'para', em pedacos de 8."""
        de, para = tuple(de), tuple(para)
        vem, fila = {de: None}, [de]
        for p in fila:
            if p == para: break
            for d in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                q = ((p[0] + d[0]) % (L * 2), (p[1] + d[1]) % (A * 2))
                if q not in vem and self.livre(*q):
                    vem[q] = (p, d); fila.append(q)
        if para not in vem: return None
        out, p = [], para
        while vem[p]: out.append(vem[p][1]); p = vem[p][0]
        return out[::-1]

    def alcance(self, de):
        v, f = {tuple(de)}, [tuple(de)]
        for p in f:
            for d in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                q = ((p[0] + d[0]) % (L * 2), (p[1] + d[1]) % (A * 2))
                if q not in v and self.livre(*q): v.add(q); f.append(q)
        return v


if __name__ == "__main__":
    m = Mundo(int((sys.argv + ["0"])[1]))
    for i, s in enumerate(m.saidas): print(i, "vale" if s[0] & 128 else "-", (s[0] & 127, s[1] & 63), "nome", hex(s[2]), "cena", s[3] | (s[4] & 1) << 8, "dir", s[4] >> 1, s[5:])
