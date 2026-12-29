# Como funciona

In English: [HOW_IT_WORKS.md](HOW_IT_WORKS.md).

Oi, e seja bem-vindo! Esta página conta como um jogo de Super Nintendo foi parar no Mega Drive: a ideia, os truques e o que fizemos em cada parte, da música à corrida de motos.

Você não precisa ser programador para ler. Quando aparece uma palavra técnica, ela é explicada ali mesmo ou no [pequeno dicionário](#pequeno-dicionário), no fim. Se você *é* programador, cada parte termina com os arquivos onde o trabalho é feito, e o **[guia técnico](GUIA_TECNICO.md)** tem as fórmulas, o código e os números, com detalhe suficiente para você fazer o mesmo no seu próprio projeto.

**Nesta página**

1. [A ideia em um minuto](#1-a-ideia-em-um-minuto)
2. [Dois consoles muito diferentes](#2-dois-consoles-muito-diferentes)
3. [Por que não cabe num cartucho normal de 4 MB](#3-por-que-não-cabe-num-cartucho-normal-de-4-mb)
4. [Como o jogo inteiro foi espremido em 15 MB](#4-como-o-jogo-inteiro-foi-espremido-em-15-mb)
5. [Mapas e cenários](#5-mapas-e-cenários)
6. [Cores](#6-cores)
7. [Névoa, luz, neve e outros efeitos visuais](#7-névoa-luz-neve-e-outros-efeitos-visuais)
8. [Cenário que se mexe](#8-cenário-que-se-mexe)
9. [Personagens e animações](#9-personagens-e-animações)
10. [A história: roteiros e textos](#10-a-história-roteiros-e-textos)
11. [Batalhas](#11-batalhas)
12. [Mapas do mundo e viagem no tempo](#12-mapas-do-mundo-e-viagem-no-tempo)
13. [Mode 7: a corrida, o relógio, os túneis](#13-mode-7-a-corrida-o-relógio-os-túneis)
14. [Músicas](#14-músicas)
15. [Efeitos sonoros](#15-efeitos-sonoros)
16. [Menus, lojas e jogos salvos](#16-menus-lojas-e-jogos-salvos)
17. [Roda num Mega Drive de verdade?](#17-roda-num-mega-drive-de-verdade)
18. [Como sabemos que está perto do original](#18-como-sabemos-que-está-perto-do-original)
19. [O que acontece quando você manda montar](#19-o-que-acontece-quando-você-manda-montar)
20. [Quero mudar alguma coisa. Por onde começo?](#20-quero-mudar-alguma-coisa-por-onde-começo)
21. [Perguntas que você pode ter](#21-perguntas-que-você-pode-ter)
22. [Portas abertas: o que isto ensina para outros ports](#22-portas-abertas-o-que-isto-ensina-para-outros-ports)
23. [Pequeno dicionário](#pequeno-dicionário)

---

## 1. A ideia em um minuto

Existem três jeitos comuns de levar um jogo para outro console:

- **Emular.** A máquina nova finge ser a antiga. O Mega Drive é lento demais para fingir que é um SNES.
- **Refazer.** Alguém joga o original, anota tudo e constrói de novo à mão. Leva anos, e o resultado é o que essa pessoa lembra do jogo.
- **Traduzir.** É o que nós fazemos.

*Traduzir* quer dizer que aqui ninguém decide a força de um inimigo, quanto tempo o Crono espera antes de falar ou qual é a próxima nota de uma música. Tudo isso já está escrito no jogo. Os nossos programas **leem da sua própria ROM** e reescrevem na língua do Mega Drive.

São três tipos de trabalho, e cada parte desta página é um deles, ou uma mistura:

| O quê | Como chega ao Mega Drive |
| --- | --- |
| **As regras** (batalha, inimigos, menus, lojas, mapa do mundo, corrida) | Um programa lê o código de máquina do jogo de SNES e escreve as mesmas instruções para o processador do Mega Drive. |
| **O conteúdo** (mapas, desenhos, cores, roteiros, textos, músicas) | Conversores passam cada coisa para um formato que o Mega Drive consegue mostrar ou tocar. |
| **A máquina** (pôr a imagem na TV, fazer o som) | Escrita do zero para o Mega Drive. Aqui os dois consoles não têm nada em comum, então não há o que traduzir. |

É também por isso que não há nada do jogo no código-fonte. O que está ali é o *tradutor*. O jogo sai da sua ROM, no seu computador.

## 2. Dois consoles muito diferentes

Eles eram rivais nas mesmas lojas, mas por dentro são opostos. O SNES tem um processador mais lento, cercado de chips especiais que fazem coisas lindas sozinhos. O Mega Drive tem um processador mais rápido e chips mais simples em volta.

| | SNES | Mega Drive |
| --- | --- | --- |
| Cores na tela | até 256, de 32.768 | 64 (4 paletas de 16), de 512 |
| Imagens uma por cima da outra | 3 na maioria das cenas deste jogo | 2 |
| Transparência | feita pelo chip de vídeo | não existe |
| Girar e esticar uma imagem (Mode 7) | feito pelo chip de vídeo | não existe |
| Sprites (as figuras que se mexem) nesta largura de tela | 128 | 64 |
| Som | 8 vozes que tocam instrumentos gravados, com eco | 6 vozes de sintetizador (FM), 3 tons simples e chiado; uma das vozes FM pode tocar gravações no lugar. Sem eco |

Então, para cada coisa que os chips do SNES fazem sozinhos, havia duas saídas: fazer com o processador do Mega Drive enquanto você joga, ou deixar pronto no seu PC durante a montagem. Quase toda esta página é sobre essas escolhas.

## 3. Por que não cabe num cartucho normal de 4 MB

É uma pergunta justa: *"o jogo de SNES tem 4 MB. Por que o de vocês tem 15?"*

**Primeiro, o cartucho do SNES é muito bem compactado.** Ele guarda as coisas pequenas e *monta* enquanto você joga: o chip de vídeo mistura as camadas, soma a luz, gira a imagem. O Mega Drive não tem chip para isso. Parte desses resultados precisa ser guardada já pronta, e isso ocupa lugar.

**Segundo, só o som já passa de 4 MB.** O SNES toca pequenas gravações de instrumentos em qualquer altura, com eco, num chip separado. Para o Mega Drive guardamos a música como ordens para o sintetizador dele, mais as gravações de bateria e vozes, mais os 356 efeitos sonoros. São uns 4,6 MB antes do primeiro desenho.

Mais ou menos para onde vão os 15 MB:

| O quê | Cerca de |
| --- | --- |
| Cenários, personagens, roteiros, textos, batalhas, menus e o próprio programa | 7,5 MB |
| Músicas | 3,2 MB |
| Cenas de Mode 7 (corrida, relógio, finais) | 1,8 MB |
| Efeitos sonoros | 1,4 MB |
| Mapas do mundo | 0,6 MB |
| Outras partes pequenas e sobras | 0,5 MB |

**E aqui está o problema de verdade: o processador do Mega Drive só enxerga 4 MB de um cartucho.** Não adianta comprar um chip de memória maior. O console não tem endereço para o resto, como uma rua em que a numeração acaba no 4.000.

### A saída: a troca de bancos

Imagine uma mesa onde só cabem 8 pastas, e um armário com 30. Não dá para abrir as 30 ao mesmo tempo, mas dá para guardar uma e pegar outra tão rápido que ninguém percebe.

Isso é a **troca de bancos** (*bank switching*):

- O jogo é dividido em **30 bancos** de 512 KB (as pastas do armário). 30 × 512 KB = exatamente 15 MB.
- O console enxerga **8 janelas** de 512 KB (os lugares na mesa). 8 × 512 KB = os 4 MB que ele consegue ver.
- Um pequeno circuito *dentro do cartucho* escuta o jogo. Quando o jogo escreve um número num endereço especial, o circuito mostra outro banco naquela janela.

Isso não é invenção nossa nem gambiarra no console. Já era feito nas lojas da época: [*Super Street Fighter II*](https://en.wikipedia.org/wiki/Super_Street_Fighter_II) saiu no Mega Drive com 5 MB e usava [essa mesma técnica](https://en.wikipedia.org/wiki/Bank_switching).

O port usa as 8 janelas assim:

| Janela | O que fica ali |
| --- | --- |
| 1 e 2 | O programa, os heróis, as letras. Sempre no lugar, nunca trocam |
| 3, 4, 5 e 6 | A cena em que você está. Trocam com a tela preta, entre uma sala e outra. Na batalha, uma delas também cede o lugar por um instante às regras da luta |
| 7 | A música que está tocando. O processador de som lê dali o tempo todo |
| 8 | O efeito sonoro que está tocando. Troca na hora em que o efeito começa |

Um conversor trabalha como um jogador de Tetris: decide quais cenas, músicas e efeitos dividem um banco, para que nada que uma cena precise fique fora da mesa e quase nenhum espaço se perca.

**Nos arquivos:** `jogo/ferramentas/cartucho.py` (arruma o cartucho), `jogo/src/bancos.c` (troca as janelas).

## 4. Como o jogo inteiro foi espremido em 15 MB

A primeira versão deste projeto (v0.1) usava 15,6 MB só para o prólogo. A primeira conta para o jogo inteiro passou de 21 MB. Foi isto que fez caber:

- **Guardar o desenho uma vez, e não o resultado.** Muitas salas usam o mesmo desenho com outra luz ou outras cores. Agora o cartucho guarda o desenho e uma pequena *receita*: "pega isto, soma esta luz, usa estas cores". O console segue a receita enquanto carrega a sala.
- **Mapas em pedaços.** O mapa é uma lista de blocos pequenos que se repetem, como no SNES, e não uma imagem grande.
- **Uma coleção de sons para o jogo inteiro.** Antes cada música trazia a própria bateria e os próprios instrumentos. Agora todas usam os mesmos.
- **Gravações em metade do espaço.** Cada byte da gravação guarda dois passos da onda do som, em vez de um.
- **Textos em metade do espaço.** As letras mais comuns gastam menos, e quais são comuns depende da letra anterior (depois de um "q" quase sempre vem um "u").
- **Calcular em vez de gravar.** Na v0.1, o túnel do tempo era uma animação pronta de 609 KB. Agora o console desenha na hora, com uns 12 KB, e ficou mais fluido.

## 5. Mapas e cenários

**No SNES**, uma cena é feita de até três imagens, uma por cima da outra: em geral o chão e as paredes, o que passa na sua frente (telhados, copas de árvore) e uma terceira com névoa, luz ou sombra.

**Aqui** só existem duas imagens. O conversor pega as três camadas de cada uma das 512 cenas e calcula o que se veria em cada ponto. Quando a terceira camada é uma luz ou sombra parada, ela é misturada nas cores das outras duas. O que sai são duas imagens, cortadas em blocos de 8 × 8 pontos, que é como o Mega Drive desenha.

Três coisas vêm direto do original e não são refeitas:

- **por onde você pode andar** e o que barra você;
- **quem passa atrás de quê**: o personagem passa atrás de uma coluna ou debaixo de uma ponte como no original;
- **a câmera**: as regras de como ela segue você foram lidas no programa do jogo.

A memória de vídeo é o limite mais duro: 64 KB para tudo o que está na tela. Nos mapas grandes, o motor prepara cada linha e coluna nova do cenário um pouco antes de você ver, para a corrida não fazer o jogo tropeçar. Em algumas cenas muito cheias há mais blocos diferentes do que cabe, e no lugar entram blocos parecidos. Essas cenas estão listadas no [ROADMAP.md](ROADMAP.md) (em inglês).

**Nos arquivos:** `jogo/ferramentas/rom.py` (lê a ROM), `jogo/ferramentas/cena_grande.py` e `jogo/ferramentas/converter.py` (convertem as cenas), `jogo/src/rola.c` (câmera e rolagem).

## 6. Cores

Foi uma das partes mais difíceis, e uma das mais criticadas na primeira versão, com razão.

O SNES mostra 256 cores ao mesmo tempo, escolhidas entre 32.768. O Mega Drive mostra 64, em **quatro paletas de 16**, escolhidas entre só 512. E tem uma pegadinha: cada bloco de 8 × 8 só pode usar uma das quatro paletas.

Então o conversor resolve um quebra-cabeça para cada grupo de cenas:

1. Conta todas as cores que a cena usa no SNES, já com a luz acesa.
2. Procura as quatro paletas que fazem a menor diferença na imagem inteira.
3. Escolhe uma paleta para cada bloco e depois uma cor para cada ponto, de olho nos vizinhos, para a mesma grama não sair com um verde em cada bloco.
4. Quando um tom não existe no Mega Drive, pode misturar dois próximos num padrão fino, que o olho junta.

Há também um truque do próprio console, o modo de **sombra e luz** (*shadow/highlight*): ele escurece ou clareia uma parte da tela sem gastar cores da paleta. Usamos em salas escuras, efeitos de luz e nas cenas de Mode 7.

Não fica igual ao SNES, nem tem como. Mas nenhuma cor é escolhida à mão: a conta é a mesma para todas as cenas, e um programa mede a distância de cada uma até o original e até o melhor que o console conseguiria.

**Nos arquivos:** `jogo/ferramentas/cores.py`, `jogo/ferramentas/refina.py`, `jogo/ferramentas/fino.py`.

## 7. Névoa, luz, neve e outros efeitos visuais

O SNES faz tudo isso com transparência: soma ou subtrai as cores de duas imagens. O Mega Drive não consegue, então cada tipo de efeito ganhou a própria solução:

| Efeito | O que fazemos |
| --- | --- |
| **Névoa e nuvens** | Sobre o preto, a névoa de verdade anda atrás de "furos" abertos nas partes escuras. No resto da imagem ela é misturada nas cores, e ali fica parada |
| **Neve** | Os flocos são pequenos sprites, na velocidade do original. Na neve fraca estão todos. Na neve forte (2 das 8 cenas com neve) fica mais ou menos um em cada quatro, porque os nossos são cheios e os do SNES são meio transparentes: com todos, a imagem sumiria atrás deles |
| **Noite, pôr do sol, clarões, escurecimentos** | A paleta inteira é recalculada pelo mesmo comando que o original usa |
| **Fachos e círculos de luz** | A forma é calculada linha por linha com a conta do original, e preenchida com sprites ou com o modo de luz do console |
| **Cortinas e aberturas redondas entre cenas** | O Mega Drive tem uma "janela" que cobre parte da tela. Mudamos o tamanho dela várias vezes enquanto a TV desenha uma imagem |
| **Tremor de tela** | O mesmo movimento do original |

**Nos arquivos:** `jogo/src/tela.c`, `jogo/src/facho.c`, `jogo/src/formas.c`, `jogo/src/cortina.c`, `jogo/src/neve.c`, `jogo/ferramentas/neve.py`, `jogo/ferramentas/luz.py`.

## 8. Cenário que se mexe

Água, tochas, máquinas, bandeiras: no SNES elas se mexem de dois jeitos. Ou o desenho de um bloco é trocado pelo seguinte, ou as cores se revezam enquanto o desenho fica parado.

O conversor lê na ROM quais blocos se mexem, quantos desenhos cada um tem e **quanto tempo dura cada desenho**, e o motor repete esse ritmo.

A água nos ensinou uma lição. Ela é feita de três ou quatro tons quase iguais que se revezam. Arredondados um por um para as 512 cores do Mega Drive, eles deixavam de ser "quase iguais", e o mar inteiro piscava. Agora os tons de cada água são escolhidos *juntos*, para que só as ondas se mexam.

### Como a corrida fica lisa

A TV mostra 60 imagens por segundo e não espera ninguém: se uma imagem não fica pronta, a velha continua na tela, e você sente um engasgo. O processador do Mega Drive tem muito o que fazer nesse tempo, porque é ele quem monta o cenário e as pessoas. Num lugar cheio, como a Feira do Milênio, não cabia. Desde a versão 1.0.3, o motor faz assim:

- **Trabalha adiantado.** Enquanto você anda, ele prepara as próximas faixas do mapa, um pouco antes de elas entrarem pelas beiradas da tela. Na hora certa, é só copiar.
- **Não fica parado na fila.** Uma imagem pronta só pode ir para a tela na pequena pausa entre uma imagem da TV e a outra. Antes o motor esperava essa pausa sem fazer nada. Agora ele deixa a imagem pronta e já começa a seguinte. Isso tem um preço: os botões são lidos mais cedo, e você vê a resposta uma imagem depois. Por isso, desde a versão 1.0.4, só vale para os lugares pesados, que precisam. Nos outros, o Crono responde tão rápido quanto no SNES.
- **Em lugar pesado, desenha uma imagem inteira e só move a seguinte.** Desenhar trinta pessoas de novo demora mais que uma imagem da TV. Então, entre duas imagens inteiras, o jogo mostra uma ou duas "leves": os mesmos desenhos, levados para o lugar novo. O cenário rola, e o Crono e os amigos andam. O olho acompanha o movimento, e ele é liso.
- **Se mesmo assim atrasar, recupera aos poucos,** um passo por vez, para ninguém dar pulo.

**Nos arquivos:** `jogo/ferramentas/cena_grande.py`, `jogo/src/rola.c`, `jogo/ferramentas/mapas/agua.py`; a corrida lisa está em `jogo/src/main.c` e `jogo/src/tela.c`.

## 9. Personagens e animações

Cada personagem do SNES é um conjunto de pedacinhos montados como um quebra-cabeça para cada pose. Mantivemos assim: cada conjunto de desenhos entra no cartucho **uma vez só**, e cada pose é apenas uma lista dizendo que pedaço vai em que lugar. As cores são aplicadas quando o pedaço vai para a tela, conforme a cena, e por isso o mesmo guarda serve de dia e de noite.

O comportamento também sai da ROM: velocidade ao andar, colisão, qual é o próximo quadro do passo, quem fica na frente, como o grupo segue o Crono. Comparados com o jogo de SNES, 4.210 de 4.336 personagens estavam no mesmo lugar e na mesma pose.

Até a espada do Crono acompanha o jogo: ela muda de cor quando você troca a arma.

**Nos arquivos:** `jogo/ferramentas/fichas.py` (desenhos e poses), `jogo/src/objetos.c` (movimento, colisão, desenho).

## 10. A história: roteiros e textos

A história de *Chrono Trigger* não fica dentro do programa principal. Cada cena tem um **roteiro**, e nele cada pessoa e cada porta tem a sua listinha de ordens: "anda até aqui", "vira", "diz isto", "se o jogador já fez aquilo, então...".

Para um port, essa é uma ótima notícia. Se o motor entende as ordens, a história inteira vem junto: segredos, missões paralelas e as cenas que mudam com o que você já fez.

São 155.800 ordens na ROM, de 263 tipos diferentes. O conversor lê todas e o motor cumpre, na mesma ordem e com os mesmos tempos de espera. Se algum dia o conversor encontrar uma ordem que não conhece, a montagem **para e avisa**. Nada é pulado calado.

Os textos também saem da ROM, com os nomes que você deu aos personagens, as pausas, a velocidade que você escolheu e as perguntas com resposta.

**Nos arquivos:** `jogo/ferramentas/roteiros.py` (lê os roteiros), `jogo/src/roteiro.c` (cumpre as ordens), `jogo/src/fala.c` (caixa de texto), `jogo/ferramentas/letras.py` (compacta os textos). Quer ler o roteiro de uma cena? Rode `python ferramentas\ver_roteiro.py 84` dentro de `jogo`.

## 11. Batalhas

Como no original, a batalha acontece no lugar onde você está, sem tela separada. São 192 cenas com batalhas, 237 inimigos e 415 técnicas e itens.

Aqui, uma batalha são duas coisas diferentes:

**As regras.** Quem age primeiro, como enchem as barras de tempo, o que cada inimigo decide, quanto dano causa, veneno, sono, experiência, itens. Isso é o código de máquina do original, traduzido por um programa para o processador do Mega Drive. Não copiamos fórmula de nenhum guia. Num teste com 4.500 golpes, o código traduzido deu o mesmo resultado do original em todos.

**O espetáculo.** No SNES, cada golpe tem o próprio roteirinho: "corre até o inimigo, levanta a espada, solta três faíscas, treme a tela". O motor lê esse mesmo roteiro. Os desenhos dos efeitos saem da ROM, e o que depende de transparência usa as soluções da [parte 7](#7-névoa-luz-neve-e-outros-efeitos-visuais). É por isso que algumas magias têm um disco cheio onde o SNES mostra um transparente.

**Nos arquivos:** `jogo/ferramentas/regras.py` e `jogo/ferramentas/traduz_regras.py` (traduzem as regras), `jogo/ferramentas/golpe_motor.py` e `jogo/ferramentas/golpe_dados.py` (golpes), `jogo/src/batalha.c`, `jogo/src/golpe.c`, `jogo/src/efeito_tela.c`.

## 12. Mapas do mundo e viagem no tempo

Os mapas do mundo são quase outro jogo dentro do jogo, com programa próprio: andar, entrar nos lugares, voar com a Epoch, montar no Dactyl, as nuvens, o seletor de épocas.

Então receberam o mesmo tratamento das batalhas. O programa do mapa original foi traduzido inteiro, e o desenho foi escrito para o Mega Drive. Os 8 mapas estão lá, com os roteiros deles, o mapa que abre com o Select, a escolha da época na Epoch e a vista de cima em perspectiva.

**Nos arquivos:** `jogo/ferramentas/mapas/` (conversores e tradutor), `jogo/src/mundo.c`, `jogo/src/mundo_motor.c`, `jogo/src/mapao.c`, `jogo/src/dial.c`, `jogo/src/persp.c`.

## 13. Mode 7: a corrida, o relógio, os túneis

O Mode 7 é o truque mais famoso do SNES: o chip de vídeo pega uma imagem plana e gira, estica ou deita como se fosse um chão. O Mega Drive não tem nada parecido. O nosso cartucho também não leva chip extra, então **o processador do console faz todo o trabalho**, em assembly.

Não existe um truque único para tudo. Cada cena usa o mais barato que funciona:

- **A pista da corrida de motos.** Enquanto a pista segue em frente, cada linha da TV é deslocada separadamente, e é isso que dá a profundidade. Roda a 60 imagens por segundo. As regras da corrida (velocidade, turbo, batidas, quem ganha) são o programa original, traduzido.
- **As vistas que giram** (largada e chegada da corrida, os finais). Aqui o processador calcula a imagem ponto a ponto, em blocos pequenos, percorrendo o desenho original na diagonal. Faz de 14 a 20 imagens novas por segundo, enquanto o céu, as motos e as letras continuam a 60.
- **O relógio.** O fundo dele ondula, e tem um desenho próprio, a 18,7 imagens novas por segundo. Os ponteiros e as letras andam a 60.
- **Os túneis do tempo.** O console desenha as faixas de cor uma vez e depois só desloca cada linha. Rodam a 60 imagens por segundo.

**Como um processador consegue girar um chão inteiro?** Esta é a parte mais difícil, e a ideia cabe em quatro passos:

1. **Cada linha do chão é uma caminhada reta sobre a imagem original.** Perto do horizonte os passos são compridos, perto dos pés são curtos. Todas as linhas andam na mesma direção: a da câmera.
2. **Então o caminho é calculado uma vez só por imagem.** O motor anota onde estaria depois de cada passinho.
3. **Depois ele escreve um pequeno programa para si mesmo**, em que cada instrução já leva o lugar do seu ponto: "copie o ponto que está 12 casas adiante, o que está 525 casas adiante...". Na hora de desenhar não sobra conta nenhuma. Isso é mais de duas vezes mais rápido do que calcular ponto por ponto.
4. **Ele desenha menos do que mostra.** 64 fileiras de 128 pontos viram 168 linhas de 256, porque dá para mandar o chip de vídeo repetir uma linha, e cada ponto tem dois de largura.

À esquerda, o que a fórmula dá. À direita, a mesma vista no Mega Drive:

![A fórmula e o Mega Drive](examples/turning_floor/formula.png)

**Quer fazer você mesmo?** O [guia técnico](GUIA_TECNICO.md#1-mode-7-sem-mode-7) explica cada motor com as fórmulas, o código, o orçamento de tempo e os erros. E o [`examples/turning_floor`](examples/turning_floor/) é um chão pequeno, sem nada do jogo dentro: monte, dirija e ponha a sua própria imagem nele.

**Nos arquivos:** `jogo/src/m7/` (`m7_giro.c` gira, `cena_corrida.c` é a corrida, `cena_tunel.c` os túneis), `jogo/ferramentas/corrida_regras.py` (regras da corrida), `modo7/` (conversores dos desenhos).

## 14. Músicas

O SNES toca *gravações* de instrumentos. O Mega Drive tem um **sintetizador FM**: ele faz o som por cálculo, como um teclado dos anos 80. A mesma partitura tocada nos dois nunca soa igual. O trabalho é chegar o mais perto possível.

É isto que acontece com cada uma das 82 músicas durante a montagem:

1. **Deixamos o original tocar sozinho.** O programa de som do jogo de SNES roda no seu PC, numa simulação do chip de som dele. Enquanto toca, anotamos tudo: cada nota, quando começa e termina, altura, volume, lado e eco. Nada é tirado de ouvido.
2. **Procuramos os instrumentos.** Uma voz FM tem dezenas de ajustes. Para cada instrumento, em cada altura em que ele toca, um programa testa combinações e fica com a que soa mais perto da gravação original. O sino é um caso especial: os tons dele não seguem uma regra simples, e por isso o da abertura é montado com 24 tons puros, um por um.
3. **O que o FM faz mal continua gravado.** Bateria, vozes e alguns instrumentos são gravações de verdade. Até três tocam ao mesmo tempo, cada uma com o próprio volume.
4. **Repartimos as vozes.** A música tem de caber nas vozes do console. Um programa testa as divisões e escolhe a que perde menos: cortar uma nota forte custa caro, cortar o fim de uma nota fraca custa pouco.
5. **Imitamos o eco.** O Mega Drive não tem, então as notas com eco somem mais devagar, seguindo a curva que o eco teria.
6. **Ouvimos o resultado.** Um programa toca todas as músicas no jogo pronto, ao lado do SNES, e dá uma nota para cada uma. Fizemos cada música de cinco jeitos e ficamos com o melhor de cada.

No console, um pequeno programa nosso roda no processador de som (o Z80). É uma versão modificada do XGM2, o motor de som do SGDK, e toca tudo sem deixar o jogo mais lento.

Ficou bom? Medimos, dentro do jogo e contra o SNES, as 26 músicas que a v0.1 também tinha: 17 estão mais perto do original agora, 4 estão iguais e 5 ficaram um pouco atrás. Continua com cara de Mega Drive, e nós gostamos disso.

**Nos arquivos:** `jogo/ferramentas/som/spc.py` e `jogo/ferramentas/som/notas_rom.py` (tocam o original e anotam as notas), `jogo/ferramentas/som/timbre_auto.py` (acha os instrumentos), `jogo/ferramentas/som/senos.py` (procura de novo, pelo ouvido), `jogo/ferramentas/som/aditiva.py` (o sino), `jogo/ferramentas/som/toca_md.py` (reparte as vozes), `jogo/motor_som/` (o motor de som).

## 15. Efeitos sonoros

Espadas, portas, cursores, trovões: são 356, contando os que só existem na batalha.

O som exato de cada efeito é calculado a partir da ROM. Depois o conversor faz **várias versões** dele: gravado de jeitos diferentes, com ou sem a voz de chiado do Mega Drive, ou feito só com tons simples. Compara cada versão com o original e fica com a mais parecida. Nos efeitos que não acabam, como vento ou motor, o programa acha a parte que se repete, para você não ouvir a emenda.

Durante o jogo, um efeito pega emprestada da música uma das três vozes gravadas e devolve no fim. O SNES faz o mesmo.

**Nos arquivos:** `jogo/ferramentas/som/efeito_exato.py`, `jogo/ferramentas/som/efeitos_md.py`, `jogo/ferramentas/som_banco.py`, `jogo/src/som.c`.

## 16. Menus, lojas e jogos salvos

Equipamento, técnicas, itens, lojas, escolha de nomes, grupo, opções, salvar e carregar, New Game +: tudo isso é o programa de menus do original, traduzido inteiro para o processador do Mega Drive. Por isso os preços, a ordem dos itens e as manias do menu são os mesmos. Só o desenho na tela é nosso.

**Os seus jogos salvos viajam.** Eles são guardados no mesmo formato do SNES. Abrimos 48 saves do SNES e salvamos de novo nos dois consoles: 47 saíram idênticos, byte por byte (fora o relógio e o número de sorteio), e o outro difere em um bit.

O programa também descobre como o seu cartucho ou emulador guarda os jogos salvos, porque os cartuchos grandes fazem isso de mais de um jeito.

**Nos arquivos:** `jogo/ferramentas/menu_regras.py` (traduz), `jogo/src/menu_tela.c` (desenha e salva).

## 17. Roda num Mega Drive de verdade?

É um programa de Mega Drive de verdade: usa só o que o console tem, sem chip ajudante. O que ele precisa é de um cartucho com troca de bancos e espaço para 15 MB.

- **Cartucho comum de 4 MB: não.** Veja a [parte 3](#3-por-que-não-cabe-num-cartucho-normal-de-4-mb).
- **Cartuchos regraváveis**, os que levam cartão de memória: depende do tamanho. O [Mega EverDrive X7](https://krikzz.com/store/home/33-mega-everdrive-x7.html) aceita jogos de até 15 MB, exatamente o nosso tamanho, e foi por causa dele que paramos nos 15. O [Mega EverDrive Pro](https://krikzz.com/our-products/cartridges/mega-everdrive-pro.html) tem 16 MB. O X3, o X5 e o Core param nos 7 MB, então não cabe.
- **Emuladores:** sim. Usamos o Genesis Plus GX (também dentro do RetroArch) e o BlastEm o tempo todo.

> [!NOTE]
> **Sendo sincero com você: de um console de verdade, só temos uma foto até agora.** Um jogador publicou a tela de título rodando num Sega Nomad, o Mega Drive portátil, com um Mega EverDrive Pro. Como vai o resto do jogo ali, com som, batalhas e jogos salvos, ninguém nos contou ainda. Os nossos testes foram em dois emuladores. Se você tem um desses cartuchos, o seu relato ajudaria muito, dando certo ou não.

A montagem faz dois arquivos com o mesmo jogo. Só muda a primeira linha do cabeçalho, porque cada programa reconhece jogos grandes por um nome diferente:

| Arquivo | Para |
| --- | --- |
| `jogo\out\rom.bin` | RetroArch, Genesis Plus GX |
| `jogo\out\rom_everdrive.bin` | cartuchos regraváveis, BlastEm |

## 18. Como sabemos que está perto do original

A olho a gente cansa, e perdoa coisas. Então fizemos **juízes**: programas que jogam o SNES e este port ao mesmo tempo, com os mesmos botões, e comparam a imagem, os personagens, os textos, as batalhas e o som.

| O que foi comparado | Igual ao SNES |
| --- | --- |
| Entradas em cenas, em pontos diferentes da história (as 512, algumas mais de uma vez) | 553 de 618 |
| Personagens no mesmo lugar e na mesma pose | 4.210 de 4.336 |
| Textos | 4.820 de 4.912 |
| Situações com a música e os efeitos certos | 611 de 618 |
| Botões ao acaso, 44 horas de jogo | 0 travamentos |

As quatro primeiras linhas foram medidas na versão 1.0. A comparação foi repetida nas versões seguintes: as cenas deram 557 de 618 na 1.0.2 e 556 na 1.0.3, e as músicas deram 610 e 611.

Um juiz mede. Ele não tem gosto, e não substitui uma pessoa jogando. O que ainda está diferente está escrito no [ROADMAP.md](ROADMAP.md) (em inglês), sem maquiagem.

**Nos arquivos:** `jogo/testes/` e `jogo/testes/juizes/`.

## 19. O que acontece quando você manda montar

Você solta a sua ROM em cima do `install.cmd` e espera. Enquanto você toma um café (ou dois: a primeira vez leva de 60 a 90 minutos num PC rápido), acontece isto:

1. **A sua ROM é conferida.** Tem de ser a versão norte-americana. Se não for, o programa avisa e para.
2. **O som** é tocado, anotado e convertido.
3. **As cenas de Mode 7** e as regras da corrida são convertidas.
4. **Os mapas do mundo, as regras de batalha, os golpes e os efeitos** são traduzidos e convertidos.
5. **As 512 cenas** são convertidas, várias ao mesmo tempo.
6. **Uma conferência** garante que nada da ROM ficou de fora calado.
7. **Os créditos, a tela de batalha e os menus** são preparados.
8. **O compilador** transforma tudo num programa de Mega Drive, e o cartucho é arrumado em bancos.

Se um passo falha, a montagem para ali, diz por quê e mostra o comando para continuar daquele ponto. As próximas montagens só refazem o que mudou.

O passo a passo, com o que fazer se algo der errado, está no [COMO_USAR.md](COMO_USAR.md).

## 20. Quero mudar alguma coisa. Por onde começo?

Que bom! O caminho mais fácil:

1. Monte o jogo uma vez, como diz o [COMO_USAR.md](COMO_USAR.md).
2. Escolha algo pequeno no [ROADMAP.md](ROADMAP.md) (em inglês), ou algo que você viu jogando.
3. Ache o arquivo na tabela abaixo.
4. Teste a sua mudança numa cena: `python testes\try_scenes.py 84`, dentro de `jogo`. Ele monta uma ROM pequena só com aquela cena e compara com o SNES.
5. Mande para nós. O [CONTRIBUTING.md](CONTRIBUTING.md) (em inglês) explica como.

| Quero mudar... | Olhe em |
| --- | --- |
| as cores de uma cena | `jogo/ferramentas/refina.py`, `jogo/ferramentas/fino.py` |
| o que uma cena mostra | `jogo/ferramentas/cena_grande.py`, `jogo/ferramentas/converter.py` |
| como as pessoas andam ou se animam | `jogo/src/objetos.c` |
| a caixa de texto | `jogo/src/fala.c` |
| a aparência de uma magia | `jogo/src/golpe.c`, `jogo/src/efeito_tela.c` |
| um instrumento das músicas | `jogo/ferramentas/som/timbre_auto.py` |
| um efeito sonoro | `jogo/ferramentas/som/efeitos_md.py` |
| o menu na tela | `jogo/src/menu_tela.c` |
| a corrida de motos | `jogo/src/m7/cena_corrida.c` |
| a velocidade do jogo | `jogo/src/main.c`, `jogo/src/tela.c`, `jogo/src/rola.c`, `jogo/src/objetos.c` |

O [CONTINUING.md](CONTINUING.md) (em inglês) vai mais fundo, e o [`jogo/FILES.md`](jogo/FILES.md) diz o que cada arquivo faz.

## 21. Perguntas que você pode ter

**Preciso ter a minha cópia do jogo?** Sim. *Chrono Trigger* é da Square Enix, e as ferramentas montam tudo a partir da sua própria cópia.

**É um emulador?** Não. O console roda um programa feito para ele. A simulação do SNES só roda no seu PC, durante a montagem, para ler as músicas e comparar os resultados.

**Por que um lugar cheio roda mais devagar que no SNES?** Porque lá os chips de vídeo fazem boa parte do trabalho, e aqui quem faz é o processador. A versão 1.0.3 tirou a maior parte dessa diferença; a [parte 8](#como-a-corrida-fica-lisa) conta como. O que sobrou está no [roadmap](ROADMAP.md).

**Funciona com a versão japonesa, a europeia ou uma ROM traduzida para o português?** Não. As ferramentas procuram cada coisa no endereço exato da versão norte-americana.

**Dá para usar isto para portar outro jogo?** Diretamente, não: ele só conhece os formatos deste jogo. Mas as ideias, o motor, o tradutor de código de máquina, o conversor de som e os juízes são de código aberto, e são um bom ponto de partida. A [parte 22](#22-portas-abertas-o-que-isto-ensina-para-outros-ports) diz o que dá para reaproveitar, e como.

**O jogo inteiro está aí?** Todas as cenas, batalhas, mapas, músicas e roteiros da ROM foram convertidos. Ninguém jogou a história inteira, do começo ao fim, de uma vez só ainda. Então você pode achar algo que nós não vimos.

**Foi feito com IA?** O jogo, não: a história, os desenhos e as músicas são os originais, lidos da sua ROM e traduzidos. O programa que traduz, sim: o motor e as ferramentas foram escritos com o Claude Code, um agente de programação com IA, dirigido e testado por uma pessoa. Na hora de montar a ROM, nenhuma IA roda: são programas comuns, que seguem regras fixas. O README tem [uma tabela com a origem de cada parte](README.md#is-this-an-ai-game), em inglês.

## 22. Portas abertas: o que isto ensina para outros ports

Este projeto começou com uma pergunta sobre um jogo. No caminho, tivemos de descobrir como dizer numa máquina o que foi escrito para a outra, e isso serve a quem quiser tentar outro port, ou a quem só tem curiosidade de saber como esses consoles pensam.

### Onde as duas máquinas discordam

Os dois processadores somam, comparam e pulam. O problema está nos costumes:

| O costume | SNES (65816) | Mega Drive (68000) | O que o tradutor faz |
| --- | --- | --- | --- |
| **Qual metade do número vem primeiro na memória** | a pequena | a grande | Guarda a memória do SNES de trás para a frente (veja abaixo) |
| **O tamanho do número** | O programa muda o processador entre 8 e 16 bits no meio do caminho, e os mesmos bytes passam a querer dizer outra coisa | Cada instrução diz o próprio tamanho | Segue todos os caminhos do programa e lembra o tamanho em cada ponto. Se uma rotina é usada nos dois tamanhos, ele escreve duas versões |
| **Recados deixados depois de cada conta** ("deu zero", "deu negativo", "foi um") | Muitas instruções deixam, até uma simples leitura | Também, mas não nos mesmos casos, e depois de uma subtração o "foi um" quer dizer o contrário | Olha adiante e só escreve os recados que alguém vai ler. |
| **Memória de trabalho** | 128 KB | 64 KB | Dá lugar só às partes que as regras usam mesmo. Se o programa pedir um endereço sem lugar, a montagem para e avisa |

**A memória de trás para a frente** é a nossa preferida. Pegue o número 258, que é 1 × 256 + 2. O SNES escreve `2, 1`, e o Mega Drive espera `1, 2`. Trocar as duas metades a cada leitura custaria tempo em toda linha das regras. Mas, se a memória inteira é guardada do último byte para o primeiro, `2, 1` vira `1, 2` sozinho, e o 68000 lê de uma vez. Só precisa de um desvio quando o número começa num endereço ímpar, porque dali o 68000 se recusa a ler dois bytes juntos.

### Uma tradução, duas línguas

O tradutor escreve o mesmo programa duas vezes: em **C**, para o Mega Drive, e em **JavaScript**, para o PC. A segunda só existe para ser testada. Ela roda ao lado de um processador de SNES simulado, que executa o código original, com a mesma memória e os mesmos botões, e os resultados são comparados. Assim um erro aparece no PC, muito antes de existir imagem na tela.

### O que dá para levar

| Peça | O que faz | O que está preso a este jogo |
| --- | --- | --- |
| `jogo/ferramentas/traduz_regras.py` | Código de máquina do 65816 → C e JavaScript | É preciso dizer onde cada programa começa, quais bytes são código e onde cortar (desenho e som ficam de fora). Aqui ele traduziu quatro programas separados: batalhas, menus, mapas do mundo e corrida de moto |
| `jogo/ferramentas/regras/cpu.js` | O processador do SNES em JavaScript, para rodar a lógica original no PC | Pouco: ele roda o código que recebe, a partir de um momento salvo do jogo |
| `jogo/ferramentas/som/spc.py` | Roda o programa de som do SNES e anota tudo o que ele manda ao chip de som | O jeito de pedir uma música muda de jogo para jogo |
| `jogo/ferramentas/som/timbre_auto.py` | Recebe uma gravação e acha os ajustes do sintetizador FM que soam mais perto dela | Quase nada: ele trabalha a partir do próprio som |
| `jogo/ferramentas/cores.py` | Escolhe as cores do Mega Drive mais próximas das originais | A ideia serve para qualquer imagem. O que a alimenta conhece as cenas deste jogo |
| `jogo/src/m7/m7_giro.c` | Gira e estica uma imagem plana por programa | Funciona sozinho: o [`examples/turning_floor`](examples/turning_floor/) o usa fora do jogo, e o [guia técnico](GUIA_TECNICO.md#110-use-no-seu-projeto) mostra como |
| `jogo/ferramentas/cartucho.py`, `jogo/src/bancos.c` | Jogos de mais de 4 MB, com troca de bancos | A divisão das 8 janelas foi decidida para este jogo |

### Se você quiser tentar outro jogo

Esta é a ordem que seguiríamos hoje, depois de errar várias coisas:

1. **Faça o juiz primeiro.** Antes de desenhar qualquer coisa, tenha um programa que rode o original, aperte botões e guarde o que vê. Sem ele, é palpite.
2. **Ache o que já está escrito como dado.** Roteiros, mapas e tabelas vêm quase de graça depois que você entende o formato. Neste jogo, isso foi a história inteira.
3. **Traduza as regras, não imite.** Copiar uma fórmula de um guia é rápido. Descobrir o que o guia não contou, não é.
4. **Escreva o desenho e o som do zero**, para a máquina de destino. Aqui os dois consoles não têm nada em comum, e imitar o chip de vídeo do outro é lento demais.
5. **Decida cedo o que o PC prepara e o que o console faz.** O que vai pronto no cartucho é rápido e grande. O que é feito na hora é pequeno e lento. Quase toda escolha deste port foi sobre isso.
6. **Jogue como jogador.** Os nossos juízes aprovaram cenas que se arrastavam, porque nenhum deles entrava pela porta e corria. Meça isso também.

Se tentar, conte para a gente nas [discussões](https://github.com/martinsomorg-cpu/ChronoTriggerGenesis/discussions). Vamos adorar ver.

## Pequeno dicionário

- **ROM:** o arquivo com o conteúdo de um cartucho.
- **Banco:** uma fatia de 512 KB do cartucho.
- **Bloco (tile):** um quadradinho de 8 × 8 pontos. O cenário é feito deles.
- **Paleta:** um conjunto de 16 cores que um desenho pode usar.
- **Sprite:** uma figura que se mexe livre por cima do cenário.
- **FM:** um jeito de fazer som por cálculo, usado pelo sintetizador do Mega Drive (o chip YM2612).
- **68000 e Z80:** os dois processadores do Mega Drive. O primeiro roda o jogo, o segundo cuida do som.
- **65816:** o processador do SNES.
- **Assembly:** a linguagem mais próxima da máquina. Difícil de escrever, muito rápida.
- **SGDK:** o kit gratuito usado para fazer programas para o Mega Drive.
- **Cabeçalho:** as primeiras linhas de um arquivo de ROM, com o nome do jogo e o tipo de cartucho.
