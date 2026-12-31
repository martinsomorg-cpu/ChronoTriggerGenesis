"""Monta o motor de som do jogo: a copia do XGM2 do SGDK (motor_som/) com volume por canal gravado, 3 canais, relogio exato e som de meio tamanho.
Escreve src/motor_som.s e src/motor_som.h. Uso: python ferramentas/motor_som.py"""
import re,subprocess,sys,shutil
from pathlib import Path
J=Path(__file__).resolve().parent.parent; A=J/"motor_som"; G=J.parent/"ferramentas/SGDK-2.11"; D=J/"out/motor_som"; D.mkdir(parents=True,exist_ok=True)
for f in A.iterdir(): shutil.copy(f,D/f.name)
def troca(nome,pares):
    p=D/nome; s=p.read_text(encoding="latin-1")
    for a,b,n in pares:
        k=len(re.findall(a,s,re.S)); assert k==n,(nome,a[:60],k,n); s=re.sub(a,lambda m:m.expand(b) if "\\" in b else b,s,flags=re.S)
    p.write_text(s,encoding="latin-1",newline="\n"); return s
# toda saida: vira o sinal na hora (XOR L, HL' = $4080)
troca("drv_xgm2_pcm_mac.i80",[(r"(            LD      A, \(BC\)         ; read sample from buffer[^\n]*\n)",r"\1            XOR     L\n",7)])
# com a musica abaixo do volume cheio o motor original baixava tambem o ponto em que a nota troca de queda (SL), e no chip esse ponto nao depende do volume: nota que so cai depois dele nao caia nunca, e crescia junto
# com a subida do volume (o primeiro sino da abertura). CP tem o mesmo tamanho e o mesmo tempo do ADD, e nao mexe no valor
troca("drv_xgm2_ym_mac.i80",[(r"            ADD     \(IY\+FM_STATE_OP_ATT\+off\)    ; A = SL \+ slot att\.    ","            CP      (IY+FM_STATE_OP_ATT+off)    ; SL sem o volume         ",1)])
s=(D/"drv_xgm2.s80").read_text(encoding="latin-1"); i=s.index("; main loop is busy filling the PCM buffers"); j=s.index("; IDLE LOOP"); s=s[:i]+(A/"canal.i80").read_text(encoding="utf-8").replace("\nmain_loop  ","\n"+(A/"meio.i80").read_text(encoding="utf-8")+"\nmain_loop  ")+"\n"+s[j:]
s=s.replace("PCM_VOL             EQU     VARS+$EF        ; projeto CTMD: 0 = som gravado no volume cheio","AVISO               EQU     $C4             ; projeto CTMD: diferente de 0 = ha um quadro da musica para fazer\nVOLUME_H            EQU     $16             ; projeto CTMD: tres tabelas de volume")
for a,b in (("            LD      A, $80                  ; $80 = silent sample ($00-$FF = unsigned sample)","            XOR     A                       ; silencio (com sinal)"),("            LD      HL, YMPORT0             ; HL' point to YMPORT0","            LD      HL, YMPORT0+$80         ; HL' = espelho da porta: L = $80 vira o sinal")):
    assert s.count(a)==1,a; s=s.replace(a,b)
a="            XOR     A                       ; initialise PCM buffer read / write position"; assert s.count(a)==1
s=s.replace(a,"            LD      HL, $F4FE               ; projeto CTMD: mascara do STATUS e lugar dos argumentos de cada canal\nMAPA_H              EQU     $1D             ; projeto CTMD: mapa dos volumes em 1D00, 1D20, 1D40 e 1D60 (os sons 65, 73, 81 e 89 da tabela nao podem ser usados)\n            LD      (PCM0_VARS+6), HL\n            LD      HL, $F8FD\n            LD      (PCM1_VARS+6), HL\n            LD      HL, $FCFB\n            LD      (PCM2_VARS+6), HL\n\n"+a)
# o motor original descontava o quadro atrasado sem toca-lo (a musica perdia andamento): agora ele continua na conta e e tocado no quadro seguinte
a="            isPCMLessThan 140                       ; need PCM fill ?               ' 24    |\n            JR      C, .done                        ;"; assert s.count(a)==1
s=s.replace(a,a.replace("C, .done     ","C, .done_pre "))
# o aviso de quadro so levanta a bandeira: antes ele entrava no meio de um laco e soltava amostras fora de hora (ate 35 a mais por segundo)
def t1(a,b,n=1):
    global s
    assert s.count(a)==n,(a,s.count(a)); s=s.replace(a,b)
