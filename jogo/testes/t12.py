import sys; sys.path.insert(0,'ferramentas')
from pula import *
ate_o_quarto(); M=simb['mem']; G=simb['grupo']
poke8(G+1,1); poke8(M,8)
entra(8,8,11); fs=[]
def espera_falas(n=1500,tecla='A'):
    for i in range(n):
        f=var('fala_estado',u8)
        if f: roda(1,tecla) if i%10==0 else roda(1)
        elif not var('explora',u8) and i%60==59: roda(1,'START')
        else: roda(1)
        if i%150==0: fs.append(foto())
        if not f and var('explora',u8) and i>60: return
for k in range(1500):
    f=var('fala_estado',u8); roda(1,'A') if (f and k%10==0) else roda(1)
    if u8(M+0x210)==1 and not f: break
print(estado(),'L8',u8(M+0x210))
O=simb['obj']; T=var('tam_obj'); lx,ly=s16(O+13*T)>>4,s16(O+13*T+2)>>4; print('lucca',lx,ly)
print(vai(lx,ly+18),estado()); roda(6,'UP'); roda(2,'A'); espera_falas(3000)
print(estado(),'mem0',u8(M))
print(vai(72,120))
for i in range(60): roda(1,'UP')
for t in range(8):
    espera_falas(1500); print(t,estado(),'mem0',u8(M),'grupo',[u8(G+k) for k in range(3)],flush=True)
    if var('cena_atual')!=8: break
print(estado(),'mem0',u8(M),'grupo',[u8(G+k) for k in range(3)])

def pos(k): return s16(O+k*T)>>4, s16(O+k*T+2)>>4
def fala_com(k):
    a,b=pos(k)
    for dx,dy,d in ((0,16,'UP'),(0,-16,'DOWN'),(-16,0,'RIGHT'),(16,0,'LEFT')):
        if vai(a+dx,b+dy): break
    print('vai a',k,(a,b),onde(),d); roda(6,d); roda(2,'A'); espera_falas(4000)
    print(' ->',estado(),'mem0',u8(M),'itens',u8(simb['item_num']),u8(simb['item_qtd']),flush=True)
print('sai do telepod',[vai(*q) for q in ((168,133),(168,158),(136,165))],onde())       # por baixo da Lucca, que fica em (147,131), igual ao SNES
for passo in ('m14','o11','m13','pod'):
    if var('cena_atual')!=8: break
    if passo=='pod':
        print(vai(72,120)); [roda(1,'UP') for i in range(60)]; espera_falas(4000); print(' pod ->',estado(),'mem0',u8(M))
    else: fala_com(int(passo[1:]))
roda(300); print('fim',estado(),'mem0',u8(M)); fs.append(foto())
folha(fs[-30:],'out/z12.png',10,1)
