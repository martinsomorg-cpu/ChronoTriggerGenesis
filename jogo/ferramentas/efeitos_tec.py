"""Parte 12: efeitos visuais das tecnicas, gravados do SNES (make_captures.py -> out/ef30/ROTULO.pkl) e convertidos em sprites do Mega Drive.
Cada quadro guarda so os sprites do efeito (paletas que nao estavam na tela antes do A e desenhos que nao sao de heroi nem de inimigo),
na posicao relativa ao alvo (pes do inimigo que pisca, paleta 4 do SNES). As cores vao para a paleta 3 (a do Hero1, fixa em todas as cenas).
Uso: python ferramentas/efeitos_tec.py  -> out/ef30_folha_*.png (folhas para conferir); python ferramentas/efeitos_tec.py gera  -> src/efeitos_tec.c e src/efeitos_tec.h"""
import pickle, sys
from pathlib import Path
import numpy as np
from PIL import Image
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / 'ferramentas'))
# rotulo da gravacao -> indice da tecnica em TECS (batalha.py) [CERTO: sons iguais aos medidos na parte 11]
TECS = {'cyc': 'Tec1', 'a10': 'Tec2', 'a20': 'Tec3', 'a21': 'Tec3 Cut', 'aw2': 'Fire Whirl', 'sl': 'Slash', 'au': 'Aura', 'aw9': 'Aura Whirl'}
# parte 13: sl, au e aw9 de out/tec32_lote.py (cortadas no fim por out/ef32_corta.py). Provoke e Hypno Wave nao tem sprite de efeito no SNES
# (a Hypno Wave sao aneis numa camada do cenario, que o Mega Drive nao soma) [CERTO: nenhum sprite de paleta nova]
PAL3 = [0x0, 0xEEE, 0x8E, 0x222, 0x8CE, 0x6AA, 0x662, 0x6AC, 0x4, 0x424, 0x68E, 0x20A, 0x220, 0xEC2]   # pal_hero1 (src/dados.c), sem 14 e 15 (luz e sombra)
P3 = np.array([[(c & 15) * 255 / 14, (c >> 4 & 15) * 255 / 14, (c >> 8 & 15) * 255 / 14] for c in PAL3])