i=s.index("            LD      A, (BANK_SAVE)"); j=s.index("\n",s.index("            setBankFast",i))+1; assert j-i<260; s=s[:i]+s[j:]      # quem devolve o banco e trata
i=s.index("            BLOCK   $0038-$"); j=s.index("            DI",i); a0=s.index("            sampleOutput",s.index("            BLOCK   $0020-$")); a1=s.index("RET",a0)+3
s=s[:a0]+"            JP      trata                   ; projeto CTMD: posto pelo aviso de quadro no comeco dos lacos\n"+s[a1:i]+"""            BLOCK   $0038-$

interrupt                                           ; projeto CTMD: marca os lacos e volta sem EI (quadro religa): 103 ciclos
            PUSH    AF
            LD      A, $E7                  ; RST 20
            LD      (canal.sv0), A
            LD      (canal.ev0), A
            LD      (canal.sd0), A
            LD      (canal.en0), A
            POP     AF
            RET

quadro
"""+s[j:]
t1("idle_loop\n            CALL    sampleOutputNoIntSafeFunc\n\n            DI                              ;                           ' 4     |\n","idle_loop\n            RST     $08\n            veQuadro\n")
i=s.index("idle_loop\n"); j=s.index("            EI ",i); assert j-i<700; s=s[:j]+s[s.index("\n",j)+1:]
(D/"drv_xgm2.s80").write_text(s,encoding="latin-1",newline="\n")
s=(D/"drv_xgm2_ym_fct.i80").read_text(encoding="latin-1"); i=s.index("            LD      H, SID_TABLE_H >> 1     ; H = SID_TABLE_H >> 1"); j=s.index("            JP      .set_com                ; set command",i)
s=s[:i]+"""            ADD     A, A                    ; projeto CTMD: 4 bytes por som: endereco / 256, tamanho / 64 com o volume nos bits 13 e 14
            LD      H, SID_TABLE_H >> 1
            LD      L, A
            ADD     HL, HL

            SAMPLE_OUTPUT_FASTCALL

            LD      C, (HL)
            INC     L
            LD      B, (HL)
            INC     L
            EX      DE, HL
            LD      (HL), C
            INC     L
            LD      (HL), B
            INC     L
            EX      DE, HL
            LD      C, (HL)
            INC     L
            LD      B, (HL)
            EX      DE, HL
            LD      (HL), C
            INC     L
            LD      A, B
            AND     $1F
            LD      (HL), A
            LD      A, B
            AND     $E0
            LD      E, A                    ; E = volume e, no bit 7, a marca de repetir (som sem fim)
            POP     BC

            SAMPLE_OUTPUT_FASTCALL

            EX      AF, AF'
            LD      D, A
            AND     3
            ADD     (PCM0_ARG & $FF)
            LD      H, (PCM0_ARG >> 8)
            LD      L, A
            LD      A, D
            AND     $8
            OR      $17
            OR      E
            LD      (HL), A
"""+s[j:]
(D/"drv_xgm2_ym_fct.i80").write_text(s,encoding="latin-1",newline="\n")
# a amostra sai ANTES de zerar o relogio: todas as saidas caem do mesmo lado da troca do chip (a cada 67,2 ciclos)
s=(D/"drv_xgm2_pcm_mac.i80").read_text(encoding="latin-1"); i=re.search(r"^            macro sampleOutput\s*$",s,re.M).end(); j=s.index("            endm",i)
CORPO="""
            EXX
            LD      A, (BC)
            XOR     L
            INC     C
            LD      (HL), $2A
.wait
            BIT     0, (HL)
            JR      Z, .wait
            LD      (DE), A
            LD      A, IXL
            LD      (HL), $27
            LD      (DE), A
%s            EXX
"""
s=s[:i]+CORPO%""+s[j:]; (D/"drv_xgm2_pcm_mac.i80").write_text(s,encoding="latin-1",newline="\n")
s=(D/"drv_xgm2.s80").read_text(encoding="latin-1"); i=s.index("            sampleOutput",s.index(".done_fast")); j=s.index("\n",i); s=s[:i]+CORPO%"            LD      (HL), $2A               ; volta para um laco de saiCurto\n"+s[j:]
i=s.index("            sampleOutput",s.index("            BLOCK   $0008-$")); j=s.index("\n",i); s=s[:i]+(CORPO%"            LD      (HL), $2A               ; saiCurto conta com o DAC apontado\n")+s[j:]; (D/"drv_xgm2.s80").write_text(s,encoding="latin-1",newline="\n")
# quadro da musica: com a fila abaixo do limite ele era adiado para o quadro seguinte (batida 17 ms atrasada, de 2 a 4% das vezes)
import os; LIM=int(os.environ.get("LIMITE","90")); s=(D/"drv_xgm2.s80").read_text(encoding="latin-1"); a="            isPCMLessThan 150 "; assert s.count(a)==1; s=s.replace(a,"            isPCMLessThan %d "%LIM); (D/"drv_xgm2.s80").write_text(s,encoding="latin-1",newline="\n")
# rotinas que ninguem mais chama: abrem espaco
for nome,fs in (("drv_xgm2_fct.i80",("setBankBC_func","wait31_func","wait37_func","wait50_func","wait73_func","wait81_func")),("drv_xgm2_pcm_fct.i80",("sampleOutputDirectFastFunc","sampleOutputNoIntSafeFunc","setBankForPCM"))):
    s=(D/nome).read_text(encoding="latin-1")
    for n in fs:
        i=re.search(r"^%s\b"%n,s,re.M).start(); j=re.compile(r"^\s+RET\b[^\n]*\n",re.M).search(s,i).end(); s=s[:i]+s[j:]
    (D/nome).write_text(s,encoding="latin-1",newline="\n")
