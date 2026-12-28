"""Joga a ROM sozinho (emulador sem janela) e confere o resultado.
Uso: python ferramentas/testar.py <pasta para as imagens>"""
import ctypes as C, os, re, sys
from pathlib import Path
from PIL import Image
RAIZ = Path(__file__).resolve().parent.parent
core = C.CDLL(str(RAIZ.parent / "ferramentas/emulador-teste/genesis_plus_gx_libretro.dll"))
CAMINHO = Path(os.environ.get("CTMD_ROM", RAIZ / "out/rom.bin"))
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
    if cmd == 15 and os.environ.get("CTMD_PAL"):             # testes: o console europeu, de 50 quadros por segundo
        v = C.cast(d, C.POINTER(C.c_char_p))
        if v[0] and b"region_detect" in v[0]: v[1] = b"pal"; return True
        return False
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
simb = {m[2]: int(m[1], 16) & 0xFFFF for m in re.finditer(r"^([0-9a-f]+) \w (\w+)", Path(os.environ.get("CTMD_SIMB", RAIZ / "out/symbol.txt")).read_text(), re.M)}

def u8(a): return C.c_uint8.from_address(ram + (a ^ 1)).value       # o nucleo guarda a RAM com os bytes trocados
def u16(a): return u8(a) << 8 | u8(a + 1)
def s16(a): v = u16(a); return v - 65536 if v > 32767 else v
def u32(a): return u16(a) << 16 | u16(a + 2)
def var(n, f=u16): return f(simb[n])

def roda(n=1, *bot):
    est["bot"] = {BOT[b] for b in bot}
    for _ in range(n): core.retro_run(); VIGIA and vigia()

# Vigia da caixa de texto (VIGIA=1): em qualquer teste, enquanto uma caixa esta na tela, confere na memoria de video se os desenhos dela e o mapa em branco que
# aparece atras dela estao limpos, e se nenhum desenho de gente ficou sem lugar. O que achar vai para out/vigia.txt.
VIGIA = os.environ.get("VIGIA"); _vig = dict(q=0, visto=set())


def sprites_por_linha(L=224, larg=256):
    """[sprites por linha], [pontos por linha] da tabela de sprites do video (o que o console desenha: 16 sprites e 256 pontos por linha em 256 de largura; o resto some, e e isso que pisca)."""
    core.retro_serialize_size.restype = C.c_size_t; k = core.retro_serialize_size(); buf = C.create_string_buffer(k); core.retro_serialize(buf, C.c_size_t(k))
    a = 74789 + u16(simb["slist_addr"]); b = buf.raw[a:a + 640]; b = b"".join(b[i:i + 2][::-1] for i in range(0, 640, 2)); s, p, n = [0] * L, [0] * L, 0
    for _ in range(80):
        y, t, x = (b[n * 8] << 8 | b[n * 8 + 1]) & 0x3FF, b[n * 8 + 2], (b[n * 8 + 6] << 8 | b[n * 8 + 7]) & 0x1FF; w, h = (t >> 2 & 3) + 1, (t & 3) + 1
        for l in range(max(0, y - 128), min(L, y - 128 + 8 * h)): s[l] += 1; p[l] += 8 * w
        n = b[n * 8 + 3] & 127
        if not n: break
    return s, p


def sons_mudos():
    """Efeito pedido pelo jogo que o cartucho nao tem (som.c, ef_mudos)."""
    n = var("ef_mudos")
    if n > _vig.setdefault("mudos", n): open(RAIZ / "out/vigia.txt", "a", encoding="utf8").write(f"{' '.join(sys.argv[:4])[-90:]} | cena {var('cena_atual')} | EFEITO MUDO perto do {var('ef_ultimo')} (quadro {_vig['q']})\n")
    _vig["mudos"] = n


def sprites_demais():
    s, p = sprites_por_linha(); m = max(max(a / 16, c / 256) for a, c in zip(s, p)); c = var("cena_atual"), bool(var("em_batalha", u8)); v = _vig.setdefault("sp", {})
    if m > max(1, v.get(c, 0)):
        v[c] = m; n = sum(a > 16 or z > 256 for a, z in zip(s, p)); l = max(range(len(s)), key=lambda i: max(s[i] / 16, p[i] / 256))
        open(RAIZ / "out/vigia.txt", "a", encoding="utf8").write(f"{' '.join(sys.argv[:4])[-90:]} | cena {c[0]}{' luta' * c[1]} | PISCA quadro {_vig['q']}: {n} linhas passam do limite; a pior, {l}, com {s[l]} sprites e {p[l]} pontos\n")


