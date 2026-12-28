"""Depois de igual_prova.py: quantas vezes o chao (linhas 0 a 159) mudou de imagem em cada lado, e o desencontro de cada imagem.  python ritmo_prova.py CENA"""
import sys,numpy as np
A,B=(np.load(f"../modo7/out/n6/ip_{l}_{sys.argv[1]}.npz")["p"][:,:80] for l in "ab")
m=lambda p:(p[1:]!=p[:-1]).any((1,2)).sum(); print("mudancas do chao: antes",m(A),"agora",m(B)); D=[]
for i in range(60,len(A)-6,7): e=[(int((A[i]!=B[i+o]).sum()),abs(o),o) for o in range(-4,5)]; D.append(min(e))
D=np.array(D); print("imagem igual a menos de 1%:",round(float((D[:,0]<102).mean()),3),"desencontro",{int(o):int((D[:,2]==o).sum()) for o in np.unique(D[:,2])})
