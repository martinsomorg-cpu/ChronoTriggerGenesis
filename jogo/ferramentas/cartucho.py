"""Arruma a ROM alem dos 4 MB (troca de bancos do cartucho, 512 KB por banco).
O que o processador enxerga:
  000000-0FFFFF  bancos 0 e 1, sempre no lugar: codigo, herois, efeitos, letras
  100000-2FFFFF  4 vagas (2 a 5): dados da cena. O banco N so entra na vaga 2 + N % 4, por isso os ponteiros do C ja saem certos (BANCO(N), em jogo.h)
  300000-3FFFFF  vagas 6 e 7: a musica que esta tocando (o Z80 le dali o tempo todo)
Arquivos grandes (musicas e fitas) nao passam pelo compilador: sao colados no fim da ROM e o jogo os acha pelo endereco, em src/cartucho.h.
Uso: cartucho.py mapa (antes de compilar) | cartucho.py junta (depois)"""
import json, re, sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent
BANCO, FIXOS = 0x80000, 2
FOLGA = 32768                                   # o ultimo banco de cena pode crescer isto sem passar por cima das musicas (junta confere)


def bancos_de_cena():                           # os que o conversor usou
    return sorted({int(n) for f in (R / "src").glob("dados*.c") for n in re.findall(r"\bBANCO\((\d+)\)", f.read_text("utf8"))})


EFEITOS = 0x8D100                               # onde comecam os efeitos da parte fixa (ver mapa())
NO_FIM = {"musica_55"}                         # as de musica.py NO_FIM vao depois de todas, sem tirar o lugar de nenhuma: a 55 (16/12/2026)


def mapa():
    b = bancos_de_cena()
    pos, onde = (max(b, default=FIXOS - 1) + 1) * BANCO, {}
    fita = [R / "res" / (n + ".bin") for n in ("fita_tiles", "fita_demo", "fita_voo", "fita_tunel")]
    soltos = [R / "res/menu_jogo.bin"]          # parte 8: o menu (menu_jogo.py) nao cabe mais na janela das fitas; vai em 2 bancos seus (abre_bloco)
    musicas = [R / f"res/musica_{n}.xgc" for n in re.findall(r"\d+", (R / "res/musicas.txt").read_text())]
    # o fim do ultimo banco de cena sobra: as musicas que cabem ali vao antes das fitas (as fitas precisam de 4 bancos a partir do comeco de um)
    sec = R / "out/secoes.txt"
    usado = {m[1]: int(m[2], 16) for m in re.finditer(r"\s*\d+ \.(banco\d+)\s+([0-9a-f]+)", sec.read_text())} if sec.exists() else {}
    ult = max(b, default=FIXOS - 1)
    if f"banco{ult}" in usado:
        p = (ult * BANCO + usado[f"banco{ult}"] + FOLGA + 255) & ~255
        for f in sorted([m for m in musicas if m.stem not in NO_FIM], key=lambda f: -f.stat().st_size):
            if p + f.stat().st_size <= pos:
                onde[f.stem] = p
                p = (p + f.stat().st_size + 255) & ~255
    for f in fita + soltos + [m for m in musicas if m.stem not in onde]:
        t = f.stat().st_size
        pos = (pos + 255) & ~255
        if (f in musicas or f in soltos) and (pos % BANCO) + t > 2 * BANCO:
            pos = (pos + BANCO - 1) & -BANCO
        onde[f.stem] = pos
        pos += t
    assert pos - onde["fita_tiles"] // BANCO * BANCO <= 4 * BANCO or all(onde[f.stem] + f.stat().st_size - onde["fita_tiles"] // BANCO * BANCO <= 4 * BANCO for f in fita)
    (R / "out/cartucho.json").write_text(json.dumps(onde, indent=1))
    c = "// gerado por ferramentas/cartucho.py: posicao dos arquivos grandes na ROM inteira\n" + "".join(f"#define ROM_{n.upper()} 0x{p:X}\n" for n, p in onde.items())
    (R / "src/cartucho.h").write_text(c)
    ld = (R.parent / "ferramentas/SGDK-2.11/md.ld").read_text()
    ld = ld.replace("LENGTH = 0xE0000000", f"LENGTH = 0x{FIXOS * BANCO:X}")
    # Efeitos da parte fixa num endereco fixo (parte 7, 16/12/2026): o mesmo da ROM da parte 5 (rom_bak23), onde o som do quarto foi conferido.
    # Quando o codigo crescia, os efeitos andavam junto e o 001 passou a cruzar a divisa de 32 KB do Z80 (0x90000): o som do quarto mudava.
    # Algumas tabelas grandes da fita vao depois dos efeitos, para o codigo ter onde crescer antes deles (o ld para com erro se passar de EFEITOS).
    ld = ld.replace("    *(.rodata_binf)\n", "")
    ld = ld.replace("  .text 0x00000000:", f"  .fixo2 0x{EFEITOS:X} :\n  {{\n    KEEP(*(.rodata_binf))\n" + "    KEEP(*(.depois_efeitos))\n" + "  } > rom\n\n  .text 0x00000000:", 1)
    ld = ld.replace("  _stext = SIZEOF (.text);", "  _stext = LOADADDR (.data);\n  ASSERT (ADDR (.text) + SIZEOF (.text) <= ADDR (.fixo2), \"codigo passou do endereco dos efeitos: por mais tabelas em DEPOIS_EFEITOS (converter.py)\")", 1)
    ld = ld.replace("AT ( ADDR (.text) + SIZEOF (.text) )", "AT ( ADDR (.fixo2) + SIZEOF (.fixo2) )", 1)
    extra = "".join(f"  .banco{n} 0x{(2 + n % 4) * BANCO:X} : AT(0x{n * BANCO:X}) {{ *(.banco{n}) }}\n" for n in b)
    ld = ld.replace("  .stab 0 (NOLOAD) :", extra + "\n  .stab 0 (NOLOAD) :", 1)
    (R / "out/cartucho.ld").write_text(ld)
    print("cartucho: scene banks", b, "| total %.2f MB" % (pos / 1048576))
    if pos > 0x1000000: sys.exit("cartucho: over 16 MB; the test emulator core does not see the banks past it (the title music goes silent and the start skips). See CONTINUING.md, section 1")


