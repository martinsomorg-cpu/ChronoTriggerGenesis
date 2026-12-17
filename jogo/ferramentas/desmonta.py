"""Le o codigo da ROM original (processador 65816), para descobrir as regras do jogo.
Uso: python ferramentas/desmonta.py C05D6E [linhas] [m=1] [x=1]   (m e x: 1 = 8 bits). Endereco do SNES."""
import sys
from rom import ROM
NOMES = ("BRK ORA COP ORA TSB ORA ASL ORA PHP ORA ASL PHD TSB ORA ASL ORA BPL ORA ORA ORA TRB ORA ASL ORA CLC ORA INC TCS TRB ORA ASL ORA "
         "JSR AND JSL AND BIT AND ROL AND PLP AND ROL PLD BIT AND ROL AND BMI AND AND AND BIT AND ROL AND SEC AND DEC TSC BIT AND ROL AND "
         "RTI EOR WDM EOR MVP EOR LSR EOR PHA EOR LSR PHK JMP EOR LSR EOR BVC EOR EOR EOR MVN EOR LSR EOR CLI EOR PHY TCD JML EOR LSR EOR "
         "RTS ADC PER ADC STZ ADC ROR ADC PLA ADC ROR RTL JMP ADC ROR ADC BVS ADC ADC ADC STZ ADC ROR ADC SEI ADC PLY TDC JMP ADC ROR ADC "
         "BRA STA BRL STA STY STA STX STA DEY BIT TXA PHB STY STA STX STA BCC STA STA STA STY STA STX STA TYA STA TXS TXY STZ STA STZ STA "
         "LDY LDA LDX LDA LDY LDA LDX LDA TAY LDA TAX PLB LDY LDA LDX LDA BCS LDA LDA LDA LDY LDA LDX LDA CLV LDA TSX TYX LDY LDA LDX LDA "
         "CPY CMP REP CMP CPY CMP DEC CMP INY CMP DEX WAI CPY CMP DEC CMP BNE CMP CMP CMP PEI CMP DEC CMP CLD CMP PHX STP JML CMP DEC CMP "
         "CPX SBC SEP SBC CPX SBC INC SBC INX SBC NOP XBA CPX SBC INC SBC BEQ SBC SBC SBC PEA SBC INC SBC SED SBC PLX XCE JSR SBC INC SBC").split()
# modo por coluna, com as excecoes: i = implicito, # = imediato, d = pagina zero, a = absoluto, l = longo, r = desvio
COL = ["", "(d,x)", "", "d,s", "d", "d", "d", "[d]", "i", "#m", "i", "i", "a", "a", "a", "l",
       "r", "(d),y", "(d)", "(d,s),y", "d,x", "d,x", "d,x", "[d],y", "i", "a,y", "i", "i", "a,x", "a,x", "a,x", "l,x"]
EXC = {0x00: "#8", 0x20: "a", 0x40: "i", 0x60: "i", 0x80: "r", 0xA0: "#x", 0xC0: "#x", 0xE0: "#x", 0x02: "#8", 0x22: "l", 0x42: "#8", 0x62: "R",
       0x82: "R", 0xA2: "#x", 0xC2: "#8", 0xE2: "#8", 0x14: "d", 0x1C: "a", 0x44: "mv", 0x54: "mv", 0x5C: "l", 0x6C: "(a)", 0x7C: "(a,x)",
       0x96: "d,y", 0xB6: "d,y", 0xBE: "a,y", 0x9C: "a", 0xD4: "(d)", 0xDC: "[a]", 0xF4: "a", 0xFC: "(a,x)"}


def linha(p, m, x):
    """(texto, tamanho, m, x) da instrucao no endereco p (arquivo)."""
    op = ROM[p]
    modo = EXC.get(op, COL[op & 31])
    n = {"i": 0, "#m": 1 if m else 2, "#x": 1 if x else 2, "#8": 1, "r": 1, "R": 2, "mv": 2}.get(modo, 3 if "l" in modo else 2 if "a" in modo else 1)
    v = int.from_bytes(ROM[p + 1:p + 1 + n], "little")
    if modo == "r":
        t = "%04X" % ((p + 2 + (v ^ 128) - 128) & 0xFFFF)
    elif modo == "R":
        t = "%04X" % ((p + 3 + v) & 0xFFFF)
    elif modo == "i":
        t = ""
    elif modo[0] == "#":
        t = "#$%0*X" % (n * 2, v)
    elif modo == "mv":
        t = "%02X->%02X" % (v >> 8, v & 255)
    else:
        t = modo.replace("d", "$%02X" % v).replace("a", "$%04X" % v).replace("l", "$%06X" % v)
    if op == 0xC2: m, x = (0 if v & 32 else m), (0 if v & 16 else x)
    if op == 0xE2: m, x = (1 if v & 32 else m), (1 if v & 16 else x)
    return f"{NOMES[op]} {t}", n + 1, m, x


def desmonta(a, n=60, m=1, x=1):
    p = a & 0x3FFFFF
    for _ in range(n):
        t, k, m2, x2 = linha(p, m, x)
        print("%06X  %-12s %s" % (p | 0xC00000, ROM[p:p + k].hex(), t))
        if t[:3] in ("RTS", "RTL", "JMP", "JML", "RTI", "BRA"): print()
        p, m, x = p + k, m2, x2


if __name__ == "__main__":
    a = sys.argv[1:]
    op = dict(z.split("=") for z in a if "=" in z)
    a = [z for z in a if "=" not in z]
    desmonta(int(a[0], 16), int(a[1]) if len(a) > 1 else 60, int(op.get("m", 1)), int(op.get("x", 1)))
