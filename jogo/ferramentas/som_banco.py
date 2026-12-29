"""O som do jogo no cartucho: as 82 musicas, os timbres e os efeitos, ja convertidos da ROM (out/som, feito por som_gera.py; ou a pasta em CTMD_SOM).
Musicas: cada peca (res/musicas_K.bin, ate 512 KB, num banco so) leva as tabelas, as partituras e os sons gravados das musicas dela; o som que varias musicas usam vai uma vez por peca, e os mais usados
de todas ficam na parte fixa (res/som_comum.bin, ate COMUM KB), que o Z80 enxerga sempre. Efeitos: res/efeitos_K.bin, com o som gravado e as linhas do chip de cada um. Escreve src/lista_som.h e res/som.res."""
import collections, hashlib, json, os, pickle, struct
from pathlib import Path
R = Path(__file__).resolve().parent.parent; D = Path(os.environ.get("CTMD_SOM", R / "out/som")); BANCO = 0x80000; COMUM = int(os.environ.get("COMUM", "96")) << 10; QUADRO = 1 / 59.9228
if not (D / "efeitos/efeitos.pkl").exists() or not (D / "musicas/timbres.bin").exists(): import subprocess, sys; subprocess.run([sys.executable, "-B", str(R / "ferramentas/som_gera.py")], check=True)      # a primeira vez: uns 7 minutos
cheio = lambda b: b + bytes(-len(b) % 256)
def grava(f, b): f.exists() and f.read_bytes() == b or f.write_bytes(b)
# ---------- musicas
P, T, S, uso = {}, {}, {}, collections.Counter()
for n in range(1, 1 + max(int(p.name[1:]) for p in (D / "musicas").glob("m[0-9][0-9]"))):
    d = D / f"musicas/m{n:02d}"; b, t = (d / "b.bin").read_bytes(), (d / "t.bin").read_bytes(); P[n] = cheio((d / "m.bin").read_bytes()); T[n] = []
    for i in range(t[0] << 8 | t[1]):
        a, l = struct.unpack_from(">HH", t, 2 + 4 * i); s = b[a << 8:(a << 8) + (l & 0x1FFF) * 64]; h = hashlib.md5(s).hexdigest(); S[h] = cheio(s); T[n].append((h, l))
    assert len(T[n]) <= 63, (n, len(T[n]))
    uso.update({h for h, _ in T[n]})
tam = {h: len(s) for h, s in S.items()}; fixo = lambda g: 256 + sum(4 * len(T[n]) for n in g); comum = set()
def custo(g): return sum(tam[h] for h in {h for n in g for h, _ in T[n]} - comum) + sum(len(P[n]) for n in g) + fixo(g) + 255 & ~255
def mais_copiados(G):
    """os sons que, na parte fixa, poupam mais copias entre as pecas"""
    c = collections.Counter(h for g in G for h in {h for n in g for h, _ in T[n]}); r = set(); s = 0
    for h in sorted(c, key=lambda h: (-c[h], tam[h], h)):
        if c[h] > 1 and s + tam[h] <= COMUM: r.add(h); s += tam[h]
    return r
_g = json.loads((R / "ferramentas/som_grupos.json").read_text()); G = _g["grupos"]      # que musicas andam juntas: achado por busca longa, uma vez
comum = {h for h in _g["comum"] if h in tam}
if sum(tam[h] for h in comum) > COMUM or sorted(n for g in G for n in g) != sorted(P) or max(map(custo, G)) > BANCO:      # a conversao mudou e nao cabe mais: reparte na hora, pior mas certo
    print("som_banco: a divisao pronta nao serve mais; refazendo"); comum = set(); G = []
    for n in sorted(P, key=lambda n: -custo([n])):
        k = [(custo(g + [n]) - custo(g), i) for i, g in enumerate(G) if custo(g + [n]) <= BANCO]
        if k and (len(G) >= 5 or min(k)[0] < custo([n]) * .7): G[min(k)[1]].append(n)
        else: G.append([n])
    comum = mais_copiados(G)
