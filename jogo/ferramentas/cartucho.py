"""Arruma a ROM alem dos 4 MB (troca de bancos do cartucho, 512 KB por banco).
O que o processador enxerga:
  000000-0FFFFF  bancos 0 e 1, sempre no lugar: codigo, herois, letras
  100000-2FFFFF  4 vagas (2 a 5): dados da cena. O banco N so entra na vaga 2 + N % 4, por isso os ponteiros do C ja saem certos (BANCO(N), em jogo.h).
                 N e so um nome: na ROM os bancos ficam um atras do outro (fisicos()), sem buraco; o jogo acha o lugar em banco_fisico[N] (bancos.c)
  300000-37FFFF  vaga 6: a musica que esta tocando (o Z80 le dali o tempo todo). Cada musica cabe num banco so
  380000-3FFFFF  vaga 7: o efeito sonoro que esta tocando, trocada na hora em que ele comeca (som.c)
Arquivos grandes (musicas, efeitos e fitas) nao passam pelo compilador: sao colados na ROM, nas sobras dos bancos de cena e depois deles, e o jogo os acha pelo endereco,
em src/cartucho.h. As musicas e os efeitos vem em pecas de ate 512 KB (som_banco.py), cada uma num banco so.
Uso: cartucho.py mapa (antes de compilar) | cartucho.py junta (depois)"""
import json, os, random, re, sys
import m7_ld
from pathlib import Path

R = Path(__file__).resolve().parent.parent
BANCO, FIXOS = 0x80000, 2
LIMITE = 0xF00000                             # 15 MB: o limite combinado para o jogo inteiro numa ROM so
FOLGA = 256                                   # quanto um banco de cena pode crescer sem passar por cima do que foi colado na sobra dele (junta confere, e a montagem repete)


def bancos_de_cena():                           # os que algum .c gerado usa (dados_*.c, batalha_dados)
    return sorted({int(n) for f in [*(R / "src").glob("*.[ch]"), *(R / "src").glob("*_rom.s")] for n in re.findall(r"\bBANCO\((\d+)\)|\.banco(\d+)", f.read_text("utf8")) for n in n if n})      # .bancoNc: o banco das regras da luta, que pode nao ter cena nenhuma


def tamanhos():                                 # o tamanho de cada banco na montagem anterior
    f = R / "out/secoes.txt"
    return {int(m[1]): int(m[2], 16) for m in re.finditer(r"\s*\d+ \.banco(\d+)\s+([0-9a-f]+)", f.read_text())} if f.exists() else {}


def lugares():
    """{N: (banco fisico, comeco dentro dele)}. Os bancos da mesma vaga (N % 4) que cabem juntos dividem um banco fisico; o que ainda nao tem tamanho medido fica sozinho."""
    t = tamanhos(); g = []                      # [vaga, livre, [(N, comeco)]]
    for n in sorted(bancos_de_cena(), key=lambda n: (n % 4, -t.get(n, BANCO), n)):
        u = min(BANCO, t[n] + FOLGA + 255 & ~255) if n in t else BANCO
        c = min((x for x in g if x[0] == n % 4 and x[1] >= u), key=lambda x: x[1], default=None)
        if c: c[2].append((n, BANCO - c[1])); c[1] -= u
        else: g.append([n % 4, BANCO - u, [(n, 0)]])
    return {n: (FIXOS + i, c) for i, (_, _, v) in enumerate(g) for n, c in v}


def fisicos():
    return {n: f for n, (f, _) in lugares().items()}


def soltos():
    """{nome: conteudo} do que vai num banco so, em qualquer lugar da ROM."""
    r = [(f.stem, f.read_bytes()) for n in ("musicas", "efeitos") for f in sorted(R.glob(f"res/{n}_*.bin"), key=lambda f: int(f.stem[8:]))]      # som_banco.py
    r += [(f.stem, f.read_bytes()) for f in sorted(R.glob("res/eras_*.bin"))]      # os cenarios das epocas da ultima luta (eras.py)
    return dict(r)


def vazios_fixos(rom=None):
    """Os buracos de 16 KB ou mais da parte fixa (o alinhamento dos sons e o que sobra ate 1 MB), medidos na montagem anterior. Com a ROM crua, mede de novo e guarda."""
    f = R / "out/vazios.json"
    if rom is None: return json.loads(f.read_text()) if f.exists() else []
    v = [[m.start(), m.end()] for m in re.finditer(rb"\0{16384,}", bytes(rom[:FIXOS * BANCO]).ljust(FIXOS * BANCO, b"\0"))]; velho = vazios_fixos(); f.write_text(json.dumps(v)); return v, velho


