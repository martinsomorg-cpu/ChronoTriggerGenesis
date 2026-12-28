"""As cores das ondas do relogio com os tons do Mega que o resto do jogo usa (nao lineares) -> modo7/dados/relogio_cores_jogo.s.  O calculo e o de ferramentas/relogio.py; muda so a tabela de tons."""
import sys, os; F = "../modo7/ferramentas/"; sys.path.insert(0, F); sys.argv = ["x"]
s = open(F + "relogio.py", encoding="utf8").read(); a = s.index("onde_, lugar = fios()"); b = s.index("# blocos de sprite"); s = s[:a] + s[a:b].replace("onde_, lugar = fios()", "")
def t(x, y):
    global s; assert s.count(x) >= 1, x; s = s.replace(x, y)
t("NV = np.array([0, 16, 32, 48.5, 66.5, 83.5, 98, 115])", "NV = np.array([0, 27, 49, 71, 87, 103, 119, 130])"); t("O = np.floor(alvo / 16.4).astype(int) + PASSOS", "O = np.searchsorted(NV, alvo, 'right') - 1 + PASSOS"); t("115 / max(c.max(), 1)", "130 / max(c.max(), 1)"); t("** .7, 115)", "** .7, 130)")
i = s.index("cs = [q for k in range(36"); s = s[:i] + '''
import itertools
O3 = np.array(list(itertools.product(range(8), repeat=3))); V3 = NV[O3]; I3, J3 = np.triu_indices(512); ok3 = np.abs(O3[I3] - O3[J3]).max(1) <= 2; I3, J3 = I3[ok3], J3[ok3]; ME = (V3[I3] + V3[J3]) / 2
DY = np.abs((V3[I3] - V3[J3]) @ Yl); OP = np.minimum(np.maximum(V3[I3] - V3[J3], 0).sum(1), np.maximum(V3[J3] - V3[I3], 0).sum(1)); MT = ME - ME.mean(1, keepdims=True)
def dupla(al):      # par quase igual: a trama de duas cores aparecia (vermelho e verde lado a lado)
    e = (np.array([1.2, 1.6, 1.]) * (ME - al) ** 2).sum(1) + 9 * DY ** 2 + 9 * OP ** 2 + ((MT - (al - al.mean())) ** 2).sum(1); k = int(e.argmin()); return sorted((O3[I3[k]].tolist(), O3[J3[k]].tolist()), key=lambda q: np.dot(q, Yl))
def alvo_(k, a, b): return np.minimum((cor[k][a+1:b+1] * hist[a:b, None]).sum(0) / hist[a:b].sum() * 255 / 31, 130)
''' + s[i:]
exec(s); (D/"relogio_cores_jogo.s").write_text(W("relogio_cores", [len(cs) // 16] + cs)); print(len(cs) // 16, "tabelas")
