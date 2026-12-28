"""A trava: a ROM so sai como pronta se nada nela estiver reprovado, sem comparar ou sem conversao.
python ferramentas/trava.py            le o que o conversor deixou por fazer (out/pendente.json) e o que cada juiz achou nesta ROM (out/placar/*.json), e escreve out/TRAVA.txt.
                                       Tudo certo: copia out/rom.bin para out/rom_pronta.bin. Senao apaga a rom_pronta.bin de antes, diz o que falta, cena por cena, e termina com erro.
Placar de um juiz: {"rom": sha1 da ROM medida, "itens": {"cena": [passou, "o que deu"]}}. Placar de outra ROM nao vale: conta como nao comparado."""
import hashlib, json, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent; O = R / "out"
JUIZES = {"imagem": "cenario e cores", "tom": "cor puxada para um lado", "clarao": "clarao ao entrar", "trama": "quadriculado e coisa parada", "gente": "personagens", "anima": "animacao do cenario", "camera": "camera", "falas": "falas", "historia": "o que o roteiro faz", "entrada": "montagem da cena e memoria", "menu": "abrir e fechar o menu", "liso": "desenho que virou mancha lisa", "tinta": "cor da tela inteira", "pisca": "area que pisca so no nosso"}


GERAIS = {                                                   # juizes por lugar, luta, bau...: nome -> (o que e, itens que o jogo inteiro tem)
    "lutas": ("comeco de luta com os mesmos passos", 100), "baus": ("baus: item, dinheiro e mensagem", 200), "menu_abre": ("abrir e fechar o menu", 270), "conversa": ("conversa com cada personagem", 300),
    "golpes": ("tecnicas dos herois", 56), "golpes_inimigos": ("golpes dos inimigos", 200), "mapas": ("mapas-mundi", 7), "modo7": ("efeitos de Modo 7", 20), "lojas": ("lojas", 40),
    "menus": ("telas do menu", 20), "salvar": ("gravar e carregar", 3), "velocidade": ("velocidade contra o SNES", 400), "robo": ("robo: horas de jogo sem queda", 400), "musicas": ("musicas contra o SNES", 74)}


def confere_gerais(sha):
    ruim = []
    for j, (nome, minimo) in GERAIS.items():
        p = O / "placar" / f"{j}.json"; d = json.loads(p.read_text("utf8")) if p.exists() else {}; v = d.get("itens", {}) if d.get("rom") == sha else {}
        if len(v) < minimo: ruim.append(("*", f"nao comparado: {nome}: {len(v)} de {minimo}"))
        ruim += [("*", f"reprovado: {nome}: {k}: {r[1]}") for k, r in v.items() if not r[0]]
    return ruim


def confere(rom=O / "rom.bin"):
    from cenas_feitas import CENAS
    sha = hashlib.sha1(Path(rom).read_bytes()).hexdigest(); f = O / "pendente.json"; ruim = []
    if not f.exists() or f.stat().st_mtime > Path(rom).stat().st_mtime: ruim.append(("*", "o conversor rodou depois desta ROM, ou nunca rodou: monte de novo"))
    else: ruim += [(n, "sem conversao: " + t) for n, t in json.loads(f.read_text("utf8"))]
    import cobertura                                         # e o que o roteiro, os inimigos, as musicas e os efeitos destas cenas pedem e o porter ainda nao faz
    ruim += [(n, "falta: " + t) for n, t in sorted(cobertura.faltas(cobertura.le(), cobertura.musicas_prontas()))]
    from cenas_feitas import CENAS as feitas; from rom import Cena, Roteiro, saidas     # porta ou roteiro que leva a uma cena fora da ROM: o jogo mostraria "Fim desta parte!"
    for n in sorted(feitas):
        para = {o[4] for o in saidas(n)} | {(i[1] | i[2] << 8) & 0x1FF for i in Roteiro(Cena(n).roteiro).cmd.values() if 0xDC <= i[0] <= 0xE1}
        ruim += [(n, f"leva a cena {d}, que nao esta na ROM") for d in sorted(para) if d < 496 and d not in feitas]
    for j, nome in JUIZES.items():
        p = O / "placar" / f"{j}.json"; d = json.loads(p.read_text("utf8")) if p.exists() else {}
        v = d.get("itens", {}) if d.get("rom") == sha else {}
        if not v: ruim.append(("*", f"nao comparado: {nome}, nenhuma cena nesta ROM")); continue
        for n in CENAS:
            r = v.get(str(n))
            if r is None: ruim.append((n, f"nao comparado: {nome}"))
            elif not r[0]: ruim.append((n, f"reprovado: {nome}: {r[1]}"))
    return sha, len(CENAS), ruim + confere_gerais(sha)


def principal():
    sha, n, ruim = confere(); P = O / "rom_pronta.bin"; cenas = {c for c, _ in ruim if c != "*"}; geral = any(c == "*" for c, _ in ruim)
    t = [f"ROM {sha}", f"{0 if geral else n - len(cenas)} de {n} cenas passam em tudo", ""] + [f"{'todas' if c == '*' else 'cena ' + str(c)}: {m}" for c, m in sorted(ruim, key=lambda x: (x[0] != "*", x[0] if x[0] != "*" else 0, x[1]))]
    (O / "TRAVA.txt").write_text("\n".join(t) + "\n", "utf8")
    if ruim:
        P.unlink(missing_ok=True); print("\n".join(t[:2] + t[3:15])); print(f"NAO ESTA PRONTA: {len(ruim)} itens. A lista inteira esta em out/TRAVA.txt"); return 1
    P.write_bytes((O / "rom.bin").read_bytes()); print("\n".join(t[:2])); print("PRONTA: out/rom_pronta.bin"); return 0


if __name__ == "__main__": sys.path.insert(0, str(R / "ferramentas")); sys.exit(principal())