def reparte(partes, vagas, novo):
    """Da um lugar a cada peca solta: a maior primeiro, na sobra mais justa. Se passar de LIMITE, tenta outras ordens (sempre as mesmas) antes de aceitar um banco a mais:
    uma peca de 3,5 KB sem vaga abria um banco novo com 20 KB livres espalhados pelos outros (27/12/2026)."""
    melhor = None
    for s in range(600):
        r = random.Random(s); sobra = {k: list(v) for k, v in vagas.items()}; onde, prox = {}, novo
        for n, d in sorted(partes.items(), key=lambda x: -len(x[1]) * (1 + r.random() * .5 if s else 1)):
            t = len(d) + 255 & ~255; cabe = [k for k, (p, f) in sobra.items() if f - p >= t]
            if cabe: k = min(cabe, key=lambda k: sobra[k][1] - sobra[k][0])
            else: k = prox; sobra[k] = [k * BANCO, (k + 1) * BANCO]; prox += 1
            onde[n] = sobra[k][0]; sobra[k][0] += t
        fim = max(p + len(partes[n]) for n, p in onde.items())
        if melhor is None or fim < melhor[0]: melhor = fim, onde, sobra
        if fim <= LIMITE: break
    return melhor[1:]


def refaz_velhos():
    """O make so vigia os arquivos anotados na montagem passada; numa pasta copiada de outra ele vigia a pasta errada, e a ROM saia com os sons e os timbres velhos (28/12/2026)."""
    for f in sorted(R.glob("res/**/*.res")) + sorted(R.glob("src/**/*.s")):
        o = R / "out" / f.relative_to(R).with_suffix(".o"); t = o.stat().st_mtime if o.exists() else None
        if t and any(p.is_file() and p.stat().st_mtime > t for a in re.findall(r'"([^"]+)"', f.read_text(encoding="utf8", errors="replace")) for p in (R / a, f.parent / a)): f.touch(); print("cartucho: refaz", f.name)