# --- v19: som de meio tamanho no canal 3. Precisa de 1 pagina para os degraus (1500) e de lugar para o laco: a tabela de sons passa a 63 por musica e a pagina 1D vira codigo
s=(D/"drv_xgm2.s80").read_text(encoding="latin-1")
i=s.index("            XOR     A\n            LD      (STATUS), A             ; driver not ready"); j=s.index("            EXX",s.index("            LD      BC, PCM_BUFFER+64")); s=s[:i]+"""            LD      BC, PCM_BUFFER+64       ; BC' = proxima amostra a sair. As variaveis ja vem prontas na imagem
            LD      HL, YMPORT0+$80         ; HL' = espelho da porta: L = $80 vira o sinal
            LD      DE, YMPORT1
"""+s[j:]
i=s.index("            LD      A, 64\n            LD      (PCM_SAMPLE_IND), A"); j=s.index("            LD      DE, $24FF"); s=s[:i]+s[j:]
i=s.index("            XOR     A\n            LD      (FM_BUF_RD_POS), A"); j=s.index("            CALL    FM_mute ",i); s=s[:i]+s[j:]
a="            LD      A, STAT_READY\n"; t1(a,"            LD      IYH, 64                 ; depois do FM_mute, que usa o IY\n"+a)
t1("AVISO               EQU     $C4 ","MAPA_H              EQU     $1D             ; mapa dos volumes em 1D00, 1D20, 1D40 e 1D60\nDEGRAUS_H           EQU     $15             ; os 16 degraus no giro\nACUM                EQU     VARS+$EF        ; ultima amostra do som de meio tamanho\nAVISO               EQU     $C4 ")
ym=(D/"drv_xgm2_ym_fct.i80").read_text(encoding="latin-1"); fc=(D/"drv_xgm2_fct.i80").read_text(encoding="latin-1")
def tira(z,n):
    i=re.search(r"^%s\b"%n,z,re.M).start(); j=re.compile(r"^\s+RET\b[^\n]*\n",re.M).search(z,i).end(); return z[:i]+z[j:],z[i:j]