total = sum(map(custo, G)); so = {n: {h for h, _ in T[n]} - comum for n in T}; comum = sorted(comum)
onde_c, bc = {}, b""
for h in comum: onde_c[h] = len(bc) >> 8; bc += S[h]
musicas = {}; ult = dict.fromkeys(P, 0) | {int(n): q for n, q in json.loads((D / "musicas/curtas.json").read_text()).items()}      # a que nao repete: em quantos quadros acaba (notas_rom.py)
for k, g in enumerate(G):
    tab = b""; lt = {}
    for n in g: lt[n] = len(tab) >> 2; tab += b"\0\0\0\0" * len(T[n])
    p = len(cheio(tab)); corpo = b""; lp = {}; ls = {}
    for n in g: lp[n] = p + len(corpo) >> 8; corpo += P[n]
    for h in sorted(set().union(*[so[n] for n in g])): ls[h] = p + len(corpo) >> 8; corpo += S[h]
    tab = b"".join(struct.pack(">HH", 0x8000 | onde_c[h] if h in onde_c else ls[h], l) for n in g for h, l in T[n]); b = cheio(tab) + corpo; assert len(b) <= BANCO, (k, len(b)); grava(R / f"res/musicas_{k}.bin", b)
    for n in g: musicas[n] = (k, lp[n], lt[n], len(T[n]), ult[n])
for f in R.glob("res/musicas_*.bin"):
    if int(f.stem[8:]) >= len(G): f.unlink()
# ---------- em que quadro cada partitura acaba e para onde volta (na conta do motor): retoma.c e guarda_musica usam
from empacota import comando
def descompacta(z, tab):
    out = bytearray(); p = 0
    while p < len(z):
        h = z[p]; p += 1; l, m = h >> 5, h & 31
        if h == 2: e = (z[p + 1] << 8 | z[p] & 0xE0) & 0x7FFF | (z[p] & 31) << 15; out += tab[e:e + 30]; p += 2; continue
        out += z[p:p + l]; p += l
        if m > 1:
            k = 256 - z[p] if z[p] else 256; p += 1
            for _ in range(m): out.append(out[-k])
    return bytes(out)
def quadros(z, fm):
    """(quadros ate o fim, quadro para onde volta; os dois iguais = nao volta)"""
    onde, p, q = {}, 0, 0; d = descompacta(z, _tab); dz = {}
    k = i = 0                                 # o alvo da volta esta em bytes compactados: guarda onde cada bloco comeca
    while i < len(z):
        dz[i] = k; j = i
        while z[j]:
            h = z[j]; j += 3 if h == 2 else 1 + (h >> 5) + ((h & 31) > 1); k += 30 if h == 2 else (h >> 5) + (h & 31 if (h & 31) > 1 else 0)
        i = j + 1
        if k >= len(d): break
    while True:
        onde.setdefault(p, q); n, fim, v = comando(d, p, fm); a, x = d[p] >> 4, d[p] & 15
        if v: alvo = int.from_bytes(d[p + 1:p + 4], "little"); return q + 1, q + 1 if alvo == 0xFFFFFF else onde[dz[alvo]]
        if fim: q += 1 + (0 if a else (d[p + 1] + (15 if fm else 14)) if n == 2 else x)
        p += n
_tab = (D / "musicas/timbres.bin").read_bytes(); anda = {}
for n in P:
    u = lambda a: P[n][a] | P[n][a + 1] << 8; f = u(4) * 256; a, b = quadros(P[n][0x100:0x100 + f], True), quadros(P[n][0x100 + f:0x100 + f + u(6) * 256], False); assert a == b and a[0] < 65536, (n, a, b); anda[n] = a
