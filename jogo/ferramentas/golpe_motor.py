"""O motor de animacao dos golpes (servico 4 da luta: C1:4058 a 7C2A, CC:F06B a F364 e quem move, CF:EC78 a F977) entra na mesma traducao das regras.
Aqui ficam so as entradas, os cortes (desenho, video e som ficam nossos: src/golpe.c) e a memoria. Usado por regras.py.
uso: python ferramentas/golpe_motor.py     (so mostra o que o tradutor achou)"""
import json, os, re, subprocess, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
ROM = (R / "dados_privados/rom.sfc").read_bytes()
W = lambda a: ROM[a & 0x3FFFFF] | ROM[(a & 0x3FFFFF) + 1] << 8
CORTES = {0xC1007E: "g_nada", 0xC110FA: "g_nada", 0xCCF110: "g_nada", 0xC14833: "g_nada", 0xCD001B: "g_comando80"}
RAIZES = {"golpe_r_zera": 0xCCF06B, "golpe_r_zera2": 0xCCF102, "golpe_r_quem": 0xCCF156, "golpe_r_carrega": 0xC14310, "golpe_r_lista": 0xC148EC, "golpe_r_objetos": 0xCCF278, "golpe_r_cores": 0xCCF1E7,
          "golpe_r_contas": 0xC14212, "golpe_r_trilhas": 0xC14BBE, "golpe_r_move": 0xCFEFAF, "golpe_r_caminho": 0xCFEC78, "golpe_r_segue": 0xCFECC2, "golpe_r_rastro": 0xCFED18}