i=re.search(r"^FM_unmute\b",ym,re.M).start(); j=ym.index("; FM_loadInst\n",i); ym=ym[:i]+ym[j:]; i=fc.index("            BIT     CMD_RESUME_SFT, B"); j=fc.index("\n.no_resume",i)+1; fc=fc[:i]+fc[j:]        # o jogo nunca pausa nem retoma pelo motor
# v20: os sons gravados da musica entram pelo mesmo comando do jogo (FM_playPCM.set_com): uma rotina para os tres canais. So o canal 3 zera a conta do som de meio tamanho
i=fc.index("            handlePCMCommand 0 "); j=fc.index("\n",fc.index("            handlePCMCommand 2 "))+1
fc=fc[:i]+"".join("            BIT     CMD_PCM_SFT+%d, B\n%s            LD      HL, PCM_ADDR_ARG+%d\n            LD      DE, PCM_VARS+%d\n            LD      A, (PCM_ARG+%d)\n            CALL    %spoePCM\n"%(k,"            JR      Z, .sem2\n            XOR     A\n            LD      (ACUM), A\n" if k==2 else "",4*k,8*k,k,"" if k==2 else "NZ, ") for k in range(3))+".sem2\n"+fc[j:]
i=fc.index("            BIT     PSG_UNMUTE_REQ_SFT, (HL)"); j=fc.index(".no_unmute",fc.index("CALL    PSG_unmute")); fc=fc[:i]+fc[j:]; ps=(D/"drv_xgm2_psg_fct.i80").read_text(encoding="latin-1"); i=re.search(r"^PSG_unmute\b",ps,re.M).start(); j=re.search(r"^PSG_setAttenuation\b",ps,re.M).start(); (D/"drv_xgm2_psg_fct.i80").write_text(ps[:i]+ps[j:],encoding="latin-1",newline="\n")
i=fc.index(".slow_lit\n")+10; j=fc.index(".fast_lit",i); fc=fc[:i]+"""            SAMPLE_OUTPUT_FASTCALL
            LD      A, (HL)
            INC     HL
            LD      (DE), A
            INC     E
            DEC     C
            JR      NZ, .slow_lit
            JP      .lit_done
"""+fc[j:]
i=fc.index("unpackCmds "); assert len(re.findall(r"^            setBank_BC\b[^\n]*",fc[i:],re.M))==2; fc=fc[:i]+re.sub(r"(?m)^            setBank_BC\b[^\n]*","            CALL    poeBanco",fc[i:])
# timbre da tabela (empacota2.py): cabeca 02 e 2 bytes, com o endereco dentro do banco nos bits 5-15 e o numero do banco, a partir do primeiro da tabela, nos bits 0-4. Entram 30 bytes
i=fc.index(".no_lit_mat"); fc=fc[:i]+"            CP      2\n            JP      Z, .timbre\n\n"+fc[i:]; i=fc.index("\n.end_block")+1; fc=fc[:i]+""".timbre
            LD      A, (HL)
            INC     HL
            LD      B, (HL)
            INC     HL
            PUSH    HL
            LD      H, B
            LD      L, A
            AND     $1F
            ADD     A, $00                  ; primeiro banco da tabela de timbres: quem escreve aqui e o 68000 (MOTOR_TIMBRES)
            CALL    poeBanco
            RST     $08
            LD      A, L
            AND     $E0
            LD      L, A
            LD      C, 5
.tim
            RST     $08
"""+"            LD      A, (HL)\n            LD      (DE), A\n            INC     L\n            INC     E\n"*6+"""            DEC     C
            JR      NZ, .tim
            POP     HL
            EX      AF, AF'
            LD      C, A
            EX      AF, AF'
            LD      A, C
            RLA
            LD      A, IXH
            RLA
            CALL    poeBanco
            JP      .loop

"""+fc[i:]
fc+="\n"+(A/"enxuga.i80").read_text(encoding="utf-8")
# o efeito manda no canal 3 enquanto toca (no SNES ele toma a voz da musica): a ordem da musica e pulada. Efeito = bit 7 do endereco, tocando (STATUS) ou ja pedido (COMMAND)
a="            LD      A, $C6 | (CMD_PCM2_SFT << 3)"; assert ym.count(a)==1
ym=ym.replace(a,"""            LD      HL, PCM2_ADDR_ARG+1
            LD      A, (COMMAND)
            AND     1 << CMD_PCM2_SFT
            JR      NZ, .olha
            LD      A, (STATUS)
            AND     1 << STAT_PCM2_SFT
            JR      Z, .livre
            LD      HL, PCM2_VARS+2
.olha
            BIT     7, (HL)
            JR      Z, .livre
            readCmdBuf
            JP      FM_nextFrame_loop
.livre
"""+a)
def muda(n):                       # rotina pequena que acaba em JP: vai para um buraco da pagina 1D
    global ym
    i=re.search(r"^%s\b"%n,ym,re.M).start(); j=ym.index("\n\n",i)+1; c=ym[i:j]; assert "JP      FM_" in c and "JR" not in c,n; ym=ym[:i]+ym[j:]; return c
