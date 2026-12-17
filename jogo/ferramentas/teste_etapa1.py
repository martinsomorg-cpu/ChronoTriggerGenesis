"""Joga a etapa 1 inteira e depois anda ao acaso, conferindo travas e velocidade.
Uso: python ferramentas/teste_etapa1.py [imagem.png]"""
import random, sys
from testar import *
from PIL import ImageDraw

ate_o_quarto()
A=simb['obj'];TAM=var('tam_obj');fs=[];MUNDO=0x1F0
QUEM={2:(1,8,9),1:(2,15,9)}                 # objetos do roteiro: Hero1, mae, gato
def at(i=0):
    if var('cena_atual')==MUNDO: return var('mundo_x'),var('mundo_y')
    p=A+QUEM[var('cena_atual')][i]*TAM;return s16(p)>>4,s16(p+2)>>4
def mostra(t): fs.append((foto(),t));print(t,'| cena',var('cena_atual'),'hero1',at(0),'mae',at(1),'gato',at(2),'atrasos',var('atrasos'),'pior',var('pior_linha'))
def espera(c,m=3000,aperta=True):
    for n in range(m):
        if c(): return n
        if aperta and var('fala_estado',u8)==4: roda(1,'A');roda(2)
        elif aperta and n%120==119: roda(1,'START')      # sai da tela do nome
        else: roda(1)
    foto().save('out/travou.png');raise SystemExit('travou esperando; %s fala %d explora %d mae pc %d'%(at(0),var('fala_estado',u8),var('explora',u8),u16(A+QUEM[var('cena_atual')][1]*TAM+36)))
def vai(x,y,m=400,corre=False):
    c0=var('cena_atual')
    for n in range(m):
        px,py=at(0);f=int(corre);b=(['LEFT'] if px>x+f else ['RIGHT'] if px<x-f else [])+(['UP'] if py>y+f else ['DOWN'] if py<y-f else [])
        if not b or var('cena_atual')!=c0 or not var('explora',u8): return n
        roda(1,*b,*(['B'] if corre else []))
    mostra('NAO CHEGOU em %d,%d'%(x,y));return None
espera(lambda:var('explora',u8));roda(80)
a=at(0);roda(1);vai(392,120);roda(40,'UP');roda(4);c=var('estado',u8);roda(1,'A');roda(30);mostra('cortina %d->%d'%(c,var('estado',u8)))
vai(320,143);vai(320,190);mostra('topo da escada')
roda(70,'RIGHT');mostra('escada so com direita');
espera(lambda:var('cena_atual')==1 ,200,False) if var('cena_atual')==2 and not vai(376,230,120) is None else 0
roda(30);mostra('casa')
roda(20,'DOWN');mostra('mae chama');
for k in range(7):
    espera(lambda:var('fala_estado',u8)==4,600,False);mostra('fala %d'%k);roda(1,'A');roda(14)
    if k==1: roda(120);mostra('nome da Hero3');roda(1,'A');roda(20);roda(1,'START');roda(150)      # troca o L por A
    if var('explora',u8): break
