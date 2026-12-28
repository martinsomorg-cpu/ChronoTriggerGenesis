"""Chega na corrida: carrega o save do futuro e troca a saida da sala pela cena da corrida."""
import base, sys
from base import *
from original import Original
from PIL import Image
o=Original(sram=str(SAVES/"ctsave02-future.srm")); o.roda(400)
o.roda(4,"START"); o.roda(90); o.roda(4,"START"); o.roda(90); o.roda(4,"A"); o.roda(240)
print("cena", hex(o.u16(0x100)), o.u8(0x1801))
(OUT/"futuro.sta").write_bytes(o.estado())
o.foto().save(OUT/"futuro.png")