# ---------- efeitos
E = pickle.load(open(D / "efeitos/efeitos.pkl", "rb")); LV = E["livro"]; E = E["ef"]; zero = next(i for i, l in enumerate(LV) if not any(l))
from som_gera import usados
falta = [n for n in usados() if n not in E and n not in (63, 272)]; assert not falta, f"efeitos que o jogo pede e nao foram convertidos: {falta}"      # 63 e 272 sao mudos no SNES. Ate a 1.0.4 faltavam nove, em silencio
def linhas(L):
    """linhas do chip (3 ondas quadradas e o chiado, por quadro): so o que muda. Byte = quadros que dura menos 1 (4 bits altos) e quais dos 4 mudam; depois os valores (2 bytes cada onda, 1 o chiado)"""
    r = bytearray(); a = (0xF000, 0xF000, 0xF000, 0xFF); i = 0; L = [tuple(l) if len(l) == 4 else (*l, 0xFF) for l in L]
    while i < len(L):
        j = i + 1
        while j < len(L) and L[j] == L[i] and j - i < 16: j += 1
        m = sum(1 << k for k in range(4) if L[i][k] != a[k]); r.append(j - i - 1 << 4 | m)
        for k in range(4):
            if m >> k & 1: r += struct.pack(">H", L[i][k]) if k < 3 else bytes([L[i][3] & 255])
        a = L[i]; i = j
    return bytes(r)
