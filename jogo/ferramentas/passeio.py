"""Anda pelo original como um jogador, para guardar pontos de partida (estados) e imagens de gabarito.
  p = Passeio("quarto_livre"); p.vai(320, 143); p.aperta("A"); p.guarda("nome"); p.marca("legenda"); p.folha("x.png")"""
from original import Original, RAIZ
from PIL import Image, ImageDraw
REF = RAIZ.parent / "referencia/gabarito"


class Andarilho:
    """O que vale para as duas ROMs."""
    def aperta(self, b, depois=30): self.roda(3, b); self.roda(depois)

    def vai(self, x, y, m=600, corre=False):
        """Anda em linha reta ate (x, y). Devolve False se emperrar."""
        parado, f = 0, 2 if corre else 1
        for _ in range(m):
            px, py = self.pos()
            b = (["LEFT"] if px > x + f else ["RIGHT"] if px < x - f else []) + (["UP"] if py > y + f else ["DOWN"] if py < y - f else [])
            if not b:
                return True
            self.roda(1, *b, *(["B"] if corre else []))
            parado = parado + 1 if self.pos() == (px, py) else 0
            if parado > 25:
                return False
        return False

    def marca(self, t=""): self.fs.append((self.foto().convert("RGB").crop((0, 0, 256, 224)), f"{t} q{self.q}"))

    def folha(self, arq, col=5):
        w = Image.new("RGB", (256 * col, 224 * ((len(self.fs) + col - 1) // col)))
        for k, (f, t) in enumerate(self.fs):
            ImageDraw.Draw(f).text((3, 212), t, fill=(255, 255, 0))
            w.paste(f, (k % col * 256, k // col * 224))
        w.save(arq)


class Passeio(Andarilho, Original):
    def __init__(self, estado=None, lider=1):
        super().__init__()
        self.roda(5)
        self.lider, self.fs, self.q = lider, [], 0
        if estado:
            self.restaura((REF / (estado + ".sta")).read_bytes())

    def roda(self, n=1, *b):
        super().roda(n, *b)
        self.q = getattr(self, "q", 0) + n

    def pos(self, i=None):
        i = self.lider if i is None else i
        return self.u16(0x1800 + 2 * i) / 16, self.u16(0x1880 + 2 * i) / 16

    def mem(self, n): return self.u8(0x10000 + n)

    def guarda(self, nome): (REF / (nome + ".sta")).write_bytes(self.estado())



class Nosso(Andarilho):
    """A nossa ROM, com os mesmos comandos do Passeio. So pode haver um por processo."""
    def __init__(self, lider=None):
        import testar
        self.t, self.fs, self.q = testar, [], 0

    def roda(self, n=1, *b): self.t.roda(n, *b); self.q += n

    def foto(self): return self.t.foto()

    def pos(self, i=None):
        t = self.t
        a = t.simb["obj"] + (t.var("lider", t.u8) if i is None else i) * t.var("tam_obj")
        return t.s16(a) / 16, t.s16(a + 2) / 16

    def mem(self, n): return self.t.u8(self.t.simb["mem"] + n)


def lado_a_lado(a, b, arq, col=3):
    """Folha com os pares: SNES a esquerda, Mega Drive a direita."""
    n = max(len(a), len(b))
    w = Image.new("RGB", (512 * col, 240 * ((n + col - 1) // col)))
    for x, l in ((0, a), (256, b)):
        for k, (f, t) in enumerate(l):
            w.paste(f, (k % col * 512 + x, k // col * 240))
            ImageDraw.Draw(w).text((k % col * 512 + x + 3, k // col * 240 + 226), ("SNES " if not x else "Mega ") + t, fill=(255, 255, 0))
    w.save(arq)
