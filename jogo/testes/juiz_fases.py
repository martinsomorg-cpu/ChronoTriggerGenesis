"""A velocidade do menu com o botao apertado em varios momentos (o juiz_velocidade.py aperta sempre no mesmo quadro, e o numero dele muda 2 a 3 quadros por sorte do encontro com o laco do menu).
python -B testes/juiz_fases.py PASTA CASO PASSOS(1,2,3) FASES        com CTMD_ROM e CTMD_SIMB; PASTA tem o menu_ini.json
Para cada passo: quadros ate a tela ficar pronta em cada fase, e a media."""
import sys, os
from pathlib import Path
P, caso, passos, fases = sys.argv[1:5]; A = Path(__file__).resolve().parent / "juiz_menus.py"; src = A.read_text(encoding="utf8")
passos = [int(x) for x in passos.split(",")]
i = src.index("    for nome in sys.argv[3].split(\",\"):", src.index("core.retro_serialize(base")); f = src.index("    sys.exit()", i)
novo = f'''    nome = {caso!r}; PASSOS = {passos}; core.retro_unserialize(base.raw, C.c_size_t(tam)); roda(2)
    if CMD(nome): loja(CMD(nome) & 255)
    else: roda(3, "X")
    guarda = C.create_string_buffer(tam)
    for k, b in enumerate([None] + SEQ[nome]):
        if k in PASSOS:
            core.retro_serialize(guarda, C.c_size_t(tam)); r = []
            for fase in range({fases}):
                core.retro_unserialize(guarda.raw, C.c_size_t(tam)); roda(fase); roda(3, b); ult = 0
                for q in range(110):
                    roda(1)
                    if u8(simb["limpos"]) == 0 or u8(simb["segura"]): ult = q + 4
                r.append(ult)
            print("fase", nome, k, b, r, "media %.1f" % (sum(r) / len(r)), file=sys.stderr); core.retro_unserialize(guarda.raw, C.c_size_t(tam))
            if k == max(PASSOS): break
        if b: roda(3, b)
        if CMD(nome) and not k: roda(1); tira()
        roda(espera(k - 1) + (60 if k == 0 else 0))
'''
src = src[:i] + novo + src[f:]; sys.argv = ["juiz_menus.py", "m", P, caso]; sys.path.insert(0, str(A.parent))
exec(compile(src, "jm", "exec"), {"__name__": "__main__", "__file__": str(A)})
