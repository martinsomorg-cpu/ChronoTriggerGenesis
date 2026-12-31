# The files

One line for each file, mostly taken from its first line, so it is in the language of the file (mostly Portuguese).

## jogo/ferramentas

The data files next to the programs hold addresses, measures and choices made for this project, and no graphics, music or text of the game: `*_regras.json`, `regras_exec.json`, `cortes.json` and `raizes.json` (addresses in the ROM), `mapas/dados/*.npz` (which Genesis color each tile of the world maps uses), `receitas/*.json`, `som_grupos.json` and the `.json` files of `som` (instrument and channel settings of the songs and effects), `fita_crus.json` (parts of the filmed scenes stored without compression) and `faltas_conhecidas.txt` (what the converted scenes still miss).

| File | What it does |
| --- | --- |
| `amostras.py` | Amostras de som do original: le da ROM e prepara notas prontas (com volume e eco) para os 3 canais de som gravado do Mega Drive. |
| `aperta.py` | Cena com mais desenhos ao mesmo tempo na tela do que cabem na memoria de video (624 lugares): junta os mais parecidos, so nas janelas que passam. |
| `batalha.py` | Dados da batalha (src/batalha_dados.c/h), tudo tirado da ROM: letras 8x8 da luta (fonte sem compressao, 2 bits por ponto), rotulos HP e MP, barra de tempo, |
| `blastem.ps1` | Joga uma ROM no BlastEm sem precisar da tela: fotos e, se pedido, o som em arquivo. |
| `blastem_ram.py` | Joga a ROM no BlastEm (a copia de teste em out/blastem) e le a RAM do jogo direto da memoria do programa. |
| `blastem_tela.ps1` | Foto so da janela do BlastEm. |
| `camada3.py` | A camada 3 dos efeitos de tela dos golpes (cristal, aneis, fogo...), lida da ROM: CD:0EBD (carga), CD:107D (mapas) e CF:8000 (desenhos). |
| `cartucho.py` | Arruma a ROM alem dos 4 MB (troca de bancos do cartucho, 512 KB por banco). |
| `cena_grande.py` | Cenario com rolagem (Feira e parecidos): as duas camadas da cena, com a luz ou sombra da camada 3 ja somada, viram pecas e cores do Mega Drive. |
| `cenas_feitas.py` | A lista das 512 cenas do jogo, em 178 grupos. As cenas do mesmo grupo dividem as mesmas cores. |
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
| `eras.py` | Os cenarios das cinco epocas que o Lavos chama na luta final ("Time warp" e os claroes do fim): comando F2 dos efeitos de tela, D1:ECF3 no SNES. |
| `fichas.py` | Personagens no formato do jogo: cada conjunto de graficos entra uma vez na ROM, com as cores originais (1 a 12), |
| `fino.py` | Acabamento que nao gasta memoria de video nem quadro, depois que a cena ja esta montada (converter.grupo_cenas). |
| `fita.py` | Segunda metade da 'fita': escolhe as cores, corta em pecas do Mega Drive, distribui a memoria de video e escreve a lista do que |
| `fontes.py` | Cenas em que o SNES usa truques que o Mega Drive nao tem (girar e aproximar, rolagem por coluna): aqui a imagem ja sai pronta, em celulas. |
| `golpe_dados.py` | Todos os golpes do jogo (herois, tecnicas, itens e inimigos), prontos para o interpretador do Mega Drive (src/golpe.c): roteiros, animacoes e desenhos dos |
| `golpe_motor.py` | O motor de animacao dos golpes (servico 4 da luta: C1:4058 a 7C2A, CC:F06B a F364 e quem move, CF:EC78 a F977) entra na mesma traducao das regras. |
| `golpes_rom.py` | Roteiros dos golpes do jogo inteiro, lidos da ROM (o interpretador original fica em C1:4C9E, com a tabela de comandos em C1:7A6B). |
| `gravar_efeitos.py` | Grava do SNES os efeitos sonoros (comando E8 dos roteiros), um a um, sem musica. |
| `igual_rom.py` | Duas ROMs nossas tocam a mesma coisa? Compara imagem (todos os quadros) e som, com os mesmos botoes. Para mudancas que nao deviam aparecer. |
| `janelas.py` | As caixas de fala e as janelas da luta nos oito estilos do menu Config, tirados da ROM (src/janelas_dados.c/h). O batalha.py a chama no fim. |
| `junta_regras.py` | Junta o que se repete no codigo traduzido do SNES (saida de traduz_regras.py, em C), sem mudar o que ele faz. |
| `letras.py` | As falas saem em codigos de Huffman que dependem da letra anterior: metade do cartucho, e o jogo le uma letra por vez (fala.c, decifra). As contagens saem de todas as falas da ROM. |
| `lugares.py` | Uma lista de lugares na memoria de video para varias cenas do mesmo grupo. Cada cena precisa saber em que lugar entra cada desenho (cena_grande.lugares). Quando as contas de duas cenas cabem |
| `luz.py` | Luz das janelas e do altar por cima dos personagens. |
| `luz_presa.py` | A luz presa a tela (cenas 392, 393 e 394): no SNES a camada 3 nao anda com a camera e soma 13 de 31 em volta de um octogono, onde nao soma nada: o meio da tela fica na cor do cenario e a volta, clarea |
| `m7_dados.py` | The filmed scenes, the race, the tunnel and the clock (Mode 7), all from your ROM: runs modo7/ferramentas/gera_tudo.py and puts what it made where the game reads it. python ferramentas/m7_dados.py [-- |
| `m7_ld.py` | A memoria das cenas de Mode 7 no mapa de montagem: nenhum byte fixo. Tudo fica por cima da memoria que a cena do jogo devolve ao fechar (o alto do monte do MEM_alloc, ate MEMORY_HIGH) |
| `make_captures.py` | Captures the three things the converters still take from a running game, by playing your ROM with no window for a few seconds: |
| `mapas/agua.py` | As cores das aguas dos mapas-mundi, escolhidas em conjunto. O SNES gira 3 ou 4 tons quase iguais entre lugares vizinhos: a media da agua fica parada e so o desenho anda. |
| `mapas/aperta.py` | Aperta e confere: aperta(bytes, pedaco=16384) -> [bytes ZX0 de cada pedaco] (cada um com tamanho par). Guarda o que ja fez em jogo/out/zx0 (pelo conteudo). |
| `mapas/base8.py` | O que os 8 mapas tem: blocos de 16 x 16 (com os que o roteiro troca), desenhos achatados, cores |
| `mapas/cena_rom.py` | A memoria de video de um mapa-mundi montada so com a ROM, como o carregador do SNES (C2:2CC4): nao precisa de emulador nem de estado guardado. |
| `mapas/cores8.py` | Cores dos 8 mapas: 3 paletas de 15; cada lugar da paleta segue UMA cor do SNES (o roteiro e as aguas mexem nela em tempo de jogo). |
| `mapas/cores9.py` | Paletas dos 8 mapas, segunda parte: parte de cores8.paletas() e afina as 45 cores, a troca de cor e a paleta de cada tile. |
| `mapas/dial_dados.py` | O seletor de epocas da Epoch (C2:6A34): as ondas que giram, o relogio, os nomes e as cores. python dial_dados.py -> confere com out/dial_12.npz e faz out/zoom.png |
| `mapas/instala.py` | Os 8 mapas-mundi, o Select, o seletor de epocas e a vista em perspectiva: tudo sai da ROM do jogo que esta em dados_privados/. |
| `mapas/mapao.py` | O mapa do Select (C2:631F): o mapa-mundi inteiro em 96 x 128 pontos, um ponto por meia celula. |
| `mapas/mapao_cores.py` | As 15 cores de cada mapa do Select |
| `mapas/mundo_dados.py` | Dados dos 8 mapas-mundi para o motor traduzido e para o desenho -> banca/dados/*.bin, banca/src/mundo_dados.s e .h (saem da ROM do jogo: nao publicar) |
| `mapas/mundo_img.py` | Imagem dos 8 mapas-mundi no Mega Drive -> banca/dados/mN_*.bin (saem da ROM do jogo: nao publicar). Le out/paletas_N.pkl |
| `mapas/mundo_jogo.py` | Tudo que o mapa-mundi do jogo precisa -> JOGO/out/mundo/*.bin, JOGO/src/mundo_dados.s e .h, JOGO/src/mundo_rom.s (saem da ROM do jogo: nao publicar) |
| `mapas/mundo_nomes.py` | Letras e largura (pixels) de cada nome de lugar, com as larguras da ROM (C2:60E6). |
| `mapas/mundo_regras.py` | O motor do mapa-mundi tirado da ROM: o codigo do original (tarefas, roteiro, herois, seguidores, Epoch, Dactyl, gatilhos, cores: C2:0471 a 7DE3 e C6:E000 a F000) vira linguagem do 68000. |
| `mapas/nave4.py` | A nave submersa do mapa 4 (camada 1, linha 5 de cores): mede onde esta e como fica no plano A. |
| `mapas/onde.py` | Onde esta cada coisa. J: a pasta do jogo (com ferramentas/ e dados_privados/); AQ: esta pasta, com as escolhas (dados/); OUT: rascunho |
| `mapas/persp_dados.py` | A cena do mapa em perspectiva (C6:E90F, mapa 0): textura, ceu e cores. Tudo sai da ROM; o ceu foi conferido com o SNES (115,80,B) |
| `mapas/roteiro_mapa.py` | Desmonta o roteiro de um mapa-mundi: python roteiro_mapa.py N -> texto. Seguindo os desvios; o que ninguem alcanca fica de fora. |
| `mapas/sprites9.py` | Cores dos sprites dos 8 mapas: que linha de cores do SNES cada desenho usa (roteiro + animacoes) e, por grupo de herois, as 13 cores da paleta 3 e a linha do Mega de cada linha do SNES |
| `mapas/zx0.py` | Compressor no formato ZX0 v2 (de Einar Saukas), escrito do zero. |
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
| `reaviva.py` | Segunda busca das cores do cenario, a partir do que refina() entregou. |
| `refina.py` | Acabamento das cores de um cenario, o mesmo para todos: melhora as paletas e a cor de cada ponto cobrando o erro de cada ponto E o da media de cada celula, e tambem o contraste entre pontos vizinhos. |
| `regras.py` | Regras da luta tiradas da ROM: o laco inteiro da batalha (tempo, decisoes dos inimigos, golpes, dano, estados, premios e niveis) vira C. |
| `regras/confere_luta.js` | Juiz das regras de luta: a batalha inteira traduzida contra o codigo original, com os mesmos botoes. |
| `regras/confere_rotinas.js` | Juiz das rotinas que o motor chama direto: a mesma memoria no codigo original e no traduzido. |
| `regras/cpu.js` | O processador do SNES (65816) em JavaScript, para rodar a logica original no PC. |
| `relevo.py` | Devolve o desenho que virou mancha lisa na escolha das cores (cena_grande.converte). |
| `remendos.py` | As copias de pedacos do mapa que o roteiro da cena manda fazer (E4 e E5): portas, alavancas, pontes, paredes que somem. |
| `report.py` | Packs what an issue needs into jogo\out\report.zip: versions, the last build messages and the size and SHA-1 of the ROM you built. |
| `resto_cor.py` | Quando o roteiro escurece so parte das cores do cenario (2E 5x), a cor de mistura nao vai ao preto: sobra a camada que ele nao mexe (o roxo da 422, o desenho entalhado das 346 a 350 e 456 a 459). |
| `rolo.py` | Rolo: compressor de fita, para o que o Mega le em ordem durante a cena (listas de sprites, cores, letras). So bytes, para abrir aos poucos (rolo_ em src/cena_filme.c). |
| `rom.py` | Leitor da ROM original do jogo de SNES (USA). So le a ROM; nao depende de nenhum arquivo extraido. |
| `rom_confere.py` | Checks that jogo/dados_privados/rom.sfc is the ROM the tools expect: Chrono Trigger (SNES), USA, no copier header. |
| `roteiros.py` | Traduz os roteiros da ROM para os comandos do jogo (src/roteiro.c). |
| `som/aditiva.py` | Musica inteira em ondas puras (o sino da abertura): reparte os tons de verdade das notas pelos 24 osciladores do chip, cada um com o proprio volume e a propria queda. |
| `som/amostra16.py` | Completa amostras.py: o instrumento 16 do programa de som (onda de pulso que ele mesmo desenha na memoria) e as amostras sem altura definida (batidas), que davam erro. |
| `som/dsp.py` | O chip de som do SNES em conta: transforma a lista de registradores de spc.toca() no som de 32 kHz (amostras, envelope, chiado, modulacao, eco). Serve de fonte para os efeitos e de referencia para as |
| `som/eco_snes.py` | Eco do SNES pela conta do proprio chip de som (registradores gravados na musica): quanto ele aumenta ou cancela cada nota, no tempo, e a cauda depois que ela acaba. |
| `som/efeito_exato.py` | Os efeitos sonoros direto da ROM: roda o programa de som do SNES com a ordem do efeito e calcula o som exato. python efeitos_rom.py PASTA [n...] -> PASTA/NNN.wav (32 kHz, 8 s ou ate acabar) |
| `som/efeitos_md.py` | Os efeitos sonoros no Mega Drive pela regra, sem numero posto a mao: python efeitos_md.py PASTA [n...] |
| `som/empacota2.py` | Empacota as partituras de todas as musicas juntas: os timbres vao para uma tabela so (cada um uma vez no cartucho) e o corte dos pedacos e o de menor tamanho. |
| `som/harmonicos.py` | Quanto cada harmonico tem de verdade na amostra do original, na altura em que a nota toca, contra o que a receita do sintetizador poe. excesso(amostra, semitom, hz, mult, atenuacao, atenuacao da base) |
| `som/meio.py` | Som gravado em metade do espaco: cada byte e um par de diferencas de um livro de 256 pares (2 paginas no Z80). O codificador procura o melhor caminho (feixe) |
| `som/musica_banco.py` | O banco unico de sons das musicas: junta, reparte, insere e reduz os sons gravados. |
| `som/notas_rom.py` | Le uma musica (ou efeito) pelo programa de som do SNES e devolve as notas prontas: quando comeca, quando solta, amostra, altura, volume de cada lado, envelope, eco e chiado, tudo exato e sem tabela a |
| `som/onde.py` | Onde estao a ROM do usuario e o conversor de partitura do SGDK. |
| `som/senos.py` | Segunda busca de timbre, sem supor que os tons sao multiplos da nota: parte da receita atual e de quatro ondas puras, muda aos poucos e fica com a que o ouvido (efeitos_md.py) acha mais parecida. python senos.py PASTA_DAS_NOTAS -> atualiza timbres_auto.json |
| `som/spc.py` | Roda o programa de som do proprio SNES (lido da ROM da pessoa) num SPC700 emulado e anota tudo o que ele manda ao chip de som. |
| `som/timbre_auto.py` | Buscador de timbre do porter: para QUALQUER amostra do original, em cada altura em que ela toca, acha os 4 operadores do YM2612 que mais se parecem com ela. |
| `som/toca_md.py` | Qualquer musica da ROM no chip de som do Mega Drive, sem tabela a mao: as notas exatas vem de notas_rom.py, os canais sao repartidos por conta, o timbre e o achado por timbre_auto.py e as batidas vao |
| `som_banco.py` | O som do jogo no cartucho: as 82 musicas, os timbres e os efeitos, ja convertidos da ROM (out/som, feito por som_gera.py; ou a pasta em CTMD_SOM). |
| `som_gera.py` | Gera da ROM do usuario todo o som do jogo, num comando so: python ferramentas/som_gera.py [etapa ...] |
| `tabelas_rom.py` | As tabelas de numeros do jogo que o motor usa: saem da ROM do usuario para src/tabelas_rom.h. Nenhuma fica escrita nos fontes. python ferramentas/tabelas_rom.py |
| `testar.py` | Joga a ROM sozinho (emulador sem janela) e confere o resultado. |
| `timbres.py` | Timbres do Mega Drive para cada instrumento do original, escolhidos pelos harmonicos medidos na amostra da ROM. |
| `tomada.py` | Primeira metade da 'fita': olha o original quadro a quadro e anota, para cada cena sem jogador (titulo, demonstracao, voo), |
| `revisa.py` | A selva de 65.000.000 a.C. (281, 282 e 339) revista desenho por desenho, cada um olhado com os vizinhos: experimenta outras cores da paleta e fica com a que mais se parece com o SNES. O fino.py a chama no fim. |
| `tons.py` | Os tons das cenas escuras escolhidos pelo conjunto (464 e o grupo dela, 474), e o chao da festa da Ayla (280) que tinha virado blocos pretos. O fino.py a chama no fim. |
| `traduz_regras.py` | O tradutor das regras: le o programa do SNES (65816) na ROM e escreve o mesmo em C, para o Mega Drive, e em JavaScript, para a conferencia. |
| `trava.py` | A trava: a ROM so sai como pronta se nada nela estiver reprovado, sem comparar ou sem conversao. |
| `ver_cena.py` | Entra direto em qualquer cena, no original e na nossa ROM, e poe as duas telas lado a lado. Serve para uma cena nova, antes de haver caminho jogado ate ela. |
| `ver_roteiro.py` | Lista o roteiro de uma cena, com as falas. Uso: python ferramentas/ver_roteiro.py <cena> [-r para numero de roteiro] > out/rot.txt |

## jogo/src

The other `.h` files go with the `.c` file of the same name, or are small tables made by the converters.

| File | What it does |
| --- | --- |
| `abre.s` | Descompressor do formato ZX0 v2 (Einar Saukas), escrito para velocidade no 68000. void abre_zx0(const u8 *de, u8 *para); para: memoria comum, de qualquer endereco. |
| `bancos.c` | Troca de bancos do cartucho: a ROM passa de 4 MB, mas o processador so enxerga 4. O mapa esta explicado em ferramentas/cartucho.py. |
| `batalha.c` | Batalha, como no SNES: no proprio cenario, sem tela separada. Quem decide tudo (tempo, inimigos, dano, premios) sao as regras tiradas da ROM |
| `boot/rom_head.c` | O cabecalho da ROM: nome do jogo, enderecos e memoria do cartucho. Do modelo de projeto da SGDK. |
| `boot/sega.s` | Partida do console e tabela de interrupcoes, do modelo de projeto da SGDK, com a nossa linha na tela de erro. |
| `camada3.c` | A camada 3 dos golpes (cristal do Ice, aneis do Hypno Wave, raios, chamas): no SNES soma por cima de tudo; aqui fica no plano da frente. |
| `cortina.c` | FF 92 a 95: a cena abre ou fecha com uma cortina de borda rasgada (C3:01E4, WinFx_StepWipe). No SNES e a janela 2, com um limite por linha de TV; aqui e o plano de janela do |
| `coze.s` | Monta um desenho de 8x8 do cenario: desenho do SNES + tabela de cores (e a camada 3, quando ela soma luz). |
| `creditos.c` | O texto dos creditos por cima da cena, nos finais. |
| `dial.c` | O seletor de epocas da Epoch: as ondas que giram, o relogio com o ponteiro e os nomes. |
| `efeito_tela.c` | Os efeitos de tela que andam junto com um golpe: tempo, sons, cores e tremor, para os 146 roteiros do jogo. |
| `era_a.s` | Abre os desenhos dos cenarios das epocas da ultima luta (ferramentas/eras.py): um codigo curto por ponto.  void era_blocos(EraLe *l, u32 *para, u16 n, const u8 *tab, const u8 *fila);   n blocos de 8x8, ate 8 por vez |
| `eras.c` | Os cenarios das cinco epocas que o Lavos chama na ultima luta (479): o golpe "Time warp" e os claroes do fim. No SNES sao a camada 3, com 48 cores, somada ao tunel. |
| `facho.c` | Janela de cor do SNES: a cor do F1 somada so dentro de uma forma, por cima de tudo. FE = quatro pontos que andam em linha reta (fachos de luz); FF 97 = circulo que cresce, FF 98 = encolhe. |
| `fala.c` | Caixa de dialogo e letras. |
| `fita.c` | Toca as cenas sem jogador da abertura (titulo, demonstracao, voo sobre o mapa), preparadas no PC por ferramentas/fita.py. |
| `formas.c` | As formas de luz dos golpes (circulos, feixes, triangulos). No SNES cada linha da tela tem o comeco e o fim de duas janelas, e a cor so soma ali dentro. |
| `gente.s` | A gente da cena na lista de sprites do video: os lacos que rodam para toda gente, todo quadro (objetos.c). |
| `golpe.c` | Os golpes do jogo. O motor (trilhas, contas, caminhos, movimentos, quadros dos sprites do efeito) e o do original, traduzido da ROM junto com as regras |
| `jogo.h` | O que as partes do jogo dividem entre si. |
| `m7/cena_corrida.c` | A corrida de moto inteira: entrada, corrida, chegada. Usa o motor do chao (m7) e as regras (regras.c). |
| `m7/cena_filme.c` | Toca qualquer cena convertida por ferramentas/filme_md.py: partes de chao (motor de giro) e de fundo, sprites, cores e cargas de video, tudo no relogio da TV. |
| `m7/cena_gate.c` | FF 9B: o portal que leva o grupo depois da luta com o Magus (cena 172; programa 5 do modulo C3 do SNES, 7E:7092). Tabelas em ferramentas/gate9b.py. |
| `m7/cena_objeto.c` | O casco de Lavos no espaco (FF24), a cena inteira: ele chega girando de muito longe, some, passa rente a camera e cai na Terra. Trajeto medido no SNES quadro a quadro (out/filme_24.npz); as estrelas s |
| `m7/cena_tunel.c` | Tunel do tempo (FF80 a FF83), a 60 quadros por segundo e quase sem dados: o degrade de cada linha e desenhado uma vez na memoria de video, |
| `m7/corrida_som.c` | Os sons da corrida de moto: a hora de cada um e o ronco dos motores. |
| `m7/filme_fundos.c` | Partes dos filmes sem o motor de giro: lua com nuvens, campo de estrelas, Terra com creditos. Todas a 60 quadros por segundo. |
| `m7/filme_telas.c` | Telas especiais fora do modo 7, como partes de filme a 60 quadros por segundo: imagem parada (FF 07 e FF 61), Black Omen (FF 23), estrelas com creditos e The End (FF 2D). Dados de ferramentas/filme_te |
| `m7/m7.c` | O motor do chao da corrida enquanto a pista segue em frente: cada linha da TV e deslocada separada. |
| `m7/m7_anel.s` | Atualiza o anel: posicao, rolagem e so os pontos novos, de 8 em 8. Primeiro as linhas soltas, depois os pares (qualquer conta pode ser 0). |
| `m7/m7_cenas.c` | Porta de entrada das cenas de Mode 7: comando FF do roteiro -> cena. Este arquivo e tudo o que o jogo precisa chamar. |
| `m7/m7_estrelas.c` | O campo de estrelas em tres dimensoes, com as regras do SNES. |
| `m7/m7_estrelas_a.s` | A conta de cada estrela, em assembly. |
| `m7/m7_gate_a.s` | O giro do mapa no portal da cena 172 (FF 9B), em assembly. |
| `m7/m7_giro.c` | O motor de giro: desenha o chao por programa, em qualquer angulo e tamanho. |
| `m7/m7_giro_a.s` | A parte pesada do motor de giro, em assembly. |
| `m7/m7_iris.c` | A abertura redonda no meio da tela, que abre e fecha cenas. |
| `m7/m7_memoria.c` | A memoria das cenas de Mode 7: nenhum byte fixo. O lugar de cada variavel sai de ferramentas/m7_ld.py; aqui ela e pedida, zerada e devolvida. |
| `m7/m7_monta_a.s` | Junta blocos repetidos, que ficam uma vez so no cartucho, na ordem que a lista manda. |
| `m7/m7_objeto.c` | Um objeto solto que gira e muda de tamanho a 60 quadros por segundo (o casco de Lavos). |
| `m7/m7_objeto_a.s` | As fileiras do objeto que gira, em assembly. |
| `m7/m7_sprites.s` | As listas de sprites das cenas de Mode 7. |
| `m7/roteiro.c` | Le e cumpre os roteiros de camera das cenas de Mode 7, com a lista de comandos do SNES. |
| `m7_jogo.c` | Liga as cenas de Mode 7 (src/m7) ao jogo: memoria, bancos, som e a volta da tela. |
| `main.c` | O laco principal do jogo e a troca de cenas. |
| `mapa.s` | As celulas de uma fileira ou coluna nova do cenario, e os nomes dos motores de som do SGDK que o jogo nao usa. |
| `mapao.c` | O mapa que abre com o Select: o mapa-mundi inteiro visto de cima, que se afasta a partir do heroi e volta para ele. |
| `menu.c` | As escolhas do comeco (modo de luta e nome do Crono) e os nomes dados no meio da historia. |
| `menu_tela.c` | O menu do jogo, as lojas, a troca do grupo, o nome e os arquivos salvos: a imagem, o controle e a gravacao. As regras sao as do original, traduzidas (menu_regras.py). |
| `mundo.c` | Mapa-mundi: o desenho. As regras (andar, seguidores, entradas, roteiro de cada mapa) sao as do original, traduzidas (mundo_rom.s) e conversadas em mundo_motor.c; |
| `mundo_motor.c` | O chao do motor traduzido (mundo_rom.s): memoria, mapas, listas e o que o roteiro pede ao resto. O desenho fica em mundo.c |
| `neve.c` | Neve que cai (camada 3 do SNES, misturada por cima de tudo): os flocos dela em pecas de 32 x 32, no passo do SNES. O desenho e as cenas saem da ROM (ferramentas/neve.py). |
| `objetos.c` | Objetos da cena: carga, movimento, colisao, animacao e desenho. As regras vem da ROM original (rotinas em C0). |
| `oficina.c` | O que ajuda a achar defeito: a linha da tela de erro e a escolha da cena onde o jogo comeca (segurar C ao ligar). |
| `persp.c` | O mapa de 1000 d.C. em perspectiva, a cena que mostra onde ficam as coisas. |
| `preto.h` | Quanto tempo a tela fica preta no SNES ao abrir cada cena (medidas de tempo). |
| `regras.c` | Ponte entre as regras da luta traduzidas da ROM (regras_rom.s, feito por ferramentas/regras.py) e o motor do jogo. |
| `retoma.c` | A musica volta do ponto em que parou, depois da luta ou de uma musica curta, como no original. |
| `rola.c` | Cenario maior que a tela: camera, linhas e colunas novas, pecas e desenhos que se mexem. As regras da camera foram lidas no programa do original (C0:99DE e C0:7506). |
| `rolo_a.s` | Abre, um pouco de cada vez, o que ferramentas/rolo.py apertou. |
| `roteiro.c` | Executa os roteiros das cenas, ja traduzidos no PC por ferramentas/roteiros.py. |
| `som.c` | Musica e efeitos: motor XGM2 do SGDK refeito (motor_som/): 3 canais gravados com volume, relogio exato, timbres em tabela propria e efeito gravado em degraus no canal 3. Roda no Z80 e nao pesa no jogo |
| `tela.c` | Imagem: cortes no meio da tela, cores, brilho, cenario e o relogio do jogo. |
| `versao.h` | O numero da versao, que aparece na tela de erro e na escolha de cena. |

## jogo/testes

Some of them start from saved games made on the SNES (`referencia/saves`), which are not in this repository because they come from the game. The `.sh` ones run in Git Bash, and the `.js` ones here and in `ferramentas/regras` need Node.js. Nothing of this is needed to build the game.

| File | What it does |
| --- | --- |
| `anda.py` | SNES (s) ou nosso (m): anda pelos pontos, vence as batalhas no caminho (A de 12 em 12) e para quando a cena muda: |
| `anda_regra.py` | A regra de andar do jogo (C0:8B5D a 9B9A, a mesma do src/objetos.c), em Python, para o robo da historia achar o caminho como o Crono anda de verdade. |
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
| `filme_lado.py` | Filma uma cena nos dois consoles, com a historia pedida, e monta uma folha: em cima o SNES, embaixo o Mega, uma imagem a cada PASSO quadros desde que a cena entrou. |
| `folha30.py` | Folha de fotos de um teste de tecnica (feito por tec30.py). python testes/folha30.py ROT [P] [q0] [q1] |
| `folha_gente.py` | folha_gente.py SAIDA.png PASTA[,PASTA] [quantos=40] [pula=0]: os personagens com a cor mais errada, SNES em cima e nosso embaixo (um por cena e lugar) |
| `folha_snes.py` | folha_snes.py saida pasta [de ate n colunas]: quadros de uma gravacao do SNES espalhados numa folha |
| `golpe_teste.py` | Luta de teste direto numa cena, para ver os golpes. python testes/golpe_teste.py prepara CENA X Y [grupo a,b,c] [quadros] -> out/gt_CENA.sta |
| `golpe_usa.py` | Usa um golpe direto na fila da luta, sem passar pelos menus. |
| `heap_livre.py` | Memoria livre do SGDK (heap) depois do comeco: anda pelos blocos (u16 tamanho, bit 0 = usado). Fila de copias nula = sem memoria. |
| `historia.py` | Robo da historia: joga do comeco, capitulo por capitulo, no SNES e no nosso, com os mesmos planos, e acusa onde o jogo nao deixa continuar. |
| `historia_planos.py` | Os planos do robo da historia (historia.py): cada um leva o jogo ao momento seguinte. A ordem e a de quem joga; o caminho o robo acha. |
| `judge.py` | Compares your ROM with the SNES game, scene by scene, and says what is ready. Needs jogo/out/rom.bin (python build.py) and your SNES ROM. |
| `juiz_anda.py` | Juiz da caminhada: os mesmos botoes nos dois consoles, na mesma cena, e a posicao do lider comparada quadro a quadro (paredes, rampas, degraus, gente, correr). |
| `juiz_arquivos.py` | Os 48 arquivos salvos de verdade (referencia/saves, 16 jogos de 3 vagas): abre cada um no nosso jogo, espera o jogo comecar, abre o menu e compara com o arquivo, |
| `juiz_bordas.py` | O cenario que entra pelas beiradas da tela enquanto o Crono corre, comparado com a mesma tela montada de novo. |
| `juiz_botoes.py` | Os botoes fora do menu, nos dois jogos: a troca de grupo pelo Y (so da historia 49 em diante), a escolha de botoes da Configuracao valendo na cena |
| `juiz_camera.py` | Onde a camera fica depois de entrar em cada cena, contra o SNES: python -B testes/juiz_camera.py rom.bin symbol.txt [cenas] [pontos por cena] -> out/camera/placar.txt |
| `juiz_clarao.py` | Todo F1 (cor na tela inteira) do jogo, disparado direto no roteiro da cena, nos dois consoles. juiz_tinta.py so ve os que rodam sozinhos (15 de 162). |
| `juiz_cobre.py` | Quem passa na frente da gente: em cada cena, as celulas 8x8 que tapam uma pessoa no nosso cartucho contra as do SNES (camadas, prioridades e telas do cabecalho da cena). |
| `juiz_comandos.py` | Juiz dos comandos de roteiro: cada comando corre no SNES e na nossa ROM, com os mesmos operandos e a mesma memoria, e o resultado e comparado |
| `juiz_degrau.py` | Degrau entre blocos: o erro de claridade muda de um quadrado de 16 pontos para o vizinho e desenha quadrados que o SNES nao tem (351: claro/sombra e paletas diferentes no escuro). |
| `juiz_derrota.py` | Perder a luta: cena 132, todos com 1 de vida e os inimigos sempre prontos, nos dois consoles; depois um botao e ate onde o jogo volta. |
| `juiz_entrada.py` | A entrada de cada cena e limpa? Da tela preta ate o brilho todo, nenhum quadro pode ser mais claro que os seguintes (cena nova com cor velha, pedaco montado pela metade). |
| `juiz_estado.py` | Estado de uma cena nos dois jogos, com a mesma historia: posicao de roteiro, tipo e memoria local. python testes/juiz_estado.py s/m CENA X Y QUADROS [objs] |
| `juiz_fases.py` | A velocidade do menu com o botao apertado em varios momentos (o juiz_velocidade.py aperta sempre no mesmo quadro, e o numero dele muda 2 a 3 quadros por sorte do encontro com o laco do menu). |
| `juiz_gente_cor.py` | Cor de cada personagem contra o SNES, nas fotos ja tiradas pelos juizes. |
| `juiz_igual.py` | As imagens de duas versoes da ROM, no mesmo passeio: cada imagem da nova tem de existir na antiga (na mesma hora ou alguns quadros antes ou depois, com a camera ate 4 pontos adiante ou atras: as duas nao perdem |
| `juiz_imagem.py` | Quanto cada cena convertida perde para o melhor que o Mega Drive faria com o mesmo numero de cores. Nao precisa de emulador. |
| `juiz_liso.py` | juiz_liso.py PASTA : quadrados de 8x8 lisos no nosso onde o SNES tem desenho e o vizinho, com as mesmas cores no SNES, saiu com desenho no nosso (112: a sombra do paredao). |
| `juiz_mapa_memoria.py` | O menu guarda a memoria do SNES em pedacos (FITA, TEXTO e FICAM de ferramentas/menu_regras.py). Este juiz anda pelo menu do ORIGINAL e lista os enderecos |
| `juiz_menus.py` | Menus e lojas: os mesmos botoes nos dois consoles, tela por tela, e a memoria do menu comparada no fim. |
| `juiz_novo.py` | Jogo novo: modo de luta e nome do Crono, os mesmos botoes nos dois consoles. python testes/juiz_novo.py [s/m] -> out/juiz/novo.txt e novo.png (SNES / nosso) |
| `juiz_oficina.py` | A oficina (C ao ligar escolhe a cena) e a tela de erro (versao, cena e endereco): python testes/juiz_oficina.py [rom.bin symbol.txt] [PASTA] -> duas fotos e o que passou |
| `juiz_ouvido.py` | As 82 musicas da ROM contra o SNES, do jeito que se ouve, com nota propria para apito (tom) e chiado (chia): python testes/juiz_ouvido.py ROM.bin SIMB.txt PASTA segundos [musicas...] |
| `juiz_pilha.py` | Ate onde a pilha do programa desce, em cada cena, nas lutas e no menu. Se passar do fim, o jogo trava mais tarde, em outro lugar. |
| `juiz_pisca.py` | juiz_pisca.py PASTA : a area que pisca inteira no nosso e no SNES so brilha miudo (a cachoeira da 142: branca e cinza, a cada poucos quadros). |
| `juiz_portas.py` | Juiz das portas que abrem sozinhas: em cada porta das cenas prontas, o lider chega por baixo nos dois consoles e o pedaco da porta e comparado. |
| `juiz_salvar.py` | Salvar, desligar e continuar: os mesmos arquivos (do SNES de verdade, referencia/saves) e os mesmos botoes nos dois consoles. |
| `juiz_tinta.py` | A cor somada ou tirada da tela inteira (comando F1): foto dos dois jogos quando a conta chega ao fim, na mesma ordem, em toda cena que usa o comando. |
| `juiz_velocidade.py` | Velocidade do menu: quantos quadros, a partir do aperto do botao, ate nao faltar mais nada na tela. |
| `juizes/juiz_anima.py` | Animacao do cenario (agua, tochas, luzes) quadro a quadro contra o SNES. |
| `juizes/juiz_aspecto.py` | Aspecto: o que a media de quadrados e a regua de trama nao veem (imagem escura, sem cor, em blocos). |
| `juizes/juiz_cenas.py` | Juiz de imagem: cada cena pronta, em ate PONTOS lugares, contra o SNES (nao contra a nossa ROM antiga). |
| `juizes/juiz_falas.py` | Falas: cada texto das cenas prontas, letra por letra na tela, nos dois consoles, com o tempo de cada pagina. |
| `juizes/juiz_fim.py` | Cena jogada ate o fim, apertando A nos dois consoles, em cada momento da historia que o roteiro dela distingue (comando 18). |
| `juizes/juiz_gente.py` | Juiz da logica das cenas: cada personagem esta no mesmo lugar, parado ou andando, como no SNES? Mesma memoria da historia nos dois. |
| `juizes/juiz_golpes.py` | Golpes: a mesma luta (cena 132, 2 Naga-ettes e 2 Henches), o mesmo grupo e os mesmos botoes nos dois consoles, golpe por golpe. |
| `juizes/juiz_mapas.py` | Mapas-mundi: os 8 do jogo, em ate 6 lugares cada, contra o SNES: imagem, para onde o jogador anda, e o que se mexe. |
| `juizes/juiz_menus.py` | Menus e lojas: os mesmos botoes nos dois consoles, com o mesmo grupo, itens, fichas e ouro, tela por tela. |
| `juizes/juiz_musica.py` | Musica e efeitos sonoros de cada cena, em cada momento da historia, contra o SNES: que musica toca, quando troca, e que efeitos a cena pede. |
| `juizes/juiz_trama.py` | Os dois pontos cegos dos juizes de imagem: quadriculado (trama) e coisa parada que no SNES se mexe. |
| `juizes/juiz_vence.py` | Vence cada luta que o roteiro de uma cena pede, nos dois consoles, e confere se a historia segue igual depois.  30/12/2026 |
| `juizes/regua_tom.py` | Tom puxado: para que lado a nossa cor foge do SNES, cena por cena. So le as fotos e os placares que o juiz de cenas ja deixou; nao roda jogo nenhum (5 s). |
| `juizes/teto.py` | A que distancia do maximo do Mega Drive esta cada cena convertida? Para cada cena: erro da nossa imagem contra o SNES e o MENOR erro possivel com as 512 cores do console |
| `laco_acha.py` | Procura o laco de um efeito sem fim: menor comeco depois do qual o som se repete, e o tamanho que mais se parece. Uso: python testes/laco_acha.py N... |
| `lentidao.py` | lentidao.py CENA X Y [QUADROS]: quantos quadros o nosso perde andando ao acaso, e a pior linha. CTMD_ROM/CTMD_SIMB para outra ROM. |
| `limpa_nossas.py` | Antes de medir: tira da pasta dos juizes o que foi tirado da NOSSA ROM anterior (as do SNES ficam) e confere que a ROM liga. Sem isto, uma ROM que nem ligava era julgada pelas fotos da anterior e pass |
| `luta.py` | A luta do nosso jogo por dentro: a memoria das regras nos enderecos do SNES (7E:5E30 = HP do primeiro heroi...). |
| `luta_foto.py` | Fotos da nossa luta a partir de out/luta_ROT.sta: python testes/luta_foto.py ROT saida.png passo n [BOTAO@quadro ...] [itens=BD:BE] (0 = a luta comecou a andar). |
| `luta_mem.py` | SNES: a memoria dos lutadores num estado salvo no meio da luta. python testes/luta_mem.py estado [estado...] |
| `luta_mem_inicio.js` | Memoria do SNES no comeco da luta: o gabarito de src/regras.c. |
| `luta_robo.py` | Joga uma luta inteira sozinho pelos botoes e conta o que aconteceu (vitoria, derrota, fuga, atrasos, erros). |
| `mapa600.py` | Mapa de 600 d.C.: a nevoa sai igual a do SNES (sem sprite) e nada pisca? Entra no mapa, anda, e em todo quadro soma os sprites de cada linha (limite do console: 16 ou 256 pontos). |
| `mapa_vai.py` | No mapa de 600 d.C., anda ate a entrada de uma cena e entra, nas duas ROMs: python testes/mapa_vai.py s/m estado_in cena estado_out [mundo] |
| `md_estado.py` | Fotografia do emulador de teste (Genesis Plus GX): salva() / carrega(). Uso: import md_estado depois de pula/testar. |
| `md_mapa600.py` | Teste: carrega um estado nosso e tira duas fotos do mapa de 600 d.C. |
| `mede_atraso.py` | O jogo fica lento em alguma cena? python testes/mede_atraso.py PASTA rom.bin symbol.txt [saida.json] |
| `mede_entrada.py` | Quanto cada cena demora para montar e quanta memoria sobra: python testes/mede_entrada.py PASTA rom.bin symbol.txt [saida.json] |
| `menu_em_todas.py` | Abre e fecha o menu em todas as cenas do jogo de hoje: codigo de erro, memoria que sobrou, e se a cena volta igual (o fundo antes e depois). python testes/menu_em_todas.py PASTA |
| `menu_rola.py` | Lista de itens do menu: nenhum quadro pode mostrar letra fora da caixa da lista enquanto rola. |
| `menu_snes.py` | As cenas em que o nosso menu nao abre: no SNES ele abre? python -B testes/menu_snes.py menu.json PASTA_DO_JUIZ (mesma historia, mesmos botoes) |
| `musicas_compara.py` | Compara duas gravacoes de testes/musicas_som.py: nivel por faixa (dB, B menos A) e deslize no tempo no comeco e no fim (com a semelhanca do volume, r). |
| `musicas_som.py` | Grava as musicas do cartucho pela tela de sons (B ao ligar). Uso: CTMD_ROM=... CTMD_SIMB=... python testes/musicas_som.py PASTA segundos [indices...] -> PASTA/NN.npy (mono) |
| `pausa_luta.py` | Pausa com Start na luta (CD:3E44): metade da luz, tudo e o som parados, e o proximo Start devolve tudo; e o reinicio no meio da luta. |
| `pc.py` | Onde o processador esta: le os registros do 68000 dentro da fotografia do emulador. uso: from pc import regs; regs() -> dict, onde(pc) -> funcao+deslocamento |
| `perfil.py` | perfil.py CENA X Y HIST [BOTOES[,BOTOES]] [QUADROS] : onde o tempo da tela vai, numa ROM feita com MEDIR=-DPERFIL.  31/12/2026 |
| `perfil_quadros.py` | perfil_quadros.py CENA X Y HIST [BOTOES] [QUADROS] : quadro a quadro, o que se perdeu, quantas palavras de copia havia e o que o programa fazia (ROM de medir: tambem as rotinas) |
| `placares.py` | Junta o que os juizes acharam nesta ROM nos placares que a trava (ferramentas/trava.py) le: python -B testes/placares.py rom.bin PASTA [PASTA ...] -> out/placar/*.json |
| `prova.sh` | prova das rotinas das regras refeitas a mao contra as traduzidas; no fim volta a ROM normal. bash testes/prova.sh [quadros] |
| `prova_nativas.py` | Prova das funcoes escritas a mao contra as traduzidas (regras.py, PROVA). Precisa da ROM feita com MEDIR=-DPROVA; depois, refazer a normal. |
| `recomeco.py` | FF 96 (cena 172): o jogo recomeca do logotipo? python testes/recomeco.py PASTA (poe o roteiro no comando e fotografa; a memoria tem de voltar ao comeco) |
| `reinicio.py` | O botao Reset no meio do jogo: aperta em 40 momentos e compara a imagem, o som e os saves dos 20 segundos seguintes com os de um jogo que acabou de ligar. |
| `robo.py` | Robo que joga ao acaso, para achar travamento: entra em cada lugar das cenas, em cada momento da historia que o roteiro dela distingue, e aperta botoes sorteados (anda, fala, corre, menu, luta, sai po |
| `rota.py` | Mesmo caminho nas duas ROMs: python testes/rota.py s/m nome estado_in estado_out pontos.... |
| `segura.py` | Segura botoes N quadros nas duas ROMs e anota cena, musica e posicao, com fotos de 30 em 30 quadros. |
| `sobra_cena.py` | O que uma cena deixa para a seguinte: passa por cada cena do jogo (QUANTO quadros), pula para uma cena calma e compara as imagens com as de quem chegou nela direto. Nada pode sobrar: luz, brilho, faixas, sombra, camadas. |
| `sons_luta.py` | SNES: que sons a luta pede e quando cada um e cortado (som 255 ou outro som). python testes/sons_luta.py estado quadros [aperta] |
| `t12.py` | Teste rapido da entrada na cena 8 (floresta). |
| `t15.py` | Da 113 (depois da batalha) ate a 112 (Truce Canyon). 'full' refaz do comeco (t12) e grava out/md_113.sta; senao parte dele. |
| `tec30.py` | Tecnica com efeito no nosso jogo, desde a partida: grupo Crono, Lucca, Frog na 132, anda ate a luta e usa a tecnica. |
| `teste_menu.py` | Abre o menu do jogo num estado do nosso e fotografa: python testes/teste_menu.py estado.sta pasta [sequencia: botao:quadros ...] |
| `teste_menu.sh` | refaz o estado da 120 com a ROM de agora e abre o menu: bash testes/teste_menu.sh pasta sequencia... |
| `teste_menu2.py` | parte 8: como testes/teste_menu.py, mas antes poe um inventario de teste (armas, elmo, Tonics...) e tira HP do Crono |
| `try_scenes.py` | Tries scenes of the original in a ROM of their own, without touching your build. Run it from the jogo folder: |
| `ve_mem.py` | Le uma memoria gravada por um teste e mostra as partes que as regras da luta usam. |

## jogo/motor_som

| File | What it does |
| --- | --- |
| `canal.i80` | Mistura dos sons gravados com volume por canal (3 canais, 13,3 kHz). Parte nossa. |
| `drv_xgm2_fct.i80` | XGM2, da SGDK: as funcoes principais. |
| `drv_xgm2_mac.i80` | XGM2, da SGDK: as macros principais. |
| `drv_xgm2_pcm_fct.i80` | XGM2, da SGDK: funcoes dos sons gravados. |
| `drv_xgm2_pcm_mac.i80` | XGM2, da SGDK: macros dos sons gravados. |
| `drv_xgm2_psg_fct.i80` | XGM2, da SGDK: funcoes dos tons simples e do chiado (PSG). |
| `drv_xgm2_psg_mac.i80` | XGM2, da SGDK: macros dos tons simples e do chiado (PSG). |
| `drv_xgm2_ym_fct.i80` | XGM2, da SGDK: funcoes do sintetizador (YM2612). |
| `drv_xgm2_ym_mac.i80` | XGM2, da SGDK: macros do sintetizador (YM2612). |
| `enxuga.i80` | Comeca (ou cala) um som gravado num canal. Parte nossa. |
| `meia.i80` | Som gravado em meia velocidade: 16 bytes viram 64 amostras. Parte nossa. |
| `meio.i80` | som de meio tamanho: cada byte e um par de diferencas (giro de 16 degraus, meio.py). HL = ROM, DE = memoria, A = 2 x bytes por bloco |

## jogo

| File | What it does |
| --- | --- |
| `build.py` | The whole build, step by step (`build.cmd` calls it). `python build.py --list` shows the steps. |
| `monta.cmd` | Compiles the engine and puts the ROM together: the last step of the build. |
| `makefile` | The one from SGDK, with our memory map, to go past 4 MB. |

## modo7/ferramentas

What the Mode 7 scenes use: converters, and the programs that compare them with the SNES. The build runs the converters. The ones that compare were used with the small ROM described in the next section.

| File | What it does |
| --- | --- |
| `analisa.py` | Mede uma cena de modo 7 (FF n) no SNES, quadro a quadro: matriz, centro, rolagem, cores e foto.  python analisa.py n(hex) [quadros] [passo] -> out/cena_NN.npz |
| `apaga_cores.py` | As cores do chao que gira e do ceu em cada um dos 16 brilhos do SNES, ja arredondadas para as 8 claridades do Mega Drive: o par escolhido guarda o tom (marrom nao vira cinza, cinza nao vira amarelo) e a media da tela fica igual a do SNES. |
| `aperto/rolo.py` | Rolo: compressor de fita, para o que o Mega le em ordem durante a cena (listas de sprites, cores, letras).  So bytes, para abrir aos poucos (rolo_ em src/cena_filme.c). |
| `arquivo_epoch.py` | A saved game made here, byte by byte, with only what the recording of the Epoch clock needs: the party on the world map of 1000 A.D., next to the Epoch, with every era open. |
| `atraso.py` | Jogo ao acaso (mesma semente): conta quadros atrasados em 3000 quadros de inclinar, acelerar e frear. |
| `base.py` | Caminhos da bancada: usa as ferramentas que ja existem em jogo/ferramentas. |
| `blast_tudo.py` | No BlastEm (tempo mais fiel que o do Genesis Plus GX): a corrida inteira sem apertar nada, da largada a volta da vitoria, e depois cada cena. Resultado em out/blast_tudo.txt e fotos em out/blast_tudo.png. |
| `blast_vence.py` | A corrida vencida no BlastEm, levada para perto da chegada, ate o fim da volta da vitoria -> out/blast_vence.txt e .png |
| `botoes.py` | O que cada botao faz com a camera. Uso: botoes.py BOTAO modo |
| `casco.py` | Casco de Lavos no espaco (FF24): velocidade das estrelas em cada quadro e a Terra, tiradas da cena rodando no SNES.  -> dados/casco_tab.s, dados/terra.bin, dados/terra_cor.bin |
| `cena9b.py` | FF 9B no lugar dela (cena 172): roda o roteiro verdadeiro, pula a luta (D8 em 0582) e guarda o estado logo antes do comando -> modo7/out/antes_9b.sta. Rodar de dentro de jogo_golpes. |
| `cenas.py` | Conversor geral das cenas de modo 7: roda a cena no SNES (so com a ROM), mede a matriz de cada linha em cada quadro, escolhe a parte do motor que serve e gera os dados. |
| `ceu.py` | Ceu da corrida: nuvens (plano B, paradas) e montanhas com arvores (plano A, descem com o horizonte). Cores normais, paleta 1. |
| `ceu_anda.py` | Quanto o ceu (nuvens) e as montanhas andam de lado no SNES, pela foto, e que conta do programa da isso.  -> out/ceu_anda.npz |
| `chao_minimo.py` | A que distancia do maximo do Mega Drive esta o chao que gira?  Tres numeros por foto, em Lab, so no chao (sem motos nem placar), ponto a ponto e na media de 2 x 2: |
| `chega.py` | Chega na corrida: carrega o save do futuro e troca a saida da sala pela cena da corrida. |
| `confere_regras.py` | Compara as regras do Mega Drive com a RAM do SNES, quadro a quadro, com os mesmos botoes.  python confere_regras.py solto/turbo/ff09 ... |
| `cor_perto.py` | Cores do chao que gira: cada metade do byte vai para a cor mais perto do ponto do SNES (as pedras e as bordas ficam nitidas); entre pares quase iguais ganha o que acerta o tom medio. |
| `corre.py` | Liga uma cena de modo 7 no SNES (0 = a corrida): escreve o comando FF n num canto livre do roteiro e aponta o objeto 0 para ele. Precisa so da ROM. |
| `cortes.py` | Dois defeitos de um quadro so que as medias escondem, na cena 26 (todos os quadros da TV): |
| `dados_rom.py` | Material da corrida lido direto da ROM (tabela de blocos comprimidos em FE0000). |
| `epoch.py` | Prova: com o save 14, anda ate a Epoch, decola e voa; imprime os modos de video usados (so o 1). Precisa do save; so conferencia. |
| `faixa.py` | Faixa branca da largada e da chegada: no SNES e o desenho 0 da pista, posto no mapa em X = 1024 (0 a 7), linhas 176 a 327. |
| `fase.py` | De quantos quadros a imagem do Mega esta adiantada ou atrasada, foto a foto: procura, de -12 a +12, o quadro do Mega mais parecido com cada foto do SNES.  python fase.py CENA [so linhas y0 y1] |
| `filme.py` | Grava uma cena inteira de modo 7 no SNES, com a musica que o roteiro toca, para o conversor de filmes (filme_md.py): por quadro, registradores, matriz, sprites e cores; memoria de video so quando muda; foto a cada 10. |
| `filme_26.py` | O que so a cena FF26 tem: a moldura escura do meio dela, o raio azul e o clarao do fim, em escritas no plano A. |
| `filme_banco.py` | Junta o que os filmes tem de igual, sem mudar um ponto da imagem: um banco so de blocos (cada bloco diferente uma vez; cada figura vira pedacos dele), |
| `filme_cargas.py` | Cada figura do filme chega a memoria de video antes de aparecer?  python filme_cargas.py NN |
| `filme_corre.py` | Um filme inteiro no Mega: imagens por segundo, folga e retratos. python filme_corre.py NN saida.npz [passo] (CTMD_ROM e CTMD_SIMB escolhem a ROM) |
| `filme_extra.py` | O que ferramentas/filme.py nao guarda: rolagem dos planos em cada quadro e as velocidades das estrelas (RAM 0B00, 0B02, 0B04).  python filme_extra.py NN quadros musica [espera] -> out/extra_NN.npz |
| `filme_fundos.py` | Partes dos filmes que nao sao chao: a lua com nuvens, o campo de estrelas e a Terra com os creditos.  FUNDOS[tipo](n, i, z, a, b) -> simbolo, cores por quadro, blocos e escritas. |
| `filme_md.py` | Conversor de filmes de modo 7: pega a gravacao inteira de uma cena (out/filme_NN.npz) e gera tudo o que src/cena_filme.c toca: chao (motor de giro), sprites, cores e fundos, no tempo do SNES. |
| `filme_plano.py` | Decodifica, da gravacao de filme.py, um plano de blocos do SNES (indices de cor de 256) num quadro. |
| `filme_spr.py` | Sprites de uma gravacao de ferramentas/filme.py: junta os do SNES que se encostam em figuras inteiras, sem repetir nenhuma.  separa(n, de, ate, fica) -> figuras, listas |
| `filme_telas.py` | Telas especiais do bloco 6b, como partes de filme (todas a 60 quadros por segundo): |
| `fim_anel.py` | Em que linha da TV o anel da pista termina, em media, por velocidade e horizonte (menos = mais rapido).  CTMD_ROM / CTMD_SIMB escolhem a ROM |
| `fim_vint.py` | Em que linha da TV acaba o trabalho do intervalo, quadro a quadro, com o chao girando (255 = linha 261, a ultima; depois disso o chao entorta).  python fim_vint.py [largada/vitoria] |
| `gate9b.py` | Dados da FF 9B (o portal que leva o grupo depois da luta com o Magus, cena 172; programa 5 do modulo C3): python gate9b.py -> dados/gate9b.s e dados/gate9b_*.bin |
| `gate_grava.py` | Grava no SNES a FF 9B (cena 172) para o gate9b.py: python gate_grava.py -> out/antes_9b_X.sta, out/t9b_X.npz (X = quem vai com o Crono e o Frog: 2 inteira, 1, 3 e 5 so as cores) e out/t9b.npz |
| `gera_tudo.py` | Refaz todos os dados do modo 7 so com a ROM do SNES (e os saves de teste).  python gera_tudo.py [--de PASSO] |
| `giro_sombra.py` | Cores do chao que gira na corrida (largada e volta da vitoria), no modo de sombra e sem quadriculado. |
| `giro_tex.py` | Material do motor de giro (src/m7_giro.c), tirado da ROM: a pista em 3 reducoes (1/2, 1/4 e 1/8), cada ponto ja com o par de cores do Mega Drive, a paleta e as tabelas. |
| `giros.py` | Grava do SNES os trechos em que a camera gira: a largada e a vitoria (foto, matriz de cada linha, centro, rolagem, brilho e RAM) -> out/giro_NOME.npz.  python giros.py largada/vitoria |
| `grava9b.py` | python grava9b.py X (terceira pessoa do grupo: 1, 2, 3 ou 5): do estado antes_9b_X.sta ao fim da FF 9B -> out/t9b_X.npz (cores, sprites, variaveis do programa); a do 2 leva tambem a memoria de video da sala. |
| `joga.py` | Joga a corrida no Mega Drive com os mesmos botoes gravados no SNES (out/ref_NOME.npz, desde o quadro 293) e grava os dois lado a lado.  python joga.py nome [quadros ampliados] [v] |
| `juiz.py` | Juiz das cenas de Mode 7: a cena inteira no Mega Drive contra a gravacao do SNES, em TODAS as fotos da gravacao (uma a cada 10 quadros; na corrida, todos os quadros). |
| `juiz_ceu.py` | Os dois defeitos que a media de quadrados de juiz.py nao ve, na corrida inteira, em TODOS os quadros (depois de FOTOS=1 mesmo_quadro.py): |
| `juiz_motos.py` | Vista e tamanho das motos com a camera girando: a caixa de cada moto (pela cor) no SNES e no Mega, foto a foto. A vista trocada na hora errada muda a caixa. |
| `juiz_pedaco.py` | Pedacos da tela que ficam errados por varias fotos seguidas (letras pretas, desenho estragado, coisa que sobra ou falta): a media da tela nao ve.  python juiz_pedaco.py pares_X.npz ... [--folha saida.png] |
| `lado.py` | Lado a lado: poe a camera do SNES (out/ref_NOME.npz) na bancada, quadro a quadro, e grava video e folha.  python lado.py nome |
| `m7_ld.py` | A memoria das cenas de Mode 7 no mapa de montagem: nenhum byte fixo.  Tudo fica por cima da memoria que a cena do jogo devolve ao fechar (o alto do monte do MEM_alloc, ate MEMORY_HIGH) |
| `marcas.py` | Marcas brancas da pista (faixa, pocas de luz): viram sprites de brilho normal por cima do chao, que fica na sombra. |
| `md.py` | Roda a ROM da bancada no Genesis Plus GX, com as ferramentas do jogo (testar.py). from md import * |
| `mesmo_quadro.py` | A corrida inteira nos dois consoles, com os mesmos botoes no mesmo quadro da corrida (contador 0xBC do SNES = corrida.quadro). |
| `motos.py` | Motos (ja reduzidas para cada distancia) e placar da corrida, direto da ROM -> dados/motos*.bin, dados/placar.bin e dados/motos_tab.s |
| `objeto.py` | Objeto que gira e muda de tamanho (casco de Lavos, comando FF24): textura e cores direto da ROM. Outro objeto = outro desenho: gera(nome, T, centro, cores). |
| `outras.py` | O que cada cena de modo 7 (FF n) usa: giro, escala, perspectiva. Uso: outras.py n |
| `pisca.py` | Quadro que pisca: um quadro muito diferente do anterior E do seguinte, que sao parecidos entre si (na 26 so as 96 linhas de cima: o painel treme em todo quadro, como no SNES).  python pisca.py CENA quadros [corrida]  -> PISCA e a lista (quadro, linha do fim do programa...) |
| `pista.py` | Converte a pista: para cada parada da camera e cada linha da tela, a linha da textura ja esticada para aquela distancia. |
| `provas.sh` | Todas as provas do Mode 7 na ROM atual, no maximo 4 processos ao mesmo tempo -> out/provas/*.txt e o resumo em out/provas/RESUMO.txt |
| `rasgo.py` | O feixe alcanca o anel? Mostra cada quadro em movimento e depois parado na mesma camera: as duas imagens tem de ser iguais. |
| `ref_corrida.py` | Uma corrida inteira no SNES, da largada a volta da vitoria, com foto, RAM e botoes de cada quadro: out/corrida_snes.npz; o som vai para out/som_snes.npz. |
| `regua.sh` | As duas reguas da outra revisao (trama e aspecto) nas cenas pedidas: bash ferramentas/regua.sh corrida E0 80 ...   (corrida = largada, corrida e vitoria) |
| `relogio.py` | Relogio do tempo da Epoch: as imagens do fundo ondulado, mostrador, letras, nomes e ponteiro -> dados/relogio_tab.s.  Le out/relogio.npz (relogio_grava.py). |
| `relogio_cores.py` | As cores das ondas do relogio com os tons do Mega que o resto do jogo usa (nao lineares) -> modo7/dados/relogio_cores_jogo.s.  O calculo e o de ferramentas/relogio.py; muda so a tabela de tons. |
| `relogio_grava.py` | Grava no SNES o relogio do tempo da Epoch (Mode 7 fora dos comandos FF: aparece com Y durante o voo): todas as epocas, indo e voltando -> out/relogio.npz |
| `ritmo_prova.py` | Quantas vezes o chao (linhas 0 a 159) mudou de imagem em cada lado, e o desencontro de cada imagem.  python ritmo_prova.py CENA |
| `roteiro.py` | Roteiros de camera do SNES (0A20): interpretador e copia para o Mega Drive, tudo tirado do programa da corrida (bloco 3 da ROM). |
| `som.py` | Efeitos da corrida (comandos 96, 97 e 98 do SNES), gravados da propria corrida com a musica 44 calada na copia da ROM: dados/som_150.bin, som_151.bin, som_152.bin (13,3 kHz, 8 bits, blocos de 256). |
| `som_cenas.py` | O que cada cena de Mode 7 manda para o som no SNES: escuta os pedidos (7E1E00-03, chamada C70004) e as portas do APU, quadro a quadro -> out/som_cenas.txt |
| `tamanhos.py` | Quanto cada dado do modo 7 ocupa na ROM, pelos simbolos da compilacao: python tamanhos.py [minimo em KB] |
| `telas_snes.py` | Grava no SNES as telas especiais que nao sao modo 7 (bloco 6b), pelo caminho do proprio jogo: python telas_snes.py 07/2D/161/261/361/461/561 (a pagina e 61)/23/63 -> out/filme_NN.npz (formato de filme.py), uma foto a cada 10 quadros. |
| `trama.py` | Pares de cores em xadrez: 15 cores viram ate 120 tons. Escolhe a paleta ja contando com os pares, sem deixar o xadrez aparecer (salto). |
| `tunel.py` | Tunel do tempo (comandos FF80 a FF83). No SNES tudo nele e conta, nada e desenho guardado; aqui tambem. |
| `ve9g.py` | Linha do tempo da FF 9B no SNES: mosaico, mapa da camada 1 (de onde vem cada casa), janela, camada 3, sprites -> out/t9b.npz |
| `video.ps1` | video.ps1 entrada.avi saida.mp4 : comprime com o conversor do Windows (H.264 + AAC) |
| `video.py` | Corrida inteira lado a lado, no mesmo quadro e com os mesmos botoes: SNES a esquerda, Mega Drive a direita, com o som do Mega Drive.  -> out/corrida_lado.mp4 |

## modo7/src

The source of a small ROM used to make and measure the Mode 7 scenes alone. The project has no program that builds it. The game is compiled from `jogo/src/m7`; from this folder the build only takes `dados.s`, `relogio_a.s` and the list of data files.

| File | What it does |
| --- | --- |
| `bancada.h` | O que a bancada de teste do Mode 7 divide com as cenas |
| `boot/rom_head.c` | O cabecalho da ROM de teste, do modelo de projeto da SGDK. |
| `boot/sega.s` | Partida do console, do modelo de projeto da SGDK. |
| `cena_corrida.c` | A corrida de moto inteira: entrada, corrida, chegada. Usa o motor do chao (m7) e as regras (regras.c). |
| `cena_filme.c` | Toca qualquer cena convertida por ferramentas/filme_md.py: partes de chao (motor de giro) e de fundo, sprites, cores e cargas de video, tudo no relogio da TV. |
| `cena_gate.c` | FF 9B: o portal que leva o grupo depois da luta com o Magus (cena 172; programa 5 do modulo C3 do SNES, 7E:7092). Tabelas em ferramentas/gate9b.py. |
| `cena_objeto.c` | O casco de Lavos no espaco (FF24), a cena inteira: ele chega girando de muito longe, some, passa rente a camera e cai na Terra. Trajeto medido no SNES quadro a quadro (out/filme_24.npz); as estrelas seguem as regras do original. |
| `cena_relogio.c` | Relogio do tempo da Epoch (Y durante o voo): o fundo ondula em Mode 7 e o jogador escolhe a epoca.  Nao e um comando FF: quem chama e o programa do mapa. |
| `cena_tunel.c` | Tunel do tempo (FF80 a FF83), a 60 quadros por segundo e quase sem dados: o degrade de cada linha e desenhado uma vez na memoria de video, |
| `corrida_som.c` | Os sons da corrida de moto: a hora de cada um e o ronco dos motores. |
| `corrida_som.h` | Som da corrida: a hora de cada coisa e o motor das motos. Musica e efeitos gravados sao pedidos a quem usa o modulo (no jogo, som.c; na bancada, som_bancada.c). |
| `dados.s` | Os dados convertidos que entram na ROM de teste |
| `filme.h` | Formato dos filmes de ferramentas/filme_md.py e as pecas que as partes usam. |
| `filme_fundos.c` | Partes dos filmes sem o motor de giro: lua com nuvens, campo de estrelas, Terra com creditos. Todas a 60 quadros por segundo. |
| `filme_telas.c` | Telas especiais fora do modo 7, como partes de filme a 60 quadros por segundo: imagem parada (FF 07 e FF 61), Black Omen (FF 23), estrelas com creditos e The End (FF 2D). Dados de ferramentas/filme_telas.py. |
| `m7.c` | O motor do chao da corrida enquanto a pista segue em frente: cada linha da TV e deslocada separada. |
| `m7.h` | Motor de Mode 7 do ChronoTriggerGenesis: "anel por linha". |
| `m7_anel.s` | Atualiza o anel: posicao, rolagem e so os pontos novos, de 8 em 8. Primeiro as linhas soltas, depois os pares (qualquer conta pode ser 0). |
| `m7_cenas.c` | Porta de entrada das cenas de Mode 7: comando FF do roteiro -> cena. Este arquivo e tudo o que o jogo precisa chamar. |
| `m7_estrelas.c` | O campo de estrelas em tres dimensoes, com as regras do SNES. |
| `m7_estrelas.h` | Campo de estrelas em tres dimensoes, com as regras do SNES (programa das cenas FF24 e FF2A): cada estrela tem x, y (com sinal) e distancia z; na tela, 128 + x * 128 / (z + 128). |
| `m7_estrelas_a.s` | A conta de cada estrela, em assembly. |
| `m7_gate_a.s` | O giro do mapa no portal da cena 172 (FF 9B), em assembly. |
| `m7_giro.c` | O motor de giro: desenha o chao por programa, em qualquer angulo e tamanho. |
| `m7_giro.h` | Motor de Mode 7 com giro: desenha o chao por programa, em qualquer angulo e escala, 128 pontos (dobrados) x 64 fileiras, 20 imagens por segundo. |
| `m7_giro_a.s` | A parte pesada do motor de giro, em assembly. |
| `m7_iris.c` | A abertura redonda no meio da tela, que abre e fecha cenas. |
| `m7_iris.h` | Iris redonda no meio da tela (abre e fecha cenas): so sprites pretos de 32 x 32, no maximo 64, 8 por linha; a borda e desenhada na hora num quarto da tela e virada nos outros tres. |
| `m7_memoria.c` | A memoria das cenas de Mode 7: nenhum byte fixo. O lugar de cada variavel sai de ferramentas/m7_ld.py; aqui ela e pedida, zerada e devolvida. |
| `m7_memoria.h` | Nenhuma variavel destas cenas ocupa memoria fixa do jogo (ferramentas/m7_ld.py): valem de m7_abre a m7_fecha, comecam em 0, e valor inicial diferente de 0 tem de ser posto pela cena. |
| `m7_objeto.c` | Um objeto solto que gira e muda de tamanho a 60 quadros por segundo (o casco de Lavos). |
| `m7_objeto.h` | Terceira parte do motor de Mode 7: um objeto solto, de ate 48 x 48 pontos, que gira e muda de tamanho a 60 quadros por segundo, na resolucao cheia. |
| `m7_objeto_a.s` | As fileiras do objeto que gira, em assembly. |
| `m7_sprites.s` | As listas de sprites das cenas de Mode 7. |
| `main.c` | Bancada. Ao ligar: a corrida (com turbo; na vez seguinte, sem). Segurando ao ligar, ou ao apertar START: A = final 2E, B = tuneis, C = relogio do tempo e casco de Lavos, cima = final 2B, baixo = Lavos no subsolo, esquerda = final 2A, direita = Black Omen, "the future refused to change", estrelas com The End e nomes (uma de cada vez). START volta ao comeco. |
| `regras.h` | Regras da corrida (o que o programa do SNES faz a cada quadro), sem desenho nem video. regras.c nasce da ROM: ferramentas/corrida_regras.py |
| `relogio_a.s` | Relogio do tempo: rolagem do fundo e desenho do ponteiro |
| `roteiro.c` | Le e cumpre os roteiros de camera das cenas de Mode 7, com a lista de comandos do SNES. |
| `roteiro.h` | Roteiros de camera do SNES (0A20), lidos tal como estao na ROM. |
| `som_bancada.c` | So na bancada: musica e efeitos pelo motor XGM2 que vem no SGDK. No jogo, quem atende estes pedidos e o som.c dele. |
