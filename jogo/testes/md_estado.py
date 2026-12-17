"""Fotografia do emulador de teste (Genesis Plus GX): salva() / carrega(). Uso: import md_estado depois de pula/testar."""
import ctypes as C, testar
def salva(arq):
    testar.core.retro_serialize_size.restype = C.c_size_t; n = testar.core.retro_serialize_size()
    b = C.create_string_buffer(n); testar.core.retro_serialize(b, C.c_size_t(n)); open(arq, 'wb').write(b.raw)
def carrega(arq):
    e = open(arq, 'rb').read(); testar.core.retro_unserialize(e, C.c_size_t(len(e)))
