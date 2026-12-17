"""Checks that jogo/dados_privados/rom.sfc is the ROM the tools expect: Chrono Trigger (SNES), USA, no copier header.

  python ferramentas/rom_confere.py                   check the ROM and say what is wrong, if anything
  python ferramentas/rom_confere.py --strip-header    remove a 512-byte copier header (keeps a copy of the original)

The other tools call confere() before reading the ROM, so a wrong file stops them with a clear message.
"""
import hashlib
import sys
from pathlib import Path

ARQ = Path(__file__).resolve().parent.parent / "dados_privados" / "rom.sfc"
NOME = "jogo/dados_privados/rom.sfc"     # shown in messages instead of the full path, so pasting them in an issue does not show your user name
TAMANHO = 4_194_304
SHA1 = "de5822f4f2f7a55acb8926d4c0eaa63d5d989312"


def problema(b):
    """What is wrong with these bytes, or None if they are the expected ROM."""
    if len(b) == TAMANHO + 512 and hashlib.sha1(b[512:]).hexdigest() == SHA1:
        return ("this ROM has a 512-byte copier header. Remove it with:\n"
                "  python ferramentas/rom_confere.py --strip-header")
    h = hashlib.sha1(b).hexdigest()
    if h == SHA1:
        return None
    return (f"wrong ROM: SHA-1 {h}, size {len(b):,} bytes.\n"
            f"Expected: Chrono Trigger (SNES), North American (USA) version, {TAMANHO:,} bytes, no header,\n"
            f"SHA-1 {SHA1}. The tools read the game at the addresses of that version only.")


def confere(arq=ARQ):
    """Returns the ROM bytes, or stops with a clear message if the file is missing or is not the expected ROM."""
    if not arq.exists():
        sys.exit(f"ROM missing: put your dump of the game at {NOME} (see HOW_TO_USE.md, step 2).")
    b = arq.read_bytes()
    p = problema(b)
    if p:
        sys.exit(f"{NOME}: {p}")
    return b


if __name__ == "__main__":
    if {"-h", "--help"} & set(sys.argv[1:]):
        print(__doc__); sys.exit(0)
    if "--strip-header" in sys.argv[1:]:
        if not ARQ.exists():
            sys.exit(f"ROM missing: {NOME}")
        b = ARQ.read_bytes()
        if len(b) != TAMANHO + 512:
            sys.exit(f"{NOME} is {len(b):,} bytes; a ROM with a copier header has {TAMANHO + 512:,}. Nothing changed.")
        copia = ARQ.with_name("rom_with_header.sfc")
        copia.write_bytes(b)
        ARQ.write_bytes(b[512:])
        print(f"header removed; the original is kept as {copia.name}")
    confere()
    print(f"OK: {NOME} is the expected ROM (USA, no header).")
