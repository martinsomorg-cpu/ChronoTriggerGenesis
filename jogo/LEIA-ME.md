# ChronoTriggerGenesis: o que cada arquivo faz

Versão em português do [FILES.md](FILES.md). Como instalar, converter, compilar e jogar: [../COMO_USAR.md](../COMO_USAR.md). Como seguir depois do prólogo: [../CONTINUING.md](../CONTINUING.md) (em inglês). O método: [../PLANO.md](../PLANO.md). Nomes como `Hero1` são apelidos; a tabela do [README](../README.md#names-in-the-code-and-docs) diz quem são.

## Arquivos

- **Motor (`src/`)**
  - `main.c`: laço principal, troca de cenas e saídas.
  - `tela.c`: cortes de tela, cores, brilho e cenário.
  - `objetos.c`: movimento, colisão, animação e desenho dos personagens.
  - `roteiro.c`: executa os roteiros e abre os baús (`abre_bau`; o desenho do baú aberto fica em `rola.c`).
  - `fala.c`: caixa de texto. `som.c`: música, efeitos e tela de sons.
  - `fita.c`: toca as cenas sem jogador (título, demonstração e voo).
  - `menu.c`: telas Active/Wait e nomes do Hero1 e da Hero3. `mundo.c`: mapa-múndi. `bancos.c`: troca de bancos do cartucho.
  - `menu_jogo.c`: menu do jogo (X no campo): barra de ícones, status, equipamento, itens, técnicas, configuração e troca. O desenho sai de `ferramentas/menu_jogo.py` (`res/menu_jogo.bin`, em 2 bancos próprios abertos por `abre_bloco`; a rolagem por coluna do SNES é refeita na interrupção de linha). Troca de equipamento, itens (tipo, cor, rolagem, descrição, uso) e a conta dos atributos (`atributos_de`, em `batalha.c`, a mesma da batalha). Técnicas por herói: TP e aprender saem das tabelas da ROM (`her_tpf`/`her_tec` em `batalha.c`). O mesmo menu abre no mapa do mundo (`menu_jogo_com`, com a volta em `mundo.c`).
  - `batalha.c`: o motor da batalha.
- `src/dados.c` e `res/`: gerados, não editar.
- **Conversores (`ferramentas/`)**
  - `converter.py`: gera os dados. Usa `rom.py` (lê a ROM do SNES; antes, `rom_confere.py` confere a ROM), `cores.py` (escolhe as cores), `fichas.py` (personagens em peças) e `roteiros.py` (traduz os roteiros).
  - `mundo.py`: converte o mapa-múndi (`mundo_rom.py` lê da ROM). Guarda o trabalho em `out/mundo_0.pkl`; rodar sozinho refaz e desenha `out/mundo_*.png`. Em 600 d.C. a camada 3 do SNES vira sombra em sprites (cor 15 da paleta 3, blocos de 32×32, `desenha_nuvens`); para refazer só o 600: `mundo.pega(True, 1)` e depois `converter.py`.
  - `efeitos_tec.py`: efeitos visuais das técnicas, gravados do SNES (`make_captures.py` → `out/ef30/*.pkl`). `gera` escreve `src/efeitos_tec.c/.h` no banco 13 (vaga 3 do processador durante a luta), com o golpe e o caminho de quem usa. Slash, Aura e Aura Whirl também estão nele. Teste no nosso: `testes/tec30.py` e `testes/folha30.py`.
  - `luz.py`: luz das janelas e do altar por cima dos personagens (mapa por bloco e tabela clara por desenho, `luz_cenas`; `luz_ve` em `objetos.c`).
  - `batalha.py`: tabelas da batalha (inimigos, golpes, técnicas, mensagens; `MSGS` 3 é o título «Double Technique»). Depois de mexer nele, rodar `python ferramentas\batalha.py`.
  - `menu_jogo.py`: o desenho do menu, com os bonecos dos heróis nas telas de técnica e troca (`bon*`, estado `tec_m` do `make_captures.py`; `boneco()` em `menu_jogo.c`, tiles em 0xD800, paleta 3).
  - **`receita.py N`: música nova com um comando só**, do SNES à conferência. As escolhas ficam em `ferramentas/receitas/NN.json`.
  - `refina.py`: acabamento das cores, usado pelo mapa e pronto para outros cenários.
  - `musica.py`: gera as músicas. Usa `partitura.py` (lê as notas da ROM), `timbres.py` (sons sintetizados) e `amostras.py` (instrumentos gravados, da ROM).
  - `empacota.py`: compacta a música no formato do motor (o do SGDK perde a repetição). `gravar_original.py` e `comparar_som.py`: gravam a música do SNES e comparam com a nossa. `ajusta_timbre.py`: procura o ajuste do chip para um instrumento.
  - `gravar_efeitos.py`, `efeitos.py` e `comparar_efeitos.py`: gravam os efeitos do SNES, convertem e comparam. `so_efeitos.py`: grava os efeitos dentro da abertura, com a música calada; saem com o número + 256.
  - `cenas_fita.py`, `tomada.py`, `fontes.py` e `fita.py`: fazem as fitas da abertura a partir do original (`ppu.py` lê o vídeo do SNES). Guardam o trabalho em `out/fita`: apagar o `.md` da cena depois de mexer em `fita.py`, e o `.pkl` também depois de mexer nos outros. `conferir_fita.py demo|voo` compara a memória de vídeo. `telas.py`: telas de escolha.
  - `cartucho.py`: mapa da ROM acima de 4 MB; cola músicas e fitas no fim e confere as músicas com `aprovadas/` quando essa pasta existe (ela não vem no repositório: guarda as músicas que você aprovou). `makefile`: o do SGDK com esse mapa.
  - `make_captures.py`: faz todas as capturas do original que os conversores pedem (COMO_USAR.md, passo 3). `conferir_entradas.py`: lista o que falta.
- `motor_som/`: cópia do motor de som XGM2 do SGDK com uma mudança nossa, o volume dos sons gravados da música (os efeitos não mudam). `ferramentas/motor_som.py` monta e gera `src/motor_som.s`. Licença MIT, de Stephane Dallongeville: veja [../THIRD_PARTY.md](../THIRD_PARTY.md). `src/boot/` também vem do SGDK.
- `PLACAR.md`: gerado; uma conta aproximada de quanto dos roteiros já funciona. Ele conta as cenas 1 e 2 duas vezes (são montadas duas vezes: a cena 1 como a cozinha, a 2 como o quarto) e as duas telas pretas (271 e 108); a linha `Roteiros` conta só os roteiros das cenas 1 e 2, e o número de músicas (29) não é o das 27 que estão na ROM. A conta exata das 56 cenas: `python testes/next_scenes.py --missing`.
- `testes/`: testes no nosso jogo. `bash testes/cadeias.sh` joga o prólogo inteiro, cena a cena, e guarda um estado em cada parada (`out/md_*.sta`); `teste_menu*.py`, `tec30.py` e `folha30.py` testam o menu e as técnicas; `next_scenes.py` lista as próximas cenas e os comandos de roteiro que faltam.
- `dados_privados/`: a sua ROM original e os dados tirados dela. Nunca publique.

## Outras ferramentas

Auxiliares das de cima, ou para um tipo de conferência. A maioria começa com umas linhas (em português) sobre o que faz e como rodar. Alguns comentários citam scripts de prova em `out/` que não foram publicados.

- `ferramentas/igual_rom.py`: duas montagens nossas jogam igual? Compara imagem e som com os mesmos botões, na demonstração e no começo até o quarto.
- `ferramentas/padrao.py N`: confere uma música convertida contra as regras de som, antes de alguém ouvir.
- `ferramentas/testar.py`: joga a nossa ROM sozinha (sem janela) e confere o resultado. `ferramentas/pula.py`: leva o jogo direto a uma cena (só no emulador, mudando a memória).
- `ferramentas/original.py`: roda a ROM original do SNES sem janela, como referência. `ferramentas/passeio.py`: anda pelo original como um jogador, para guardar estados de partida e fotos de referência (`Nosso` anda pelo nosso). `ferramentas/passeio_mapa.py`: o mesmo passeio pelo mapa-múndi inteiro, nas duas ROMs.
- `ferramentas/comparar_abertura.py`: joga a abertura na nossa ROM e compara, quadro a quadro, com fotos guardadas do original (`referencia/gabarito/abertura`; grava as que faltarem). `comparar_quarto.py`: joga a cena do quarto nas duas ROMs com os mesmos botões e compara quadro a quadro.
- `ferramentas/teste_etapa1.py`: joga a primeira etapa e depois anda ao acaso, procurando travamento e lentidão.
- `ferramentas/ver_roteiro.py`: lista o roteiro de uma cena com as falas. `ferramentas/desmonta.py`: lê o código 65816 do original, para achar as regras do jogo.
- `ferramentas/cena_grande.py`: cenários que rolam (a Feira e parecidos): as duas camadas, com a luz ou a sombra da camada 3 já somada, viram peças e cores do Mega Drive. `ferramentas/folha_gente.py`: uma folha com os personagens de um grupo de cenas, SNES em cima e cores do Mega Drive embaixo.
- `ferramentas/fases_portal.py`: grava, do nosso jogo, os recortes do redemoinho do portal em cada fase das cores.
- Ajuste das músicas: `acerta.py` (procura os ajustes da receita que aproximam uma música do SNES), `afina_vozes.py` (a afinação de cada instrumento), `ajusta_real.py` (procura a voz do chip que bate com os harmônicos medidos), `comparar_vozes.py` (compara uma música voz por voz), `voz_mega.py`, `info_musica.py`, `entrega_par.py` e `entrega_som.py` (áudio para uma pessoa ouvir, SNES e depois Mega Drive), `vozes.sh`.
- BlastEm: `blastem.ps1` (toca uma ROM sem tela e guarda fotos e som), `blastem_tela.ps1` (foto da janela do BlastEm), `blastem_ram.py` (lê a memória do jogo no BlastEm).
- `testes/`: `anda.py`, `rota.py`, `segura.py` e `cena_a.py` andam ou apertam botões nas duas ROMs (`s` = original, `m` = nosso); os `cadeia*.sh` são as cadeias de cenas que o `cadeias.sh` roda; `onde_sta.py` diz onde um estado está; `heap_livre.py` mostra a memória livre.
- `testes/`, passos usados pelas cadeias: `t12.py`, `t15.py`, `mapa_vai.py`, `md_mapa600.py`, `cena_depois.py`, `cozinha.py` e os arquivos de rota `rota*.txt`; `md_estado.py` guarda e carrega estados do núcleo de teste.

## Cuidado técnico

- Heróis (Hero1, Hero2, Hero3): uma ficha só na parte fixa para todas as cenas, com a troca de cores feita na cópia (`converter.py`). Fichas prontas por cena custam uns 2 MB. Na luta da 132, a Hero3 usa a ficha pronta (`PRONTOS_LUTA`, `converter.py`).
- Os efeitos de som da parte fixa ficam em 0x8D100 (`EFEITOS` em `cartucho.py`), para o código crescer sem mexer no som. Se o linker disser "codigo passou do endereco dos efeitos", ponha mais tabelas em `DEPOIS_EFEITOS` (`converter.py`).
- Menu: com a imagem no ar, o vídeo aceita só umas 2 escritas na VSRAM por linha; por isso `menu_jogo.py` (`remapeia`) muda a rolagem só onde a fase muda e adianta as trocas.
- Teste do menu no núcleo: `bash testes/teste_menu.sh pasta -:20 X:1 -:40 ...` (o X do Mega Drive é o L do RetroPad, controle de 6 botões).
- Menu com inventário de teste: `python testes/teste_menu2.py out/md_120b.sta pasta -:20 X:1 ...` (depois de `bash testes/cadeia120.sh`).
- Descrições de itens e técnicas: remendos do plano B tirados de fotos do SNES (`menu/desc/`, do `make_captures.py`). Célula que o C escreve vai em `DINAMICO` (`menu_jogo.py`); `out/menu_it_dyn.png` mostra a lista de itens como o C a escreve.
- Lojas e menu: números com `div10` (`divu.w`), linhas do plano A só onde mudou (`lj_parcial`) e interrupção de linha só nas linhas com troca.
- A imagem segue o "Padrão de imagem" do `PLANO.md`. O conversor grava em `out/cores_*.png` o original em cima e o convertido embaixo: olhar antes de compilar.
- Trocar cores no meio da tela só no intervalo entre linhas (`troca_cores`). Fora dele aparecem pontinhos no BlastEm e no aparelho; o Genesis Plus GX não mostra isso. Conferir sempre nos dois.
- Não usar `SYS_doVBlankProcess` com a tela cortada na linha 211: ele acorda antes da hora.
- Menu: letra do plano A (prioridade 1) em cima de fundo na sombra acende a célula inteira; o fundo embaixo de letra sai na paleta clara (`forca_luz`, `menu_jogo.py`). Tela com a mesma rolagem em todas as colunas usa o plano inteiro (1 escrita por troca, 1 linha antes).
- VRAM livre durante o menu: 0xD800–0xDFFF e 0xF700–0xFFFF (lista do equipamento e descrições).