for q in "01":                    # a ordem "nenhum lado" nao existe nas nossas musicas (toca_md.py so escreve 40, 80 e C0): sai, e o lugar dela serve ao mono
    for c in "012": muda("FMCom_setPan%s_CH%s_OFF"%(q,c)); t1("FMCom_setPan%s_CH%s_OFF"%(q,c),"FMCom_setPan%s_CH%s_LR"%(q,c))
F=["FMCom_setFreq0_CH0","FMCom_setFreq0_CH1","FMCom_setFreq0_CH2","FMCom_setFreq1_CH0","FMCom_setFreq1_CH1","FMCom_setFreq1_CH2","FMCom_setFreq0_CH2_SL1","FMCom_setFreq0_CH2_SL2","FMCom_setFreq0_CH2_SL3"]
buracos=["".join(muda(n) for n in F[k:k+3]) for k in (0,3,6)]+["".join(muda("FMCom_loadInst%s"%x) for x in ("0_CH0","0_CH1","0_CH2","1_CH0"))]
# mono (ordem F3): o lado de cada voz passa por um OR, 0 no estereo e C0 (os dois lados) no mono. Quem escreve o numero e o 68000 (som.c, som_mono), que tambem troca na tabela de ordens "so esquerda" e "so direita" por "os dois"
ym,k=re.subn(r"(            readCmdBuf                  ; A = (?:\*src \(pan/AMS value\)|value)[^\n]*\n)(?=            LD      \(HL\), A             ; (?:YM #1 = value|write value)[^\n]*\n            DEC     L [^\n]*\n\s*\n            LD      \(IY\+FM_STATE_CH_PAN\))",r"\1            OR      $00                     ; projeto CTMD: mono\n",ym); assert k==2,k
(D/"drv_xgm2_ym_fct.i80").write_text(ym,encoding="latin-1",newline="\n"); (D/"drv_xgm2_fct.i80").write_text(fc,encoding="latin-1",newline="\n")
b="".join("            BLOCK   $1D%02X-$\n"%(1+32*k)+c for k,c in enumerate(buracos[:3]))+"            BLOCK   $1D61-$\n"+(A/"meia.i80").read_text(encoding="utf-8")+"".join(buracos[3:])
t1("            BLOCK   FM_JUMP_TABLE-$\n",b+"            BLOCK   $1DF4-$\n            BLOCK   FM_JUMP_TABLE-$\n"); (D/"drv_xgm2.s80").write_text(s,encoding="latin-1",newline="\n")
o=D/"drv_xgm2.o80"
r=subprocess.run([str(G/"bin/sjasm.exe"),*["-i%s"%(G/p) for p in ("inc","src","inc/snd","src/snd")],"drv_xgm2.s80",str(o),str(D/"drv.lst")],cwd=D,capture_output=True,text=True,stdin=subprocess.DEVNULL)
assert "Errors: 0" in r.stdout,r.stdout[-1500:]
b=bytearray(o.read_bytes()); assert len(b)==0x2000,len(b); fim=max(i for i in range(0x1C00) if b[i]); print("codigo ate %04X; sobra ate a pagina dos degraus (1500): %d; fim do codigo da pagina 1D: %04X (ate 1DF3)"%(fim,0x1500-1-fim,max(i for i in range(0x1E00) if b[i])))
dB=[float(x) for x in sys.argv[1:4]] or [3,6,9]
for k,x in enumerate(dB):
    g=10**(-x/20)
    for v in range(256): t=v-256 if v>127 else v; b[0x1600+k*256+v]=int(round(t*g))&255
