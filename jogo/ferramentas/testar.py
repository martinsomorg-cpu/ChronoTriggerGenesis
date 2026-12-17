"""Joga a ROM sozinho (emulador sem janela) e confere o resultado.
Uso: python ferramentas/testar.py <pasta para as imagens>"""
import ctypes as C, os, re, sys
from pathlib import Path
from PIL import Image
RAIZ = Path(__file__).resolve().parent.parent
core = C.CDLL(str(RAIZ.parent / "ferramentas/emulador-teste/genesis_plus_gx_libretro.dll"))
CAMINHO = Path(os.environ.get("GPKT_ROM", RAIZ / "out/rom.bin"))
ROM = CAMINHO.read_bytes()
BOT = dict(B=0, A=1, START=3, UP=4, DOWN=5, LEFT=6, RIGHT=7, C=8)     # RetroPad: Y=A, B=B, A=C no nucleo

class Info(C.Structure): _fields_ = [("path", C.c_char_p), ("data", C.c_void_p), ("size", C.c_size_t), ("meta", C.c_char_p)]
ENV = C.CFUNCTYPE(C.c_bool, C.c_uint, C.c_void_p); VID = C.CFUNCTYPE(None, C.c_void_p, C.c_uint, C.c_uint, C.c_size_t)
AUD = C.CFUNCTYPE(None, C.c_int16, C.c_int16); AUB = C.CFUNCTYPE(C.c_size_t, C.c_void_p, C.c_size_t)
POL = C.CFUNCTYPE(None); INP = C.CFUNCTYPE(C.c_int16, C.c_uint, C.c_uint, C.c_uint, C.c_uint)
est = dict(bot=set(), img=None, fmt=0)
pasta_c = C.create_string_buffer(str(RAIZ.parent / "ferramentas/emulador-teste").encode())

def env(cmd, d):
    if cmd == 10: est["fmt"] = C.cast(d, C.POINTER(C.c_int))[0]; return True
    if cmd in (9, 31): C.cast(d, C.POINTER(C.c_char_p))[0] = C.cast(pasta_c, C.c_char_p); return True
    if cmd == 17: C.cast(d, C.POINTER(C.c_bool))[0] = False; return True
    return False

def video(d, w, h, p):
    if d: est["img"] = (C.string_at(d, p * h), w, h, p)

audio, est["grava"] = bytearray(), False     # est["grava"] = True guarda o som em audio (16 bits estereo, 44100 Hz)

def som(d, n):
    if est["grava"]: audio.extend(C.string_at(d, n * 4))
    return n

cb = [ENV(env), VID(video), AUD(lambda a, b: None), AUB(som), POL(lambda: None),
      INP(lambda porta, disp, i, b: int(porta == 0 and b in est["bot"]))]
for n, f in zip(("environment", "video_refresh", "audio_sample", "audio_sample_batch", "input_poll", "input_state"), cb):
    getattr(core, "retro_set_" + n)(f)
core.retro_init()
buf = C.create_string_buffer(ROM, len(ROM))
core.retro_load_game.restype = C.c_bool
assert core.retro_load_game(C.byref(Info(str(CAMINHO).encode(), C.cast(buf, C.c_void_p), len(ROM), None)))
core.retro_set_controller_port_device(0, 1)
core.retro_get_memory_data.restype = C.c_void_p; core.retro_get_memory_size.restype = C.c_size_t
ram = core.retro_get_memory_data(2)
simb = {m[2]: int(m[1], 16) & 0xFFFF for m in re.finditer(r"^([0-9a-f]+) \w (\w+)", Path(os.environ.get("GPKT_SIMB", RAIZ / "out/symbol.txt")).read_text(), re.M)}

def u8(a): return C.c_uint8.from_address(ram + (a ^ 1)).value       # o nucleo guarda a RAM com os bytes trocados
def u16(a): return u8(a) << 8 | u8(a + 1)
def s16(a): v = u16(a); return v - 65536 if v > 32767 else v
def u32(a): return u16(a) << 16 | u16(a + 2)
def var(n, f=u16): return f(simb[n])

def roda(n=1, *bot):
    est["bot"] = {BOT[b] for b in bot}
    for _ in range(n): core.retro_run()

NIVEL = [0, 27, 49, 71, 87, 103, 119, 130, 146, 157, 174, 190, 206, 228, 255, 255]     # brilho real do aparelho (ver cores.py)
_TAB = [NIVEL[v >> 4] for v in range(256)] * 3


def foto():
    """Tela com o brilho do aparelho e do BlastEm (este nucleo usa degraus iguais)."""
    d, w, h, p = est["img"]
    f = Image.frombytes("RGB", (w, h), d, "raw", "BGRX" if est["fmt"] == 1 else "BGR;16", p)
    return f.point(_TAB)

def ate_o_quarto():
    """Passa pelo titulo, pelas duas telas de escolha, pelo voo e pelas falas no escuro. Para no primeiro quadro do quarto."""
    while var("fita_quadro") > 590: roda(1)
    while var("fita_quadro") < 600: roda(1)
    for b, n in (("START", 160), ("A", 60), ("A", 10), ("START", 15)):
        roda(2, b); roda(n)
    while var("cena_atual") != 2 or var("tocando", u8) != 18: roda(1)
    for _ in range(3):
        while var("fala_estado", u8) != 4: roda(1)
        roda(2, "A"); roda(2)
    while var("quadros_jogo", u32) > 5: roda(1)
    while not var("quadros_jogo", u32): roda(1)
