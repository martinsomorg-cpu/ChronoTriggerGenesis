"""Roda o programa de som do proprio SNES (lido da ROM da pessoa) num SPC700 emulado e anota tudo o que ele manda ao chip de som.
E a regra para qualquer musica ou efeito: nota, altura, volume, lado, envelope, eco e tempo saem do codigo original, sem conta nossa.
from spc import toca;  T = toca(rom, musica=6, segundos=60)  ou  toca(rom, efeito=78, segundos=5)
T["log"] = lista de (segundos, registrador, valor) so do que muda (KON e KOF sempre);  T["tiques"] = segundos de cada tique da partitura."""
import sys
CICLOS = [2,8,4,7,3,4,3,6,2,6,5,4,5,4,6,8, 4,8,4,7,4,5,5,6,5,5,6,5,2,2,4,6, 2,8,4,7,3,4,3,6,2,6,5,4,5,4,7,4, 4,8,4,7,4,5,5,6,5,5,6,5,2,2,3,8,
          2,8,4,7,3,4,3,6,2,6,4,4,5,4,6,6, 4,8,4,7,4,5,5,6,5,5,4,5,2,2,4,3, 2,8,4,7,3,4,3,6,2,6,4,4,5,4,7,5, 4,8,4,7,4,5,5,6,5,5,5,5,2,2,3,6,
          2,8,4,7,3,4,3,6,2,6,5,4,5,2,4,5, 4,8,4,7,4,5,5,6,5,5,5,5,2,2,12,5, 3,8,4,7,3,4,3,6,2,6,4,4,5,2,4,4, 4,8,4,7,4,5,5,6,5,5,5,5,2,2,3,4,
          3,8,4,7,4,5,4,7,2,5,6,4,5,2,4,9, 4,8,4,7,5,6,6,7,4,5,5,5,2,2,8,3, 2,8,4,7,3,4,3,6,2,4,5,3,4,3,4,1, 4,8,4,7,4,5,5,6,3,4,5,4,2,2,6,1]