for k in range(4): assert b[0x1D00+32*k]==0,"mapa"; b[0x1D00+32*k]=0x15+k if k else 0
assert fim<0x1500
import json; DEG=json.load(open(A/"degraus.json"))
def giro():
    """volta de 256 casas em que cada par de vizinhos (a, b) de 16 degraus aparece uma vez: o Z80 le o primeiro degrau, soma 1 e le o segundo, numa pagina so"""
    k, n = 16, 2; a = [0] * k * n; seq = []
    def db(t, p):
        if t > n:
            if n % p == 0: seq.extend(a[1:p + 1])
        else:
            a[t] = a[t - p]; db(t + 1, p)
            for j in range(a[t - p] + 1, k): a[t] = j; db(t + 1, t)
    db(1, 1); return seq
GIRO = giro()
for i,g in enumerate(GIRO): b[0x1500+i]=DEG[g]&255
def poe(end,*v): assert all(b[end+i]==0 for i in range(len(v))),hex(end); b[end:end+len(v)]=bytes(v)
V=0x110; poe(V+0x14,0xC0,0xC0,0xC0); poe(V+0x94,0xC0,0xC0,0xC0); poe(V+0x78,15,15,15,15); poe(V+0xD6,0xFE,0xF4); poe(V+0xDE,0xFD,0xF8); poe(V+0xE6,0xFB,0xFC); poe(0x10F,1); poe(0x158,64)      # o que a partida escrevia
m=re.search(r"^\s*\d+[+:]*\S*\s+([0-9A-F]{4})\s+C6 00\s.*primeiro banco da tabela",(D/"drv.lst").read_text(encoding="latin-1"),re.M); tb=int(m.group(1),16)+1; assert b[tb-1]==0xC6 and b[tb]==0
(J/"src/motor_som.h").write_text("/* gerado por ferramentas/motor_som.py */\n#define MOTOR_TIMBRES 0x%04X     /* o 68000 escreve aqui o banco da tabela de timbres: endereco >> 15 */\n"%tb)
mo=[int(x,16)+1 for x in re.findall(r"(?m)^\s*\d+[+:]*\S*\s+([0-9A-F]{4})\s+F6 00\s.*projeto CTMD: mono",(D/"drv.lst").read_text(encoding="latin-1"))]; assert len(mo)==2 and all(b[x-1]==0xF6 and b[x]==0 for x in mo),mo
pn=[[b[0x1EC0+32*q+2*k]|b[0x1EC1+32*q+2*k]<<8 for k in range(16)] for q in (0,1)]; assert all(l[4*v+k]==l[12+k]-27*(3-v) for l in pn for v in (1,2) for k in range(3)),pn      # direita, esquerda, os dois: 9 bytes por ordem
(J/"src/motor_mono.h").write_text("/* gerado por ferramentas/motor_som.py */\n#define MOTOR_MONO1 0x%04X     /* o 68000 escreve aqui: 0 = estereo, C0 = mono */\n#define MOTOR_MONO2 0x%04X\n#define MOTOR_LADOS 0x1EC0     /* a tabela das ordens de lado: 16 enderecos para cada metade do chip */\n"%tuple(mo))
(J/"src/motor_som.s").write_text(".section .rodata\n    .align 2\n    .global drv_xgm2\ndrv_xgm2:\n"+"".join("    dc.b "+",".join("0x%02X"%x for x in b[i:i+16])+"\n" for i in range(0,len(b),16)))
q=[[int(round((v-256 if v>127 else v)*10**(-3*k/20)))*(k<11) for v in range(256)] for k in range(12)]        # a tabela de cada passo de 3 dB (o 11 e mudo)
h=J/"src/motor_som.h"; h.write_text("// gerado por ferramentas/motor_som.py: as tabelas de volume dos sons gravados, de 3 em 3 decibeis\nstatic const s8 queda_db[12][256] = {"+",".join("{"+",".join(map(str,l))+"}" for l in q)+"};\n"+h.read_text())
