"""Velocidade do menu: quantos quadros, a partir do aperto do botao, ate nao faltar mais nada na tela.
python testes/juiz_velocidade.py PASTA [SEQ,SEQ...]      grava velocidade.json e compara com o anterior (velocidade_antes.json)
python testes/juiz_velocidade.py PASTA [SEQ...] snes   mede o original do mesmo jeito (velocidade_snes.json): quadros ate o cenario parar de mudar, sem os bonecos.
O numero depois da barra e o do SNES: a descricao de um item, por exemplo, ele mesmo escreve letra a letra em 15 quadros.
Metas da revisao (26/12): cursor 6, troca de pagina 15, abrir 30."""
import sys, os, json, subprocess
from pathlib import Path
AQUI = Path(__file__).resolve().parent; P = Path(sys.argv[1]).resolve()
if len(sys.argv) > 3 and sys.argv[3] == "filho":
    src = (AQUI / "juiz_menus.py").read_text(encoding="utf8"); args = sys.argv[2]; sys.argv = ["juiz_menus.py", "m", str(P), args]
    a = "            roda(espera(k - 1) + (60 if k == 0 else 0))\n"; i = src.index(a, src.index("core.retro_unserialize(base.raw"))
    novo = '''            ult = q_ = parou = 0; m0 = u8((u32(simb["menu_base"]) & 0xFFFF) - 0x67 & 0xFFFF) if k else 255; abriu = -1
            while q_ < (110 if k else 320):
                roda(1); q_ += 1
                if q_ == 1 and CMD(nome) and not k: tira()
                if not k and abriu < 0 and u8(simb["menu_aberto"]) and u8(simb["brilho"]): abriu = q_
                if u8(simb["limpos"]) == 0 or u8(simb["segura"]): ult = q_ + 3
            m1 = u8((u32(simb["menu_base"]) & 0xFFFF) - 0x67 & 0xFFFF) if u8(simb["menu_aberto"]) else 254
            print("est", json.dumps([nome, k, b, ult if k else abriu, m0, m1]))
            continue
'''
    src = src[:i] + novo + src[i + len(a):]
    src = src.replace("            if CMD(nome) and not k: tira()\n", "")
    exec(compile(src, "jm", "exec"), {"__name__": "__main__", "__file__": str(AQUI / "juiz_menus.py")}); sys.exit()
if len(sys.argv) > 3 and sys.argv[3] == "filho_snes":
    src = (AQUI / "juiz_menus.py").read_text(encoding="utf8"); args = sys.argv[2]; (P / "vel_snes").mkdir(exist_ok=True); sys.argv = ["juiz_menus.py", "s", str(P / "vel_snes"), args]
    a = "            o.roda(espera(k - 1) + (60 if k == 0 else 0))\n"; assert src.count(a) == 1
    src = src.replace(a, '''            o.camadas(5); ant = None; ult = 0
            for q in range(espera(k - 1) + (60 if k == 0 else 0)):
                o.roda(1); f = o.foto().convert("RGB").tobytes()
                if ant is not None and f != ant: ult = q + 1
                ant = f
            print("est", json.dumps([nome, k, b, ult + 3]), flush=True); o.camadas(); continue
''')
    exec(compile(src, "js", "exec"), {"__name__": "__main__", "__file__": str(AQUI / "juiz_menus.py")}); sys.exit()
SNES = sys.argv[-1] == "snes"; sys.argv = [x for x in sys.argv if x != "snes"]
SEQ = (sys.argv[2] if len(sys.argv) > 2 else "barra,status,equipa,itens,tecnicas,config,troca,salva,loja01,loja16,usa,organiza").split(","); r = []; ROM = os.environ.get("CTMD_ROM")
fs = [subprocess.Popen([sys.executable, __file__, str(P), ",".join(SEQ[i::4]), "filho_snes" if SNES else "filho"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for i in range(4) if SEQ[i::4]]
for f in fs:
    t = f.communicate()[0].decode("latin1")
    r += [json.loads(l[l.index("est ") + 4:]) for l in t.splitlines() if "est [" in l]
    if "Traceback" in t: print(t[t.index("Traceback"):][-700:])
r.sort(key=lambda z: (SEQ.index(z[0]), z[1])); JS = P / "velocidade_snes.json"; deles = {(a[0], a[1]): a[3] for a in json.loads(JS.read_text())} if JS.exists() else {}
if SNES:
    deles.update({(a[0], a[1]): a[3] for a in r}); JS.write_text(json.dumps([[n, k, "", v] for (n, k), v in deles.items()])); print(len(r), "passos medidos no SNES"); sys.exit()
J = P / "velocidade.json"; antes = {}
if J.exists(): antes = {(a[0], a[1]): a[3] for a in json.loads(J.read_text())}
J.write_text(json.dumps(r)); T = {"abre": [], "pagina": [], "cursor": []}; META = {"abre": 30, "pagina": 15, "cursor": 6}
for nome in SEQ:
    print(nome, " ".join(f"{b or 'abre'}{'*' if m0 != m1 and k else ''}={v}/{deles.get((nome, k), '?')}" + (f"({antes[nome, k]})" if antes.get((nome, k), v) != v else "") for n, k, b, v, m0, m1 in r if n == nome))
for n, k, b, v, m0, m1 in r:
    if not v or v < 0 or m1 == 254: continue
    T["abre" if k == 0 else "pagina" if m0 != m1 or (m0 == 0 and b in ("RIGHT", "LEFT")) else "cursor"].append(v)
D = sorted(v - deles[n, k] for n, k, b, v, m0, m1 in r if (n, k) in deles and v > 0 and m1 != 254)
if D: print(f"a mais que o SNES: {len(D)} casos, meio {D[len(D) // 2]}, pior {D[-1]}, ate 6: {sum(x <= 6 for x in D)}, ate 15: {sum(x <= 15 for x in D)}")
for t, v in T.items():
    if v: v.sort(); print(f"{t}: {len(v)} casos, meio {v[len(v) // 2]}, pior {v[-1]}, dentro da meta ({META[t]}): {sum(x <= META[t] for x in v)}")