def arranjo():
    """O lugar de cada banco e de cada arquivo grande, pelas medidas da ultima montagem: (lugares, onde, fim, vazio)."""
    b = bancos_de_cena(); lug = lugares(); fis = {n: f for n, (f, _) in lug.items()}; ult = max(fis.values()); pos, onde = (ult + 1) * BANCO, {}
    for n in ("fita_demo", "fita_palacio", "fita_voo"):                     # as fitas usam 4 bancos seguidos a partir do comeco de um
        pos = (pos + 255) & ~255; onde[n] = pos; pos += (R / f"res/{n}.bin").stat().st_size
    assert pos - (ult + 1) * BANCO <= 4 * BANCO, "as fitas passaram de 4 bancos"
    usado = tamanhos(); sobra = {}
    for k in b:
        if k in usado: q = fis[k]; sobra[q] = [max(sobra.get(q, [0])[0], q * BANCO + lug[k][1] + usado[k] + FOLGA + 255 & ~255), (q + 1) * BANCO]
    sobra[pos // BANCO] = [pos + 255 & ~255, (pos // BANCO + 1) * BANCO]
    for i, (p, q) in enumerate(vazios_fixos()): sobra[-1 - i] = [p + (1024 if q < FIXOS * BANCO else 512) + 255 & ~255, q]      # com folga, porque o codigo cresce um pouco de uma montagem para a outra
    partes = soltos(); lugar, sobra = reparte(partes, sobra, pos // BANCO + 1); onde.update(lugar)
    fim = max(onde[n] + (len(partes[n]) if n in partes else 0) for n in onde); vazio = sum(f - p for k, (p, f) in sobra.items() if p < fim and k >= 0)
    return lug, onde, fim, vazio


def mapa():
    refaz_velhos()
    m = R / "out/sem_medida"; m.write_text("") if set(bancos_de_cena()) - set(tamanhos()) else m.unlink(missing_ok=True)      # banco de tamanho desconhecido fica sozinho: junta() manda repetir
    b = bancos_de_cena(); lug, onde, fim, vazio = arranjo(); fis = fisicos(); (R / 'out/bancos.json').write_text(json.dumps(lug)); sec = R / "out/secoes.txt"
    (R / "out/cartucho.json").write_text(json.dumps(onde, indent=1))
    c = "// gerado por ferramentas/cartucho.py: posicao dos arquivos grandes na ROM inteira\n#ifndef CARTUCHO_H\n#define CARTUCHO_H\n" + "".join(f"#define ROM_{n.upper()} 0x{p:X}\n" for n, p in onde.items())
    c += "// o lugar de cada banco na ROM\n#define BANCOS_FISICOS " + ", ".join(str(fis.get(n, 0)) for n in range(max(b, default=0) + 1)) + "\n"
    c += "#endif\n"
    (R / "src/cartucho.h").write_text(c)
    ld = (R.parent / "ferramentas/SGDK-2.11/md.ld").read_text()
    ld = ld.replace("LENGTH = 0xE0000000", f"LENGTH = 0x{FIXOS * BANCO:X}")
    extra = "".join(f"  .banco{n} 0x{(2 + n % 4) * BANCO + lug[n][1]:X} : AT(0x{fis[n] * BANCO + lug[n][1]:X}) {{ *(.banco{n}) *(.banco{n}c) }}\n" for n in b)
    ld = ld.replace("  .stab 0 (NOLOAD) :", extra + "\n  .stab 0 (NOLOAD) :", 1)
    (R / "out/cartucho.ld").write_text(m7_ld.muda(ld, "menu_texto"))
    print("cartucho: bancos de cena", b, "| total %.2f MB, com %d KB de sobras" % (fim / 1048576, vazio // 1024))
    if fim > 0x1000000 and sec.exists() and not (R / "out/sem_limite").exists(): sys.exit("cartucho: passou de 16 MB; o emulador de teste nao enxerga os bancos dali (a musica do titulo some e o comeco pula)")


def junta():
    if (R / "out/sem_medida").exists(): (R / "out/montar_de_novo").write_text(""); sys.exit("cartucho: primeira montagem; agora o tamanho de cada banco e conhecido, e a montagem repete para juntar os bancos")
    onde = json.loads((R / "out/cartucho.json").read_text())
    rom = bytearray((R / "out/rom.bin").read_bytes())
    tam, lug = {}, {int(n): v for n, v in json.loads((R / 'out/bancos.json').read_text()).items()}      # o arranjo com que esta ROM foi montada
    for l in (R / "out/secoes.txt").read_text().splitlines():          # objdump -h
        m = re.match(r"\s*\d+ \.(\w+)\s+([0-9a-f]+)\s+([0-9a-f]+)\s+([0-9a-f]+)", l)
        if m:
            tam[m[1]] = (int(m[2], 16), int(m[4], 16))
    fixo = tam["data"][0] + tam["data"][1]
    assert fixo <= FIXOS * BANCO, f"a parte fixa passou de 1 MB: {fixo}"
    for n, (t, _) in tam.items():
        assert not n.startswith("banco") or t <= BANCO, f"{n} cheio: {t}"
        if n.startswith("banco"):                   # nada colado no fim do banco pode ficar por cima dele
            f, c = lug[int(n[5:])]; ini = f * BANCO + c
            if any(ini <= p < ini + t for p in list(onde.values()) + [x * BANCO + y for k, (x, y) in lug.items() if k != int(n[5:])]):      # o mapa usou o tamanho da montagem anterior: com o de agora, a segunda vez da certo (monta.cmd repete)
                (R / "out/montar_de_novo").write_text(n); sys.exit(f"cartucho: {n} cresceu; as musicas mudam de lugar e a montagem repete")
    partes = soltos(); v, velho = vazios_fixos(rom)
    if not velho and v or any(p < FIXOS * BANCO and not any(a <= p and p + len(partes[n]) <= b for a, b in v) for n, p in onde.items()):
        (R / "out/montar_de_novo").write_text("fixa"); sys.exit("cartucho: os vazios da parte fixa mudaram; a montagem repete")
    # O arranjo sai das medidas da montagem anterior. Se com as de agora ele seria outro, a montagem repete: assim a mesma ROM do SNES e o mesmo codigo dao sempre os mesmos bytes, venha a pasta de onde vier (29/12/2026).
    novo = arranjo()
    if int(os.environ.get("VEZ", 4)) < 4 and ({n: list(x) for n, x in novo[0].items()} != {n: list(x) for n, x in lug.items()} or novo[1] != onde):
        (R / "out/montar_de_novo").write_text("arranjo"); sys.exit("cartucho: com as medidas de agora os sons mudam de lugar; a montagem repete, para a ROM sair sempre igual")
    for n, p in sorted(onde.items(), key=lambda x: x[1]):
        d = partes[n] if n in partes else (R / f"res/{n}.bin").read_bytes()
        rom.extend(b"\0" * (p + len(d) - len(rom)))
        rom[p:p + len(d)] = d
    rom.extend(b"\xFF" * (-len(rom) % 0x20000))
    s = sum(int.from_bytes(rom[i:i + 2], "big") for i in range(0x200, len(rom), 2)) & 0xFFFF
    rom[0x18E:0x190] = s.to_bytes(2, "big")
    # Dois arquivos da mesma ROM, so com o cabecalho (16 bytes) diferente, por causa do save: com "SEGA SSF" o Genesis Plus GX (RetroArch) nao liga a memoria do cartucho [CERTO: medido, 26/12/2026],
    # e o Mega EverDrive precisa dele para enxergar mais de 10 MB. O BlastEm tambem precisa do SEGA SSF: com o comum ele nao troca os bancos, le lixo e a abertura fica preta ou para [CERTO: medido, 26/12/2026, 5 ROMs]. O jogo descobre sozinho como a memoria funciona (sram(), menu_tela.c).
    rom[0x100:0x110] = b"SEGA SSF        "; (R / "out/rom_everdrive.bin").write_bytes(rom)
    rom[0x100:0x110] = b"SEGA MEGA DRIVE "; (R / "out/rom.bin").write_bytes(rom)
    print("ROM %.2f MB | parte fixa %d de 1024 KB |" % (len(rom) / 1048576, fixo // 1024), ", ".join(f"{n} {t // 1024}" for n, (t, _) in tam.items() if n.startswith("banco")), "de 512 KB cada")


mapa() if sys.argv[1] == "mapa" else junta()
