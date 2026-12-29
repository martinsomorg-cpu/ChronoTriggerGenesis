# Guia técnico: como cada peça foi construída

*In English: [TECHNICAL_GUIDE.md](TECHNICAL_GUIDE.md)*

O [COMO_FUNCIONA.md](COMO_FUNCIONA.md) conta a história em palavras simples. Este guia é a outra metade: as fórmulas, os formatos dos dados, os orçamentos em ciclos e os erros, com detalhe suficiente para você fazer o mesmo no **seu próprio projeto**, com outro jogo ou sem jogo nenhum.

Ele começa pelo **Mode 7 num Mega Drive sem chip extra**, que é o que mais perguntam, e há um [exemplo pequeno que você monta e dirige](examples/turning_floor/), sem nada do jogo dentro.

**Como ler**

- Números que começam com `0x` e endereços estão em hexadecimal. "Linha" é uma linha da TV; "imagem" é uma tela inteira da TV (60 por segundo).
- *Em teoria* quer dizer somado a partir dos tempos de instrução do manual do 68000. *Medido* quer dizer lido dentro de um emulador (Genesis Plus GX, e BlastEm onde estiver escrito). Nada aqui foi medido num console de verdade.
- Os nomes no código estão em português.

## Conteúdo

1. [Mode 7 sem Mode 7](#1-mode-7-sem-mode-7)
   - [O que o SNES faz](#11-o-que-o-snes-faz) · [O que o Mega Drive oferece](#12-o-que-o-mega-drive-oferece) · [Que motor para que cena](#13-que-motor-para-que-cena)
   - [Motor A: um chão que gira](#14-motor-a-um-chão-que-gira) · [Motor B: uma pista que não gira, a 60](#15-motor-b-uma-pista-que-não-gira-a-60) · [Motor C: um objeto solto](#16-motor-c-um-objeto-solto-que-gira-e-cresce) · [Motor D: os túneis](#17-motor-d-os-túneis-do-tempo) · [O mapa visto de cima](#18-o-mapa-do-mundo-em-perspectiva)
   - [De onde vem a câmera](#19-de-onde-vem-a-câmera) · [Use no seu projeto](#110-use-no-seu-projeto) · [O que não funcionou](#111-o-que-não-funcionou-e-o-que-ainda-é-diferente)
2. [Traduzir o programa de um jogo de SNES](#2-traduzir-o-programa-de-um-jogo-de-snes)
3. [Cenários e cores](#3-cenários-e-cores)
4. [Manter 60 imagens por segundo](#4-manter-60-imagens-por-segundo)
5. [Som](#5-som)
6. [Mais de 4 MB](#6-mais-de-4-mb)
7. [Juízes: como saber que está certo](#7-juízes-como-saber-que-está-certo)

---

## 1. Mode 7 sem Mode 7

### 1.1 O que o SNES faz

No Mode 7, o chip de vídeo tem uma imagem plana de 1024 × 1024 pontos. Para cada ponto da tela, ele calcula que ponto da imagem mostrar, com quatro números (uma matriz) e um centro:

```
x na imagem = A·(x da tela − cx) + B·(y da tela − cy) + cx
y na imagem = C·(x da tela − cx) + D·(y da tela − cy) + cy
```

Com `A = D = S·cos` e `B = −C = S·sen`, a imagem gira e estica. `S` é a **escala**: quantos pontos da imagem passam para cada ponto da tela (o SNES escreve com 256 = 1).

Só isso dá uma folha plana. O chão aparece quando o programa **troca os quatro números em cada linha** da TV: perto do horizonte `S` é grande (cabe muito chão numa linha), perto dos pés é pequeno. O chip faz a conta de cada ponto de graça. O processador principal só prepara uma tabela com uma matriz por linha.

### 1.2 O que o Mega Drive oferece

O chip de vídeo do Mega Drive não tem nada disso. O que ele tem:

| O quê | Como usamos |
| --- | --- |
| Rolagem horizontal **por linha** | desloca cada linha sozinha, sem desenhar de novo |
| Rolagem vertical que pode mudar **no meio da imagem** | repete uma linha: calcula uma, mostra duas ou três |
| Interrupção no fim da linha que você escolher (H-int) | o momento de fazer essa troca |
| Cópia rápida da RAM para o vídeo (DMA), boa só no intervalo entre duas imagens | leva o desenho pronto |
| Modo de sombra | tons escuros que não gastam cores |

E o orçamento, num console de 60 imagens por segundo, com a tela de 256 pontos de largura:

- O 68000 tem uns **128.000 ciclos** por imagem (262 linhas de 488 ciclos).
- No intervalo entre as imagens, o DMA manda uns **167 bytes por linha**, e o intervalo tem 38 linhas: uns 6 KB no máximo, com o processador parado enquanto copia.
- Um chão de 256 × 168 pontos tem 43.008 pontos. Sobram **3 ciclos por ponto** para fazer isso a 60. A instrução mais rápida do 68000 leva 4.

Ou seja: um chão inteiro, ponto a ponto, 60 vezes por segundo, não existe nesta máquina. Tudo o que vem abaixo é sobre escolher o que ceder, cena por cena.

### 1.3 Que motor para que cena

| Cena | O que se mexe nela | Motor | Imagens novas por segundo (medido) |
| --- | --- | --- | --- |
| Corrida de motos, na reta | a pista só corre de lado; a câmera inclina | **B**, linhas que dão a volta em anel | 60 |
| Largada da corrida | a câmera gira | **A**, chão desenhado por programa | 14,4 |
| Volta da vitória | a câmera gira e sobe | **A** | 16,5 |
| Lavos no subsolo | gira, com névoa | **A** | 18,9 |
| Finais, voos sobre a terra | gira, com qualquer perspectiva | **A** | 19,9 a 20 |
| Casco de Lavos no espaço | uma coisa só, que gira e cresce | **C**, objeto solto | 60 |
| Túneis do tempo | faixas de luz em perspectiva | **D**, só rolagem | 60 |
| Relógio da Epoch | um fundo que ondula | desenho próprio, 112 fileiras de 2 linhas | 18,7 |
| Mapa de 1000 d.C. visto de cima | gira e se afasta | uma versão mais simples do A | só muda quando a câmera anda |

"Imagens novas" vale só para o chão. Em todas elas o céu, as motos, as letras e os ponteiros continuam andando a 60.

> A primeira regra que aprendemos: **olhe o que a cena faz de verdade antes de escrever um motor.** A corrida parece a mais difícil. Mas em quase toda ela a câmera não gira, e um chão que não gira se faz quase sem conta.

### 1.4 Motor A: um chão que gira

Arquivos: [`m7_giro.c`](jogo/src/m7/m7_giro.c) e [`m7_giro_a.s`](jogo/src/m7/m7_giro_a.s) (no console), [`giro_tex.py`](modo7/ferramentas/giro_tex.py) (no PC).

![O que a fórmula dá e o que o Mega Drive mostra](examples/turning_floor/formula.png)

*À esquerda, a fórmula abaixo calculada num PC. À direita, a mesma câmera no Mega Drive, no exemplo deste repositório.*

#### A câmera

É a câmera do jogo de SNES: escala `K` (até 255), ângulo (1024 = uma volta), linha do horizonte `H`, o ponto do chão para onde ela olha `(x, y)`, e `h`, a distância desse ponto até o pé da tela. Esta é a matemática inteira, em Python que roda:

```python
import numpy as np

def chao(T, K, h, angulo, H, x, y, q0=24):
    """T: uma imagem de 512 x 512. Devolve as linhas da tela, do horizonte para baixo."""
    a = angulo * np.pi / 512; s, c = np.sin(a), np.cos(a); P = 223 + q0 - H
    sx = np.arange(256) - 128; saida = []
    for r in range(224 - H):                        # r = linhas abaixo do horizonte
        S = K * 255 / (r + q0)                      # escala desta linha, 256 = um para um
        m = K * 4080 * (1 - P / (r + q0)) / 4096    # distancia ate a linha de baixo (negativo = a frente)
        u = x - (h + m) * s - sx * S / 256 * c      # um passo para a direita anda (-cos, +sen) no chao
        v = y - (h + m) * c + sx * S / 256 * s
        saida.append(T[np.floor(v).astype(int) % 512, np.floor(u).astype(int) % 512])
    return np.array(saida)
```

`q0` é a força da perspectiva: com 24, a linha do horizonte fica com escala de uns 10 × `K`/256 e a de baixo, com `H` = 56, uns 1,3 × `K`/256. O programa da corrida no SNES usa a mesma divisão, `K·255 / (linha + 24)`; nós a lemos na ROM e a comparamos com a matriz de cada linha num emulador.

Duas coisas nesse código valem para tudo o que vem depois:

1. **Dentro de uma linha, o passo nunca muda.** Cada linha do chão é uma caminhada reta pela imagem, sempre com o mesmo `(−S·cos, S·sen)`.
2. **Todas as linhas andam na mesma direção.** Só mudam o tamanho do passo e o ponto de partida.

#### Primeira economia: menos pontos

O motor desenha **128 pontos por fileira** (cada um com dois pontos de largura) e **64 fileiras** em vez de 168 linhas. Cada fileira aparece por 2 linhas na parte de cima (24 fileiras) e 3 na de baixo (40 fileiras): 24 × 2 + 40 × 3 = 168. São 8.192 pontos por imagem em vez de 43.008.

Por que pares de pontos? No Mega Drive, um byte guarda **dois pontos vizinhos** (4 bits de cor cada um). Se um ponto do chão é um byte, copiá-lo é uma instrução só, sem deslocar nem juntar bits.

#### Segunda economia: um programa que se escreve sozinho

O jeito clássico de andar por uma imagem com um passo inclinado é somar duas frações e refazer um endereço a cada ponto. Este é o laço do nosso mapa do mundo em perspectiva, e é um bom laço:

```
move.w  d0,d4            |  4   U
move.b  d1,d4            |  4   V
move.b  (a0,d4.w),(a1)+  | 18   le a imagem, escreve na tela
add.l   d2,d0            |  8   proximo U, e a fracao de V
addx.b  d3,d1            |  4   proximo V
                         | 38 ciclos por ponto
```

Mas lembre: dentro de uma linha o passo nunca muda, e linhas próximas têm quase o mesmo passo. O caminho é o mesmo; só o ponto de partida é outro. Em vez de calcular o caminho a cada ponto, o motor **escreve o caminho dentro das instruções**:

```
move.b  12(a1),(a2)+     | 16
move.b  525(a1),(a2)+    | 16
move.b  781(a1),(a2)+    | 16
move.b  1294(a1),(a2)+   | 16
lea     28(a2),a2        |  8   pula para o bloco de 8 x 8 seguinte
...
rts
```

`a1` é o meio da fileira na imagem. Os números 12, 525, 781... dizem a que distância dali está cada ponto. São **18 ciclos por ponto**, menos da metade, e os números só são reescritos quando o passo muda.

Esse programa mora na RAM (`giro_codigo`, 161 palavras): 16 blocos × (4 `move.b` + 1 `lea`) + `rts`. Ele desenha **meia** fileira, 64 pontos, e é chamado duas vezes. O caminho da borda esquerda até o meio é igual ao do meio até a borda direita, então os mesmos números servem às duas metades:

```
sub.w   d2,a1            | d2 = quanto a imagem anda em meia tela
jsr     giro_codigo      | metade esquerda
add.w   d2,a1
jsr     giro_codigo      | metade direita
```

#### De onde vêm os números: um raio por imagem

No começo de cada imagem, o motor anda **uma vez** na direção da câmera, em passos bem pequenos (meio ponto da imagem), e anota onde está. É o raio, `giro_r[j]` = `(V << 8) + U` depois de `j` meios pontos:

```
move.w  d6,(a0)+         | anota a posicao
add.w   d3,d1            | fracao de V
bcc.s   1f
add.w   d5,d6            |   uma fileira abaixo: +256 (ou -256)
1:
add.w   d2,d0            | fracao de U
addx.w  d7,d6            |   d7 = 0: soma so o que transbordou
```

É o velho algoritmo de traçar retas, andando por uma imagem. As duas frações começam em `0x8000`, a metade, para arredondar para o ponto mais próximo. Quando começavam em 0, as duas metades da tela se afastavam uma da outra e o chão ganhava um bico no meio.

Agora, numa fileira de escala `S`, o ponto número `k` precisa da entrada `k·S` desse raio. Preencher o programa é copiar números do raio para as instruções:

```
move.w  2j(a0),d(a3)     | 20 ciclos: entrada j do raio -> numero da instrucao em d
```

E qual `j`? Depende só da escala. Por isso o PC prepara **61 cópias prontas** desse código de preencher (`giro_variantes`), uma para cada passo inteiro, de 6 a 66 meios pontos a cada 16 pontos da fileira. Cada cópia preenche 16 pontos e tem 102 bytes. O motor escolhe a cópia `n` ou `n+1` para cada um dos 4 pedaços da meia fileira, com um acumulador que decide quando usar a maior, e assim consegue as escalas do meio do caminho.

#### Terceira economia: fileiras que dividem o passo

Preencher o programa custa 64 × 20 = 1.280 ciclos, mais da metade de desenhar uma fileira. Perto dos pés, a escala muda pouco de uma fileira para a outra. Então fileiras vizinhas **dividem** o mesmo preenchimento: 20 grupos de 2 fileiras e 8 grupos de 3. São 28 preenchimentos em vez de 64, e o erro na borda da tela fica abaixo de um ponto. Na corrida, que tem 72 fileiras, o PC escolhe os grupos sozinho: junta fileiras enquanto o erro na borda for de no máximo 6 pontos.

#### A espiral: uma imagem sem beiradas

O chão da corrida se repete. Quando a caminhada sai pela direita da imagem, tem de entrar pela esquerda. Conferir isso a cada ponto estragaria tudo.

A imagem é guardada de modo que **a fileira `v` começa onde a `v−1` acaba**. O endereço é `256·v + u`, e ninguém corta o `u`: se ele passa de 255, cai na fileira seguinte da memória, e essa fileira começa exatamente com os pontos certos, porque o PC guardou a imagem inclinada. Andar 256 pontos para o lado é o mesmo que descer uma fileira, e a conta da câmera desconta essa inclinação. A volta na horizontal não custa nada.

Na vertical, só o meio da fileira é trazido de volta para dentro da imagem, com um AND. Cada metade da fileira anda então para um lado só, para cima ou para baixo. A que desce encontra algumas fileiras a mais guardadas depois do fim. A que sobe, quando está perto demais do começo, parte de uma volta inteira adiante, onde o desenho é o mesmo (`pula`, no assembly).

#### Três tamanhos da imagem

Longe, um passo pode saltar 8 pontos, e saltar pontos faz o chão cintilar. Por isso a imagem é guardada em 1/2, 1/4 e 1/8 do tamanho, e cada grupo de fileiras usa a primeira que serve (escala até 512, até 1024, e daí para cima). É também o que mantém as cópias entre 6 e 66.

Uma imagem de 512 × 512 ocupa 64 + 16 + 8 KB (a menor é guardada duas vezes, lado a lado), mais as fileiras de sobra. A do exemplo tem 191 KB: a câmera dele olha para todos os lados, uma fileira pode andar até 130 fileiras para cima ou para baixo, e essas também são guardadas. No jogo, o PC calcula todas as vistas que a câmera de cada cena vai ter e guarda **só as fileiras que alguma vista lê**.

#### Mostrar uma fileira por duas ou três linhas

O desenho na memória de vídeo tem 64 fileiras. A tela precisa de 168 linhas. A rolagem vertical diz que linha do desenho aparece em cada linha da TV; então, para repetir uma fileira, ela volta uma linha no momento certo. Quem faz isso é a interrupção de linha. É só isto:

```
giro_hint_r:
    move.w  (a6)+,(a5)      | quantas linhas ate a proxima
    move.l  a4,(a5)         | "vou escrever a rolagem vertical"
    move.w  (a6)+,-4(a5)    | o valor novo
    rte
```

Quatro instruções, porque a rotina que desenha **abriu mão de três registradores** (`a4`, `a5`, `a6`) e os deixa prontos para a interrupção. Nada para guardar, nada para carregar. Quando outro código está rodando, entra no lugar uma versão mais lenta. Numa divisão de 64 fileiras são umas 104 dessas por imagem da TV. A 116 ciclos cada, já com a entrada da interrupção, dá 12.000 ciclos.

Um detalhe que custa uma tarde: o chip só obedece a um valor novo do contador **uma interrupção depois**. Por isso a tabela sempre leva a contagem de duas trocas adiante, e a primeira interrupção da tela só arma a seguinte.

#### Duas imagens, uma troca

Enquanto uma imagem está na tela, a seguinte vai para outro lugar da memória de vídeo, uma fatia em cada intervalo: 3 fatias de até 2.816 bytes (uma imagem tem 8.192). É por isso que o limite é de 20 imagens por segundo: 60 ÷ 3.

Para trocar, nenhum mapa é reescrito. O plano B tem 64 blocos de largura, o dobro da tela, e guarda **as duas imagens lado a lado**. Há duas tabelas completas de rolagem horizontal, em `D800` e `DC00`: a primeira mostra a imagem da esquerda e a segunda está deslocada 256 pontos. Trocar é escrever **um registrador** (`0x8D`, o endereço da tabela). Os sprites da imagem nova vão no mesmo intervalo, e assim um sprite no chão nunca escorrega.

#### Cores: um ponto que é um par

Cada byte da imagem é um par de cores, e quem escolhe é o PC. Com 15 cores há 120 pares diferentes. A paleta é escolhida já sabendo que cada ponto será um par: o custo olha a média dos dois, castiga pares de brilho muito diferente e dá mais peso ao tom do que ao brilho, porque uma estrada marrom que fica cinza é pior do que uma um pouco mais escura.

A tabela de rolagem também desloca as linhas ímpares em um ponto. Assim os pares não viram listras em pé: viram um xadrez bem fino.

Na corrida, o chão usa o **modo de sombra**, e isso tem uma história. Nós misturávamos duas cores distantes em xadrez para imitar as que faltavam. O nosso juiz de imagem comparava médias de quadrados e aprovava tudo. Uma pessoa olhou uma vez e detestou. O modo de sombra dá o dobro de tons escuros, pontos vizinhos podem ter quase a mesma cor, e o xadrez caiu de 8,3% dos quadradinhos de 8 × 8 da imagem para 0,27%. O preço: na sombra não existe branco. A solução é uma regra do chip de vídeo: no modo de sombra, a cor 14 de um sprite (nas paletas 0 a 2) aparece sempre com o brilho normal. O branco da imagem é a cor 14. Em volta de cada mancha branca, o motor põe sprites que são **cópias do próprio chão**: tudo continua igual, menos o branco, que acende.

#### A conta

Para uma imagem do chão (64 fileiras, 28 grupos):

| Parte | Ciclos, em teoria |
| --- | --- |
| 64 fileiras: 2.376 para desenhar cada uma, uns 370 para achar o meio dela (duas multiplicações) | 176.000 |
| 28 preenchimentos do programa | 53.000 |
| o raio (272 passos) | 8.000 |
| interrupções de linha durante 3 imagens da TV | 36.000 |
| processador parado pelas cópias | 25.000 |
| **Total** | **298.000, ou 611 linhas** |

No exemplo, uma imagem leva de **626 a 636 linhas** (medido), das 786 linhas de três imagens da TV. O resto sobra para o jogo.

### 1.5 Motor B: uma pista que não gira, a 60

Arquivos: [`m7.c`](jogo/src/m7/m7.c), [`m7_anel.s`](jogo/src/m7/m7_anel.s), [`pista.py`](modo7/ferramentas/pista.py).

Na reta, a câmera só vai para a frente, e "para a frente", nesta corrida, é de lado na imagem. Cada linha da tela mostra sempre **a mesma fileira da imagem, sempre na mesma escala**. Só muda a posição, mais rápido embaixo e mais devagar no horizonte.

Então cada linha pode estar pronta no cartucho, **já esticada** para a distância dela. O PC faz isso com a fórmula do SNES (na corrida, `K = 96 + H − 56`, então a câmera também se afasta quando o horizonte desce). As 28 linhas mais perto do horizonte também escurecem, um degrau a cada 2 linhas, como no SNES. Uma volta da pista, 512 pontos da imagem, vira `512 · 256 / S` pontos naquela linha, arredondados para um múltiplo de 8.

Na tela, o desenho tem 256 pontos de largura e se repete: o que sai de um lado entra pelo outro. Cada linha é um **anel** de 256 pontos com a sua própria rolagem horizontal. Quando a pista anda 5 pontos naquela linha:

1. a rolagem da linha muda em 5;
2. os pontos que saíram da tela são o lugar onde os novos vão aparecer, e só esses são escritos: 8 pontos são 4 bytes, uma única escrita no chip de vídeo.

A posição de cada linha sai de uma multiplicação: `posição = (câmera · pontos de uma volta) >> 16 + acerto`. A câmera é um número de 16 bits que completa a volta exatamente quando transborda, e assim nunca precisa ser cortada.

Os tamanhos: 96 entradas, das quais 23 são as linhas soltas perto do horizonte e 73 são pares de linhas que dividem a posição. Ocupa 22 fileiras de blocos. Sem desenho na RAM e sem cópia grande: o processador escreve direto no chip de vídeo.

**Quando a câmera inclina**, o horizonte sobe ou desce, a escala de todas as linhas muda e todas têm de ser refeitas. Isso não cabe numa imagem. Há 7 posições do horizonte (56, 61, 66, 71, 76, 82, 87), cada uma com as suas linhas. No caminho de uma para a outra, até 26 entradas são trocadas por imagem, **logo atrás do feixe da TV**: o motor lê que linha a TV está desenhando e refaz as que acabaram de aparecer. Por instantes, algumas linhas ainda têm a escala da posição anterior.

**As marcas brancas da pista** são sprites presos ao chão, porque a pista está na sombra (o mesmo motivo de antes). Há um conjunto para cada horizonte.

**As regras da corrida** (velocidade, turbo, batidas, quem ganha) não são nossas. São o programa original, [traduzido](#2-traduzir-o-programa-de-um-jogo-de-snes). Comparadas com a memória do SNES em três corridas: 6.155 imagens, 0 diferenças.

### 1.6 Motor C: um objeto solto que gira e cresce

Arquivos: [`m7_objeto.c`](jogo/src/m7/m7_objeto.c), [`m7_objeto_a.s`](jogo/src/m7/m7_objeto_a.s).

O casco de Lavos flutua no espaço, girando e crescendo, e tem no máximo 48 × 48 pontos. Aqui há tempo para cada ponto, sem pares, a 60 imagens por segundo. A ideia é a do motor A, um programa escrito para cada imagem, mas agora duas leituras fazem um byte:

```
move.b  o(a0),d0         | ponto da esquerda, de uma copia com a cor na metade alta
or.b    o(a0),d0         | ponto da direita, de uma copia com a cor na metade baixa
move.b  d0,(a2)+
```

A imagem (128 × 128) é guardada **duas vezes**, uma cópia para cada metade do byte. Ocupa o dobro e economiza o deslocamento. O motor recebe os quatro números da matriz do SNES como eles são, e o resultado são 4 sprites de 24 × 24.

### 1.7 Motor D: os túneis do tempo

Arquivos: [`cena_tunel.c`](jogo/src/m7/cena_tunel.c), [`tunel.py`](modo7/ferramentas/tunel.py).

O túnel parece o efeito mais caro do jogo e é o mais barato. No SNES, cada linha mostra um degradê que se repete, com escala **fixa**, e só a posição dele anda em ondas. Se a escala de uma linha nunca muda, ela só precisa ser desenhada uma vez.

- **Escala de cada linha:** `149479 / (|linha − 111,5| + 9,9)`, com 256 = um para um. Achamos essa fórmula medindo a matriz do SNES em cada linha.
- **Quando a cena abre**, o console desenha as 224 linhas, cada uma na sua escala, com 7 degraus de cor e uma trama de 4 × 4 que os mistura. Ele desenha só metade da onda, do escuro ao claro, com 256 pontos de largura. A outra metade é o mesmo desenho espelhado, pelo mapa.
- **Em cada imagem**, só mudam os 224 valores da rolagem horizontal: `pico − passo · seno[((altura + tempo) >> 3) & 63]`.
- **As cores** vão do verde ao magenta e voltam em 256 imagens, trocando a paleta.
- **A estrela do meio** fica no outro plano, parada, e também só troca de cores: 15 cores que andam pelos raios.
- O SNES **soma** as duas camadas e divide por dois. Aqui os dois planos ficam no modo de sombra, e a divisão é essa.

A primeira versão desta cena era uma gravação, com 609 KB, que mudava a imagem 11,8 vezes por segundo. Esta tem uns 12 KB e roda a 60.

### 1.8 O mapa do mundo em perspectiva

Arquivo: [`persp.c`](jogo/src/persp.c).

É a cena que mostra onde fica cada lugar no mapa de 1000 d.C. Usa o laço de 38 ciclos mostrado acima, com uma imagem de 256 bytes de largura: o byte alto do índice é U e o baixo é V. São 128 × 112 pontos de 2 × 2, e uma interrupção de linha repete cada fileira.

É mais lenta que o motor A, e tudo bem. A câmera também fica parada, e aí sobra tempo. Por isso há duas qualidades: enquanto ela anda, só metade das fileiras é calculada e cada uma aparece duas vezes; quando para, a imagem é refeita inteira. O pedaço de cada fileira que cai fora do mapa é cortado antes de começar, com uma divisão, e não é desenhado.

### 1.9 De onde vem a câmera

Mover a câmera a olho nunca ficaria certo. Havia dois jeitos:

- **Quando o SNES tem um roteiro**, nós o executamos. A largada e a volta da vitória da corrida são programinhas na ROM, com ordens como "ponha a escala", "some 2 ao ângulo", "repita 40 vezes, uma por imagem". O [`roteiro.c`](jogo/src/m7/roteiro.c) cumpre as mesmas ordens.
- **Quando não tem**, nós medimos. O [`analisa.py`](modo7/ferramentas/analisa.py) roda a cena num emulador com a sua ROM e anota, em cada imagem, a matriz das 224 linhas. O [`cenas.py`](modo7/ferramentas/cenas.py) desmonta os números (`S = √(A² + B²)`, e o ângulo pelo arco tangente de `B` e `A`), confere se é mesmo só girar e esticar, e acha o ponto para onde ela olha. O [`filme_md.py`](modo7/ferramentas/filme_md.py) transforma isso em cinco curvas (escala, ângulo, x, y, altura), feitas de pedaços retos: "da imagem `t` em diante, comece em `v` e some `passo` a cada vez".

As curvas são lidas pelo relógio da TV, não pela contagem de imagens desenhadas. Se uma imagem leva 3 e a seguinte leva 4, o chão continua no lugar certo, e a cena dura exatamente o mesmo que no SNES.

A perspectiva também não precisa ser a da fórmula: uma divisão da tela pode levar **qualquer escala para cada linha** (`FormaLivre`, no `giro_tex.py`). Os finais usam isso.

### 1.10 Use no seu projeto

O [`examples/turning_floor`](examples/turning_floor/) é um programa completo, com 76 linhas de C e 69 de Python, e nada do *Chrono Trigger* dentro. Você anda por um chão, gira, se afasta e chega perto, e há bolas em pé sobre ele.

![O exemplo rodando](examples/turning_floor/turning_floor.png)

```
python examples/turning_floor/make.py                    o chão da imagem acima
python examples/turning_floor/make.py meu_desenho.png    o seu desenho, 512 x 512
```

Precisa do SGDK 2.11: o `install.cmd` o coloca em `ferramentas`, ou aponte a variável `GDK` para o seu. A ROM sai em `examples/turning_floor/out/rom.bin`. No Genesis Plus GX ele faz 20 chãos novos por segundo, com qualquer botão; no BlastEm, vimos que ele começa e desenha certo.

**Os passos**, que você pode seguir no [`make.py`](examples/turning_floor/make.py) e no [`main.c`](examples/turning_floor/main.c):

1. **A imagem.** `T` guarda um número para cada ponto e `rgb` a cor de cada número, de 0 a 31, como no SNES. Chame `giro_tex.gera(nome, T, rgb, vistas)`. `vistas` é uma lista de câmeras (escala, altura, ângulo, horizonte, y): o conversor só guarda o que elas veem. Se a sua câmera vai a qualquer lugar, dê muitas.
2. **As tabelas.** `giro_tex.tabelas((PISTA,))` escreve o seno, os 61 programas de preencher e a divisão das 64 fileiras.
3. **A memória.** O motor pede `m7_tela`, 18.432 bytes para as duas imagens. Quem diz o tamanho é o seu arquivo `m7_memoria.h`. Contando as tabelas, o motor usa uns 30.000 bytes de RAM, quase metade do console. É o preço de desenhar na RAM com duas imagens.
4. **Ligar:** `giro_inicio()` e depois `giro_liga(imagem, bloco0, bloco1, &giro_forma_pista, horizonte)`. Cada imagem do chão usa 256 blocos.
5. **A cada imagem:** mude a câmera e chame `giro_quadro(&camera, sprites, quantos)`. Ele desenha, põe a cópia na fila e volta. Se a imagem anterior ainda não foi, espera.
6. **Uma coisa em pé no chão:** `giro_acha(&camera, x, y, &tx, &ty, &escala)` diz onde um ponto cai na tela e de que tamanho deve ser.
7. **Para andar para a frente**, some `sen(ângulo)` a `x` e `cos(ângulo)` a `y`.

**Memória de vídeo enquanto ele está ligado:** plano B em `E000`, sprites em `D000`, as duas tabelas de rolagem de `D800` a `DFFF`. A função `video()`, no exemplo, mostra como ajustar esses endereços. O plano A é seu, mas a rolagem vertical dele segue o horizonte.

**Armadilhas em que caímos, para você não cair:**

- **Nunca mande uma lista de sprites vazia.** Um DMA de zero é, para o chip, um de 128 KB. Mande um sprite fora da tela.
- **O horizonte tem de ser par.**
- **Compile com `-fno-lto`.** O assembly divide variáveis com o C, e o otimizador do programa inteiro não enxerga isso.
- **Ninguém mais mexe na interrupção de linha nem na rolagem vertical** enquanto o motor está ligado. Se precisar fazer algo em cada intervalo, use `giro_no_intervalo`.
- **Nunca desligue as interrupções perto do alto da tela.** Uma interrupção atrasada move o chão inteiro uma linha, por uma imagem. Só vimos isso quando um programa conferiu 3.150 imagens seguidas.
- **Meça o tempo pela TV** (`vtimer`), não pelo número de chãos desenhados.

### 1.11 O que não funcionou, e o que ainda é diferente

Coisas que tentamos, medimos e largamos. Podem poupar o seu tempo:

| Ideia | Por que não |
| --- | --- |
| Imagens do chão girando já prontas no cartucho | A volta da vitória ocuparia 7,1 MB. E, com uns 5 KB por intervalo para mandá-las, daria as mesmas 15 a 20 por segundo |
| Outras paletas para alturas diferentes do chão, trocadas no meio da tela | 4% menos erro, e tira tempo do desenho |
| Uma cópia da imagem para cada direção da câmera, com os pares na ordem certa | 1,4 MB a mais e a mesma medida |
| Misturar cores distantes em xadrez | A média fica certa e o olho detesta |

**Ainda diferente do SNES:** 14 a 20 chãos por segundo em vez de 60, pontos de 2 × 2 ou 2 × 3, e 15 cores onde a pista do SNES tem 45. Calculamos o menor erro que este formato poderia ter, e a maior parte do que falta vem da **idade** da imagem (ela chega 2 a 4 imagens da TV atrasada), não do desenho. Então, se você quiser melhorar este motor, mais imagens por segundo valem mais do que mais pontos.

---

## 2. Traduzir o programa de um jogo de SNES

Arquivos: [`traduz_regras.py`](jogo/ferramentas/traduz_regras.py) (o tradutor), [`regras.py`](jogo/ferramentas/regras.py) (batalhas), [`menu_regras.py`](jogo/ferramentas/menu_regras.py) (menus), [`corrida_regras.py`](jogo/ferramentas/corrida_regras.py) (corrida), [`cpu.js`](jogo/ferramentas/regras/cpu.js) (o processador do SNES em JavaScript).

As regras de um jogo (dano, decisões dos inimigos, experiência) estão no código de máquina dele. Há três jeitos de trazê-las: copiar fórmulas de guias, que são incompletas; emular o processador, que é lento demais num 68000; ou **traduzir o código de máquina, instrução por instrução, uma vez, no PC**. Fizemos o terceiro. Deu umas 65.000 linhas de C.

**1. Seguir o programa.** Partimos de algumas entradas conhecidas e seguimos cada salto e cada chamada. No 65816, os mesmos bytes querem dizer coisas diferentes conforme duas chaves: `M` (o acumulador tem 8 ou 16 bits) e `X` (o mesmo para os índices). `REP` e `SEP` as mudam, `PHP` e `PLP` as guardam e trazem de volta. Por isso uma função não é só um endereço, é **endereço + M + X**: `f_C18006_10` é a rotina em `C1:8006` quando chamada com M = 1 e X = 0. A mesma rotina pode virar duas funções.

**2. Achar as fronteiras.** Uma lista de endereços que são código separa código de dados. A nossa veio do [ChronoRET](https://github.com/ThisIsAkill/ChronoRET), uma desmontagem comentada feita por Akill. Para um jogo que não tenha uma, serviria um emulador que anote cada endereço que executa. Tabelas de saltos são lidas até onde a seguinte começa. Depois dizemos onde **cortar**: chamadas que desenham, tocam som ou leem o controle viram chamadas ao nosso próprio C.

**3. Descobrir o que é usado de verdade.** Quase toda instrução do 65816 deixa anotações (Z, N, C, V). Escrever todas em C deixaria o código muito maior e mais lento. O tradutor percorre cada função de trás para a frente e guarda, em cada ponto, só o que alguém ainda vai ler. O mesmo vale para os registradores.

**4. Escrever.** Um exemplo inventado, no estilo do que sai:

| 65816 | C |
| --- | --- |
| `LDA $10` | `A=RW(0x10);` |
| `CLC` | `C=0;` |
| `ADC $12,X` | `tv=RWX(0x12,X); tr=A+tv+C; A=tr&0xFFFF; Z=A;` |
| `STA $14` | `WW(0x14,A);` |
| `BEQ longe` | `if(!Z)goto L_longe;` |

`Z` guarda o próprio valor: "deu zero?" só é respondido quando alguém pergunta. As anotações `N`, `C` e `V` daquele `ADC` não aparecem porque ninguém as lê.

**5. A memória, de trás para a frente.** O SNES guarda primeiro a metade pequena de um número, o 68000 a metade grande. Se a memória do SNES for guardada **do último byte para o primeiro**, um número de 16 bits já fica na ordem que o 68000 quer:

```c
#define RB(a) (*(M - (a)))                                /* 8 bits */
#define RW(a) ((a) & 1 ? dois_bytes(M - (a)) : *(u16 *)(M - (a) - 1))    /* 16 bits */
```

O byte `a+1`, a metade grande, fica em `M−a−1`, logo antes do byte `a`. `M` é um endereço ímpar, então, quando `a` é par, uma leitura só resolve. `M` fica no registrador `a5` durante todas as regras.

**6. A memória, menor.** O SNES tem 128 KB de RAM, o Mega Drive tem 64. O tradutor conhece cada endereço em que as regras mexem. Só os trechos usados ganham lugar, um ao lado do outro, e para um endereço conhecido no PC o lugar é calculado lá e não custa nada no jogo. Se o programa pedir um endereço sem lugar, a montagem para e diz qual.

**7. Código menor.** Num programa de SNES, uma rotina cai dentro de outra ou entra no meio dela. Cada entrada vira uma função, e a parte comum sai repetida. O [`junta_regras.py`](jogo/ferramentas/junta_regras.py) acha funções com o mesmo final e as une, com um número que diz por onde entrar. Ele também transforma o que o SNES põe e tira da pilha em variáveis comuns.

**8. Provar.** A mesma tradução também sai em **JavaScript**. No PC, ela roda lado a lado com o `cpu.js`, que executa os bytes originais, a partir da mesma memória. Se um byte estiver diferente no fim, o teste diz qual. Foi assim que comparamos 4.500 ataques, sem diferença.

---

## 3. Cenários e cores

Arquivos: [`cena_grande.py`](jogo/ferramentas/cena_grande.py), [`refina.py`](jogo/ferramentas/refina.py), [`cores.py`](jogo/ferramentas/cores.py), [`lugares.py`](jogo/ferramentas/lugares.py), [`rola.c`](jogo/src/rola.c).

**Três camadas viram duas.** O cabeçalho de cada mapa diz como o SNES mistura as três camadas: quais estão na tela, quais são somadas ou subtraídas, e se o resultado é dividido por dois. O conversor faz essa conta em cada ponto. A terceira camada, quando é luz ou sombra, some dentro das cores das outras duas.

**As cores são comparadas como nós as vemos.** Todas as distâncias são no espaço CIE Lab, não em RGB. E os degraus do Mega Drive não são iguais: por medidas do console, os 15 níveis são

```
0  27  49  71  87  103  119  130  146  157  174  190  206  228  255
```

As cores normais usam um sim, um não (0, 49, 87, 119...). **O modo de sombra usa a primeira metade da lista, um por um**: quase o dobro de tons escuros. É por isso que ele vale tanto em salas escuras.

**Escolher as paletas.** Cada célula de 8 × 8 da tela pode usar uma de 4 paletas na frente, uma de 4 atrás, e estar na sombra ou não: 32 escolhas por célula. Duas das paletas são livres para o cenário. As outras duas são das pessoas e do Crono, e o cenário também pode usar as cores delas, mas não mudá-las. O `refina.py` vai trocando uma cor de uma paleta livre, calcula a melhor das 32 para cada célula, e fica com a troca se o total baixar. O custo tem três partes:

- o erro de cada ponto;
- o erro da **média** da célula, com peso 3. Sem ele, a mesma grama sai de um tom em cada célula e você vê quadrados em volta das coisas;
- o erro no **contraste entre pontos vizinhos**, para a textura não virar uma mancha lisa.

**Cores que se mexem** (água, fogo) não são uma cor, são uma sequência. Cada uma é escolhida inteira, com um custo para a mudança entre um estado e o seguinte. Quando escolhíamos só pelo primeiro estado, pontos que deviam ficar parados piscavam.

**A memória de vídeo como um mapa a pintar.** Um mapa grande tem mais desenhos diferentes do que cabem. Dois desenhos que nunca podem estar na tela ao mesmo tempo podem dividir um lugar. É o velho problema de pintar um mapa sem que vizinhos tenham a mesma cor: os desenhos são os países, "podem aparecer juntos" é a fronteira, e o lugar na memória é a cor. O PC resolve uma vez, para todas as posições da câmera. No jogo, o lugar de cada desenho é uma tabela, e não há nada para administrar.

---

## 4. Manter 60 imagens por segundo

Arquivos: [`tela.c`](jogo/src/tela.c), [`rola.c`](jogo/src/rola.c), [`main.c`](jogo/src/main.c).

- **Não deixe trabalho para a última hora.** Quando você anda, uma coluna nova do mapa aparece a cada 8 pontos. Montá-la de uma vez custava de 65 a 150 linhas numa imagem só. Como a Feira do Milênio já usa umas 200 das 262, aquela imagem se perdia: o Crono parava e pulava. Agora as fileiras e colunas em volta da tela são preparadas antes, um pedaço de cada vez. O plano tem 64 × 32 células e a tela só 32 × 28: há espaço para isso. O PC dá aos desenhos da beira lugares que nada na tela usa (só as cenas mais cheias ficam sem essa folga).
- **Prepare a cópia, não só os dados.** Pedir uma cópia ao SGDK levava uns 1.300 ciclos, e uma fileira nova podia pedir 24. Agora as ordens para o chip de vídeo são escritas prontas numa lista nossa: uns 80 ciclos cada.
- **Não espere parado.** Quando uma imagem fica pronta antes de a TV acabar a atual, as contas da seguinte já começam. O que sobra numa imagem leve paga uma pesada. Só se perde uma imagem quando a *média* não cabe.
- **A imagem leve.** Com 30 pessoas na cena, desenhar todo mundo de novo leva mais do que uma imagem da TV. Então, no meio, o jogo mostra a imagem anterior **levada de lugar**: o cenário rola, os sprites vão junto, e o Crono e os amigos andam o que andaram de verdade. É só uma soma por sprite. O olho segue o movimento muito mais do que segue a troca de uma pose.
- **Meça em linhas da TV.** Leia o contador de linhas antes e depois de cada parte (`-DMEDE` liga isso). "Está lento" não ajuda. "Desenhar as pessoas leva 113 linhas nesta sala" ajuda.

---

## 5. Som

Arquivos: [`spc.py`](jogo/ferramentas/som/spc.py), [`notas_rom.py`](jogo/ferramentas/som/notas_rom.py), [`timbre_auto.py`](jogo/ferramentas/som/timbre_auto.py), [`senos.py`](jogo/ferramentas/som/senos.py), [`aditiva.py`](jogo/ferramentas/som/aditiva.py), [`toca_md.py`](jogo/ferramentas/som/toca_md.py), [`efeitos_md.py`](jogo/ferramentas/som/efeitos_md.py), [`motor_som/`](jogo/motor_som/).

**1. Deixar o original tocar.** O som do SNES é um programa para um processador próprio, o SPC700. O `spc.py` roda esse programa no PC e anota tudo o que ele manda ao chip de som: `(segundo, registrador, valor)`. Não é preciso entender como o jogo guarda as músicas. Dessa lista, o `notas_rom.py` monta cada nota: quando começa, quando é solta, que amostra, altura, volume de cada lado, envelope, eco.

**Uma armadilha nas amostras.** A amostra do SNES vem comprimida em blocos, e cada bloco é aberto *a partir dos dois últimos valores do bloco anterior*. Quando a amostra chega ao fim e pula de volta para a repetição, o chip não recomeça: ele continua dos valores que tem. Em quase todas as amostras, a segunda volta sai igual à primeira. Em quatro deste jogo (104, 106, 107 e 108, o vento e o mar), cada volta sai diferente, e é isso que faz um sopro de vento com poucos milissegundos de dados. Abra uma vez só, repita aquele pedaço, e o que sai é um apito metálico. Esse foi o nosso erro até a versão 1.0.4. Agora o `dsp.py` e o `amostras.py` continuam abrindo até o estado se repetir. Se você fizer uma ferramenta de som do SNES, confira este ponto contra um emulador de verdade.

**2. Procurar os instrumentos.** O YM2612 faz som com 4 osciladores que alteram uns aos outros, ligados de 8 jeitos. O `timbre_auto.py` pega uma amostra, toca na altura da nota e mede a força de cada harmônico até 9 kHz. Depois cria candidatos: 2.400 no começo, 45 gerações, ficando com os mais próximos, misturando e mudando um pouco. A distância é em decibéis, com o peso do ouvido, e conta metade do filtro do console: assim não fica estridente num emulador sem o filtro nem abafado no aparelho. A mesma amostra ganha um timbre diferente a cada 4 semitons, porque um piano não tem os mesmos harmônicos nas duas pontas.

Dois tipos de instrumento escapam dessa busca, porque ela supõe que os tons de uma nota são 1, 2, 3... vezes a nota.

- **`senos.py`** larga essa ideia. Ele parte da receita que já temos e de outra feita com quatro tons puros, muda as duas centenas de vezes e deixa o "ouvido" do item 7 decidir. Só fica com a nova quando ela é claramente mais parecida, no instrumento inteiro.
- **`aditiva.py`** é para o sino da abertura. Os tons dele são cerca de 1,46, 2,17, 3,0, 3,95, 5,0 e 6,1 vezes a nota. A música tem só 4 notas e o chip tem 24 osciladores, então cada nota ganha 6 tons puros, cada um com o próprio volume e a própria queda. Os quatro osciladores de um canal só podem ficar em múltiplos inteiros de uma frequência, e por isso o programa procura o jeito de repartir os 24 tons que menos desafina: 1,4 centésimo de semitom, em média. Mais um detalhe, sobre o fim de cada batida. O conversor dos primeiros modelos do Mega Drive soma um pequeno degrau fixo a todo som que não é silêncio, então um canal muito baixinho sai mais alto do que se pediu, e com um zumbido. Medimos até 9 dB na cauda do sino. Por isso o programa calcula quanto o degrau vai somar e pede esse tanto a menos, e põe no mesmo canal os quatro tons que mais duram, para que os outros cinco possam calar cedo.

**3. Os envelopes.** A velocidade com que uma nota morre no YM2612, em decibéis por segundo, para uma taxa `R` de 0 a 63, já com a altura:

```
0,09375 · 17755,7 / 2^(11 − R/4) · (0,5  0,625  0,75  0,875)[R mod 4]
```

(`R/4` sem a fração; conferida num emulador, com erro de até 3%). Do lado do SNES, a queda é uma curva até 1/8 do volume, e dali uma reta até o silêncio. Usar só a curva deixava notas que nunca morriam.

**4. Quem toca o quê.** A música tem até 8 vozes e o chip tem 5 canais FM (o sexto cede o lugar ao som gravado), 3 ondas quadradas e um ruído. O `toca_md.py` percorre a música nota por nota, com os 40 melhores arranjos vivos. Cada coisa tem um preço: cortar uma nota que ainda soa, perder uma nota, trocar o instrumento de um canal, tocar num canal que a imita mal. O que mais sofre, por KB, vira gravação. A escolha é feita por instrumento, desde que caiba, para uma melodia não pular entre som gravado e sintetizado.

O chiado dos dois consoles não é igual. O SNES manda para fora o registrador inteiro, de 15 bits, e isso tira os graves; o Mega Drive manda um bit só, que tem todos. Num prato de bateria ninguém nota. Nas duas músicas do mar, em que o chiado *é* a música, os graves saíam até 18 dB mais altos, e por isso ali cada onda é uma gravação (`MAR`, no `toca_md.py`). Uma gravação de 13.300 amostras por segundo acaba em 6.600 Hz, e o mar do SNES vai muito além disso; então o chiado do chip toca junto, bem baixinho e no ajuste mais agudo, só para completar o topo (`BRISA`).

Um som gravado não consegue mudar de volume no meio. Um vento que cresce por 18 segundos entraria tarde e já alto, então ele recomeça a cada degrau de 3 dB. Num sopro de vento, ninguém ouve a emenda.

**O ponto em que a música se repete** merece um teste próprio. O som gravado sai um quadro antes, para chegar na hora. Quando uma batida caía exatamente no ponto da repetição, ela ficava do lado errado e só tocava na primeira vez. O arredondamento faz o mesmo: a nota que começa uma fração de quadro antes desse ponto é da repetição, e, arredondada para o quadro anterior, ela se perde, em qualquer canal. Tínhamos os dois erros, em 35 músicas, e comparar os primeiros segundos de cada música nunca mostra. E a ordem de "voltar" custa um quadro: conte com ele, ou cada repetição fica 17 ms mais longa.

**Se você usa o XGM2, olhe como ele baixa o volume do sintetizador.** O motor do SGDK 2.11 soma a atenuação ao nível total de cada oscilador, o que está certo, e também ao nível de sustentação, o que não está: no chip, esse nível é um ponto da curva da nota e não depende do volume. Com um instrumento que só começa a cair depois desse ponto, a nota tocada em volume baixo não cai nunca. Achamos isso porque a primeira batida do sino crescia quando devia sumir: com metade do volume ela saía 2,7 dB mais alta, e não 6 dB mais baixa. O conserto troca uma instrução e tem o mesmo tamanho e o mesmo tempo ([`motor_som.py`](jogo/ferramentas/motor_som.py), `updateSLRRFast`).

**5. O eco.** O Mega Drive não tem. O volume da nota somado aos ecos dela é calculado para cada momento, e a nota no chip segue essa curva.

**6. No console.** O motor é o XGM2, do SGDK, mudado por nós: 3 canais gravados a 13,3 kHz, agora cada um com o seu volume, por tabelas de 256 bytes. A mudança principal foi o relógio: uma amostra a cada 268,8 ciclos do Z80, com cada caminho do programa contado para levar o mesmo tempo. O original perdia de 31 a 40 amostras por segundo dentro do nosso jogo.

**7. Os efeitos.** De cada um são feitas várias versões (três cortes da gravação, com e sem o ruído do chip, ondas quadradas) e comparadas com o som exato do SNES, em 40 faixas, a cada 10 milésimos de segundo. Fica a mais próxima. Nos efeitos sem fim, o programa procura o ponto em que o som melhor se repete.

**8. Ouvir tudo de novo.** O [`juiz_ouvido.py`](jogo/testes/juiz_ouvido.py) toca as 82 músicas na ROM pronta e compara cada uma com o SNES. A média esconde justamente o que mais incomoda o ouvido, e por isso duas coisas têm número próprio: `tom` (o nosso apita onde o SNES sopra) e `chia` (o nosso chia onde o SNES canta). Com ele, os ajustes do conversor foram escolhidos num torneio: cada música foi feita de cinco jeitos, e ficou o mais parecido.

---

## 6. Mais de 4 MB

Arquivos: [`cartucho.py`](jogo/ferramentas/cartucho.py), [`bancos.c`](jogo/src/bancos.c).

O 68000 do Mega Drive enxerga 4 MB de cartucho. Com a troca de bancos que a Sega usou no *Super Street Fighter II*, esses 4 MB são 8 janelas de 512 KB, e o programa escolhe o que aparece em 7 delas.

| Janela | Endereço | O que fica ali |
| --- | --- | --- |
| 0 e 1 | `000000` | código, heróis, letras: sempre no lugar |
| 2 a 5 | `100000` | a cena atual |
| 6 | `300000` | a música que está tocando: o processador de som a lê o tempo todo |
| 7 | `380000` | o efeito sonoro que está tocando |

**O truque que salvou o código em C:** o banco `N` só pode aparecer na janela `2 + N mod 4`. Parece uma limitação, mas quer dizer que o endereço de tudo já é conhecido quando o programa é compilado. Os ponteiros do C simplesmente saem certos, sem conversão. Antes de usar uma cena, basta chamar os bancos dela.

Arquivos muito grandes (músicas, gravações) não passam pelo compilador. São colados na ROM depois, nos buracos que sobraram, e o compilador só recebe os endereços.

Dois avisos. Uma cópia para a memória de vídeo **não pode atravessar uma divisa de 128 KB** do cartucho. E os emuladores reconhecem esse tipo de cartucho pelo cabeçalho, cada um do seu jeito: por isso a montagem faz dois arquivos, só com a primeira linha diferente.

---

## 7. Juízes: como saber que está certo

Arquivos: [`jogo/testes/juizes/`](jogo/testes/juizes/), [`modo7/ferramentas/juiz.py`](modo7/ferramentas/juiz.py).

Um juiz roda os dois jogos em emuladores, a partir do mesmo momento da história e com os mesmos botões, e compara. O que diríamos a nós mesmos no começo:

1. **Comece pela memória, não pela imagem.** A posição de cada personagem é um número na RAM dos dois jogos. Comparar números dá uma resposta clara.
2. **A média é cega.** Comparar médias de quadrados de 16 × 16 aprovou um xadrez horrível e um céu que devia andar e estava parado. Para cada coisa de que o olho reclama, faça uma medida para aquela coisa: xadrez, blocos, cor fraca, algo que parou.
3. **Compare com os vizinhos no tempo.** Se a imagem do SNES mais parecida com a sua é a de 3 imagens atrás, a sua cena está atrasada, mesmo que o erro pareça pequeno.
4. **Teste o juiz com algo errado.** Um juiz que nunca reprova não está dizendo nada. Rode-o numa versão velha com um defeito conhecido: ele tem de reclamar.
5. **Calcule o melhor resultado possível.** Saber a que distância você está do SNES não basta. Saber a que distância está **do melhor que este console faria** diz se vale a pena continuar.
6. **Olhe. E jogue.** Todos os juízes aprovaram uma Feira do Milênio que se arrastava, porque nenhum deles entrou pela porta e correu.

---

## Quer ir em frente?

- [COMO_FUNCIONA.md](COMO_FUNCIONA.md): a mesma viagem, em palavras simples, com as partes que não estão aqui (história, batalhas, menus).
- [`jogo/FILES.md`](jogo/FILES.md): o que cada arquivo faz.
- [ROADMAP.md](ROADMAP.md): o que ainda é diferente do SNES.
- [Discussões](https://github.com/martinsomorg-cpu/ChronoTriggerGenesis/discussions): pergunte, corrija a gente, mostre o que você fez.

Se você usar alguma coisa daqui num projeto seu, vamos adorar saber.
