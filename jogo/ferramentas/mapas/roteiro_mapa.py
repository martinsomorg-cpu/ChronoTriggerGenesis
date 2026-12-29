"""Desmonta o roteiro de um mapa-mundi: python roteiro_mapa.py N -> texto. Seguindo os desvios; o que ninguem alcanca fica de fora.
python roteiro_mapa.py sons -> os efeitos sonoros que os 8 roteiros pedem (som_gera.py usa)"""
import sys,os; from onde import J,AQ; os.chdir(J)
from mundo_rom import Mundo
import re,pathlib
NOMES={0x01:"SetSprPalette",0x07:"SetMapCell",0x09:"SpawnScript",0x1A:"Jump",0x1B:"LoopTaskByte",0x1C:"IfTaskByteZero",0x1D:"IfTaskByteNonZero",0x1E:"IfTaskByteNe",0x1F:"IfTaskByteEq",0x20:"IfTaskBitsSet",0x21:"IfTaskBitsClear",
    0x22:"IfRamByteZero",0x23:"IfRamByteNonZero",0x24:"IfRamByteNe",0x25:"IfRamByteEq",0x26:"IfRamBitsSet",0x27:"IfRamBitsClear",0x4C:"IfRamByteLess",0x4D:"IfRamByteGe",0x30:"SetAnim",0x34:"CallNear",0x35:"SpawnTask",0x42:"SpawnTaskLow",
    0x43:"SpawnScriptLow",0x36:"Call",0x37:"Return",0x4E:"CallLong",0x4F:"CopyMapBlock",0x06:"Halt",0x41:"Halt2",0x52:"End"}
T=[NOMES.get(i,"Cmd%02X"%i) for i in range(83)]
LEN=dict(zip(range(83),[1,2,2,10,6,5,1,5,4,4,2,2,2,3,3,3,3,3,3,4,4,4,4,4,3,5,3,3,3,3,4,4,4,4,4,4,5,5,5,5,2,2,3,3,5,2,5,5,2,2,2,8,3,3,3,1,2,2,3,3,3,2,2,5,5,1,3,4,3,3,3,3,4,4,2,5,5,5,4,9,5,3,1]))
rot,mem={},{}                                             # nomes das rotinas e da memoria, so para ler o texto
I=pathlib.Path(J).parent/"reference"
for l in open(I,encoding="utf8") if I.exists() else []:
    c=l.split("\t")
    if c[0]=="R": rot[c[1]]=c[2].replace("C2Scene_","")
    if c[0]=="M": mem.setdefault(int(c[1],16)&0xFFFF if int(c[1],16)<0x10000 or c[1].startswith("7E") else int(c[1],16),c[2].replace("C2Scene_",""))
def desmonta(b,base=0x400,entradas=None):
    out={}; fila=[base]+list(entradas or []); alvo={}
    w=lambda i:b[i]|b[i+1]<<8
    while fila:
        p=fila.pop()
        while p not in out and base<=p<base+len(b):
            i=p-base; o=b[i]
            if o>=83: out[p]=("??%02X"%o,[],1); break
            n=T[o]; L=LEN[o]; a=list(b[i+1:i+L]); s=lambda v:v-256 if v>127 else v; fim=False; txt=" ".join("%02X"%x for x in a)
            if n in("SpawnScript","SpawnScriptLow"): t=w(i+1); alvo.setdefault(t,[]).append(p); fila.append(t); txt="-> %04X banco %02X"%(t,b[i+3])
            elif n in("Jump","Call"): t=w(i+1)+(n=="Jump"); alvo.setdefault(t,[]).append(p); fila.append(t); txt="-> %04X"%t; fim=n=="Jump"
            elif n in("LoopTaskByte","IfTaskByteZero","IfTaskByteNonZero"): t=p+s(b[i+2]); fila.append(t); alvo.setdefault(t,[]).append(p); txt="%02X -> %04X"%(a[0],t)
            elif n.startswith("IfTask"): t=p+s(b[i+3]); fila.append(t); alvo.setdefault(t,[]).append(p); txt="%02X %02X -> %04X"%(a[0],a[1],t)
            elif n in("IfRamByteZero","IfRamByteNonZero"): t=p+s(b[i+3]); fila.append(t); alvo.setdefault(t,[]).append(p); txt="%s -> %04X"%(mem.get(w(i+1),"")+"$%04X"%w(i+1),t)
            elif n.startswith("IfRam"): t=p+s(b[i+4]); fila.append(t); alvo.setdefault(t,[]).append(p); txt="%s %02X -> %04X"%(mem.get(w(i+1),"")+"$%04X"%w(i+1),b[i+3],t)
            elif n in("SpawnTask","SpawnTaskLow","CallNear"): txt=rot.get("C2%04X"%w(i+1),"")+" $%04X"%w(i+1)
            elif n=="CallLong": txt=rot.get("%02X%04X"%(b[i+3],w(i+1)),"")+" $%02X%04X"%(b[i+3],w(i+1))
            elif "RamB" in n and o not in(0x16,0x17,0x19): txt=mem.get(w(i+1),"")+"$%04X "%w(i+1)+" ".join("%02X"%x for x in a[2:])
            elif o==0x16: txt="t%02X -> %s$%04X"%(a[0],mem.get(w(i+2),""),w(i+2))
            elif o==0x17: txt="t%02X <- %s$%04X"%(a[0],mem.get(w(i+2),""),w(i+2))
            elif o==0x19: txt="%s$%04X <- %s$%04X"%(mem.get(w(i+1),""),w(i+1),mem.get(w(i+3),""),w(i+3))
            out[p]=(n,txt,L); fim=fim or n in("Halt","Halt2","End","Return"); p+=L
            if fim: break
    return out,alvo
def sons(): return sorted({int(t[:2],16) for n in range(8) for c,t,_ in desmonta(Mundo(n).roteiro)[0].values() if c in("Cmd3B","Cmd3C")}-{255})      # C2:18C8 e C2:18D7: ordens 18 e 19 do som
if __name__=="__main__" and sys.argv[1]=="sons": print(*sons())
elif __name__=="__main__":
    n=int(sys.argv[1]); m=Mundo(n); b=m.roteiro; o,al=desmonta(b); print("mapa",n,"ficha",list(m.ficha),"roteiro",len(b),"bytes; lidos",sum(x[2] for x in o.values()),"comandos",len(o))
    ant=None
    for p in sorted(o):
        if ant is not None and p!=ant: print("  ---- falta %04X-%04X"%(ant,p-1),b[ant-0x400:min(p-0x400,ant-0x400+24)].hex())
        print("%04X%s %s %s"%(p,"*" if p in al else " ",o[p][0],o[p][1])); ant=p+o[p][2]
