"""O que uma cena deixa para a seguinte: passa por cada cena do jogo (QUANTO quadros), pula para uma cena calma e compara as imagens com as de quem chegou nela direto. Nada pode sobrar: luz, brilho, faixas, sombra, camadas.
python -B testes/sobra_cena.py PASTA [cena_calma x y] [QUANTO]      CTMD_ROM/CTMD_SIMB escolhem a ROM; 8 processos -> PASTA/sobra.json e as piores em PASTA/*.png (referencia | depois da outra)"""
import sys, os, json, subprocess; from pathlib import Path; import numpy as np
P = Path(sys.argv[1]); P.mkdir(parents=True, exist_ok=True); A = [int(v) for v in sys.argv[2:]]; B, BX, BY = A[:3] if len(A) > 2 else (1, 8, 8); Q = A[3] if len(A) > 3 else 330
if os.environ.get('PARTE'):
    g = int(os.environ['PARTE']); sys.path[:0] = ['ferramentas', 'testes']; import ctypes as C, pula, testar as t; from rom import Cena; from PIL import Image
    core, simb, var, roda, poke8, poke16, u8, ate = (getattr(pula, k) for k in 'core simb var roda poke8 poke16 u8 ate_o_quarto'.split()); H = Path('out/historia/historia.bin').read_bytes(); d = simb['destino']
    ate(); core.retro_serialize_size.restype = C.c_size_t; T = core.retro_serialize_size(); b = C.create_string_buffer(T); core.retro_serialize(b, C.c_size_t(T))
    def vai(c, x, y):
        for i, v in enumerate(H): poke8(simb['mem'] + i, v)
        poke8(simb['mem'], 0); poke16(d, c); poke8(d + 2, 1); poke8(d + 3, 0); poke8(d + 4, x); poke8(d + 5, y); poke8(simb['saindo'], 1); roda(2)
        for q in range(700):
            if var('cena_atual') == c and not var('saindo', u8) and var('brilho', u8): return True
            roda(1)
        return False
    def olha():
        if not vai(B, BX, BY): return None
        F = []
        for _ in range(8): roda(20); F.append(np.asarray(t.foto().convert('RGB').crop((0, 0, 256, 224)), np.int16))
        return np.stack(F)
    ref = olha(); R = []
    for c in range(g, 512, 8):
        try: Cena(c)
        except Exception: continue
        core.retro_unserialize(b, C.c_size_t(T)); foi = vai(c, 8, 8); roda(Q); ti = [var(k, u8) for k in ('tinta', 'brilho', 'facho_on')]; m = olha()
        if m is None: R.append([c, -1, foi, ti]); continue
        n = min(min(float(np.abs(m[i] - ref[j]).mean()) for j in range(max(0, i - 1), min(8, i + 2))) for i in (4, 5, 6)); R.append([c, round(n, 2), foi, ti])
        if n > 1: Image.fromarray(np.hstack([ref[6], m[6]]).astype(np.uint8)).save(P / f'sobra_{c}.png')
    (P / f'parte{g}.json').write_text(json.dumps(R)); os._exit(0)
S = [subprocess.Popen([sys.executable, '-B', *sys.argv], env=dict(os.environ, PARTE=str(g)), stdout=subprocess.DEVNULL, stderr=open(P / f'erro{g}.txt', 'w')) for g in range(8)]; [s.wait() for s in S]
R = sorted((r for g in range(8) for r in json.loads((P / f'parte{g}.json').read_text())), key=lambda r: -abs(r[1])); (P / 'sobra.json').write_text(json.dumps(R))
print(len(R), 'cenas; com sobra:', sum(r[1] > 1 for r in R), '; que nao chegaram a cena calma:', [r[0] for r in R if r[1] < 0]); [print(*r) for r in R[:40] if abs(r[1]) > .3]