def vigia():
    v = _vig; v["q"] += 1
    if v["q"] % 8: return
    sprites_demais(); sons_mudos()
    if not var("caixa_on") or var("em_batalha", u8): return
    if "certo" not in v:
        t = (RAIZ / "src/dados.h").read_text("utf8"); livre, n = (int(re.search(rf"{k} (\d+)", t)[1]) for k in ("TILE_LIVRE", "N_TILES_CAIXA"))
        e = int(re.search(r"^([0-9a-f]+) \w tiles_caixa$", Path(os.environ.get("CTMD_SIMB", RAIZ / "out/symbol.txt")).read_text(), re.M)[1], 16)
        d = ROM[e:e + n * 32]; core.retro_serialize_size.restype = C.c_size_t; k = core.retro_serialize_size()
        v.update(livre=livre, n=n, certo=b"".join(d[i:i + 2][::-1] for i in range(0, len(d), 2)), tam=k, buf=C.create_string_buffer(k), vram=None)
    core.retro_serialize(v["buf"], C.c_size_t(v["tam"])); b = v["buf"].raw
    if v["vram"] is None:
        i = b.find(v["certo"])
        if i >= 0: v["vram"] = i - v["livre"] * 32
    if v["vram"] is None: mal = "caixa nao achada"
    else:
        c = b[v["vram"] + v["livre"] * 32:][:v["n"] * 32]; z = b[v["vram"] + 0xA000:][:0x1000]
        mal = " ".join([f"desenhos da caixa trocados"] * (c != v["certo"]) + [f"lixo atras da caixa ({sum(z[k:k + 2] != bytes(2) for k in range(0, 0x1000, 2))} casas)"] * any(z) + [f"{var('sem_lugar', u8)} desenhos sem lugar"] * (var("sem_lugar", u8) > 0))
    k = (var("cena_atual"), mal)
    if k not in v["visto"]:
        v["visto"].add(k); open(RAIZ / "out/vigia.txt", "a", encoding="utf8").write(f"{' '.join(sys.argv[:4])[-90:]} | cena {k[0]} | {mal or 'limpa'}\n")

NIVEL = [0, 27, 49, 71, 87, 103, 119, 130, 146, 157, 174, 190, 206, 228, 255, 255]     # brilho real do aparelho (ver cores.py)
_TAB = [NIVEL[v >> 4] for v in range(256)] * 3


def foto():
    """Tela com o brilho do aparelho e do BlastEm (este nucleo usa degraus iguais)."""
    d, w, h, p = est["img"]
    f = Image.frombytes("RGB", (w, h), d, "raw", "BGRX" if est["fmt"] == 1 else "BGR;16", p)
    return f.point(_TAB)

def ate_o_quarto():
    """Passa pelo titulo, pelas duas telas de escolha, pelo voo e pelas falas no escuro. Para no primeiro quadro do quarto."""
    def ate(o_que, limite=9000):            # nunca espera para sempre: um passo que nao vem e erro de quem chamou ou da ROM
        for _ in range(limite):
            if o_que(): return
            roda(1)
        raise RuntimeError("ate_o_quarto: o jogo parou no caminho")
    ate(lambda: var("fita_quadro") <= 590); ate(lambda: var("fita_quadro") >= 600)
    for _ in range(20):                     # titulo -> modo de luta (tela do menu)
        roda(3, "START"); roda(57)
        if var("menu_aberto", u8): break
    roda(150)
    for b, n in (("A", 200), ("A", 60), ("START", 60)):         # Active; fecha o aviso; aceita "Crono"
        if "limpos" in simb:                # so aperta com a tela pronta (a ROM de medida e bem mais lenta)
            for _ in range(1500):
                if var("limpos", u8) >= 9 and var("brilho", u8) == 15: break
                roda(1)
        roda(3, b); roda(n)
    ate(lambda: not var("menu_aberto", u8), 600)
    ate(lambda: var("cena_atual") in (2, 271))
    for _ in range(9000):                   # a 271: as falas no escuro; o roteiro dela leva ao quarto
        if var("cena_atual") == 2: break
        if var("fala_estado", u8) == 4: roda(2, "A")
        roda(2)
    ate(lambda: var("brilho", u8) > 0 and var("quadros_jogo", u32) <= 5)
    while not var("quadros_jogo", u32): roda(1)