def quadros(rot):
    Q = pickle.load(open(RAIZ / f'out/ef30/{rot}.pkl', 'rb')); b = Q[0][1]; Q = Q[1:]
    base = Q[0][2]; bp = {s[5] for s in base}; bn = {s[6] for s in base}
    alvo = None; fs = []
    for qd, som, sp, rgb, hp, cm, br in Q:
        k = qd - b - 1                      # o nosso acao.q: o som da Tec1 sai em 58 (aqui em 59)
        fl = [s for s in sp if s[5] == 4 and s[6] in bn]          # o inimigo piscando
        if fl and alvo is None:
            x0 = min(s[1] for s in fl); x1 = max(s[1] + s[3] for s in fl); y1 = max(s[2] + s[4] for s in fl)
            alvo = ((x0 + x1) // 2, y1)
        ef = [s for s in sp if s[5] not in bp and s[6] not in bn and not (s[3] == 8 and s[6] >= 0x180)]
        im = np.zeros((224 + 64, 256 + 64, 3), int); m = np.zeros((224 + 64, 256 + 64), bool)
        for i, x, y, w, h, pal, nome, pr, hf, vf, px in reversed(ef):
            c = px.astype(int); ok = c > 0
            cor = rgb[(c - 128) & 127] * 255 // 31
            im[y + 32:y + 32 + h, x + 32:x + 32 + w][ok] = cor[ok]; m[y + 32:y + 32 + h, x + 32:x + 32 + w][ok] = True
        fs.append((k, im, m))
    return fs, alvo


QUEM = {'cyc': 5, 'a10': None, 'a20': 7, 'a21': 7, 'aw2': 5, 'sl': 5, 'au': None, 'aw9': None}     # paleta do SNES de quem usa a tecnica e anda (None = fica no lugar) [CERTO: a que mais anda na gravacao]


def caminho(rot, alvo):
    """Golpe (primeiro quadro do inimigo piscando, 0 = sem) e o caminho dos pes de quem usa, relativo aos pes do alvo: (q0, [(dx, dy)...])."""
    Q = pickle.load(open(RAIZ / f'out/ef30/{rot}.pkl', 'rb')); b = Q[0][1]; Q = Q[1:]
    bn = {s[6] for s in Q[0][2]}
    fl = [qd - b - 1 for qd, som, sp, *_ in Q if any(s[5] == 4 and s[6] in bn for s in sp)]
    p = QUEM[rot]; cam = []
    if p is not None:
        for qd, som, sp, *_ in Q:
            g = [s for s in sp if s[5] == p]
            if g: cam.append((qd - b - 1, (min(s[1] for s in g) + max(s[1] + s[3] for s in g)) // 2 - alvo[0], max(s[2] + s[4] for s in g) - alvo[1]))
        # so o trecho em que sai do lugar (mais de 4 pontos do comeco) ate voltar
        x0, y0 = cam[0][1], cam[0][2]; fora = [i for i, (q, x, y) in enumerate(cam) if abs(x - x0) + abs(y - y0) > 4]
        cam = cam[fora[0]:fora[-1] + 1] if fora else []
    fim = max(qd - b - 1 for qd, som, sp, *_ in Q if any(s[5] not in {t[5] for t in Q[0][2]} and s[6] not in bn and not (s[3] == 8 and s[6] >= 0x180) for s in sp))
    cam = [c for c in cam if c[0] <= fim]          # depois do efeito, o nosso volta andando
    return (fl[0] if fl else 0), (cam[0][0] if cam else 0), [(x, y) for q, x, y in cam]


MEIO = {'sl', 'au', 'aw9'}


def converte(rot):
    fs, alvo = quadros(rot)
    if alvo is None:                        # sem inimigo piscando: o centro do primeiro efeito
        k, im, m = next(f for f in fs if f[2].any()); ys, xs = np.nonzero(m); alvo = ((xs.min() + xs.max()) // 2 - 32, ys.max() - 32)
    figs, linha = [], []
    for k, im, m in fs:
        if rot in MEIO and k & 1 and linha: linha.append((k, linha[-1][1])); continue     # parte 13: as novas a 30 quadros por segundo (o banco 13 nao cabia)
        if not m.any(): linha.append((k, -1)); continue
        ys, xs = np.nonzero(m); y0, x0 = ys.min() & ~7, xs.min() & ~7; y1, x1 = (ys.max() + 8) & ~7, (xs.max() + 8) & ~7
        d = np.sqrt(((im[y0:y1, x0:x1, None, :] - P3[None, None, 1:]) ** 2).sum(-1))
        idx = np.where(m[y0:y1, x0:x1], d.argmin(-1) + 1, 0).astype(np.uint8)
        chave = (x0 - 32 - alvo[0], y0 - 32 - alvo[1], idx.tobytes(), idx.shape)
        f = next((i for i, g in enumerate(figs) if g[0] == chave), None)
        if f is None: figs.append((chave, idx)); f = len(figs) - 1
        linha.append((k, f))
    return figs, linha, alvo


def sprites_de(idx):
    """Corta a figura em sprites de ate 32x32 sem tiles vazios (parte 13: em cada bloco de 32x32, retangulos gulosos de tiles com algum ponto;
    antes o bloco inteiro ia, com ~25% de tiles vazios, e o banco 13 nao cabia); devolve [(dx, dy, w, h, tiles 4bpp em ordem do MD)]."""
    H, W = idx.shape; th, tw = -(-H // 8), -(-W // 8)
    p = np.zeros((th * 8, tw * 8), np.uint8); p[:H, :W] = idx
    ne = p.reshape(th, 8, tw, 8).any((1, 3)); out = []
    for by in range(0, th, 4):
        for bx in range(0, tw, 4):
            m = ne[by:by + 4, bx:bx + 4].copy()
            while m.any():
                ys, xs = np.nonzero(m); y, x = int(ys[0]), int(xs[0]); w = 1
                while x + w < m.shape[1] and m[y, x + w] and w < 4: w += 1
                h = 1
                while y + h < m.shape[0] and m[y + h, x:x + w].all() and h < 4: h += 1
                m[y:y + h, x:x + w] = False
                ts = []
                for cx in range(w):
                    for cy in range(h):
                        t = p[(by + y + cy) * 8:(by + y + cy) * 8 + 8, (bx + x + cx) * 8:(bx + x + cx) * 8 + 8]
                        ts.append(bytes((int(t[r, 2 * i]) << 4 | int(t[r, 2 * i + 1])) for r in range(8) for i in range(4)))
                out.append(((bx + x) * 8, (by + y) * 8, w, h, ts))
    return out


if __name__ == '__main__' and 'gera' not in sys.argv:
    import json
    tot = 0; res = {}
    for rot, nome in TECS.items():
        figs, linha, alvo = converte(rot)
        sp = [sprites_de(idx) for chave, idx in figs]
        nt = [sum(len(s[4]) for s in f) for f in sp]
        ativos = [k for k, f in linha if f >= 0]
        print(nome, 'alvo', alvo, 'figuras', len(figs), 'tiles por figura max', max(nt), 'total', sum(nt), 'sprites max', max(len(f) for f in sp), 'quadros', ativos[:1], ativos[-1:])
        tot += sum(nt)
        # folha: as figuras em cima de fundo cinza
        W = 8; fol = Image.new('RGB', (64 * W, 64 * (-(-len(figs) // W))), (90, 90, 90))
        for i, (chave, idx) in enumerate(figs):
            a = P3[idx].astype(np.uint8); a[idx == 0] = (90, 90, 90)
            fol.paste(Image.fromarray(a[:64, :64]), (64 * (i % W), 64 * (i // W)))
        fol.resize((fol.width * 2, fol.height * 2), 0).save(RAIZ / f'out/ef30_folha_{rot}.png')
    print('tiles no total', tot, 'KB', tot * 32 // 1024)


# ---------------------------------------------------------------- saida para o C (parte 12)
NUM = {'Tec1': 0, 'Slash': 1, 'Aura': 2, 'Tec2': 3, 'Tec3': 4, 'Tec3 Cut': 5, 'Fire Whirl': 8, 'Aura Whirl': 9}     # indice em b_tecs (TECS de batalha.py)
BANCO_EF = 13                               # vaga 1 (13 % 4): livre em todas as cenas com luta do prologo, e a vaga das 200 a 203 ja e o 13


def gera():
    c = ['// gerado por ferramentas/efeitos_tec.py (parte 12): efeitos das tecnicas gravados do SNES', '#include "jogo.h"', '#include "efeitos_tec.h"', '#include "dados.h"']
    ind = ['0'] * 10; max_t = 0; total = 0; G = {}       # G: figura igual em outra tecnica -> os mesmos vetores (a Aura e a Aura Whirl)
    for rot, nome in TECS.items():
        figs, linha, alvo = converte(rot)
        unicas, qual = {}, []
        for chave, idx in figs: qual.append(unicas.setdefault((chave[2], chave[3]), (len(unicas), idx))[0])
        u = sorted(unicas.values())
        sp = [sprites_de(idx) for _, idx in u]
        r = rot; nomes = []
        for i, f in enumerate(sp):
            ts = [t for s in f for t in s[4]]; max_t = max(max_t, len(ts))
            ch = (u[i][1].tobytes(), u[i][1].shape)
            if ch in G: nomes.append(G[ch]); continue
            total += 32 * len(ts)
            c.append(f"static const u32 ef_{r}_t{i}[{8 * len(ts)}] BANCO({BANCO_EF})={{" + ",".join("0x%X" % int.from_bytes(t[k:k + 4], 'big') for t in ts for k in range(0, 32, 4)) + "};")
            o = 0; ss = []
            for dx, dy, w, h, tl in f: ss.append(f"{{{dx},{dy},{(w - 1) << 2 | (h - 1)},{o}}}"); o += len(tl)
            c.append(f"static const EfSpr ef_{r}_s{i}[{len(f)}] BANCO({BANCO_EF})={{" + ",".join(ss) + "};")
            G[ch] = (f"ef_{r}_t{i}", f"ef_{r}_s{i}"); nomes.append(G[ch])
        c.append(f"static const EfFig ef_{r}_f[{len(u)}] BANCO({BANCO_EF})={{" + ",".join(f"{{{nomes[i][0]},{nomes[i][1]},{sum(len(s[4]) for s in f)},{len(f)}}}" for i, f in enumerate(sp)) + "};")
        # passos: de q em diante mostra a figura (255 = nada) em x, y relativos aos pes do alvo; so quando muda
        ps, ant = [], None
        for k, f in linha:
            if k < 0: continue
            if f < 0: p = (255, 0, 0)
            else: ch = figs[f][0]; p = (qual[f], ch[0], ch[1])
            if p != ant: ps.append((k,) + p); ant = p
        if ps and ps[-1][1] != 255: ps.append((linha[-1][0] + 1, 255, 0, 0))
        c.append(f"static const EfPasso ef_{r}_p[{len(ps)}] BANCO({BANCO_EF})={{" + ",".join(f"{{{k},{x},{y},{fg}}}" for k, fg, x, y in ps) + "};")
        golpe, c0, cam = caminho(rot, alvo)
        c.append(f"static const s16 ef_{r}_c[{max(1, 2 * len(cam))}] BANCO({BANCO_EF})={{" + (",".join(f"{x},{y}" for x, y in cam) or "0") + "};")
        c.append(f"static const EfTec ef_{r} BANCO({BANCO_EF})={{ef_{r}_p,ef_{r}_f,ef_{r}_c,{len(ps)},{ps[-1][0]},{golpe},{c0},{len(cam)}}};")
        print('   golpe', golpe, 'caminho de', c0, 'quadros', len(cam))
        ind[NUM[nome]] = f"&ef_{r}"
        print(nome, 'figuras', len(u), 'passos', len(ps), 'fim', ps[-1][0])
    c.append("const EfTec *const ef_tecs[10]={" + ",".join(ind) + "};")
    (RAIZ / 'src/efeitos_tec.c').write_text("\n".join(c) + "\n")
    h = ['// gerado por ferramentas/efeitos_tec.py (parte 12)', '#ifndef EFEITOS_TEC_H', '#define EFEITOS_TEC_H',
         'typedef struct { u8 x, y, tam, t; } EfSpr;              // ponto de cima a esquerda na figura, SPRITE_SIZE, primeiro tile',
         'typedef struct { const u32 *tiles; const EfSpr *spr; u8 n_tiles, n_spr; } EfFig;',
         'typedef struct { u16 q; s16 x, y; u8 fig; } EfPasso;     // de acao.q em diante: a figura em x, y relativos aos pes do alvo (255 = nada)',
         'typedef struct { const EfPasso *passos; const EfFig *figs; const s16 *cam; u16 n_passos, fim, golpe, c0, n_c; } EfTec;   // golpe: quadro do dano (0 = o nosso); cam: pes de quem usa, de c0 em diante, relativos ao alvo',
         f'#define EF_BANCO {BANCO_EF}', f'#define EF_TILES {max_t}', 'extern const EfTec *const ef_tecs[10];', '#endif']
    (RAIZ / 'src/efeitos_tec.h').write_text("\n".join(h) + "\n")
    print('efeitos_tec:', total // 1024, 'KB, no maximo', max_t, 'tiles por figura')


if __name__ == '__main__' and 'gera' in sys.argv: gera()
