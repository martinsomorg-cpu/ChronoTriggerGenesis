"""Roda a ROM original do SNES sem janela, para servir de gabarito.
Uso em scripts:  from original import Original
  o = Original(); o.roda(600); o.roda(1, "START"); o.foto().save("x.png")
  o.u8(0x0100)  le a memoria do SNES; o.audio guarda o som (16 bits estereo, o.taxa Hz)
  Original(sram="arquivo.srm") comeca com um save."""
import ctypes as C
import struct
from pathlib import Path
from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent
PASTA = RAIZ.parent / "ferramentas/emulador-teste"
BOT = dict(B=0, Y=1, SELECT=2, START=3, UP=4, DOWN=5, LEFT=6, RIGHT=7, A=8, X=9, L=10, R=11)


class Info(C.Structure):
    _fields_ = [("path", C.c_char_p), ("data", C.c_void_p), ("size", C.c_size_t), ("meta", C.c_char_p)]


class AV(C.Structure):
    _fields_ = [("w", C.c_uint), ("h", C.c_uint), ("mw", C.c_uint), ("mh", C.c_uint), ("asp", C.c_float), ("fps", C.c_double), ("taxa", C.c_double)]


class Original:
    def __init__(self, sram=None, rom=RAIZ / "dados_privados/rom.sfc"):
        core = self.core = C.CDLL(str(PASTA / "snes9x_libretro.dll"))
        self.bot, self.img, self.fmt, self.audio, self.grava = set(), None, 0, bytearray(), False
        self.opcoes, self.mudou = {}, False
        self._dir = C.create_string_buffer(str(PASTA).encode())
        T = C.CFUNCTYPE
        self._cb = [
            T(C.c_bool, C.c_uint, C.c_void_p)(self._env), T(None, C.c_void_p, C.c_uint, C.c_uint, C.c_size_t)(self._vid),
            T(None, C.c_int16, C.c_int16)(lambda a, b: None), T(C.c_size_t, C.c_void_p, C.c_size_t)(self._aud), T(None)(lambda: None),
            T(C.c_int16, C.c_uint, C.c_uint, C.c_uint, C.c_uint)(lambda p, d, i, b: int(p == 0 and b in self.bot))]
        for n, f in zip(("environment", "video_refresh", "audio_sample", "audio_sample_batch", "input_poll", "input_state"), self._cb):
            getattr(core, "retro_set_" + n)(f)
        core.retro_init()
        self._rom = Path(rom).read_bytes()
        self._buf = C.create_string_buffer(self._rom, len(self._rom))
        core.retro_load_game.restype = C.c_bool
        assert core.retro_load_game(C.byref(Info(str(rom).encode(), C.cast(self._buf, C.c_void_p), len(self._rom), None)))
        core.retro_set_controller_port_device(0, 1)
        core.retro_get_memory_data.restype = C.c_void_p
        core.retro_get_memory_size.restype = C.c_size_t
        av = AV()
        core.retro_get_system_av_info(C.byref(av))
        self.taxa, self.fps = av.taxa, av.fps
        self.ram = core.retro_get_memory_data(2)
        if sram:
            d = Path(sram).read_bytes()
            C.memmove(core.retro_get_memory_data(0), d, min(len(d), core.retro_get_memory_size(0)))

    def _env(self, cmd, d):
        if cmd == 10:
            self.fmt = C.cast(d, C.POINTER(C.c_int))[0]
            return True
        if cmd in (9, 31):
            C.cast(d, C.POINTER(C.c_char_p))[0] = C.cast(self._dir, C.c_char_p)
            return True
        if cmd == 15:                       # opcoes: serve para esconder camadas (1 a 4 = cenario, 5 = personagens)
            par = C.cast(d, C.POINTER(C.c_char_p))
            if par[0] in self.opcoes:
                par[1] = self.opcoes[par[0]]
                return True
            return False
        if cmd == 17:
            C.cast(d, C.POINTER(C.c_bool))[0] = self.mudou
            self.mudou = False
            return True
        return False

    def _vid(self, d, w, h, p):
        if d:
            self.img = (C.string_at(d, p * h), w, h, p)

    def _aud(self, d, n):
        if self.grava:
            self.audio += C.string_at(d, n * 4)
        return n

    def roda(self, n=1, *bot):
        self.bot = {BOT[b] for b in bot}
        for _ in range(n):
            self.core.retro_run()

    def camadas(self, *escondidas):
        """Esconde camadas do video: 1 a 4 sao cenario, 5 sao os personagens."""
        self.opcoes = {b"snes9x_layer_%d" % k: (b"disabled" if k in escondidas else b"enabled") for k in range(1, 6)}
        self.mudou = True

    def foto(self):
        d, w, h, p = self.img
        modo = "BGRX" if self.fmt == 1 else "BGR;16" if self.fmt == 2 else "BGR;15"
        return Image.frombytes("RGB", (w, h), d, "raw", modo, p)

    def u8(self, a):
        return C.c_uint8.from_address(self.ram + a).value

    def cores(self):
        """As 256 cores que estao na tela agora (BGR555)."""
        e = self.estado()
        return struct.unpack_from(">256H", e, e.find(b"PPU:") + 11 + 64)

    def u16(self, a):
        return self.u8(a) | self.u8(a + 1) << 8

    def estado(self):
        """Fotografa a maquina inteira; volta com restaura()."""
        self.core.retro_serialize_size.restype = C.c_size_t
        n = self.core.retro_serialize_size()
        b = C.create_string_buffer(n)
        self.core.retro_serialize(b, C.c_size_t(n))
        return b.raw

    def restaura(self, e):
        self.core.retro_unserialize(e, C.c_size_t(len(e)))