def junta():
    onde = json.loads((R / "out/cartucho.json").read_text())
    rom = bytearray((R / "out/rom.bin").read_bytes())
    tam = {}
    for l in (R / "out/secoes.txt").read_text().splitlines():          # objdump -h
        m = re.match(r"\s*\d+ \.(\w+)\s+([0-9a-f]+)\s+([0-9a-f]+)\s+([0-9a-f]+)", l)
        if m:
            tam[m[1]] = (int(m[2], 16), int(m[4], 16))
    fixo = tam["data"][0] + tam["data"][1]
    assert fixo <= FIXOS * BANCO, f"cartucho: the fixed part went over 1 MB ({fixo} bytes). See CONTINUING.md, section 1"
    livre_antes = EFEITOS - tam["text"][0]            # o codigo cresce ate o endereco dos efeitos
    fixo = tam["text"][0] + tam["fixo2"][0] + tam["data"][0]
    for n, (t, _) in tam.items():
        assert not n.startswith("banco") or t <= BANCO, f"{n} full: {t} bytes"
        if n.startswith("banco"):                   # nada colado no fim do banco pode ficar por cima dele
            ini = int(n[5:]) * BANCO
            assert all(not (ini <= p < ini + t) for p in onde.values()), f"{n} grew over a song: run the build again (cartucho.py mapa uses the sizes of the last build)"
    for n, p in sorted(onde.items(), key=lambda x: x[1]):
        d = next(R.glob(f"res/{n}.*[bc]*")) if n.startswith("fita") or n == "menu_jogo" else R / f"res/{n}.xgc"
        d = d.read_bytes()
        ap = R / f"aprovadas/{n}.xgc"
        assert not ap.exists() or ap.read_bytes() == d, f"{n} changed: the approved version in aprovadas/ is different"
        rom.extend(b"\0" * (p - len(rom)))
        assert len(rom) == p
        rom += d
    rom.extend(b"\xFF" * (-len(rom) % 0x20000))
    s = sum(int.from_bytes(rom[i:i + 2], "big") for i in range(0x200, len(rom), 2)) & 0xFFFF
    rom[0x18E:0x190] = s.to_bytes(2, "big")
    (R / "out/rom.bin").write_bytes(rom)
    print("ROM %.2f MB | fixed part %d of 1024 KB (code: %d KB free before the effects) |" % (len(rom) / 1048576, fixo // 1024, livre_antes // 1024), ", ".join(f"{n} {t // 1024}" for n, (t, _) in tam.items() if n.startswith("banco")), "of 512 KB each")


mapa() if sys.argv[1] == "mapa" else junta()
