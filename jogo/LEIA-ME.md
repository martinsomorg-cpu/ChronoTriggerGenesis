# ChronoTriggerGenesis: o que cada arquivo faz

Como instalar, converter, compilar e jogar: `..\COMO_USAR.md`. O método: `..\PLANO.md`.

## Arquivos
- `src/main.c`: laço principal, troca de cenas e saídas. `tela.c`: cortes de tela, cores, brilho e cenário. `objetos.c`: movimento, colisão, animação e desenho dos personagens. `roteiro.c`: executa os roteiros e abre os baús (`abre_bau`; o desenho do baú aberto fica em `rola.c`). `fala.c`: caixa de texto. `som.c`: música, efeitos e tela de sons. `fita.c`: toca as cenas sem jogador (título, demonstração e voo). `menu.c`: telas Active/Wait e nomes do Hero1 e da Hero3. `mundo.c`: mapa-múndi. `bancos.c`: troca de bancos do cartucho. `menu_jogo.c`: menu do jogo (X no campo): barra de ícones, status, equipamento, itens, técnicas, configuração e troca. O desenho sai de `ferramentas/menu_jogo.py` (`res/menu_jogo.bin`, em 2 bancos próprios abertos por `abre_bloco`; a rolagem por coluna do SNES é refeita na interrupção de linha). Troca de equipamento, itens (tipo, cor, rolagem, descrição, uso) e a conta dos atributos (`atributos_de`, em `batalha.c`, a mesma da batalha). Técnicas por herói (TP e aprender pelas tabelas da ROM, `her_tpf`/`her_tec` em `batalha.c`). O mesmo menu abre no mapa do mundo (`menu_jogo_com`, com a volta em `mundo.c`).
- `src/dados.c` e `res/`: gerados, não editar.
- `ferramentas/converter.py`: gera os dados. Usa `rom.py` (lê a ROM do SNES), `cores.py` (escolhe as cores), `fichas.py` (personagens em peças) e `roteiros.py` (traduz os roteiros).
- `ferramentas/mundo.py`: converte o mapa-múndi (`mundo_rom.py` lê da ROM). Guarda o trabalho em `out/mundo_0.pkl`; rodar sozinho refaz e desenha `out/mundo_*.png`.
- `ferramentas/efeitos_tec.py` (parte 12): efeitos visuais das técnicas gravados do SNES (`make_captures.py` → `out/ef30/*.pkl`); `gera` escreve `src/efeitos_tec.c/.h` no banco 13 (vaga 3 do processador durante a luta), com o golpe e o caminho de quem usa. Teste no nosso: `testes/tec30.py` e `testes/folha30.py`.
- Parte 13: Slash, Aura e Aura Whirl entram no `efeitos_tec.py` (capturas do `make_captures.py`; sprites sem tiles vazios). `ferramentas/luz.py`: luz das janelas e do altar por cima da gente (mapa por bloco e tabela clara por desenho, `luz_cenas`; `luz_ve` em `objetos.c`). Na 132 a Hero3 usa a ficha pronta (`PRONTOS_LUTA`, `converter.py`). A lista de técnicas da luta tem o título «Double Technique» (`MSGS` 3 em `batalha.py`; depois de mexer em `batalha.py`, rodar `python ferramentas\batalha.py`).
- Parte 12: em 600 d.C. a camada 3 do SNES vira sombra em sprites (cor 15 da paleta 3, blocos de 32×32, `mundo.py` e `desenha_nuvens`); refazer só o 600 com `mundo.pega(True, 1)` e depois `converter.py`. Bonecos dos heróis nas telas de técnica e troca: `menu_jogo.py` (`bon*`, estado `tec_m` do `make_captures.py`) e `boneco()` em `menu_jogo.c` (tiles em 0xD800, paleta 3). Loja e menu: números com `div10` (`divu.w`), linhas do plano A só onde mudou (`lj_parcial`) e interrupção de linha só nas linhas com troca.
- **`ferramentas/receita.py N`: música nova com um comando só**, do SNES à conferência. As escolhas ficam em `ferramentas/receitas/NN.json`.
- `ferramentas/refina.py`: acabamento das cores, usado pelo mapa e pronto para outros cenários.
- `ferramentas/musica.py`: gera as músicas. Usa `partitura.py` (lê as notas da ROM), `timbres.py` (sons sintetizados) e `amostras.py` (instrumentos gravados, da ROM).
- `ferramentas/empacota.py`: compacta a música no formato do motor (o do SGDK perde a repetição). `gravar_original.py` e `comparar_som.py`: gravam a música do SNES e comparam com a nossa. `ajusta_timbre.py`: procura o ajuste do chip para um instrumento.
- `ferramentas/gravar_efeitos.py`, `efeitos.py` e `comparar_efeitos.py`: gravam os efeitos do SNES, convertem e comparam. `so_efeitos.py`: grava os efeitos dentro da abertura, com a música calada; saem com o número + 256.
- `ferramentas/cenas_fita.py`, `tomada.py`, `fontes.py` e `fita.py`: fazem as fitas da abertura a partir do original (`ppu.py` lê o vídeo do SNES). Guardam o trabalho em `out/fita`: apagar o `.md` da cena depois de mexer em `fita.py`, e o `.pkl` também depois de mexer nos outros. `conferir_fita.py demo|voo` compara a memória de vídeo. `telas.py`: telas de escolha.
- `motor_som/`: cópia do motor XGM2 do SGDK com uma mudança nossa, o volume dos sons gravados da música (o efeito não muda). `ferramentas/motor_som.py` monta e gera `src/motor_som.s`.
- `ferramentas/cartucho.py`: mapa da ROM acima de 4 MB; cola músicas e fitas no fim e confere as músicas com `aprovadas/`. `makefile`: o do SGDK com esse mapa.
- `PLACAR.md`: gerado; quanto dos roteiros já funciona.
- `testes/`: testes no nosso jogo. `bash testes/cadeias.sh` joga o prólogo inteiro, cena a cena, e guarda um estado em cada parada (`out/md_*.sta`); `teste_menu*.py`, `tec30.py` e `folha30.py` testam o menu e as técnicas; `next_scenes.py` lista as próximas cenas e os comandos de roteiro que faltam. Como seguir o port depois do prólogo: `..\CONTINUING.md`.
- `dados_privados/`: ROM original e dados extraídos. Não publicar.
- `antigo/`: versões anteriores, só para consulta.

