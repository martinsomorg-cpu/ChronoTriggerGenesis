"""A memoria de video de um mapa-mundi montada so com a ROM, como o carregador do SNES (C2:2CC4): nao precisa de emulador nem de estado guardado.
QuadroRom(n) tem o que os geradores usam: vram, reg, cg, rgb e tiles().   python cena_rom.py -> confere com os estados guardados (out/m8_N.sta)"""
from onde import J,AQ
import numpy as np
from rom import ROM,ponteiro,descomprime
OBJ,GRAF,PAL,MONT3=0x06FDF0,0x06FE20,0x06FEA0,0x06FF40; ULTIMA=0x06F620
from rom import u16
def pacote(tab,i): return descomprime(ponteiro(tab,i))
class QuadroRom:
    def __init__(self,n):
        h=ROM[0x060000+u16(0x06FD00+2*n):][:23]; V=np.zeros(0x10000,np.uint8)
        def poe(em,b): b=np.frombuffer(bytes(b),np.uint8)[:0x10000-em]; V[em:em+len(b)]=b
        for k in range(4):
            if h[12+k]<0x80: poe(k*0x1000,pacote(OBJ,h[12+k]))
        for k in range(7):
            if h[k]<0x80: poe(0x4000+k*0x1000,pacote(GRAF,h[k]))
        if h[8]<0x80: poe(0xE000,pacote(GRAF,h[8]))
        if h[20]<0x80: poe(0xF000,pacote(MONT3,h[20]))
        self.vram=V; C=np.zeros(512,np.uint8); p=np.frombuffer(bytes(pacote(PAL,h[10])),np.uint8)[:512]; C[:len(p)]=p
        g=np.frombuffer(bytes(pacote(PAL,0)),np.uint8)
        for k in range(3): C[0x180+k*32:0x190+k*32]=g[k*32:k*32+16]           # Crono, Marle, Lucca: so para medir; no jogo quem carrega e o motor
        C=np.frombuffer(C.tobytes(),"<u2").astype(int).copy(); C[128:132]=0,0x14A5,0x294A,0x6B5A; C[240:256]=np.frombuffer(bytes(ROM[ULTIMA:ULTIMA+32]),"<u2")
        self.cg=C; self.rgb=np.stack([C&31,C>>5&31,C>>10&31],-1); self.reg=bytearray(64); self.reg[0x09]=0x79; self.reg[0x0B]=0x22; self.reg[0x0C]=0x07
    def tiles(self,base,bpp):
        b=self.vram[(base*2)&0xFFFF:]; t=bpp*8; b=b[:len(b)//t*t].reshape(-1,t); o=np.zeros((len(b),8,8),int)
        for k in range(0,bpp,2):
            for j in range(2): o|=((b[:,k*8+j:k*8+16:2][...,None]>>np.arange(7,-1,-1)&1).astype(int))<<(k+j)
        return o
if __name__=="__main__":
    from ppu import Quadro
    for n in range(8):
        r=QuadroRom(n); q=Quadro(open(f"../modo7/mundo/out/m8_{n}.sta","rb").read()); v=np.frombuffer(bytes(q.vram[:0x10000]),np.uint8); d=(r.vram!=v).reshape(16,-1).sum(1)
        a,b=r.tiles(0x2000,4),q.tiles((q.reg[0x0B]&15)<<12,4); m=min(len(a),len(b),1024)
        print(n,"regs",[hex(q.reg[i]) for i in (9,0x0B,0x0C)],"bytes diferentes por 4 KB",d.tolist(),"desenhos do chao iguais",bool((a[:m]==b[:m]).all()),"cores diferentes",np.flatnonzero(r.cg[:256]!=q.cg[:256]).tolist()[:60])
