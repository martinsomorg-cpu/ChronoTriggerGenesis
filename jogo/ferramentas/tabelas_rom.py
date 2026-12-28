"""As tabelas de numeros do jogo que o motor usa: saem da ROM do usuario para src/tabelas_rom.h. Nenhuma fica escrita nos fontes. python ferramentas/tabelas_rom.py"""
from pathlib import Path
J = Path(__file__).resolve().parents[1]; ROM = (J / "dados_privados/rom.sfc").read_bytes()
def tab(end, n, tipo="u8"):
    k = 2 if tipo == "u16" else 1; b = ROM[end & 0x3FFFFF:][:n * k]; return [int.from_bytes(b[i:i + k], "little", signed=tipo[0] == "s") for i in range(0, n * k, k)]
if __name__ == "__main__":
    L = ["// Gerado por ferramentas/tabelas_rom.py a partir da ROM: nao editar"]
    for nome, end, n, tipo in (("QUEDA", 0xCEF1D2, 128, "s8"), ("BORDA", 0xCEF28E, 256, "u8"), ("RAMPA_DESL", 0xC09BF5, 22, "u8"), ("RAMPA_SOMA", 0xC09C0B, 22, "u8"), ("RAMPA_SINAL", 0xC09C21, 22, "u8"),
                               ("MIOLO", 0xC2EEF5, 16, "u8"), ("MAPAO_DIV", 0xC6F560, 32, "u16"), ("TRECHO", 0xC05D37, 19, "u8")):
        v = tab(end, n, tipo); L.append(f"#define ROM_{nome} " + (",".join(f"{{{a},{b}}}" for a, b in zip(v[::2], v[1::2])) if nome == "BORDA" else ",".join(map(str, v))))
    (J / "src/tabelas_rom.h").write_text("\n".join(L) + "\n", "utf8", newline="\n"); print("tabelas da ROM:", len(L) - 1)