LACO, TIQUE, RECEBE = 0x0299, 0x0399, None
def _gera():
    """escreve o interpretador: uma arvore de ifs com o corpo de cada instrucao (mais rapida que 256 funcoes)"""
    B = "b1=M[pc];pc=pc+1&65535"; W = "b1=M[pc]|M[pc+1&65535]<<8;pc=pc+2&65535"; NZ = lambda v: f"z={v};n={v}"
    L = lambda e, d: f"{d}=le({e}) if ({e})&0xFFF0==0xF0 else M[{e}]"                          # leitura (F0 a FF = portas e relogios)
    G = lambda e, v: f"a_={e}\nif a_&0xFFF0==0xF0: poe(a_,{v})\nelse: M[a_]={v}"
    DP, DX, DY = f"{B};e=P|b1", f"{B};e=P|b1+X&255", f"{B};e=P|b1+Y&255"; AB, AX, AY = f"{W};e=b1", f"{W};e=b1+X&65535", f"{W};e=b1+Y&65535"
    IX = f"{B};q=P|b1+X&255;e=M[q]|M[P|q+1&255]<<8"; IY = f"{B};q=P|b1;e=(M[q]|M[P|q+1&255]<<8)+Y&65535"; XX = "e=P|X"
    def alu(k, d, s):
        if k < 3: return f"{d}={d}{'|&^'[k]}{s};{NZ(d)}"
        if k == 3: return f"r=({d})-{s};c=r>=0;r&=255;{NZ('r')}"
        if k == 5: s = f"({s}^255)"
        return f"r={d}+{s}+c;v=(~({d}^{s})&({d}^r)&128)!=0;h=(({d}&15)+({s}&15)+c)>15;c=r>255;{d}=r&255;{NZ(d)}"
    O = {}
    for k, base in enumerate((0x00, 0x20, 0x40, 0x60, 0x80, 0xA0)):
        for o, m in ((4, DP), (5, AB), (6, XX), (7, IX), (0x14, DX), (0x15, AX), (0x16, AY), (0x17, IY)): O[base + o] = f"{m}\n{L('e', 's')}\n{alu(k, 'A', 's')}"
        O[base + 8] = f"{B}\n{alu(k, 'A', 'b1')}"
        fim = "" if k == 3 else "\n" + G("e", "t")
        O[base + 9] = f"{B};e=P|b1\n{L('e', 's')}\n{B};e=P|b1\n{L('e', 't')}\n{alu(k, 't', 's')}{fim}"
        O[base + 0x18] = f"{B};s=b1\n{B};e=P|b1\n{L('e', 't')}\n{alu(k, 't', 's')}{fim}"
        O[base + 0x19] = f"e=P|Y\n{L('e', 's')}\ne=P|X\n{L('e', 't')}\n{alu(k, 't', 's')}{fim}"
    for o, m in ((0xE4, DP), (0xE5, AB), (0xE6, XX), (0xE7, IX), (0xF4, DX), (0xF5, AX), (0xF6, AY), (0xF7, IY)): O[o] = f"{m}\n{L('e', 'A')}\n{NZ('A')}"
    for o, m in ((0xC4, DP), (0xC5, AB), (0xC6, XX), (0xC7, IX), (0xD4, DX), (0xD5, AX), (0xD6, AY), (0xD7, IY)): O[o] = f"{m}\n{G('e', 'A')}"
    for o, m, r in ((0xE9, AB, "X"), (0xF8, DP, "X"), (0xF9, DY, "X"), (0xEB, DP, "Y"), (0xFB, DX, "Y"), (0xEC, AB, "Y")): O[o] = f"{m}\n{L('e', r)}\n{NZ(r)}"
    for o, m, r in ((0xC9, AB, "X"), (0xD8, DP, "X"), (0xD9, DY, "X"), (0xCB, DP, "Y"), (0xDB, DX, "Y"), (0xCC, AB, "Y")): O[o] = f"{m}\n{G('e', r)}"
    for o, r in ((0xE8, "A"), (0xCD, "X"), (0x8D, "Y")): O[o] = f"{B};{r}=b1;{NZ(r)}"
    for o, r in ((0xC8, "X"), (0xAD, "Y")): O[o] = f"{B}\n{alu(3, r, 'b1')}"
    for o, m, r in ((0x1E, AB, "X"), (0x3E, DP, "X"), (0x5E, AB, "Y"), (0x7E, DP, "Y")): O[o] = f"{m}\n{L('e', 's')}\n{alu(3, r, 's')}"
    muda = [lambda d: f"c_={d}>>7;{d}={d}<<1&255;c=c_;{NZ(d)}", lambda d: f"c_={d}>>7;{d}=({d}<<1|c)&255;c=c_;{NZ(d)}", lambda d: f"c_={d}&1;{d}>>=1;c=c_;{NZ(d)}",
            lambda d: f"c_={d}&1;{d}={d}>>1|c<<7;c=c_;{NZ(d)}", lambda d: f"{d}={d}-1&255;{NZ(d)}", lambda d: f"{d}={d}+1&255;{NZ(d)}"]
    for k, f in enumerate(muda):
        for o, m in ((0x0B, DP), (0x1B, DX), (0x0C, AB)): O[k * 32 + o] = f"{m}\n{L('e', 't')}\n{f('t')}\n{G('e', 't')}"
        O[k * 32 + 0x1C] = f("A")
    O[0x1D], O[0x3D], O[0xDC], O[0xFC] = muda[4]("X"), muda[5]("X"), muda[4]("Y"), muda[5]("Y")
    PSW = "(n&128)|v<<6|(P>>3)|h<<3|(z==0)<<1|c"
    for o, r in ((0x0D, PSW), (0x2D, "A"), (0x4D, "X"), (0x6D, "Y")): O[o] = f"M[256|S]={r};S=S-1&255"
    TIRA = "S=S+1&255;t=M[256|S]"; SOLTA = "n=t&128;v=t>>6&1;P=(t&32)<<3;h=t>>3&1;z=0 if t&2 else 1;c=t&1"
    for o, r in ((0xAE, "A=t"), (0xCE, "X=t"), (0xEE, "Y=t"), (0x8E, SOLTA)): O[o] = f"{TIRA};{r}"
    for o, d, s in ((0x5D, "X", "A"), (0x7D, "A", "X"), (0x9D, "X", "S"), (0xDD, "A", "Y"), (0xFD, "Y", "A")): O[o] = f"{d}={s};{NZ(d)}"
    O[0xBD] = "S=X"; O[0xED] = "c^=1"; O[0x60], O[0x80], O[0xE0] = "c=0", "c=1", "v=0;h=0"; O[0x20], O[0x40] = "P=0", "P=256"; O[0x00] = O[0xA0] = O[0xC0] = "pass"
    SALTA = "pc=pc+(b1-256 if b1>127 else b1)&65535"
    for o, q in ((0x10, "not n&128"), (0x30, "n&128"), (0x50, "not v"), (0x70, "v"), (0x90, "not c"), (0xB0, "c"), (0xD0, "z"), (0xF0, "not z")): O[o] = f"{B}\nif {q}: {SALTA}\nelse: cy-=2"
    O[0x2F] = f"{B};{SALTA}"
    for b in range(8):
        O[b << 5 | 2] = f"{DP}\n{L('e', 't')}\nt|={1 << b}\n{G('e', 't')}"; O[b << 5 | 0x12] = f"{DP}\n{L('e', 't')}\nt&={255 - (1 << b)}\n{G('e', 't')}"
        for o, q in ((3, ""), (0x13, "not ")): O[b << 5 | o] = f"{DP}\n{L('e', 't')}\n{B}\nif {q}t&{1 << b}: {SALTA}\nelse: cy-=2"
    for k in range(16): O[k << 4 | 1] = f"M[256|S]=pc>>8;M[256|S-1&255]=pc&255;S=S-2&255;pc=M[{0xFFDE - 2 * k}]|M[{0xFFDF - 2 * k}]<<8"
    PAR = f"{B};e=P|b1;e2=P|b1+1&255\n{L('e', 's')}\n{L('e2', 't')}\nw=s|t<<8"; NZW = "z=w!=0;n=w>>8"; GW = G("e", "w&255") + "\n" + G("e2", "w>>8")
    O[0x1A] = f"{PAR}\nw=w-1&65535;{NZW}\n{GW}"; O[0x3A] = f"{PAR}\nw=w+1&65535;{NZW}\n{GW}"; O[0x5A] = f"{PAR}\nr=(Y<<8|A)-w;c=r>=0;w=r&65535;{NZW}"
    O[0x7A] = f"{PAR}\nq=Y<<8|A;r=q+w;v=(~(q^w)&(q^r)&32768)!=0;h=((q&4095)+(w&4095))>4095;c=r>65535;w=r&65535;A=w&255;Y=w>>8;{NZW}"
    O[0x9A] = f"{PAR}\nq=Y<<8|A;r=q-w;v=((q^w)&(q^r)&32768)!=0;h=(q&4095)>=(w&4095);c=r>=0;w=r&65535;A=w&255;Y=w>>8;{NZW}"
    O[0xBA] = f"{PAR}\nA=s;Y=t;{NZW}"; O[0xDA] = f"{B};e=P|b1;e2=P|b1+1&255;w=Y<<8|A\n{GW}"
    BIT = f"{W};e=b1&8191;k=b1>>13\n{L('e', 't')}"
    for o, x in ((0x0A, "c|=t>>k&1"), (0x2A, "c|=t>>k&1^1"), (0x4A, "c&=t>>k&1"), (0x6A, "c&=t>>k&1^1"), (0x8A, "c^=t>>k&1"), (0xAA, "c=t>>k&1")): O[o] = f"{BIT}\nc=int(c);{x}"
    O[0xCA] = f"{BIT}\nt=t&~(1<<k)|int(c)<<k\n{G('e', 't')}"; O[0xEA] = f"{BIT}\nt^=1<<k\n{G('e', 't')}"
    O[0xFA] = f"{B};e=P|b1\n{L('e', 's')}\n{B};e=P|b1\n{G('e', 's')}"; O[0x8F] = f"{B};s=b1\n{B};e=P|b1\n{G('e', 's')}"
    O[0xAF] = f"{XX}\n{G('e', 'A')}\nX=X+1&255"; O[0xBF] = f"{XX}\n{L('e', 'A')}\nX=X+1&255;{NZ('A')}"
    O[0x0E] = f"{AB}\n{L('e', 't')}\nr=A-t&255;{NZ('r')};t|=A\n{G('e', 't')}"; O[0x4E] = f"{AB}\n{L('e', 't')}\nr=A-t&255;{NZ('r')};t&=~A&255\n{G('e', 't')}"
    for o, m in ((0x2E, DP), (0xDE, DX)): O[o] = f"{m}\n{L('e', 't')}\n{B}\nif A!=t: {SALTA}\nelse: cy-=2"
    O[0x6E] = f"{DP}\n{L('e', 't')}\nt=t-1&255\n{G('e', 't')}\n{B}\nif t: {SALTA}\nelse: cy-=2"; O[0xFE] = f"Y=Y-1&255;{B}\nif Y: {SALTA}\nelse: cy-=2"
    O[0x9E] = f"w=Y<<8|A;v=Y>=X;h=(Y&15)>=(X&15)\nif Y<X<<1: A=w//max(X,1)&255;Y=w%max(X,1)\nelse: q=w-(X<<9);A=255-q//(256-X)&255;Y=X+q%(256-X)&255\n{NZ('A')}"
    O[0xCF] = f"w=Y*A;A=w&255;Y=w>>8;{NZ('Y')}"; O[0x9F] = f"A=(A>>4|A<<4)&255;{NZ('A')}"
    CH = "M[256|S]=pc>>8;M[256|S-1&255]=pc&255;S=S-2&255"
    O[0x3F] = f"{W};{CH};pc=b1"; O[0x4F] = f"{B};{CH};pc=0xFF00|b1"; O[0x5F] = f"{W};pc=b1"; O[0x1F] = f"{W};b1=b1+X&65535;pc=M[b1]|M[b1+1&65535]<<8"; O[0x6F] = "pc=M[256|S+1&255]|M[256|S+2&255]<<8;S=S+2&255"
    def arvore(a, b, r):
        if b - a == 1:
            t = O.get(a, f"raise Exception('instrucao {a:02X} em %04X'%pc)").replace("\n", "\n" + r); return r + t + "\n"
        m = a + b >> 1; return f"{r}if op<{m}:\n{arvore(a, m, r + ' ')}{r}else:\n{arvore(m, b, r + ' ')}"
    return f'''
def corre(M, pc, S, fim, manda, recebe, semente):
    A=X=Y=P=0;n=z=c=v=h=0;cy=0;log=[];tq=[];ts=[];t0=t1=0;x0=x1=0;d0=5376;d1=16384;portas=[0]*4;R=[-1]*128;reg=0;vai=0;par=[]
    def le(e):
        nonlocal x0,x1
        if e==0xF3: return max(R[reg&127],0)
        if e==0xFD: x0+=(cy-t0_[0])//d0; t0_[0]+=(cy-t0_[0])//d0*d0; r=x0&15; x0=0; return r
        if e==0xFE: x1+=(cy-t1_[0])//d1; t1_[0]+=(cy-t1_[0])//d1*d1; r=x1&15; x1=0; return r
        if 0xF4<=e<0xF8: return portas[e-0xF4]
        return M[e]
    t0_=[0];t1_=[0]
    def poe(e,x):
        nonlocal reg
        M[e]=x
        if e==0xF2: reg=x
        elif e==0xF3:
            if reg<128 and (R[reg]!=x or reg in (0x4C,0x5C) and x): R[reg]=x; log.append((cy/1024000,reg,x))
        elif e==0xF1:
            if x&16: portas[0]=portas[1]=0
            if x&32: portas[2]=portas[3]=0
    while cy<fim:
        if pc=={LACO}:
            if vai<len(manda) and cy>=manda[vai][0]:
                if vai==0:
                    for a_,t in semente: M[a_]=t
                portas[:]=manda[vai][1]; vai+=1
            elif not portas[0] and not x0 and cy-t0_[0]<d0: cy=t0_[0]+d0-12+(cy-t0_[0])%12        # espera do relogio: pula direto (a volta da espera leva 12 ciclos)
        elif pc=={TIQUE}: tq.append(cy/1024000); ts.append(bytes(M[2:18])+bytes(M[0x26:0x36:2])+bytes(M[0xF580:0xF5C0]))
        elif pc==recebe: pc=M[256|S+1&255]|M[256|S+2&255]<<8;S=S+2&255
        op=M[pc];pc=pc+1&65535;cy+=C[op]
{arvore(0, 256, '        ')}
    return log,tq,ts
'''
_f = {"C": CICLOS}; exec(compile(_gera(), "spc700", "exec"), _f)
# 5 musicas nao dizem o lado e a oitava de alguma voz (no SNES sobra o da musica anterior): comeca no meio e na oitava 5
SEMENTE = [(0xF281 + 2 * v, 0x80) for v in range(8)] + [(0xF200 + 2 * v, 0x3C) for v in range(8)]
u16 = lambda b, a: b[a] | b[a + 1] << 8
def memoria(R, musica=None, troca2f=False, lista=None):
    """a memoria do som como o 65816 a deixa: os 6 blocos do comeco e o que a musica traz (tabelas em $C7:0010 e $C7:001C)"""
    M = bytearray(65536)
    for k in range(6):
        p = 0x70000 + u16(R, 0x70010 + 2 * k); n = u16(R, p); a = u16(R, 0x7001C + 2 * k); M[a:a + n] = R[p + 2:p + 2 + n]
    if troca2f: M[0x2F00:0x4700] = R[0x75B0D:0x75B0D + 0x1800]      # o bloco comeca com 2 bytes de tamanho
    if musica is not None:
        p = R[0x70D18 + 3 * musica] | R[0x70D19 + 3 * musica] << 8 | (R[0x70D1A + 3 * musica] - 0xC0) << 16; n = u16(R, p); M[0x2000:0x2000 + n] = R[p + 2:p + 2 + n]
        M[0xF120:0xF144] = R[0x71871 + 36 * musica:0x71895 + 36 * musica]
        for k in range(16):
            i = u16(R, 0x70E11 + 32 * musica + 2 * k)
            if not i: break
            M[0x1F40 + 2 * k:0x1F42 + 2 * k] = R[0x70C20 + 2 * (i - 1):0x70C22 + 2 * (i - 1)]; M[0x1FC0 + 2 * k:0x1FC2 + 2 * k] = R[0x70C9C + 2 * (i - 1):0x70C9E + 2 * (i - 1)]
    return M
