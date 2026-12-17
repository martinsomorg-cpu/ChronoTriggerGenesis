import sys,numpy as np
sys.path.insert(0,"ferramentas"); from comparar_som import mega,filtro
import os
arq,saida,seg=sys.argv[1:4]
np.save(saida,filtro(mega(int(sys.argv[4]) if len(sys.argv)>4 else 6,float(seg),arq)))
