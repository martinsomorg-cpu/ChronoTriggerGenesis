"""Letras e largura (pixels) de cada nome de lugar, com as larguras da ROM (C2:60E6)."""
from rom import ROM,fala,nomes_herois
ORD="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!?/“”:&()'.,=-+%♫ ♥…∞#"
N=dict(zip(["CRO","MAR","LUC","ROB","FRO","AYL","MAG","SIL"],nomes_herois()))
def letras(k):
    t=fala(0x6F400,k)
    for a,b in N.items(): t=t.replace("<"+a+">",b)
    return len(t),sum(ROM[0x260E6+ORD.index(z)] or 4 for z in t)
