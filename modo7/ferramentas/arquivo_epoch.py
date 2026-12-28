"""A saved game made here, byte by byte, with only what the recording of the Epoch clock needs: the party on the world map of 1000 A.D., next to the Epoch, with every era open.
Of the 2,560 bytes of a file only these 20 change what the clock shows (each of the others was set to zero and the recording stayed the same); the checksum is the one the game does (FF:FBE7)."""
import tempfile
from pathlib import Path
NUMEROS = {0x593: "80084000020410 20", 0x5F3: "F1017A37", 0x603: "D5", 0x7FA: "1E", 0x805: "E003A801A0", 0x814: "F101"}      # where -> bytes, in the file


def arquivo_epoch():
    b = bytearray(0xA00)
    for onde, h in NUMEROS.items(): h = bytes.fromhex(h); b[onde:onde + len(h)] = h
    a = vai = 0
    for i in range(0xA00 - 32, -1, -32):
        for j in range(0, 32, 2): s = a + (b[i + j] | b[i + j + 1] << 8) + vai; a = s & 0xFFFF; vai = s >> 16
    r = bytearray(0x2000); r[0x1400:0x1E00] = b; r[0x1FE0:] = bytes.fromhex("020200") + b"\xFF" * 17 + a.to_bytes(2, "little") + b"\xFF" * 6 + bytes.fromhex("1BE4") + b"\xFF" * 2
    f = Path(tempfile.gettempdir()) / "ctmd_epoch.srm"; f.write_bytes(r); return str(f)
