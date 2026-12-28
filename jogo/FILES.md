# The files

Made by a program from the first line of each file, so it is in the language of the file (mostly Portuguese).

## jogo/ferramentas

| File | What it does |
| --- | --- |
| `amostras.py` | Amostras de som do original: le da ROM e prepara notas prontas (com volume e eco) para os 3 canais de som gravado do Mega Drive. |
| `aperta.py` | Cena com mais desenhos ao mesmo tempo na tela do que cabem na memoria de video (624 lugares): junta os mais parecidos, so nas janelas que passam. |
| `batalha.py` | Dados da batalha (src/batalha_dados.c/h), tudo tirado da ROM: letras 8x8 da luta (fonte sem compressao, 2 bits por ponto), rotulos HP e MP, barra de tempo, |
| `blastem_ram.py` | Joga a ROM no BlastEm (a copia de teste em out/blastem) e le a RAM do jogo direto da memoria do programa. |
| `camada3.py` | A camada 3 dos efeitos de tela dos golpes (cristal, aneis, fogo...), lida da ROM: CD:0EBD (carga), CD:107D (mapas) e CF:8000 (desenhos). |
| `cartucho.py` | Arruma a ROM alem dos 4 MB (troca de bancos do cartucho, 512 KB por banco). |
| `cena_grande.py` | Cenario com rolagem (Feira e parecidos): as duas camadas da cena, com a luz ou sombra da camada 3 ja somada, viram pecas e cores do Mega Drive. |
| `cenas_feitas.py` | As cenas do jogo que ja foram convertidas. Cena nova: por o numero aqui, e so aqui (converter.py e efeitos.py leem esta lista). |
| `cenas_fita.py` | As cenas sem jogador da abertura: que quadros do original, que camadas em cada plano. alto: o original mostra as 224 linhas (nas outras a imagem acaba na 211). |
| `cobertura.py` | Mapa de cobertura: tudo que existe na ROM do SNES, contado nas tabelas dela, e o que o porter ja faz de cada coisa. |
| `confere_falas.py` | Todas as falas do jogo passam pelo leitor (rom.fala)? Lista os codigos usados, as que param e as letras que nao temos: python ferramentas/confere_falas.py |
| `converter.py` | Converte o jogo original (lido direto da ROM por rom.py) em tabelas C para o jogo. |
| `cores.py` | Escolhe as cores do Mega Drive (512 possiveis, 15 por paleta) que mais se parecem com as do original. |
| `corrida_regras.py` | As regras da corrida de moto tiradas da ROM: o programa do SNES (bloco comprimido 3 da tabela FE:0000, roda em 7E:3000) vira C, inteiro, por traduz_regras.py. |
| `creditos.py` | O texto dos creditos que o roteiro escreve por cima da cena (comandos 29, 2A, 2B, 2C, 2F e 32; C0:274D). Da ROM: as letras (FD:0000, comprimidas) e o texto (FD:A000). |
| `degrau.py` | Degrau entre blocos: o erro de claridade muda de um quadrado de 8 pontos para o vizinho onde o original e liso, e aparecem quadrados que o SNES nao tem. |
| `desmonta.py` | Le o codigo da ROM original (processador 65816), para descobrir as regras do jogo. |
| `efeitos.py` | Converte os efeitos sonoros gravados do SNES (gravar_efeitos.py) para o Mega Drive, no mesmo nivel das musicas. Dois jeitos: |
| `efeitos_rom.py` | Desenhos dos efeitos de golpe, lidos da ROM: pacotes de 32 blocos (CF:A000 a arrumacao, D0:0000 os blocos de 2 bits, CF:E000 o grupo de cores), |
| `efeitos_tela.py` | Efeitos de tela dos golpes, lidos da ROM: o segundo interpretador da luta (CD:1609 / CD:1654, tabela de comandos em CD:16B5). Cada efeito tem ate dois roteiros |
| `empacota.py` | Compacta uma musica XGM2 do jeito que o motor de som le. Substitui a etapa .xgm -> .xgc da ferramenta do SGDK, |
| `fichas.py` | Personagens no formato do jogo: cada conjunto de graficos entra uma vez na ROM, com as cores originais (1 a 12), |
| `fino.py` | Acabamento que nao gasta memoria de video nem quadro, depois que a cena ja esta montada (converter.grupo_cenas). |
| `fita.py` | Segunda metade da 'fita': escolhe as cores, corta em pecas do Mega Drive, distribui a memoria de video e escreve a lista do que |
| `fontes.py` | Cenas em que o SNES usa truques que o Mega Drive nao tem (girar e aproximar, rolagem por coluna): aqui a imagem ja sai pronta, em celulas. |
| `golpe_dados.py` | Todos os golpes do jogo (herois, tecnicas, itens e inimigos), prontos para o interpretador do Mega Drive (src/golpe.c): roteiros, animacoes e desenhos dos |
| `golpe_motor.py` | O motor de animacao dos golpes (servico 4 da luta: C1:4058 a 7C2A, CC:F06B a F364 e quem move, CF:EC78 a F977) entra na mesma traducao das regras. |
| `golpes_rom.py` | Roteiros dos golpes do jogo inteiro, lidos da ROM (o interpretador original fica em C1:4C9E, com a tabela de comandos em C1:7A6B). |
| `gravar_efeitos.py` | Grava do SNES os efeitos sonoros (comando E8 dos roteiros), um a um, sem musica. |
| `igual_rom.py` | Duas ROMs nossas tocam a mesma coisa? Compara imagem (todos os quadros) e som, com os mesmos botoes. Para mudancas que nao deviam aparecer. |
| `junta_regras.py` | Junta o que se repete no codigo traduzido do SNES (saida de traduz_regras.py, em C), sem mudar o que ele faz. 27/12/2026 |
| `letras.py` | As falas saem em codigos de Huffman que dependem da letra anterior: metade do cartucho, e o jogo le uma letra por vez (fala.c, decifra). As contagens saem de todas as falas da ROM. |
| `lugares.py` | Uma lista de lugares na memoria de video para varias cenas do mesmo grupo. Cada cena precisa saber em que lugar entra cada desenho (cena_grande.lugares). Quando as contas de duas cenas cabem |
| `luz.py` | Parte 13: luz das janelas e do altar por cima dos personagens. |
| `luz_presa.py` | A luz presa a tela (cenas 392, 393 e 394): no SNES a camada 3 nao anda com a camera e soma 13 de 31 em volta de um octogono, onde nao soma nada: o meio da tela fica na cor do cenario e a volta, clarea |
| `m7_dados.py` | The filmed scenes, the race, the tunnel and the clock (Mode 7), all from your ROM: runs modo7/ferramentas/gera_tudo.py and puts what it made where the game reads it. python ferramentas/m7_dados.py [-- |
| `m7_ld.py` | A memoria das cenas de Mode 7 no mapa de montagem: nenhum byte fixo. Tudo fica por cima da memoria que a cena do jogo devolve ao fechar (o alto do monte do MEM_alloc, ate MEMORY_HIGH) |
| `make_captures.py` | Captures the three things the converters still take from a running game, by playing your ROM with no window for a few seconds: |
| `mapas/agua.py` | As cores das aguas dos mapas-mundi, escolhidas em conjunto. O SNES gira 3 ou 4 tons quase iguais entre lugares vizinhos: a media da agua fica parada e so o desenho anda. |
| `mapas/aperta.py` | Aperta e confere: aperta(bytes, pedaco=16384) -> [bytes ZX0 de cada pedaco] (cada um com tamanho par). Guarda o que ja fez em aperto/feito (pelo conteudo). |
| `mapas/base8.py` | O que os 8 mapas tem: blocos de 16 x 16 (com os que o roteiro troca), desenhos achatados, cores |
| `mapas/cena_rom.py` | A memoria de video de um mapa-mundi montada so com a ROM, como o carregador do SNES (C2:2CC4): nao precisa de emulador nem de estado guardado. |
| `mapas/cores8.py` | Cores dos 8 mapas: 3 paletas de 15; cada lugar da paleta segue UMA cor do SNES (o roteiro e as aguas mexem nela em tempo de jogo). |
| `mapas/cores9.py` | Paletas dos 8 mapas, segunda parte: parte de cores8.paletas() e afina as 45 cores, a troca de cor e a paleta de cada tile. |
| `mapas/dial_dados.py` | O seletor de epocas da Epoch (C2:6A34): as ondas que giram, o relogio, os nomes e as cores. python dial_dados.py -> confere com out/dial_12.npz e faz out/zoom.png |
| `mapas/instala.py` | Os 8 mapas-mundi, o Select, o seletor de epocas e a vista em perspectiva: tudo sai da ROM do jogo que esta em dados_privados/. |
| `mapas/mapao.py` | O mapa do Select (C2:631F): o mapa-mundi inteiro em 96 x 128 pontos, um ponto por meia celula. |
| `mapas/mapao_cores.py` | As 15 cores de cada mapa do Select |
| `mapas/mundo_dados.py` | Dados dos 8 mapas-mundi para o motor traduzido e para o desenho -> banca/dados/*.bin, banca/src/mundo_dados.s e .h (saem da ROM do jogo: nao publicar) |
| `mapas/mundo_img.py` | Imagem dos 8 mapas-mundi no Mega Drive -> banca/dados/mN_*.bin (saem da ROM do jogo: nao publicar). Le out/paletas_N.pkl (busca9.py) |
| `mapas/mundo_jogo.py` | Tudo que o mapa-mundi do jogo precisa -> JOGO/out/mundo/*.bin, JOGO/src/mundo_dados.s e .h, JOGO/src/mundo_rom.s (saem da ROM do jogo: nao publicar) |
| `mapas/mundo_nomes.py` | Letras e largura (pixels) de cada nome de lugar, com as larguras da ROM (C2:60E6). |
| `mapas/mundo_regras.py` | O motor do mapa-mundi tirado da ROM: o codigo do original (tarefas, roteiro, herois, seguidores, Epoch, Dactyl, gatilhos, cores: C2:0471 a 7DE3 e C6:E000 a F000) vira linguagem do 68000. |
| `mapas/nave4.py` | A nave submersa do mapa 4 (camada 1, linha 5 de cores): mede onde esta e como fica no plano A. |
| `mapas/onde.py` | Onde esta cada coisa. J: a pasta do jogo (com ferramentas/ e dados_privados/); AQ: esta pasta, com as escolhas (dados/); OUT: rascunho |
| `mapas/persp_dados.py` | A cena do mapa em perspectiva (C6:E90F, mapa 0): textura, ceu e cores. Tudo sai da ROM; o ceu foi conferido com o SNES (115,80,B) |
| `mapas/roteiro_mapa.py` | Desmonta o roteiro de um mapa-mundi: python roteiro_mapa.py N -> texto. Seguindo os desvios; o que ninguem alcanca fica de fora. |
| `mapas/sprites9.py` | Cores dos sprites dos 8 mapas: que linha de cores do SNES cada desenho usa (roteiro + animacoes) e, por grupo de herois, as 13 cores da paleta 3 e a linha do Mega de cada linha do SNES |
| `menu_regras.py` | O menu, as lojas, a troca do grupo, o nome e os arquivos salvos tirados da ROM: o codigo do original (C2:8000 a FE0A) vira linguagem do 68000, inteiro. |
| `mistura.py` | Caixas do SNES (degrade liso de cinza azulado) com as 15 cores de uma paleta do Mega Drive: cada ponto escolhe entre duas cores numa trama fixa de 4x4, para |
| `motor_som.py` | Monta o motor de som do jogo: a copia do XGM2 do SGDK (motor_som/) com volume por canal gravado, 3 canais, relogio exato e som de meio tamanho. |
| `mundo.py` | Mapa-mundi: os 8 mapas, o Select, o seletor de epocas e a vista em perspectiva saem da ROM em ferramentas/mapas (instala.py). Quem toca e src/mundo.c, com mundo_motor.c (as regras do original), mapao. |
| `mundo_rom.py` | Le um mapa-mundi da ROM original: blocos, colisao, saidas, musica e nomes dos lugares. |
| `musica.py` | Converte as musicas da ROM para o chip de som do Mega Drive (res/musica_NN.vgm, que o SGDK transforma em XGM2). |
| `neve.py` | A neve (camada 3 que anda, misturada por cima de tudo, com quase todos os pontos da mesma cor): os flocos e o passo de cada cena, tirados da ROM -> src/neve_dados.h (src/neve.c desenha). |
| `numera.py` | O numero de cada desenho ja diz o lugar dele na memoria de video. Sem isto, cada cena leva uma lista com o lugar de cada desenho. Aqui os lugares sao repartidos por igual e o desenho |
| `original.py` | Roda a ROM original do SNES sem janela, para servir de gabarito. |
| `partitura.py` | Le as musicas direto da ROM: 83 sequencias, 8 vozes cada. |
| `passeio.py` | Anda pelo original como um jogador, para guardar pontos de partida (estados) e imagens de gabarito. |
| `perda.py` | Quanto a imagem convertida perde para o melhor que o Mega Drive faria com o mesmo numero de cores. O conversor usa para escolher (grupo_cenas) e o juiz para reprovar (testes/juiz_imagem.py). |
| `placar.py` | Grava o placar de um juiz para a trava. grava(pasta do jogo, nome, {item: [passou, "o que deu"]}): fica preso a ROM que esta em out/rom.bin. |
| `portal.py` | O redemoinho do portal (gente 57 e 58, as duas metades do mesmo desenho) nas cenas com a janela redonda do SNES (FF 90). |
| `ppu.py` | Desmonta um quadro do SNES (estado guardado pelo emulador) em camadas, cores e personagens, com os efeitos por linha. |
| `pula.py` | Apoio aos testes: leva o jogo direto para uma cena (so no emulador, mexendo na memoria) e anda por ela. |
| `reaviva.py` | Segunda busca das cores do cenario, a partir do que refina() entregou. 28/12/2026 |
| `refina.py` | Acabamento das cores de um cenario, o mesmo para todos: melhora as paletas e a cor de cada ponto cobrando o erro de cada ponto E o da media de cada celula, e tambem o contraste entre pontos vizinhos. |
| `regras.py` | Regras da luta tiradas da ROM: o laco inteiro da batalha (tempo, decisoes dos inimigos, golpes, dano, estados, premios e niveis) vira C. |
| `relevo.py` | Devolve o desenho que virou mancha lisa na escolha das cores (cena_grande.converte). 27/12/2026 |
| `remendos.py` | As copias de pedacos do mapa que o roteiro da cena manda fazer (E4 e E5): portas, alavancas, pontes, paredes que somem. |
| `report.py` | Packs what an issue needs into jogo\out\report.zip: versions, the last build messages and the size and SHA-1 of the ROM you built. |
| `resto_cor.py` | Quando o roteiro escurece so parte das cores do cenario (2E 5x), a cor de mistura nao vai ao preto: sobra a camada que ele nao mexe (o roxo da 422, o desenho entalhado das 346 a 350 e 456 a 459). |
| `rolo.py` | Rolo: compressor de fita, para o que o Mega le em ordem durante a cena (listas de sprites, cores, letras). So bytes, para abrir aos poucos (rolo_ em src/cena_filme.c). |
| `rom.py` | Leitor da ROM original do jogo de SNES (USA). So le a ROM; nao depende de nenhum arquivo extraido. |
| `rom_confere.py` | Checks that jogo/dados_privados/rom.sfc is the ROM the tools expect: Chrono Trigger (SNES), USA, no copier header. |
| `roteiros.py` | Traduz os roteiros da ROM para os comandos do jogo (src/roteiro.c). |
| `som/amostra16.py` | Completa amostras.py da auditoria: o instrumento 16 do programa de som (onda de pulso que ele mesmo desenha na memoria) e as amostras sem altura definida (batidas), que davam erro. |
| `som/dsp.py` | O chip de som do SNES em conta: transforma a lista de registradores de spc.toca() no som de 32 kHz (amostras, envelope, chiado, modulacao, eco). Serve de fonte para os efeitos e de referencia para as  |
| `som/eco_snes.py` | Eco do SNES pela conta do proprio chip de som (registradores gravados na musica): quanto ele aumenta ou cancela cada nota, no tempo, e a cauda depois que ela acaba. |
| `som/efeito_exato.py` | Os efeitos sonoros direto da ROM: roda o programa de som do SNES com a ordem do efeito e calcula o som exato. python efeitos_rom.py PASTA [n...] -> PASTA/NNN.wav (32 kHz, 8 s ou ate acabar) |
| `som/efeitos_md.py` | Os efeitos sonoros no Mega Drive pela regra, sem numero posto a mao: python efeitos_md.py PASTA [n...] |
| `som/empacota2.py` | Empacota as partituras de todas as musicas juntas: os timbres vao para uma tabela so (cada um uma vez no cartucho) e o corte dos pedacos e o de menor tamanho. |
| `som/harmonicos.py` | Quanto cada harmonico tem de verdade na amostra do original, na altura em que a nota toca, contra o que a receita do sintetizador poe. excesso(amostra, semitom, hz, mult, atenuacao, atenuacao da base) |
| `som/meio.py` | Som gravado em metade do espaco: cada byte e um par de diferencas de um livro de 256 pares (2 paginas no Z80). O codificador procura o melhor caminho (feixe) |
| `som/musica_banco.py` | Refaz uma musica com o banco unico de sons: o FM fica igual; os sons gravados saem do banco, com volume, em ate 3 canais. Le o conversor da auditoria sem mudar nada la. |
| `som/notas_rom.py` | Le uma musica (ou efeito) pelo programa de som do SNES e devolve as notas prontas: quando comeca, quando solta, amostra, altura, volume de cada lado, envelope, eco e chiado, tudo exato e sem tabela a  |
| `som/onde.py` | Onde estao a ROM do usuario e o conversor de partitura do SGDK. |
| `som/spc.py` | Roda o programa de som do proprio SNES (lido da ROM da pessoa) num SPC700 emulado e anota tudo o que ele manda ao chip de som. |
| `som/timbre_auto.py` | Buscador de timbre do porter: para QUALQUER amostra do original, em cada altura em que ela toca, acha os 4 operadores do YM2612 que mais se parecem com ela. |
| `som/toca_md.py` | Qualquer musica da ROM no chip de som do Mega Drive, sem tabela a mao: as notas exatas vem de notas_rom.py, os canais sao repartidos por conta, o timbre e o achado por timbre_auto.py e as batidas vao  |
| `som_banco.py` | O som do jogo no cartucho: as 82 musicas, os timbres e os efeitos, ja convertidos da ROM (out/som, feito por som_gera.py; ou a pasta em CTMD_SOM). |
| `som_gera.py` | Gera da ROM do usuario todo o som do jogo, num comando so: python ferramentas/som_gera.py [etapa ...] |
| `tabelas_rom.py` | As tabelas de numeros do jogo que o motor usa: saem da ROM do usuario para src/tabelas_rom.h. Nenhuma fica escrita nos fontes. python ferramentas/tabelas_rom.py |
| `testar.py` | Joga a ROM sozinho (emulador sem janela) e confere o resultado. |
| `timbres.py` | Timbres do Mega Drive para cada instrumento do original, escolhidos pelos harmonicos medidos na amostra da ROM. |
| `tomada.py` | Primeira metade da 'fita': olha o original quadro a quadro e anota, para cada cena sem jogador (titulo, demonstracao, voo), |
| `traduz_regras.py` |  |
| `trava.py` | A trava: a ROM so sai como pronta se nada nela estiver reprovado, sem comparar ou sem conversao. |
| `ver_cena.py` | Entra direto em qualquer cena, no original e na nossa ROM, e poe as duas telas lado a lado. Serve para uma cena nova, antes de haver caminho jogado ate ela. |
| `ver_roteiro.py` | Lista o roteiro de uma cena, com as falas. Uso: python ferramentas/ver_roteiro.py <cena> [-r para numero de roteiro] > out/rot.txt |
| `vozes.sh` | uso: vozes.sh S musica segundos [vozes] (na musica 1 as vozes vao aos pares: "04 15 26 3"; o arquivo leva o nome da primeira) |

## jogo/src

| File | What it does |
| --- | --- |
| `abre.s` | Descompressor do formato ZX0 v2 (Einar Saukas), escrito para velocidade no 68000. void abre_zx0(const u8 *de, u8 *para); para: memoria comum, de qualquer endereco. |
| `bancos.c` | Troca de bancos do cartucho: a ROM passa de 4 MB, mas o processador so enxerga 4. O mapa esta explicado em ferramentas/cartucho.py. |
| `batalha.c` | Batalha, como no SNES: no proprio cenario, sem tela separada. Quem decide tudo (tempo, inimigos, dano, premios) sao as regras tiradas da ROM |
| `boot/rom_head.c` | include "genesis.h" |
| `boot/sega.s` | include "task_cst.h" |
| `camada3.c` | include "jogo.h" |
| `cortina.c` | FF 92 a 95: a cena abre ou fecha com uma cortina de borda rasgada (C3:01E4, WinFx_StepWipe). No SNES e a janela 2, com um limite por linha de TV; aqui e o plano de janela do |
| `coze.s` |  |
| `creditos.c` | tamanho: |
| `dial.c` | tamanho: |
| `efeito_tela.c` | include "jogo.h" |
| `facho.c` | Janela de cor do SNES: a cor do F1 somada so dentro de uma forma, por cima de tudo. FE = quatro pontos que andam em linha reta (fachos de luz); FF 97 = circulo que cresce, FF 98 = encolhe. |
| `fala.c` | tamanho: |
| `fita.c` | tamanho: |
| `formas.c` | As formas de luz dos golpes (circulos, feixes, triangulos). No SNES cada linha da tela tem o comeco e o fim de duas janelas, e a cor so soma ali dentro. |
| `golpe.c` | Os golpes do jogo. O motor (trilhas, contas, caminhos, movimentos, quadros dos sprites do efeito) e o do original, traduzido da ROM junto com as regras |
| `m7/cena_corrida.c` | A corrida de moto inteira: entrada, corrida, chegada. Usa o motor do chao (m7) e as regras (regras.c). |
| `m7/cena_filme.c` | Toca qualquer cena convertida por ferramentas/filme_md.py: partes de chao (motor de giro) e de fundo, sprites, cores e cargas de video, tudo no relogio da TV. |
| `m7/cena_gate.c` | FF 9B: o portal que leva o grupo depois da luta com o Magus (cena 172; programa 5 do modulo C3 do SNES, 7E:7092). Tabelas em ferramentas/gate9b.py. |
| `m7/cena_objeto.c` | O casco de Lavos no espaco (FF24), a cena inteira: ele chega girando de muito longe, some, passa rente a camera e cai na Terra. Trajeto medido no SNES quadro a quadro (out/filme_24.npz); as estrelas s |
| `m7/cena_tunel.c` | Tunel do tempo (FF80 a FF83), a 60 quadros por segundo e quase sem dados: o degrade de cada linha e desenhado uma vez na memoria de video, |
| `m7/corrida_som.c` | include "corrida_som.h" |
| `m7/filme_fundos.c` | Partes dos filmes sem o motor de giro: lua com nuvens, campo de estrelas, Terra com creditos. Todas a 60 quadros por segundo. |
| `m7/filme_telas.c` | Telas especiais fora do modo 7, como partes de filme a 60 quadros por segundo: imagem parada (FF 07 e FF 61), Black Omen (FF 23), estrelas com creditos e The End (FF 2D). Dados de ferramentas/filme_te |
| `m7/m7.c` | include "m7_memoria.h" |
| `m7/m7_anel.s` | Atualiza o anel: posicao, rolagem e so os pontos novos, de 8 em 8. Primeiro as linhas soltas, depois os pares (qualquer conta pode ser 0). |
| `m7/m7_cenas.c` | Porta de entrada das cenas de Mode 7: comando FF do roteiro -> cena. Este arquivo e tudo o que o jogo precisa chamar (ficha em MODULO.md). |
| `m7/m7_estrelas.c` | include "m7_estrelas.h" |
| `m7/m7_estrelas_a.s` | void estrelas_passo(Estrela *e, u16 n, const u32 *linha, const u16 *inverso, const u32 *forma, u16 *sorte, s16 vz, s16 vx, s16 vy) */ |
| `m7/m7_gate_a.s` | void gate_gira(u16 *dest, const u16 *pecas, u16 *est, u16 linhas, const u8 *cobre): giro do mapa (C3Mod_RotateMap, 7E:7441), com os vai-um que a ROM deixa passar. */ |
| `m7/m7_giro.c` | include "m7_giro.h" |
| `m7/m7_giro_a.s` | Parte pesada do motor de giro. Ordem de Par em m7_giro.c. Dentro de giro_desenha, a4, a5 e a6 sao da interrupcao de linha. */ |
| `m7/m7_iris.c` | include "m7_iris.h" |
| `m7/m7_memoria.c` | A memoria das cenas de Mode 7: nenhum byte fixo. O lugar de cada variavel sai de ferramentas/m7_ld.py; aqui ela e pedida, zerada e devolvida. |
| `m7/m7_monta_a.s` | void m7_monta(u8 *para, const u16 *lista, const u8 *blocos, u16 n): junta n blocos de 32 bytes, repetidos no cartucho so uma vez; a lista diz onde cada um comeca */ |
| `m7/m7_objeto.c` | include "m7_objeto.h" |
| `m7/m7_objeto_a.s` | void m7_objeto_linhas(codigo, dest, tex, s32 u, s32 v, s16 b, s16 d, u16 n): n = fileiras / fileiras ate o fim do primeiro sprite << 8 */ |
| `m7/m7_sprites.s` | Listas de sprites do motor. O byte "link" nunca e tocado: a corrente fica pronta desde o comeco. */ |
| `m7/roteiro.c` | include "roteiro.h" |
| `m7_jogo.c` | tamanho: |
| `main.c` | tamanho: |
| `mapao.c` | tamanho: |
| `menu.c` | tamanho: |
| `menu_tela.c` | tamanho: |
| `mundo.c` | Mapa-mundi: o desenho. As regras (andar, seguidores, entradas, roteiro de cada mapa) sao as do original, traduzidas (mundo_rom.s) e conversadas em mundo_motor.c; |
| `mundo_motor.c` | O chao do motor traduzido (mundo_rom.s): memoria, mapas, listas e o que o roteiro pede ao resto. O desenho fica em mundo.c |
| `neve.c` | Neve que cai (camada 3 do SNES, misturada por cima de tudo): os flocos dela em pecas de 32 x 32, no passo do SNES. O desenho e as cenas saem da ROM (ferramentas/neve.py). |
| `objetos.c` | Objetos da cena: carga, movimento, colisao, animacao e desenho. As regras vem da ROM original (rotinas em C0). |
| `oficina.c` | tamanho: |
| `persp.c` | tamanho: |
| `regras.c` | Ponte entre as regras da luta traduzidas da ROM (regras_rom.s, feito por ferramentas/regras.py) e o motor do jogo. |
| `retoma.c` | tamanho: |
| `rola.c` | Cenario maior que a tela: camera, linhas e colunas novas, pecas e desenhos que se mexem. As regras da camera foram lidas no programa do original (C0:99DE e C0:7506). |
| `rolo_a.s` |  |
| `roteiro.c` | tamanho: |
| `som.c` | Musica e efeitos: motor XGM2 do SGDK refeito (motor_som/): 3 canais gravados com volume, relogio exato, timbres em tabela propria e efeito gravado em degraus no canal 3. Roda no Z80 e nao pesa no jogo |
| `tela.c` | Imagem: cortes no meio da tela, cores, brilho, cenario e o relogio do jogo. |

## jogo/testes

| File | What it does |
| --- | --- |
| `alcance.py` | Inventario do que se alcanca a pe: chao dos mapas-mundi (ROM) + saidas e trocas de cena dos roteiros. python -B testes/alcance.py [saida.md] |
| `anda.py` | SNES (s) ou nosso (m): anda pelos pontos, vence as batalhas no caminho (A de 12 em 12) e para quando a cena muda: |
| `anda_todas.py` | Juiz da caminhada em todas as cenas que ja estao no jogo, entrando por cada porta que leva a elas na ROM: python testes/anda_todas.py [QUADROS] [PROCESSOS] [CENA...] |
| `cadeia.sh` | refaz os estados do nosso jogo depois que a memoria muda: 113 -> 112 -> mapa -> 119 (floresta) |
| `cadeia120.sh` | refaz os estados do nosso ate a entrada do castelo (120, depois da fala dos guardas) |
| `cadeia122.sh` | continua a cadeia do nosso jogo da entrada do castelo (md_120b) ate o quarto da rainha (122); mesmos passos que no SNES (snes_*.sta) |
| `cadeia129.sh` | do estado da volta da 108 (md_108 / snes_108) ate a entrada da Catedral (129): sai do castelo, mapa, floresta (119) de cima para baixo, mapa, 129 |
| `cadeia130.sh` | do md_129 (entrada da Catedral) ate a 130: batalha das Naga-ettes (B: ate acabar), Frog, nome (K: ate a tela escurecer, START), |
| `cadeia131.sh` | do md_130b (depois da luta do corredor) ao salao de cima, 131 e 132, com o HP cheio (CURA: o A de 12 em 12 quase perde as lutas) |
| `cadeia198.sh` | da 132 (md_132.sta, de testes/cadeia131.sh) a 198 e a luta do Yakra, com o HP cheio (CURA) |
| `cadeia_600.sh` | a volta por 600 d.C. (md_vsai, de testes/cadeia_sai.sh): mapa ate a floresta 119, floresta de cima para baixo, mapa ate o Truce Canyon 112, |
| `cadeia_luc.sh` | do quarto da rainha (122, depois da Marle sumir) de volta a 120: a Lucca chega. s ou m |
| `cadeia_luc2.sh` | 120 (torre da direita, depois da Marle sumir): desce ao salao do trono e espera a Lucca. s ou m |
| `cadeia_sai.sh` | depois da Marle (md_122m, de testes/cadeia_volta.sh): sai do quarto da rainha, desce a torre 468 (escadas da esquerda), a despedida do Frog |
| `cadeia_toda.sh` | refaz todos os estados do nosso, do comeco ate a Lucca na 120 (depois de mudar o codigo) |
| `cadeia_volta.sh` | a volta do Yakra (md_198c, de testes/cadeia198.sh): sai da 198 (o chanceler de verdade), sala do trono 120 (o Frog vai embora), |
| `cadeias.sh` | todas as cadeias do nosso, em ordem (depois de recompilar): ate md_130.sta |
| `caixa_limpa.py` | Alguem escreve por cima dos desenhos fixos da caixa de texto? Entra em cada cena, anda para os lados e compara a VRAM da caixa com o cartucho. |
| `cena_a.py` | Aperta A de 12 em 12 quadros por N quadros nas duas ROMs e guarda eventos e fotos: python testes/cena_a.py s/m estado_in N nome [estado_out] |
| `cena_depois.py` | Nosso: em que cena o jogo esta N quadros depois de um estado (para saber se a luta foi perdida: volta ao comeco): python testes/cena_depois.py estado [N] |
| `controle.py` | Controle de 3 botoes e reinicio: CTMD_ROM=.. CTMD_SIMB=.. python testes/controle.py |
| `cozinha.py` | Passos na cozinha (123) nas duas ROMs: python testes/cozinha.py s/m estado_in nome passos... |
| `entra_snes.py` | SNES: entra em qualquer cena e guarda o estado. python testes/entra_snes.py CENA X Y saida.sta (X, Y em blocos de 16). Usa a troca do ver_cena.py (so na memoria do PC). |
| `ficha_mem.py` | A ficha dos herois e a luta na memoria do nosso jogo, pelos enderecos do SNES (src/regras_mapa.h), para os testes que so tem o modulo testar. |
| `folha30.py` | Parte 12: folha de fotos de out/tec30/ROT (passo P quadros), em out/tec30_ROT_folha.png. python testes/folha30.py ROT [P] [q0] [q1] |
| `folha_gente.py` | folha_gente.py SAIDA.png PASTA[,PASTA] [quantos=40] [pula=0]: os personagens com a cor mais errada, SNES em cima e nosso embaixo (um por cena e lugar) |
| `folha_snes.py` | folha_snes.py saida pasta [de ate n colunas]: quadros de uma gravacao do SNES espalhados numa folha |
| `golpe_teste.py` | Luta de teste direto numa cena, para ver os golpes. python testes/golpe_teste.py prepara CENA X Y [grupo a,b,c] [quadros] -> out/gt_CENA.sta |
| `golpe_usa.py` | Usa um golpe direto na fila da luta, sem passar pelos menus. |
| `heap_livre.py` | Memoria livre do SGDK (heap) depois do comeco: anda pelos blocos (u16 tamanho, bit 0 = usado). Fila de copias nula = sem memoria. |
| `judge.py` | Compares your ROM with the SNES game, scene by scene, and says what is ready. Needs jogo/out/rom.bin (python build.py) and your SNES ROM. |
| `juiz_anda.py` | Juiz da caminhada: os mesmos botoes nos dois consoles, na mesma cena, e a posicao do lider comparada quadro a quadro (paredes, rampas, degraus, gente, correr). |
| `juiz_arquivos.py` | Os 48 arquivos salvos de verdade (referencia/saves, 16 jogos de 3 vagas): abre cada um no nosso jogo, espera o jogo comecar, abre o menu e compara com o arquivo, |
| `juiz_botoes.py` | Os botoes fora do menu, nos dois jogos: a troca de grupo pelo Y (so da historia 49 em diante), a escolha de botoes da Configuracao valendo na cena |
| `juiz_camera.py` | Onde a camera fica depois de entrar em cada cena, contra o SNES: python -B testes/juiz_camera.py rom.bin symbol.txt [cenas] [pontos por cena] -> out/camera/placar.txt |
| `juiz_cobre.py` | Quem passa na frente da gente: em cada cena, as celulas 8x8 que tapam uma pessoa no nosso cartucho contra as do SNES (camadas, prioridades e telas do cabecalho da cena). |
| `juiz_comandos.py` | Juiz dos comandos de roteiro: cada comando corre no SNES e na nossa ROM, com os mesmos operandos e a mesma memoria, e o resultado e comparado |
| `juiz_degrau.py` | Degrau entre blocos: o erro de claridade muda de um quadrado de 16 pontos para o vizinho e desenha quadrados que o SNES nao tem (351: claro/sombra e paletas diferentes no escuro). |
| `juiz_derrota.py` | Perder a luta: cena 132, todos com 1 de vida e os inimigos sempre prontos, nos dois consoles; depois um botao e ate onde o jogo volta. 26/12/2026 |
| `juiz_entrada.py` | A entrada de cada cena e limpa? Da tela preta ate o brilho todo, nenhum quadro pode ser mais claro que os seguintes (cena nova com cor velha, pedaco montado pela metade). |
| `juiz_estado.py` | Estado de uma cena nos dois jogos, com a mesma historia: posicao de roteiro, tipo e memoria local. python testes/juiz_estado.py s/m CENA X Y QUADROS [objs] |
| `juiz_fases.py` | A velocidade do menu com o botao apertado em varios momentos (o juiz_velocidade.py aperta sempre no mesmo quadro, e o numero dele muda 2 a 3 quadros por sorte do encontro com o laco do menu). |
| `juiz_gente_cor.py` | Cor de cada personagem contra o SNES, nas fotos ja tiradas pelos juizes. |
| `juiz_imagem.py` | Quanto cada cena convertida perde para o melhor que o Mega Drive faria com o mesmo numero de cores. Nao precisa de emulador. |
| `juiz_liso.py` | juiz_liso.py PASTA : quadrados de 8x8 lisos no nosso onde o SNES tem desenho e o vizinho, com as mesmas cores no SNES, saiu com desenho no nosso (112: a sombra do paredao). |
| `juiz_mapa_memoria.py` | O menu guarda a memoria do SNES em pedacos (FITA, TEXTO e FICAM de ferramentas/menu_regras.py). Este juiz anda pelo menu do ORIGINAL e lista os enderecos |
| `juiz_menus.py` | [copia do conferidor da sessao Correcoes com dois acertos: o roteiro de teste da loja passa para a ROM (o menu usa a memoria onde ele ficava) e, com o menu aberto, a memoria comparada e a do menu] |
| `juiz_novo.py` | Jogo novo: modo de luta e nome do Crono, os mesmos botoes nos dois consoles. 26/12/2026 python testes/juiz_novo.py [s/m] -> out/juiz/novo.txt e novo.png (SNES / nosso) |
| `juiz_oficina.py` | A oficina (C ao ligar escolhe a cena) e a tela de erro (versao, cena e endereco): python testes/juiz_oficina.py [rom.bin symbol.txt] [PASTA] -> duas fotos e o que passou |
| `juiz_pisca.py` | juiz_pisca.py PASTA : a area que pisca inteira no nosso e no SNES so brilha miudo (a cachoeira da 142: branca e cinza, a cada poucos quadros). 27/12/2026 |
| `juiz_portas.py` | Juiz das portas que abrem sozinhas: em cada porta das cenas prontas, o lider chega por baixo nos dois consoles e o pedaco da porta e comparado. |
| `juiz_salvar.py` | Salvar, desligar e continuar: os mesmos arquivos (do SNES de verdade, referencia/saves) e os mesmos botoes nos dois consoles. 26/12/2026 |
| `juiz_tinta.py` | A cor somada ou tirada da tela inteira (comando F1): foto dos dois jogos quando a conta chega ao fim, na mesma ordem, em toda cena que usa o comando. 27/12/2026 |
| `juiz_velocidade.py` | Velocidade do menu: quantos quadros, a partir do aperto do botao, ate nao faltar mais nada na tela. |
| `juizes/juiz_anima.py` | Animacao do cenario (agua, tochas, luzes) quadro a quadro contra o SNES. 25/12/2026 |
| `juizes/juiz_aspecto.py` | Aspecto: o que a media de quadrados e a regua de trama nao veem (imagem escura, sem cor, em blocos). 25/12/2026 |
| `juizes/juiz_cenas.py` | Juiz de imagem: cada cena pronta, em ate PONTOS lugares, contra o SNES (nao contra a nossa ROM antiga). |
| `juizes/juiz_falas.py` | Falas: cada texto das cenas prontas, letra por letra na tela, nos dois consoles, com o tempo de cada pagina. 25/12/2026 |
| `juizes/juiz_fim.py` | Cena jogada ate o fim, apertando A nos dois consoles, em cada momento da historia que o roteiro dela distingue (comando 18). 26/12/2026 |
| `juizes/juiz_gente.py` | Juiz da logica das cenas: cada personagem esta no mesmo lugar, parado ou andando, como no SNES? Mesma memoria da historia nos dois. |
| `juizes/juiz_golpes.py` | Golpes: a mesma luta (cena 132, 2 Naga-ettes e 2 Henches), o mesmo grupo e os mesmos botoes nos dois consoles, golpe por golpe. 25/12/2026 |
| `juizes/juiz_mapas.py` | Mapas-mundi: os 8 do jogo, em ate 6 lugares cada, contra o SNES: imagem, para onde o jogador anda, e o que se mexe. 25/12/2026 |
| `juizes/juiz_menus.py` | Menus e lojas: os mesmos botoes nos dois consoles, com o mesmo grupo, itens, fichas e ouro, tela por tela. 25/12/2026 |
| `juizes/juiz_musica.py` | Musica e efeitos sonoros de cada cena, em cada momento da historia, contra o SNES: que musica toca, quando troca, e que efeitos a cena pede. 26/12/2026 |
| `juizes/juiz_trama.py` | Os dois pontos cegos dos juizes de imagem: quadriculado (trama) e coisa parada que no SNES se mexe. 25/12/2026 |
| `juizes/regua_tom.py` | Tom puxado: para que lado a nossa cor foge do SNES, cena por cena. So le as fotos e os placares que o juiz de cenas ja deixou; nao roda jogo nenhum (5 s). |
| `juizes/teto.py` | A que distancia do maximo do Mega Drive esta cada cena convertida? Para cada cena: erro da nossa imagem contra o SNES e o MENOR erro possivel com as 512 cores do console |
| `laco_acha.py` | Procura o laco de um efeito sem fim: menor comeco depois do qual o som se repete, e o tamanho que mais se parece. Uso: python testes/laco_acha.py N... |
| `lentidao.py` | lentidao.py CENA X Y [QUADROS]: quantos quadros o nosso perde andando ao acaso, e a pior linha. CTMD_ROM/CTMD_SIMB para outra ROM. |
| `limpa_nossas.py` | Antes de medir: tira da pasta dos juizes o que foi tirado da NOSSA ROM anterior (as do SNES ficam) e confere que a ROM liga. Sem isto, uma ROM que nem ligava era julgada pelas fotos da anterior e pass |
| `luta.py` | A luta do nosso jogo por dentro: a memoria das regras nos enderecos do SNES (7E:5E30 = HP do primeiro heroi...). |
| `luta_foto.py` | Fotos da nossa luta a partir de out/luta_ROT.sta: python testes/luta_foto.py ROT saida.png passo n [BOTAO@quadro ...] [itens=BD:BE] (0 = a luta comecou a andar). Mesmo formato de blocos/filme_s.py |
| `luta_mem.py` | SNES: a memoria dos lutadores num estado salvo no meio da luta. python testes/luta_mem.py estado [estado...] |
| `luta_robo.py` | Joga uma luta inteira sozinho pelos botoes e conta o que aconteceu (vitoria, derrota, fuga, atrasos, erros). |
| `mapa600.py` | Mapa de 600 d.C.: a nevoa sai igual a do SNES (sem sprite) e nada pisca? Entra no mapa, anda, e em todo quadro soma os sprites de cada linha (limite do console: 16 ou 256 pontos). |
| `mapa_vai.py` | No mapa de 600 d.C., anda ate a entrada de uma cena e entra, nas duas ROMs: python testes/mapa_vai.py s/m estado_in cena estado_out [mundo] |
| `md_estado.py` | Fotografia do emulador de teste (Genesis Plus GX): salva() / carrega(). Uso: import md_estado depois de pula/testar. |
| `md_mapa600.py` |  |
| `mede_atraso.py` | O jogo fica lento em alguma cena? python testes/mede_atraso.py PASTA rom.bin symbol.txt [saida.json] |
| `mede_entrada.py` | Quanto cada cena demora para montar e quanta memoria sobra: python testes/mede_entrada.py PASTA rom.bin symbol.txt [saida.json] |
| `menu_em_todas.py` | Abre e fecha o menu em todas as cenas do jogo de hoje: codigo de erro, memoria que sobrou, e se a cena volta igual (o fundo antes e depois). python testes/menu_em_todas.py PASTA |
| `menu_rola.py` | Lista de itens do menu: nenhum quadro pode mostrar letra fora da caixa da lista enquanto rola (print 10 autor). |
| `menu_snes.py` | As cenas em que o nosso menu nao abre: no SNES ele abre? python -B testes/menu_snes.py menu.json PASTA_DO_JUIZ (mesma historia, mesmos botoes) |
| `musicas_compara.py` | Compara duas gravacoes de testes/musicas_som.py: nivel por faixa (dB, B menos A) e deslize no tempo no comeco e no fim (com a semelhanca do volume, r). |
| `musicas_som.py` | Grava as musicas do cartucho pela tela de sons (B ao ligar). Uso: CTMD_ROM=... CTMD_SIMB=... python testes/musicas_som.py PASTA segundos [indices...] -> PASTA/NN.npy (mono) |
| `next_scenes.py` | Which scenes come next: the scenes that the converted ones (ferramentas/cenas_feitas.py) lead to and that are not converted yet. |
| `pausa_luta.py` | Pausa com Start na luta (CD:3E44): metade da luz, tudo e o som parados, e o proximo Start devolve tudo; e o reinicio no meio da luta. |
| `pc.py` | Onde o processador esta: le os registros do 68000 dentro da fotografia do emulador. uso: from pc import regs; regs() -> dict, onde(pc) -> funcao+deslocamento |
| `placares.py` | Junta o que os juizes acharam nesta ROM nos placares que a trava (ferramentas/trava.py) le: python -B testes/placares.py rom.bin PASTA [PASTA ...] -> out/placar/*.json |
| `prova.sh` | prova das rotinas das regras refeitas a mao contra as traduzidas; no fim volta a ROM normal. bash testes/prova.sh [quadros] |
| `prova_nativas.py` | Prova das funcoes escritas a mao contra as traduzidas (regras.py, PROVA). Precisa da ROM feita com MEDIR=-DPROVA; depois, refazer a normal. |
| `recomeco.py` | FF 96 (cena 172): o jogo recomeca do logotipo? python testes/recomeco.py PASTA (poe o roteiro no comando e fotografa; a memoria tem de voltar ao comeco) |
| `robo.py` | Robo que joga ao acaso, para achar travamento: entra em cada lugar das cenas, em cada momento da historia que o roteiro dela distingue, e aperta botoes sorteados (anda, fala, corre, menu, luta, sai po |
| `rota.py` | Mesmo caminho nas duas ROMs: python testes/rota.py s/m nome estado_in estado_out pontos... (generalizado de rota_112.py). |
| `segura.py` |  |
| `sons_luta.py` | SNES: que sons a luta pede e quando cada um e cortado (som 255 ou outro som). python testes/sons_luta.py estado quadros [aperta] |
| `t12.py` |  |
| `t15.py` | Da 113 (depois da batalha) ate a 112 (Truce Canyon). 'full' refaz do comeco (t12) e grava out/md_113.sta; senao parte dele. |
| `tec30.py` | Parte 12: tecnica com efeito no nosso, ligando o jogo (sem estado): grupo Crono, Lucca, Frog na 132, anda ate a luta e usa a tecnica. |
| `teste_menu.py` | Abre o menu do jogo num estado do nosso e fotografa: python testes/teste_menu.py estado.sta pasta [sequencia: botao:quadros ...] |
| `teste_menu.sh` | refaz o estado da 120 com a ROM de agora e abre o menu: bash testes/teste_menu.sh pasta sequencia... |
| `teste_menu2.py` | parte 8: como testes/teste_menu.py, mas antes poe um inventario de teste (armas, elmo, Tonics...) e tira HP do Crono |
| `try_scenes.py` | Tries scenes of the original in a ROM of their own, without touching your build. Run it from the jogo folder: |
| `ve_mem.py` |  |

## jogo/motor_som

| File | What it does |
| --- | --- |
| `canal.i80` | ########### projeto CTMD: mistura com volume por canal (3 canais, 13,3 kHz) ########### |
| `drv_xgm2_fct.i80` | ############################## functions ################################ |
| `drv_xgm2_mac.i80` | ############################# macro ################################# |
| `drv_xgm2_pcm_fct.i80` | ############################## functions ################################ |
| `drv_xgm2_pcm_mac.i80` | ########################### macro ############################## |
| `drv_xgm2_psg_fct.i80` | ############################## functions ################################ |
| `drv_xgm2_psg_mac.i80` | ########################### macro ############################## |
| `drv_xgm2_ym_fct.i80` | ############################## functions ################################ |
| `drv_xgm2_ym_mac.i80` | ########################### macro ############################## |
| `enxuga.i80` | ---- projeto CTMD: comeca (ou cala) um som gravado. HL = argumentos do canal, DE = variaveis do canal, A = prioridade, C = STATUS |
| `meia.i80` | meia velocidade: 16 bytes viram 64 amostras |
| `meio.i80` | som de meio tamanho: cada byte e um par de diferencas (giro de 16 degraus, meio.py). HL = ROM, DE = memoria, A = 2 x bytes por bloco |