som, lin, ef, esp = {}, {}, {}, {}
QB = 13300 / 64 / 59.9228                    # blocos de 64 amostras por quadro
def sem_silencio(pp, f):
    """o silencio do fim (so de quem nao repete) sai; o do comeco vira espera em quadros, sem errar mais de 0,2 quadro"""
    if not pp: return pp, 0
    z = bytes([0 if f == 64 else zero]); p = pp[0]
    if len(pp) == 1: k = len(p.rstrip(z)); p = p[:max(f, -(-k // f) * f)]
    n = (len(p) - len(p.lstrip(z))) // f; r = next((r for r in range(min(n, len(p) // f - 1), 0, -1) if round(r / QB) and abs(r / QB - round(r / QB)) <= .2), 0)
    return [p[r * f:], *pp[1:]], round(r / QB)
for n in sorted(E):
    e = E[n]; f = 64 if e.get("cru") else 16 if e["meia"] else 32; pp = [bytes(e["s"][k]) for k in sorted(e.get("s", {}))]; pp, esp[n] = sem_silencio(pp, f); m = [(len(p) + f - 1) // f for p in pp]; pp = [p + bytes([0 if f == 64 else zero]) * (k * f - len(p)) for p, k in zip(pp, m)]
    L = e["chip"] or []; c = linhas(L); d = b"".join(cheio(p) for p in pp[:-1]) + (pp[-1] if pp else b""); a, b = hashlib.md5(d).hexdigest(), hashlib.md5(c).hexdigest(); som[a] = d; lin[b] = c; ef[n] = (a, b, m[0] if m else 0, m[1] if len(m) > 1 else 0, int(e["meia"]) | (128 if e.get("cru") else 0), len(L)); assert esp[n] < 64 and not (e.get("cru") and len(m) > 1)
# pecas de ate 16 KB, para caberem nas sobras dos bancos: os sons comecam de 256 em 256 bytes e as linhas do chip enchem os vaos entre eles. Cada efeito fica inteiro numa peca so
PECA = 0x4000; pecas = []; lugar = {}
def teto(i): return PECA if i < 60 else 0x2000 if i < 82 else 0x1000 if i < 112 else 0x800      # as ultimas sao menores, para encher os vazios de 2 a 14 KB do fim dos bancos
class Peca:
    def __init__(p): p.b = bytearray(); p.vaos = []; p.tem = {}
    def poe(p, h, d, junto):
        if h in p.tem or not d: return p.tem.setdefault(h, 0)
        k = min((v for v in p.vaos if not junto and v[1] - v[0] >= len(d)), key=lambda v: v[1] - v[0], default=None)
        if k: p.vaos.remove(k); o = k[0]; p.b[o:o + len(d)] = d; p.vaos.append((o + len(d), k[1]))
        else:
            if junto and len(p.b) & 255: v = (len(p.b), len(p.b) + 255 & ~255); p.vaos.append(v); p.b += bytes(v[1] - v[0])
            o = len(p.b); p.b += d
        p.tem[h] = o; return o
for n in sorted(ef, key=lambda n: (-len(som[ef[n][0]]), ef[n][0], n)):
    a, b = ef[n][:2]; k = next((i for i, p in enumerate(pecas) if som[a] and a in p.tem), None)
    if k is None: k = next((i for i, p in enumerate(pecas) if len(p.b) + len(som[a]) + len(lin[b]) + 256 <= teto(i)), None)
    if k is None: pecas.append(Peca()); k = len(pecas) - 1
    o = pecas[k].poe(a, som[a], True); lugar[n] = (k, o >> 8, a, b)
for n in sorted(ef, key=lambda n: (-len(lin[ef[n][1]]), n)): k, o, a, b = lugar[n]; lugar[n] = (k, o, pecas[k].poe(b, lin[b], False))
pecas = [cheio(bytes(p.b)) for p in pecas]; assert len(pecas) < 256, len(pecas)
for n, (k, o, c) in lugar.items():
    e = ef[n]; f = 64 if e[4] & 128 else 16 if e[4] else 32; assert pecas[k][o << 8:(o << 8) + len(som[e[0]])] == som[e[0]] and pecas[k][c:c + len(lin[e[1]])] == lin[e[1]], n
for f in R.glob("res/efeitos_*.bin"): f.unlink()
for k, p in enumerate(pecas): grava(R / f"res/efeitos_{k}.bin", p)
# ---------- a parte fixa e as listas
grava(R / "res/som_comum.bin", bc or bytes(256)); grava(R / "res/timbres.bin", (D / "musicas/timbres.bin").read_bytes())
ordem = sorted(ef); ind = [255 + 256 * 255] * 512
for i, n in enumerate(ordem): ind[n] = i
c = "// gerado por ferramentas/som_banco.py: em que peca e em que lugar dela (em blocos de 256) esta cada musica e cada efeito\n#include \"cartucho.h\"\n"
c += "typedef struct {u8 peca, sons; u16 partitura, tabela, curta, fim, volta;} Musica;            // tabela: em quatros bytes; curta: a que nao repete, quadros ate acabar; fim e volta: quadros da partitura (iguais: nao volta)\n"
c += "typedef struct {u8 peca, meia; u16 onde, comeco, volta, quadros; u32 chip;} Efeito;   // meia: bit 0 = meio tamanho; bits 1 a 6 = quadros de espera antes do som gravado; bit 7 = gravacao inteira, de 8 bits; comeco e volta em 64 amostras; chip: as linhas do chip, em bytes do comeco da peca\n"
c += f"#define N_MUSICAS 82\n#define N_FAIXAS {max(P)}      // da 83 em diante: arranjos que o roteiro pede por outra ordem (toca_musica_b, ramo_musica)\nstatic const u32 peca_musica[] = {{" + ", ".join(f"ROM_MUSICAS_{k}" for k in range(len(G))) + "};\nstatic const u32 peca_efeito[] = {" + ", ".join(f"ROM_EFEITOS_{k}" for k in range(len(pecas))) + "};\n"
c += "static const Musica musicas[] = {" + ", ".join("{%d, %d, %d, %d, %d, %d, %d}" % (musicas[n][0], musicas[n][3], musicas[n][1], musicas[n][2], musicas[n][4], *anda[n]) for n in sorted(P)) + "};\n"
c += "static const u16 efeito_ind[512] = {" + ",".join(map(str, ind)) + "};\nstatic const Efeito efeitos[] = {" + ", ".join("{%d, %d, %d, %d, %d, %d, %d}" % (lugar[n][0], ef[n][4] | esp[n] << 1, lugar[n][1], ef[n][2], ef[n][3], ef[n][5], lugar[n][2]) for n in ordem) + "};\n"
grava(R / "src/lista_som.h", c.encode()); grava(R / "res/som.res", b'BIN som_comum "som_comum.bin" 256 256\nBIN som_timbres "timbres.bin" 32768 256\n')
print("som: %d musicas em %d pecas, %d KB (sem copias seriam %d) + %d comuns + %d de timbres | %d efeitos em %d pecas, %d KB (linhas do chip: %d)" % (len(musicas), len(G), total >> 10, sum(tam.values()) + sum(map(len, P.values())) >> 10, len(bc) >> 10, (R / "res/timbres.bin").stat().st_size >> 10, len(ef), len(pecas), sum(map(len, pecas)) >> 10, sum(len(linhas(e["chip"] or [])) for e in E.values()) >> 10),
      "| curtas", {n: q for n, q in ult.items() if q})