def toca(R, musica=None, efeito=None, segundos=60, volume=0xFF, lado=0x80, atraso=.1, eco=None, troca2f=False, lista=None, ordem=0x10, ramo=None):
    """atraso = segundos que o programa anda antes da ordem. O retorno conta o tempo a partir da ordem"""
    M = memoria(R, musica if lista is None else lista, troca2f); i = R.find(bytes([0x3F]), 0); eco = u16(R, 0x7241D + 2 * (musica or 0)) if eco is None else eco; t = int(atraso * 1024000)
    # Spc_XferReceive: a espera dos blocos que o 65816 mandaria; aqui ja estao na memoria. E a chamada logo antes de 'mov a,#0; mov y,a; mov dp,a' em Spc_StartSong
    p = next(a for a in range(0xBE6, 0xC40) if M[a] == 0x3F and M[a + 3] == 0xE8 and M[a + 4] == 0 and M[a + 5] == 0xFD); recebe = u16(M, p + 1)
    ordens = [(t, [ordem, musica, eco >> 8, eco & 15])] if musica is not None else []
    if musica is not None and volume != 255: ordens.append((t + 1, [0x81, 0, volume, 0]))
    if ramo is not None: ordens.append((t + 2, [0x88, ramo, 0, 0]))      # ordem 11 = segundo cabecalho; 88 = o ramo que a musica escolhe (FA)
    if efeito is not None: ordens.append((t + (0 if musica is None else 512000), [0x19, efeito, lado, 0]))
    log, tq, ts = _f["corre"](M, 0x200, 0xFF, int((atraso + segundos) * 1024000), ordens, recebe, SEMENTE); a = atraso
    return dict(log=[(s - a, r, x) for s, r, x in log], tiques=[s - a for s in tq], estados=ts, M=M)
def volta(T):
    """(segundo em que a repeticao comeca, segundo em que volta) pelo proprio estado das vozes; None se a musica acaba ou nao volta no trecho"""
    visto = {}
    for i, e in enumerate(T["estados"]):
        if e in visto: return T["tiques"][visto[e]], T["tiques"][i], visto[e], i
        visto[e] = i
if __name__ == "__main__":
    import time; R = open(__import__('onde').ROM, "rb").read(); t = time.time(); T = toca(R, musica=int(sys.argv[1]), segundos=float(sys.argv[2])); print("%.1f s de conta; %d registros; %d tiques; primeiro KON %.3f" % (time.time() - t, len(T["log"]), len(T["tiques"]), next(s for s, r, x in T["log"] if r == 0x4C)))