## Cuidado técnico
- Heróis (Hero1, Hero2, Hero3): ficha única na parte fixa em todas as cenas, com a troca de cores na cópia (`converter.py`). As fichas prontas por cena custavam ~2 MB.
- Os efeitos da parte fixa ficam em 0x8D100 (`EFEITOS` em `cartucho.py`): o código cresce sem mexer no som. Se o linker disser "codigo passou do endereco dos efeitos", ponha mais tabelas em `DEPOIS_EFEITOS` (`converter.py`).
- Menu: com a imagem no ar o vídeo aceita só ~2 escritas na VSRAM por linha; por isso `menu_jogo.py` (`remapeia`) muda a rolagem só onde a fase muda e adianta as trocas.
- Teste do menu no núcleo: `bash testes/teste_menu.sh pasta -:20 X:1 -:40 ...` (o X do Mega Drive é o L do RetroPad, controle de 6 botões).
- Menu com inventário de teste: `python testes/teste_menu2.py out/md_120b.sta pasta -:20 X:1 ...` (depois de `bash testes/cadeia120.sh`).
- Descrições de itens e técnicas: remendos do plano B tirados de fotos do SNES (`menu/desc/`, do `make_captures.py`). Célula que o C escreve vai em `DINAMICO` (`menu_jogo.py`); `out/menu_it_dyn.png` mostra a lista de itens como o C a escreve.
- A imagem segue o "Padrão de imagem" do `PLANO.md`. O conversor grava em `out/cores_*.png` o original em cima e o convertido embaixo: olhar antes de compilar.
- Trocar cores no meio da tela só no intervalo entre linhas (`troca_cores`). Fora dele aparecem pontinhos no BlastEm e no aparelho; o Genesis Plus GX não mostra isso. Conferir sempre nos dois.
- Não usar `SYS_doVBlankProcess` com a tela cortada na linha 211: ele acorda antes da hora.
- Menu: letra do plano A (prioridade 1) em cima de fundo na sombra acende a célula inteira; o fundo embaixo de letra sai na paleta clara (`forca_luz`, `menu_jogo.py`). Tela com a mesma rolagem em todas as colunas usa o plano inteiro (1 escrita por troca, 1 linha antes).
- VRAM livre durante o menu: 0xD800–0xDFFF e 0xF700–0xFFFF (lista do equipamento e descrições).