for k in range(8): roda(60);mostra('mae anda %d'%k)
espera(lambda:at(1)[1]<=88,1500,False);roda(30)
vai(200,180);vai(104,180);vai(104,104);roda(20,'UP');roda(20,'LEFT');roda(1);mostra('perto da mae');roda(1,'A');
espera(lambda:var('fala_estado',u8)==4,900,False);mostra('mesada');roda(1,'A');roda(200);mostra('mesada 2');espera(lambda:var('fala_estado',u8)==0);roda(5);assert var('ouro',u32)==600,var('ouro',u32)
roda(60);roda(1,'A');espera(lambda:var('fala_estado',u8)==4,900,False);mostra('de novo');espera(lambda:var('fala_estado',u8)==0)
vai(104,180,corre=True);vai(200,180,corre=True);mostra('correndo');vai(200,112);
vai(190,90);n=vai(150,60);mostra('subindo');roda(40);mostra('quarto de novo')
vai(320,230);vai(320,143);vai(400,143);roda(10,'RIGHT');roda(1,'A');roda(120);mostra('cama');roda(1,'DOWN');roda(8);roda(1,'A');roda(60);assert var('explora',u8) and at(0)==(400,143)
roda(1,'A');roda(120);roda(1,'A');roda(60);espera(lambda:var('cena_atual')==1 and var('explora',u8),900,False);roda(60);mostra('acordou')
vai(200,112);vai(190,90);vai(150,60);roda(60)
vai(320,190);vai(376,230);roda(40);vai(200,180);vai(176,180);vai(176,214);roda(200);mostra('mapa')
assert var('cena_atual')==MUNDO and at()==(440,280),at()
roda(8,'UP');roda(40);mostra('nome do lugar');assert at()==(440,272);roda(3,'A');roda(150);mostra('entrou de novo')
assert var('cena_atual')==1 and at(0)[0]==176
roda(40,'DOWN');roda(200);assert var('cena_atual')==MUNDO
for b,n in (('LEFT',32),('UP',8),('LEFT',8)): roda(n,b);roda(4)
mostra('mapa 2')
from mundo_rom import Mundo
mapa=Mundo(0);no_mapa=seguidas=0
def solto():        # o Hero1 precisa conseguir sair do lugar em alguma direcao
    for b in ('LEFT','RIGHT','UP','DOWN'):
        a=at(0);c=var('cena_atual');roda(6,b)
        if at(0)!=a or var('cena_atual')!=c or var('fala_estado',u8): return True
    return False
random.seed(7);visto=set();trocas=0;c0=2
for k in range(1500):
    if var('cena_atual')!=MUNDO: espera(lambda:not var('fala_estado',u8) and var('explora',u8),4000)
    no_mapa+=var('cena_atual')==MUNDO
    roda(random.randint(4,60),*random.choice([('LEFT',),('RIGHT',),('UP',),('DOWN',),('LEFT','UP'),('LEFT','DOWN'),('RIGHT','UP'),('RIGHT','DOWN')]),*random.choice([(),('B',)]))
    if random.random()<.2: roda(1);roda(1,'A');roda(2)
    c=var('cena_atual');trocas+=c!=c0;c0=c;x,y=at(0);visto.add((c,int(x)//16,int(y)//16))
    if c==MUNDO:                                # 25 voltas a toa no mapa, depois anda ate a porta da casa e entra
        seguidas+=1
        if seguidas==25:
            roda(30);seguidas=0
            for d in mapa.caminho((at()[0]//8,at()[1]//8),(55,34)): roda(8,{(0,-1):'UP',(0,1):'DOWN',(-1,0):'LEFT',(1,0):'RIGHT'}[d])
            assert at()==(440,272),at()
            roda(10);roda(3,'A');roda(150);assert var('cena_atual')==1
        continue
    assert var('saindo',u8) or ((304<=x<512 and 80<=y<240) if c==2 else (16<=x<240 and 48<=y<224)),('fora do comodo',c,x,y)
    if k%10==0: assert var('fala_estado',u8) or not var('explora',u8) or solto(),('preso',c,x,y)
print('andar ao acaso: ok | blocos visitados',len(visto),'| trocas de comodo',trocas,'| no mapa',no_mapa,'| quadros atrasados',var('atrasos'),'| pior quadro',round(var('pior_linha')/2.62),'% do tempo')
assert var('atrasos')==0
if len(sys.argv)>1:
    W=Image.new('RGB',(256*6,224*((len(fs)+5)//6)))
    for k,(f,t) in enumerate(fs): ImageDraw.Draw(f).text((4,2),t,fill=(255,255,0));W.paste(f,((k%6)*256,(k//6)*224))
    W.save(sys.argv[1])
