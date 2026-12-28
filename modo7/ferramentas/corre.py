"""Liga uma cena de modo 7 no SNES (0 = a corrida): escreve o comando FF n num canto livre do roteiro e aponta o objeto 0 para ele. Precisa so da ROM."""
import base, sys, ctypes as C
from base import *
from original import Original
from rom import Roteiro, Cena
def poe(o,a,b): C.memmove(o.ram+a, bytes(b), len(b))
def partida():
    """Estado de que as cenas partem, feito so com a ROM: liga o console e deixa a abertura rodar ate a cena 27 (quadro 3350), que aceita o comando FF. Fica guardado em out/partida.sta."""
    p=OUT/"partida.sta"
    if not p.exists():
        import subprocess; subprocess.run([sys.executable, __file__, "--partida"], check=True)          # em outro processo: o emulador nao aceita dois consoles no mesmo
    return p.read_bytes()
def liga(n, estado=None):
    o=Original(); o.roda(5); o.restaura((OUT/estado).read_bytes() if estado else partida()); o.roda(1)
    c=o.u16(0x100); fim=len(Roteiro(Cena(c).roteiro).dados)
    poe(o,0x12001+fim,[0xFF,n,0x00,0x00])
    for k in range(64): 
        if o.u16(0x1180+2*k)<fim: poe(o,0x1180+2*k,(fim).to_bytes(2,"little"))
    return o
if __name__=="__main__":
    if sys.argv[1:]==["--partida"]:
        o=Original(); o.roda(3350); assert o.u16(0x100)==27, "a abertura nao chegou na cena esperada"; (OUT/"partida.sta").write_bytes(o.estado()); sys.exit()
    from PIL import Image
    for n in [int(x,16) for x in sys.argv[1:]]:
        o=liga(n); w=Image.new("RGB",(256*6,224*4))
        for k in range(24):
            o.roda(60); w.paste(o.foto().convert("RGB").crop((0,0,256,224)),(k%6*256,k//6*224))
        w.save(OUT/f"ff{n:02X}.png"); print(n)