TABELAS = {0xC17A63: 4, 0xC17A6B: 219, 0xC179D3: (0x7A63 - 0x79D3) // 2, 0xCFF01E: 8, 0xCFF02E: 8}
# A memoria do motor: dois pedacos da memoria da fita que a luta nao usa (objetos.c). O primeiro vale a luta toda (as regras tambem leem um pouco dele); o segundo, so no golpe
G1 = [(0xA124, 0xA5CC), (0xA00E, 0xA02A), (0xA5D8, 0xA5E4), (0x5D80, 0x5DFE), (0x9876, 0x9888), (0x9930, 0x9932), (0x993C, 0x9948), (0x99AE, 0x99C0), (0x9F3A, 0x9F46), (0x9708, 0x971E), (0xA0FC, 0xA0FE), (0xA112, 0xA114),
      (0xA0DC, 0xA0E8), (0xA08A, 0xA098), (0xF000, 0xF010), (0xF010, 0xF01C), (0xF01C, 0xF028), (0xF028, 0xF030), (0xF030, 0xF03C)]
G2 = [(0x2300, 0x2348), (0x2380, 0x23A0), (0xA878, 0xAA64), (0xAA74, 0xACBC), (0xF040, 0xF050), (0xF100, 0xF200)]
G1_FIM, G1_TAM, G2_FIM = 4404, 1536, 8056              # distancia do registrador da memoria das regras ate o ultimo byte de cada pedaco (conferida em golpe.c)
SAEM = {(0xA020, 0xA028), (0xA2B4, 0xA2B6), (0xA5A8, 0xA5AA)}      # eram pedacos soltos das regras: agora moram dentro dos de cima
# vetores que no SNES passam por cima do lugar de outra coisa ja guardada: ganham lugar proprio
MUDA = {0x5DFD: 0xF000, 0x9888: 0xF010, 0xA639: 0xF01C, 0xA644: 0xF028, 0xA86D: 0xF030, 0x9853: 0xF040, 0xCFFF: 0xA0FC}
TABS_ROM = {"rgc": (0xCCF400, 0xCCFC00), "rgd": (0xCD4000, 0xCD6E0C), "rg3": (0xD14100, 0xD14B00), "rg4": (0xD14D90, 0xD15690)}
FORA = {0x922D, 0x922E, 0x922F, 0x9230, 0x92DD, 0x9499, 0x949B, 0x949C, 0x949D, 0x949E, 0x949F, 0x999F, 0x99A7, 0x7CFD, 0x7DFD, 0x7DFE, 0x7EFD, 0x7FFD, 0x8AFD, 0x2000, 0x2200, 0x1C99, 0x1C9A, 0x1CBA, 0x1CBB, 0x99D2}


def troca(c):
    """Ajustes no C ja traduzido (so nas contas de memoria)."""
    import re
    for a, b in MUDA.items(): c = re.sub(rf"\b([RW][BW]X?)\(0x{a:X}\b", rf"\1(0x{b:X}", c)
    c = re.sub(r"\bRBX\(0x1C(?:99|9A|BA|BB),\w+\)", "0", c)                 # o comeco da lista de desenhos de cada lutador: aqui ela e a da ficha, e fica so 4 x animacao
    c = re.sub(r"\bRB\(0x99D2\)", "0", c)                                    # inimigo desenhado no cenario: sem isso, o clarao dele mexe na paleta do fundo (golpe.c)
    c = re.sub(r"\bRBX\(0x7CFD,X\)", "MAPA[(u8)X]", c); c = re.sub(r"\bWBX\(0x7FFD,Y,AL\)", "guarda_casa(X,AL)", c); c = re.sub(r"\bRBX\(0x8AFD,Y\)", "casa_(Y)", c)
    assert c.count("MOVE(0x7E,0x7E,1);") == c.count("MOVE("), "copia em bloco nova nas regras"; c = c.replace("MOVE(0x7E,0x7E,1);", "")
    c = re.sub(r"\bLWX\(0xD100[06]0,X\)", "0", c)
    c = c.replace("WBX(0x2302,Y,AL);", "WBX(0x2302,Y,AL);WB(0xF04B,1);")         # cor nova: golpe.c
    i = c.index("f_C14C9E_10(void){"); i = c.index("switch(X){", i); g = dict((int(a), b) for a, b in re.findall(r"case (\d+):(f_\w+)\(\);", c[i:c.index("default:", i)]))
    NATIVAS["f_C14C9E_10"] = "static void (*const SED faz[219])(void) = {" + ",".join(g[2 * k] for k in range(219)) + "};" + TRILHA
    n = len(re.findall(r"WW\(0x84,X\);(?=[^}]{0,900}LWX?\(?B?X?\(0xD14D90|[^}]{0,900}0xD14D90)", c)); c = re.sub(r"(WW\(0x84,X\);)(?=[^}]{0,900}0xD14D90)", r"\1WW(0xF04C,X);", c); assert n >= 1, n        # qual clarao (69 e 6C), para golpe.c
    return c


# o roteiro mora no banco 13 (golpe_dados.c), que a luta deixa na vaga 3
CABECA = r"""
extern const u8 gd_cd[], gd_ce[];
#define GD_CD0 0x6E0C
#define MAPA (M + 4985)
static inline u8 RBDL(u32 a) { return ((u8)(a >> 16) == 0xCD ? gd_cd - GD_CD0 : gd_ce)[(u16)a]; }
static void SEC guarda_casa(u16 x, u8 v) { const u8 k = x & 255; u8 *const p = EX(0xF100, (RB(0xA010) & 3) * 64 + (k >> 2)); const u8 d = (k & 3) * 2; *p = (*p & ~(3 << d)) | (v == 0xFF ? 3 : (v & 0xE0) == 0xE0 ? 2 : v & 0xE0 ? 1 : 0) << d; }
static u8 SEC casa_(u16 y) { static const u8 SED de[4] = {0, 0x40, 0xE0, 0xFF}; const u8 k = y & 255; return de[RBX(0xF100, (RB(0xA010) & 3) * 64 + (k >> 2)) >> (k & 3) * 2 & 3]; }
"""
# C1:4C9E: carrega o ponteiro da trilha, faz comandos enquanto cada um pedir o seguinte (A00F) e guarda o ponteiro
TRILHA = """ const u8 t = gAL; const u16 y = gY; u8 op; WB(0xA00E, t); WW(0xE6, RWX(0x5DBD, t)); WB(0xE8, RBX(0x5DBF, t)); WW(0xA010, y);
 do {
  WB(0xA00F, 0); op = (RB(0xE8) == 0xCD ? gd_cd - GD_CD0 : gd_ce)[RW(0xE6)]; WB(0x9895, op);
  if (op >= 219) break;
  gAL = 0; gAH = 0; gX = op * 2; gY = 0; gC = 0; faz[op]();
 } while (RB(0xA00F));
 WWX(0x5DBD, t, RW(0xE6)); WBX(0x5DBF, t, RB(0xE8));"""
NATIVAS = {
    # seno x raio (CF:F9FB)
    "f_CFF9FB_10": """const u8 a = gAL; const u16 r = RB(0x0); u16 s = LBX(0xC0F900, (u16)a << 2); s = a & 0x80 ? -s : s; s = mulu_(r, s) >> 8; WB(0x5, s); gX = 0; gAL = (u8)s; gAH = 0; gN = s & 0x80;""",
    # os lacos que so procuram quem esta ligado: a ordem e a conta sao as do original; o trabalho de cada um continua na rotina traduzida
    "f_CFEFAF_10": """s8 i; u8 *p;
 for (i = 10, p = EV(0xA337) - 10; i >= 0; i--, p++) if (*p && !--RBX(0xA2EB, i)) { WBX(0xA2EB, i, RBX(0xA2FE, i)); WW(0xC6, i); WW(0xC8, 2 * i); WW(0xCA, 4 * i); gAH = 0; gC = 0; gX = RBX(0xF030, i) * 2; switch (gX >> 1) { case 0: f_CFF03E_10(); break; case 1: f_CFF087_10(); break; case 2: f_CFF194_10(); break; case 3: f_CFF1F8_10(); break; case 4: f_CFF23D_10(); break; case 5: f_CFF354_10(); break; case 6: f_CFF39F_10(); break; case 7: f_CFF405_10(); break; } }
 for (i = 7, p = EV(0xA342) - 7; i >= 0; i--, p++) if (*p && !--RBX(0xA2F6, i)) { WBX(0xA2F6, i, RBX(0xA309, i)); WW(0xC6, i); WW(0xC8, 2 * i); WW(0xCA, 4 * i); gAH = 0; gC = 0; gX = RBX(0xA878, i) * 2; switch (gX >> 1) { case 0: f_CFF4B2_10(); break; case 1: f_CFF503_10(); break; case 2: f_CFF61F_10(); break; case 3: f_CFF68D_10(); break; case 4: f_CFF6E2_10(); break; case 5: f_CFF7FC_10(); break; case 6: f_CFF39F_10(); break; case 7: f_CFF884_10(); break; } }""",
    "f_CFECC2_10": """s8 i; for (i = 7; i >= 0; i--)
 {
  const u8 c = RBX(0xA437, i);
  if (c & 0x80) continue;
  if (!(c & 0x40)) { WWX(0xA240, 2 * i, RBX(0x1D0C, c)); WWX(0xA250, 2 * i, RBX(0x1D23, c)); }      // BNE ECEF: o bit 6 e que manda seguir outro objeto
  else { const u8 q = (c & 7) * 2; WWX(0xA240, 2 * i, RWX(0xA240, q)); WWX(0xA250, 2 * i, RWX(0xA250, q)); }
 }""",
    "f_CFEC78_10": """u8 i; for (i = 0; i < 11; i++) if (RBX(0xA15B, i) && !(RBX(0xA500, i) & 0x80))
 {
  const u16 x = 7 - RBX(0xA500, i) + RBX(0xA517, i) * 8;
  RBX(0x1D0C, i) += LBX(0xCCF494, x); RBX(0x1D23, i) += LBX(0xCCF594, x); RBX(0xA500, i)--;
 }""",
    "f_CFED18_10": """u8 i; for (i = 0; i < 11; i++) if (RBX(0xA192, i)) { orig_CFED18_10(); return; }""",
    "f_C14212_10": """u8 i; for (i = 0; i < 6; i++) { const u8 c = RBX(0xA4E8, i); if (c) { WW(0x90, i); gAL = c - 1; gAH = 0; f_C1762E_10(); WBX(0x5DA0, 2 * i, RB(0xA2B0)); WBX(0x5DA1, 2 * i, RB(0xA2B2)); } }
 for (i = 0; i < 15; i++)               // as caixas (C1:283D) de quem esta no golpe: os outros nao saem do lugar
 {
  const u8 q = RBX(0xA014, i);
  if (q > 10) { if (i > 3) break; continue; }
  if (RBX(0x96F5, q)) { WBX(0xA039, q, RBX(0x1D0C, q)); WBX(0xA050, q, RBX(0x1D23, q)); gX = q; gAH = 0; f_C1285A_10(); }
 }""",
    "f_CCF1E7_10": """if (RB(0xA3B9) | RB(0xA3BA) | RB(0xA3BB) | RB(0xA3BC)) orig_CCF1E7_10();""",
    "f_CCF278_10": """u8 i; for (i = 0; i < 8; i++) if (RBX(0xA1A8, i) && RBX(0xA1B0, i)) RBX(0xA1B0, i)--;
 for (i = 0; i < 8; i++) if (RBX(0xA1A8, i) && !RBX(0xA1B0, i)) { WW(0x80, i); gX = i; gAH = 0; f_CCF2A9_10(); }""",
    # as trilhas (C1:4BBE): a que so espera o tempo do comando 20 nao entra no interpretador
    "f_C14BBE_10": """u8 t; for (t = 0; t < 16; t++)
 {
  if (t == 8 && RB(0xA3D1)) return;
  if (!RBX(0x5DAC, t)) continue;
  if (t == 4 && !(RB(0xAE99) | RB(0xAE9A))) continue;
  if (t > 7) WB(0xA2B6, t - 8);
  if (RBX(0xF000, t)) { RBX(0xF000, t)--; continue; }
  gY = t; gAL = 4 * t; gAH = 0; f_C14C9E_10();
 }""",
    # a procura do caminho (ondas de casas): o mapa e a lista usam a memoria das pecas, que so se enche no fim do quadro. Aqui ja entra quem fecha caminho (CC:F110)
    "f_C14A71_10": """u8 *const m = MAPA, *const l = m + 256; const u8 *q = EV(0x7BFD); u16 i; u8 n = 0, pos = 0, ate, onda, k, c, ini = (RB(0x81) & 0xF0) | RB(0x80) >> 4, fim = (RB(0x83) & 0xF0) | RB(0x82) >> 4;
 static const s8 SED vz[4] = {-16, 16, -1, 1};
 for (i = 0; i < 256; i++) m[i] = *q--;
 for (i = RB(0x2989) & 4 ? 3 : 0; i < 11; i++) if (RBX(0x96F5, i)) m[(RBX(0x1D23, i) & 0xF0) | RBX(0x1D0C, i) >> 4] = 0x40;
 if (ini == fim) fim -= 16;
 m[ini] = 0x20; m[fim] = 0xFF; l[n++] = ini; WW(0xA513, ini); WW(0xA515, fim); ate = 1;
 for (onda = 1; onda < 31; onda++, ate = n) for (; pos != ate; pos++) for (k = 0; k < 4; k++) { c = l[pos] + vz[k]; if (c == fim) goto achou; if (!m[c]) { m[c] = onda; l[n++] = c; } }
 WB(0x92, 0x80); gA = 0x80; gAL = 0x80; gAH = 0; return;
achou:
 m[ini] = 0; c = fim; ate = onda;     // a busca para no primeiro encontro: a duas casas ainda ha vizinha sem marca (0, igual ao comeco), e a trilha errava o caminho; o fim dela e sempre o comeco
 do { onda--; if (!onda && ate > 1) { m[ini] = 0xE0; break; } for (k = 0; k < 4; k++) if (k == 3 || m[(u8)(c + vz[k])] == onda) { c += vz[k]; m[c] |= 0xE0; break; } } while (onda);
 WB(0x92, 1); gA = 0; gAL = gAH = 0;""",
    # os numeros do dano (comandos 50 a 55): batalha.c desenha; os tres estados sao os do original
    "f_C15ADB_10": """extern void golpe_numeros(u8); const u8 e = RB(0xA3D1); u8 mais = 0;
 if (!e) { WB(0xA3D1, 1); WB(0xA3B9, 0); WB(0xA3BA, 0); WB(0xA3BB, 0); WB(0xA3BC, 0); }
 else if (e == 1) { WB(0xA3D1, 2); WB(0xA3D3, RB(0x9895) & 7); WB(0xAC5A, 1); golpe_numeros(RB(0x9895) & 7); }
 else if (!RB(0xAC5A)) { WB(0xA3D1, 0); mais = 1; }
 WW(0xE6, RW(0xE6) + mais); gA = gAL = gAH = 0;"""}
def entradas():
    e = set(RAIZES.values())
    for t, n in TABELAS.items(): e |= {(t & 0xFF0000) | W(t + 2 * k) for k in range(n)}
    return {a & 0x3FFFFF for a in e}
if __name__ == "__main__": print(sum(f - i for i, f in G1), "de", G1_TAM, "bytes na luta toda;", sum(f - i for i, f in G2), "so no golpe;", len(entradas()), "entradas")
