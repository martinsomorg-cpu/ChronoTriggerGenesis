"""A luta do nosso jogo por dentro: a memoria das regras nos enderecos do SNES (7E:5E30 = HP do primeiro heroi...).
python testes/luta.py prepara CENA GRUPO(0,2,4) ROTULO       entra na cena, anda ate a luta comecar e guarda out/luta_ROTULO.sta (na abertura)
python testes/luta.py anda ROTULO QUADROS PASSO [BOTOES]     roda e tira uma foto a cada PASSO; BOTOES = "120:A,180:DOWN" (quadro:botao, 6 quadros apertado)
python testes/luta.py ve ROTULO ENDERECO TAMANHO             mostra a memoria"""
import os, re, sys; sys.path.insert(0, 'ferramentas'); sys.path.insert(0, 'testes')
from pathlib import Path
from pula import *
import testar as t, md_estado
_m = Path('src/regras_mapa.h').read_text(encoding='utf8')
MAPA = [(int(a, 16), int(b, 16), r, int(o), int(c, 16)) for a, b, r, o, c in re.findall(r'\(a\) >= (0x[0-9A-F]+) && \(a\) < (0x[0-9A-F]+) \? (RM|RF) - (\d+) \+ (0x[0-9A-F]+)', _m)]
S_ = lambda n: next(a for nm, a in simb.items() if nm == n or nm.startswith(n + '.'))
def onde_s(a):
    for i, f, r, o, c in MAPA:
        if i <= a < f: return (u32(S_('regras_base')) if r == 'RM' else S_('regras_fica') + 609) - o + c - a
    raise KeyError(hex(a))
def s8(a): return u8(onde_s(a) & 0xFFFF)
def s16(a): return s8(a) | s8(a + 1) << 8
def sp(a, v): poke8(onde_s(a) & 0xFFFF, v)
EST = ['parada', 'corre', 'pede', 'fim']
def resumo():
    p = u32(S_('regras_pilha')) & 0xFFFF; livre = next((i for i in range(511) if u16(p + 2 * i) != 0x5A5A), 511) * 2
    return (f"fase {u8(S_('fase'))} regras {EST[u8(S_('regras_estado'))]} pede {u8(S_('regras_pedido'))} ruim {u32(S_('regras_ruim')):x} pilha livre {livre} ativo {s8(0x95D5):x} fila {s8(0x95D6):x} "
            f"HP {[s16(0x5E30 + 0x80 * k) for k in range(11) if s8(0x96F5 + k)]} vivos {[s8(0x96F5 + k) for k in range(11)]} tempo {[(s8(0x99DD + k), s8(0x9F22 + k)) for k in range(3)]} atrasos {var('atrasos')}")
def chega_perto(volta=None):
    """a luta comeca quando alguem chega perto de um inimigo: poe o heroi do lado de cada personagem da cena, um por vez, ate uma luta comecar"""
    O, H = S_('obj'), u8(S_('lider'))
    pos = lambda i: (u16(O + 88 * i), u16(O + 88 * i + 2))
    base = pos(H)
    c0 = var('cena_atual')
    for i in range(60):
        if var('cena_atual') != c0:            # saiu pela porta: entra de novo e segue no proximo
            if not volta: return -1
            volta(); H = u8(S_('lider'))
        x, y = pos(i)
        if i == H or not u8(O + 88 * i + 7) or not x or x >= 0x4000 or y >= 0x4000: continue          # escondido fora do mapa
        for dy in (384, -256, 0):
            v = (y + dy) & 0xFFFF
            for b, q in ((0, x), (2, v)): poke8(O + 88 * H + b, q >> 8); poke8(O + 88 * H + b + 1, q & 255)
            for k in range(90):
                roda(1, *(['UP'] if dy > 0 else ['DOWN'] if dy < 0 else ['A'] if k % 20 < 4 else []))
                if var('em_batalha', u8): return i
    return -1
if __name__ == '__main__':
    q = sys.argv[1]
    if q == 'prepara':
        from rom import saidas
        cena, grupo, rot = int(sys.argv[2]), [int(k) for k in sys.argv[3].split(',')], sys.argv[4]; ent = {}
        for cc in range(512):
            for s in saidas(cc): ent.setdefault(s[4], (s[7], s[8], s[5]))
        ate_o_quarto(); roda(60)
        MEM = [u8(simb['mem'] + i) for i in range(0x200)] if 0 else None; est = Path(f'out/md_{cena}.sta')
        if 'MEM_ARQ' in os.environ: MEM = list(open(os.environ['MEM_ARQ'], 'rb').read()[:0x200]); est = Path('out/nao_ha')      # a historia de outra ROM (md_CENA.sta), ja separada

        for i, k in enumerate(grupo): poke8(simb['grupo'] + i, k)
        for h in range(7):
            sp(0x2830 + h, 3); sp(0x2837 + h, 0xE0)
            for o, v in ((3, 300), (5, 300), (0x3F, 300), (7, 40), (9, 40)): sp(0x2600 + 0x50 * h + o, v & 255); sp(0x2601 + 0x50 * h + o, v >> 8)
        def vai():
            if MEM: [poke8(simb['mem'] + i, v) for i, v in enumerate(MEM)]
            x, y, d = ent[cena]; entra(cena, x, y, d); roda(60)
            if not var('explora', u8) and est.exists(): md_estado.carrega(str(est)); roda(1)      # por essa porta a cena nao da o controle: segue do proprio estado
        vai(); k = 0; [poke8(simb["mem"] + int(x.split("=")[0], 16), int(x.split("=")[1], 16)) for x in os.environ.get("PMEM", "").split(",") if x]
        while not var('em_batalha', u8) and k < 240: roda(1, 'UP'); k += 1
        if not var('em_batalha', u8): k = chega_perto(vai)
        print('luta', var('em_batalha', u8), onde(), k); md_estado.salva(f'out/luta_{rot}.sta'); print(resumo())
    elif q == 'anda':
        rot, N, P = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); b = {}
        for x in (sys.argv[5].split(',') if len(sys.argv) > 5 else []): a, c = x.split(':'); b[int(a)] = c
        md_estado.carrega(f'out/luta_{rot}.sta'); D = Path('out/luta'); D.mkdir(exist_ok=True); fotos = []; quem = None; ate = 0
        for i in range(N):
            if i in b: quem, ate = b[i], i + 6
            roda(1, quem) if quem and i < ate else roda(1)
            if i % P == 0: fotos.append(t.foto().convert('RGB').crop((0, 0, 256, 224))); print(i, resumo(), flush=True)
        from PIL import Image
        c = min(6, len(fotos)); im = Image.new('RGB', (256 * c, 224 * ((len(fotos) + c - 1) // c)))
        for i, f in enumerate(fotos): im.paste(f, (256 * (i % c), 224 * (i // c)))
        im.save(f'out/luta/{rot}.png')
        md_estado.salva(f'out/luta_{rot}_fim.sta')
    elif q == 've':
        md_estado.carrega(f'out/luta_{sys.argv[2]}.sta'); a, n = int(sys.argv[3], 16), int(sys.argv[4], 0)
        for i in range(0, n, 16): print('%04X' % (a + i), ' '.join('%02x' % s8(a + i + j) for j in range(min(16, n - i))))
