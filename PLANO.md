> Este e o caderno da versao 0.1 (o prologo), guardado como historia: o que ele diz sobre gravacoes, fitas e listas feitas a mao ja nao vale. O jeito de hoje esta em [CONTINUING.md](CONTINUING.md).

# Plano do CTMD: o port do Chrono Trigger (SNES) para o Mega Drive

Plano de trabalho do projeto original, sem o diário das sessões nem o que descreve o conteúdo do jogo. As entregas, as capturas e os arquivos de `out/` citados aqui não vêm nesta pasta; os scripts de teste que servem para continuar estão em `jogo/testes/` (ver `CONTINUING.md`). Criado em 13/12/2026. **Este é o único documento que manda.** Os arquivos `00_LEIA_PRIMEIRO.md`, `01_PRIMEIRA_MENSAGEM.txt` e os ZIPs são do Codex: servem só de histórico, não seguir.

Meta: levar **o conteúdo do jogo inteiro** para o Mega Drive (abertura, menus, mapas, personagens, falas, missões, itens, técnicas, batalhas, músicas, efeitos, finais), uma parte por sessão, e toda sessão termina com uma ROM jogável.

## 0. As bases (pedido do autor, 13/12/2026; valem para toda sessão)

1. **Trabalho ágil e com qualidade, sem retrabalho e sem gastar crédito à toa.** O autor deixou a escolha técnica por conta do Claude (extrator, conversor, método).
2. **Nunca se perder no caminho.** Este plano é lido no começo e atualizado no fim de toda sessão. Mudou de ideia sobre algo? Muda aqui antes de fazer. Quando for melhor abrir sessão nova, avisar o autor e entregar a mensagem pronta da seção 10.
3. **Usar o máximo do PC e o mínimo de conversa** (pedido do autor, 16/12/2026; o PC tem 28 núcleos).
   - Medições, comparações com o SNES, conversões, gravações e buscas de parâmetro vão em scripts locais, em segundo plano, rodando em paralelo (vários emuladores ou casos ao mesmo tempo).
   - Resultados grandes vão para arquivo; na conversa entra só um resumo de poucas linhas.
   - Para escolher um valor, o script testa todas as opções sozinho e devolve a melhor. Nada de testar uma por uma na conversa.

**Quando avisar para abrir sessão nova:** ao terminar uma parte; quando a conversa ficar longa a ponto de já ter sido resumida; ou quando o assunto mudar de parte.

**O que o Mega Drive não faz igual:** mostra 64 cores por vez (o SNES, 256), tem outro chip de som e quase não tem transparência. Nesses pontos a regra é chegar o mais perto possível ao olho e ao ouvido, e contar ao autor o que ficou diferente.

---

**Receitas prontas (pedido do autor, 14/12/2026): o que ele aprovou vira receita e se repete em tudo, sem recomeçar do zero.** Antes de fazer qualquer coisa nova, usar a receita da tabela; defeito novo se corrige **na receita**, para valer em todas as cenas.

| Para fazer | Receita | Conferidor |
|---|---|---|
| Música | `python ferramentas/receita.py N` (grava do SNES, reparte as vozes, acha timbre, volume e afinação; 2 a 4 minutos) e depois pôr N em `USADAS`, em `musica.py` | `padrao.py N` (o próprio comando roda) |
| Troca de música | `troca_musica(n)`, em `som.c` (curva medida no SNES) | comparar o volume com o SNES, quadro a quadro |
| Efeitos | número da cena em `CENAS`, em `efeitos.py` | `comparar_efeitos.py` |
| Cenário e mapas | `converter.py` e `mundo.py`; acabamento das cores com `refina.py` (cobra a cor de cada ponto, a média e o contraste) | folha lado a lado com o SNES |
| Gente, roteiros e falas | `fichas.py`, `roteiros.py` e `fala.c`, direto da ROM | `PLACAR.md` e o passeio igual nas duas ROMs |
| Cena inteira | mesmo passeio nas duas ROMs (`passeio.py`): posição, imagem, música e atrasos | `teste_etapa1.py` e BlastEm |

## 1. A estratégia

**Fazer um jogo de Mega Drive com o material do jogo original, não um Mega Drive fingindo ser SNES.**

```
ROM original ──> conversor (Python, no PC) ──> dados prontos ──> jogo (C, SGDK) ──> ROM nova
      └────────> emulador de SNES no PC = gabarito ──> comparação com a ROM nova
```

| Parte | Como é feita |
|---|---|
| Mapas, colisão, saídas, gráficos, animações, fontes, falas | **Automático**: o conversor lê direto da ROM |
| Tabelas (itens, inimigos, técnicas, lojas, níveis) | **Automático**, lido da ROM |
| Roteiros das cenas e missões | **Traduzidos no PC** para comandos nossos, simples e rápidos. Cena que sair estranha recebe ajuste à mão |
| Música | **Semiautomático**: notas vêm da ROM; os timbres são escolhidos por nós e reaproveitados entre músicas |
| Efeitos sonoros | Gravados do original pelo emulador e convertidos. Os longos são refeitos no chip |
| Batalha, menus, física, lógica | **Escritos em C**, com as tabelas da ROM e o emulador como gabarito |
| Cenas especiais (pêndulo, corrida, voo da Epoch, finais) | Feitas uma a uma, com truques próprios do Mega Drive |

**Por que traduzir os roteiros, e não escrever tudo à mão como na etapa 1:** são 497 roteiros e 155.786 comandos. Mas há só 221 tipos: 60 deles cobrem 87% do jogo e 100 cobrem 96%. Ensinar cada tipo uma vez rende para o jogo inteiro. A diferença para o Codex: a tradução acontece no PC, e no Mega Drive roda só uma lista curta de comandos, sem conferências, provas nem erro fatal.

**Por que o conversor lê a ROM, e não os arquivos prontos do Codex:** a conversão de cores dele estava errada. Na etapa 1, a mãe saiu de vestido amarelo (o certo é vermelho). A janela cinza foi simplificação da etapa 1, não erro dele. O que ele descobriu sobre os formatos serve de consulta.

## 2. Lições do Codex que viraram regra

1. **Progresso é cena jogável.** Relatório, prova e porcentagem não contam.
2. **Nada é construído "para o futuro".** Cada sistema nasce na sessão que precisa dele, já no formato definitivo.
3. **Quadro atrasado engasga, nunca trava o jogo.**
4. **Som fica no Z80** (motor XGM2 do SGDK). O processador principal fica livre para o jogo.
5. **Uma comparação com o original vale mais que dez documentos.** Só existem três textos: este plano, o `LEIA-ME.md` e a memória do projeto.
6. **Errou duas vezes a mesma coisa: parar, mudar a abordagem ou avisar o autor.** Não insistir às cegas.
7. **Número bom não basta: olhar a imagem no BlastEm, do tamanho que o autor vê.** Em 13/12 a versão com pontilhado melhorou na média e piorou ao olho.
8. **Reaproveitar do Codex só o que passar no gabarito.** Na dúvida, refazer a partir da ROM.

## 3. O que já existe

- `jogo\`: quarto e casa jogáveis, movidos pelo roteiro original traduzido; conversor, compilação e robô de teste. O que cada arquivo faz está no `jogo\LEIA-ME.md`.
- `jogo\PLACAR.md`: gerado pelo conversor; diz quantos comandos de roteiro já funcionam.
- `jogo\ferramentas\original.py`: roda a ROM do SNES sem janela, cerca de 40 vezes mais rápido que o normal. Dá imagem, som, posição dos personagens e memória.
- `jogo\ferramentas\testar.py`: faz o mesmo com a nossa ROM.
- `referencia\saves\`: 16 saves, do resgate da rainha até a batalha final. **Todo capítulo tem gabarito.**
- `referencia\gabarito\`: imagens da abertura, do quarto e dos saves.
- `referencia\codex\`: extração e código dele, **só para consulta** (formatos e endereços).
- `ferramentas\`: SGDK 2.11 e emuladores.

Medido no original: andar = 1 pixel por quadro, correr = 2. Posição do personagem na memória do SNES: X em `0x1800 + 2*n` e Y em `0x1880 + 2*n`, em 1/16 de pixel (conferidos).

**Padrão de imagem do projeto (aprovado pelo autor em 13/12/2026, não trocar sem falar com ele):**
- Tela de 256x224, com a imagem acabando na linha 211, como no SNES.
- **Sem pontilhado.** Os tons escuros vêm do modo de sombra do Mega Drive: cada tile de 8x8 escolhe cor normal ou sombra pelo bit de prioridade.
- Por isso os personagens são sempre desenhados por cima, e o que passa na frente deles vira sprite (`cobre`, em `objetos.c`).
- O conversor usa os níveis de brilho reais do aparelho (`NIVEL`, em `cores.py`), que não são degraus iguais.
- Na paleta 3 os sprites só podem usar as cores 1 a 13: a 14 e a 15 são comandos de luz e sombra. Nas outras paletas, a cor 14 de um sprite ignora a sombra; o conversor já evita isso.
- Caixa de texto: fundo em tiles, letras em sprites, paleta própria trocada no meio da tela.

**Abertura (14/12/2026), regras que valem para outras cenas:**
- **Cena sem jogador = "fita"** (`ferramentas/cenas_fita.py`, `tomada.py`, `fita.py`; toca em `src/fita.c`): o conversor roda o original, lê as camadas da memória de vídeo e grava o que muda a cada quadro. Serve para as outras cenas de filme do jogo. Cena nova = uma linha em `cenas_fita.py`. Conferir com `fita.py confere` e `conferir_fita.py`.
- **O corte na linha 211 só vale para quartos e batalhas.** Mapas, estrada, palácio e título mostram as 224 linhas.
- **Pontilhado só nas coisas meio transparentes** (nuvens e cristal) e nos degradês do título e do Blackbird: o Mega Drive não mistura duas camadas. O resto segue sem pontilhado.
- **Clarear e escurecer** usa a tabela `degraus` de `tela.c` (o tom do aparelho mais perto do tom do SNES em cada passo). Vale para o jogo inteiro.
- **Cuidados com o vídeo:** o passo de cópia tem de ser 2 sempre; nenhuma cópia pode atravessar a linha 224; trocar cor antes da linha 232 deixa pontinhos na faixa preta ou na borda, que só o BlastEm e o aparelho mostram.
- **Quem cobre quem (escadas e grades):** cabeça (da linha 16 para cima) e corpo têm prioridade separada (`cima` e `baixo`, em `objetos.c`); o bloco que pega os dois segue a cabeça.
- **Som e cópias de vídeo (erro achado pelo autor em 14/12/2026: música lenta na demonstração):** nunca parar o Z80 para copiar dentro do intervalo da TV. `fecha_quadro()` (`tela.c`) avisa o motor (`Z80_enableBusProtection`, que só vale no intervalo) e só para o Z80 para o que não cabe nele. Cena nova: medir o andamento da música do começo ao fim contra o SNES, e não só o volume.
- **Cores que giram na tela (sapo gigante):** trocar a cor por linha da tela (`poe_arco` em `tela.c`, `PASSO_ARCO` em `fita.py`), como o SNES; faixas fixas no desenho piscam. Com a tela ligada só cabem **duas cores por linha**: a terceira deixa um pontinho na borda (visto no BlastEm).
- **Dois planos rolando em velocidades diferentes:** modo `solto` em `MODOS` (`fita.py`). Com `par`, célula clara do fundo aparece por cima da célula em sombra da frente (buracos no castelo). `Montada.folha()` agora imita essa regra do aparelho: olhar ali antes de compilar.
- **Clarão:** célula em sombra não passa de metade do branco; o conversor acende tudo durante o clarão (`clarao`). Camada somada que o Mega Drive não mistura: uma linha de cada (`fio`, no palácio).
- **Conferir no BlastEm sem tela:** com o monitor apagado a janela sai em branco; usar `ferramentas/blastem.ps1`, que aperta os botões, tira as fotos internas e grava o som.

**Regras do motor original, lidas do código da ROM (já valem no nosso):**
- Cada objeto roda até 5 comandos por vez, a cada N quadros (`87 n` = n + 1); o líder roda primeiro.
- Quem é do grupo não para na divisa do bloco e nasce sem desviar dos outros; os demais param.
- Em empate de altura, o objeto de número maior fica na frente. Objeto sem imagem também responde ao botão A (a cortina é um).
- A tela acende 1 ponto por quadro na entrada da cena; depois, o ritmo `F0` n vale n + 1 quadros por ponto.
- A caixa de fala leva 5 quadros antes de abrir. O SNES trava 10 quadros ao trocar a cortina; isso não foi imitado.

**Padrão de som (o autor mandou usar em todas as músicas, a partir da Feira; cobrou de novo em 14/12/2026: "senão a gente vai ter que ficar avaliando cada áudio em separado, isso é ruim"):**
- **O modelo é a Feira** (`entregas/2026-12-14 Feira sem zumbido - Mega Drive inteira.wav`), e não o título (o autor, 14/12/2026): som sintetizado com três senoides e um modulador (`tres`), eco pelo fim da nota (`CAUDA`), gravações só para bateria e cordas dedilhadas. A `CAMA` do título fica só no título: som gravado longo mostra o chiado.
- **Chiado e zumbido: três causas achadas em 14/12/2026.** (1) A leitura dos controles parava o processador de som uma vez por quadro e cortava uma amostra: zumbido de 60 Hz em todo som gravado, no jogo inteiro. `som_inicia()` agora lê controle de 3 botões só na porta 1; quando precisar de X, Y e Z, ler sem parar o som a cada quadro. (2) Picos acima do limite dos 8 bits distorcem: conferir com tom puro e usar `alto=True` em `bytes8`. (3) Som gravado longo e puro ganha um apito perto de 12 kHz: o sino (18) virou 20 senoides do chip.
- **O emulador só carrega uma ROM por processo** e as músicas tocam dentro de `out/rom.bin`: recompilar antes de medir se `src/` mudou.
- **Nenhuma música vai para o ouvido do autor sem passar em `python ferramentas/padrao.py N`** (compara com o SNES: profundidade, palco, corpo, volume, grave a agudo, notas, pico). Passam a 6 (aprovada) e a 48 nova; a 48 recusada falha em profundidade e corpo. O limite das notas (0,85) saiu da Feira, que tem 0,864.
- **Profundidade:** toda voz que tem eco no SNES (registrador EON) tem eco aqui. Quatro jeitos: `CAMA`, `VOLTAS` (o eco de 80 ms tocado em canal FM livre, até 3 voltas), `CAUDA` (fim da nota) e `MISTURA` + `ECOA` (som gravado).
- **Corpo:** acordes longos de cordas e coro vão na `CAMA`: as amostras da ROM, todas as vozes misturadas numa gravação só, com ataque, queda e eco exatos. Nunca onda quadrada.
- **Palco:** a gravação toca no centro, então as vozes de lado tocam também no FM, à esquerda ou à direita, inclusive as que andam de um lado para o outro durante a nota (comando C7).
- **Custo:** a `CAMA` gasta 13 KB por segundo de música diferente (a 48 foi de 187 para 452 KB). [SUPOSIÇÃO] Com as 83 músicas assim, a ROM passa de 20 MB: medir o total antes de converter em massa e ver o que os cartuchos regraváveis aceitam.
- Notas, andamento, volumes e lado de cada voz vêm da ROM (`partitura.py`). As opções de cada música ficam no começo de `musica.py`.
- **Som gravado** (amostra da ROM, `amostras.py`): instrumentos de corda dedilhada, trompas, percussão e introduções curtas. **No máximo 2 ao mesmo tempo**: com 3 o motor atrasa a música 8% (medido).
- **Som sintetizado** (`timbres.py`): cordas longas, flautas e baixo. O timbre não é escolhido de ouvido: calcular os 10 primeiros harmônicos da amostra e procurar o ajuste do chip que chega neles.
- **Medir com o filtro do aparelho** (corta agudos a partir de 3390 Hz; o BlastEm imita) e **até 15 kHz**. As versões 1 e 2 soavam metálicas e abafadas porque isso não era medido: sobrava agudo falso acima de 10 kHz e faltava brilho entre 3 e 8 kHz. O conversor já compensa.
- Volume aos poucos, inclusive do som gravado: mudança nossa no motor (`motor_som/`, montada por `motor_som.py`).
- Espaço, em KB: 30 = 525, 6 = 213, 15 = 195, 48 = 454, 17 = 148, 24 = 197, 18 = 2, e 24 efeitos = 193. Os 4 MB encheram em 14/12/2026; resolvido com a troca de bancos (seção 4). A abertura ocupa 1,3 MB.
- **Músicas convertidas, pelo número da ROM (15, 30 e 6 aprovadas, servem de base; 48, 24, 17 e 18 foram REPROVADAS pelo autor em 13/12/2026):** 48 título, 24 demonstração, 17 abertura (mar e gaivotas), 18 sino de Rainha (cena 271, tela preta antes do quarto), 15 despertar, 30 casa **e também o mapa de 1000 d.C., só na região de Truce** (no resto toca a 1, convertida em 14/12/2026, a aprovar), 6 Feira, **1 mapa de 1000 d.C. fora da região de Truce**.
- **Comando único, `receita.py` (14/12/2026):** a música 1 saiu dele inteira, em 4 minutos, passando em todas as regras. Contra a versão à mão: agudo melhor (faixa mais fraca −2,5 dB, era −3,2) e notas quase iguais (0,870, era 0,877); falta o ouvido do autor. **Limite conhecido:** na 3 (bateria, baixo e 7 vozes juntas) ele acerta afinação, palco e volume, mas o conferidor reprova o agudo e as notas (0,594): música cheia ainda pede acabamento. Melhorar o comando, e não a música. O rascunho da 3 está em `out/receita_03/03.json`.
- **Abertura depois da mudança no motor (14/12/2026):** `igual_rom.py` acusa som diferente (0,57), mas é só o encaixe das ondas: volume e faixas iguais à versão aprovada (até 0,1 dB por faixa). Na imagem, 143 quadros do sapo gigante têm uma linha de cor deslocada em 1.
- **A tabela de bateria de todas as músicas está na ROM**, em 0x71871: 36 bytes por música, 12 notas de 3 bytes (instrumento, semitom, lado). Bate com a medida à mão na 6; na 24 o instrumento bate e o semitom não. [SUPOSIÇÃO] conferir antes de usar em música nova.
- **Três falhas do motor achadas na troca de música (14/12/2026), já corrigidas em `som.c` e `motor_som/`:** parar a música não para o som gravado dela (ele voltava a soar por cima da nova); com o som gravado mudo o motor fazia a conta inteira e se atrasava (estouro); mudar o volume em todo quadro toma 20% do tempo dele (agora é de 3 em 3).
- **Como o SNES troca de música (medido em 14/12/2026; já está em `som.c`):** há um silêncio antes de cada música nova (`demora`, em `toca_musica`); ela entra no volume cheio, mesmo se a anterior estava baixando; parar não corta, o que soa vai sumindo em pouco mais de um segundo.
- **Efeitos usam os instrumentos da música ou da cena do momento:** o mesmo número soa diferente em cada lugar. Gravar dentro da cena com `so_efeitos.py` (que cala a música) e numerar +256. O jogo repete o mesmo comando muitas vezes (mar e gaivotas: 37): contar os comandos, e não as mudanças.
- **A demonstração tem um final próprio de 45 s na música 24** (comando `FA` da partitura, ligado por um sinal do jogo). No jogo ela é a 124; a 24 aprovada continua igual em `res/` e voltou à ROM em 15/12/2026, porque a cena 8 (Telepod) a pede (`NO_JOGO` ficou vazio, em `musica.py`).
- **Andamento:** o relógio do SNES anda em passos de 1/8000 s (`tique()`). **Volume:** cada música tem o volume com que o jogo a chama (`MESTRE`); todas saem entre 1,4 e 1,8 vez o número do SNES, para ficarem iguais entre si.
- **Repetição:** a ferramenta do SGDK perde o ponto de repetição ao compactar (a 30 parava depois de uns 80 s). Por isso o compactador é nosso (`empacota.py`), e ele se confere sozinho.
- **Conferir voz por voz, não só a mistura (lição da reprovação de 13/12/2026).** A mistura escondia instrumentos desafinados entre si (até 56 centésimos de semitom), baixo fraco, bateria forte e harmônicos errados. Passos, já feitos na Feira: gravar cada voz sozinha (`gravar_original.py N 62 V`); gerar cada voz nossa (`VOZES=V`, `musica.py N`); `comparar_vozes.py N` (volume, harmônicos, lado); `ajusta_real.py N` (timbre pela gravação, não pela amostra); preencher em `musica.py` as tabelas `TRECHOS` (canal de cada voz por trecho), `EQUILIBRIO`, `AFINA`, `CAUDA` (eco curto) e `PRATO` (agudo dos pratos). Medir a afinação de cada instrumento na gravação. **Segunda lição (14/12/2026, o autor ouviu "muito metalizado" no começo da Feira):** (1) a medida anterior lia o pedaço errado das notas, porque o motor do SNES não anda reto (atrasa até 0,17 s em 56 s); `comparar_vozes.py` agora acompanha o atraso a cada 7 s e mede 14 harmônicos, no começo da nota e 0,2 s depois. (2) Realimentação 5 ou 6 em nota aguda deixa um zumbido parado do 6º harmônico em diante, que soa como metal: usar três senoides e um modulador só (`tres` em `timbres.py`; `ajusta_real.py` acha). (3) Usar o canal 3 inteiro quando só uma voz passa nele (canal 2 em `TRECHOS`). (4) O som gravado começa uns 20 ms depois do FM: `ADIANTA`. (6) Roteiro por música: `info_musica.py N`; `gravar_original.py N seg V` para cada voz; `vozes.sh <pasta temporária> N seg`; `afina_vozes.py N <prefixo>`; `ajusta_real.py N`; `entrega_som.py` monta os áudios. (5) A flauta do SNES NÃO tem vibrato mais forte que o nosso; os "saltos" eram o ataque da nota e o eco.
- **O eco do SNES é de 80 ms** (registrador EDL = 5 na 6, 15, 24, 30 e 48), mas `amostras.py` usa 240 ms nos sons gravados. [SUPOSIÇÃO] está errado também na 15 e na 30: conferir com a voz sozinha antes de mexer, e mostrar ao autor.
- **Medir música nova:** `gravar_original.py N segundos` (grava do SNES) e `comparar_som.py N` (toca na nossa ROM e compara). Timbre novo: `ajusta_timbre.py`.
- **Efeitos:** `gravar_efeitos.py tudo` já gravou do SNES os 256 números (`dados_privados/efeitos`). `efeitos.py` converte só os que as cenas da lista `CENAS` pedem: **cena nova = acrescentar o número dela ali**. Tocam no 3º canal gravado, por cima da música e sem obedecer ao volume dela, como no SNES. Conferir com `comparar_efeitos.py`. **Refeitos em 14/12/2026:** cada efeito toca do jeito que ficou mais perto do SNES por medida: gravado (a maioria), gravado com o ruído do chip no agudo (`CHIADOS`) ou só nas ondas quadradas do chip (`TONS`, para apitos puros, que gravados saem com chiado). O volume alto agora é contido sem cortar a onda. **Conferidor: `comparar_efeitos.py`** (volume de 0,8 a 1,6, distância até 11, atraso da música até 40 ms); nada vai para o autor sem passar nele.
- **Música que ficava para trás com os efeitos:** misturar um efeito gravado com a música fazia o motor perder quadros e não recuperar (a Feira atrasava uns 60 ms a cada efeito longo). `acerta_musica()` em `som.c` compara a conta do motor com a do jogo enquanto o efeito toca e devolve o que faltou.
- **Tela de sons:** segurar `B` ao ligar. Serve para ouvir tudo sem jogar.
- Ainda falta no som, para quando a cena pedir: efeitos contínuos com repetição (os de quase 8 s em `dados_privados/efeitos`), volume e lado escolhidos pelo roteiro (comando EC), esperar o som acabar (ED e EE) e música curta que interrompe e devolve a outra (EC 14, como a 61, de item ganho; a 43 é a de dormir).

**Mapa-múndi (feito em 14/12/2026, passo 5; a aprovar):** `mundo.py` converte e `src/mundo.c` joga; serve de base para os mapas das outras épocas.
- Regras lidas no programa do original: passo de 8 pontos, 1 ponto por quadro; entrada só com A; a música é a da região em que o jogador está **a cada quadro** (não no fim do passo): abaixa, 60 quadros depois entra a nova, e a região só volta a ser olhada 10 quadros depois. Sair e voltar rápido toca as duas em seguida, como no SNES.
- As cores do terreno saem de uma procura (`SEMENTE`, `AGUA`, `CUSTO`) e do acabamento de `refina.py`, que cobra também a média de cada pedacinho: era a média errada que deixava a grama mais verde em volta das trilhas (apontado pelo autor). Os 3 verdes de `VERDES` dão, juntos, a média da grama em sombra. Mudou alguma coisa: rodar `mundo.py` e olhar `out/mundo_zoom.png`.
- Nuvens: pontos alternados parecem mais claros que a média do SNES; o conversor escurece a cor delas para compensar.
- As cores dos personagens dependem do objeto, não do desenho (`PALETA`).
- Lugares ainda sem cena mostram "(em obra)"; quando a cena existir no conversor, a entrada passa a funcionar sozinha.
- O X do mapa (menu) entra com o menu do jogo.

## 4. Tamanho do trabalho

| Item | Total |
|---|---|
| Cenas | 512 fichas: 487 locais, 17 especiais (mapas-múndi e afins), 8 que nenhuma saída usa |
| Mapas | 197 |
| Roteiros | 497 |
| Falas | 4.341 |
| Fichas de personagens e inimigos | 512 (248 conjuntos de gráficos) |
| Inimigos | 251 |
| Técnicas | 56 individuais, mais as duplas e triplas |
| Músicas | 83 sequências, 62 amostras de som |

**Cartucho:** os dados comprimidos somam perto de 2,5 MB, sem contar som e efeitos de batalha. **Troca de bancos: feita e conferida em 14/12/2026** (até 32 MB; a ROM tem 4,6). Mapa no começo de `ferramentas/cartucho.py`: 1 MB fixo (código, heróis, efeitos, letras), 4 vagas de 512 KB para a cena e 2 para a música. O conversor distribui as cenas sozinho (`Bancos`, em `converter.py`); arquivo grande novo entra na lista de `cartucho.py`. Vaga da cena só muda com a tela preta; a da música, só com a anterior parada. `monta.cmd` só compila; `igual_rom.py` prova que uma mudança interna não alterou nada (imagem e som).

**Save com a troca de bancos (testado com uma ROM de prova, para fazer na sessão 4):** há dois jeitos e o jogo precisa descobrir qual vale. (1) BlastEm 0.6.2: o comum do SGDK (`SRAM_enable`); funciona, mas esconde os endereços da música, então gravar aos poucos, a partir de uma cópia na RAM, com o som avisado como nas cópias de vídeo. (2) Cartucho Everdrive [SUPOSIÇÃO, só vi em um texto de terceiros]: escrever 0x8000 em 0xA130F0 e 31 em 0xA130F8; o save aparece em 0x200001 e a música continua visível. O BlastEm 0.6.2 fecha sozinho se o jeito 2 for tentado: testar o 1 primeiro (escrever, ler de volta). O emulador de teste (Genesis Plus GX) não tem save neste formato, e o jeito 1 o trava: conferir o save só no BlastEm.

**Placar:** o conversor gera `PLACAR.md` a cada compilação, com o total acima e quanto já está no jogo. É a medida honesta do andamento.

---

## 5. As sessões

O jogo foi dividido em partes, uma sessão por parte. As primeiras constroem os sistemas (conversor, som, batalha, menus); as seguintes viram converter, comparar e ajustar. A lista de capítulos é do jogo de origem e não vem aqui.

---

## 7. Rotina de toda sessão

1. Ler **só**: este plano (seções 1 e 2), `jogo\LEIA-ME.md` e os arquivos que vai mexer.
2. Rodar o original no trecho da sessão e guardar as imagens de gabarito.
3. Converter as cenas, jogar com o robô, comparar lado a lado e corrigir o que diferir.
4. Pedir o teste do autor com uma lista curta do que olhar.
5. Fechar: atualizar `LEIA-ME.md`, atualizar o `ROADMAP.md` e guardar uma cópia da ROM em `jogo\entregas\`.

**Para gastar pouco:**
- Teste completo só no fim; durante o trabalho, só o trecho mexido.
- Saída grande vai para arquivo. Imagens de conferência em uma folha só.
- Sem subagentes, salvo aviso antes do custo.
- Nada de relatório, prova ou ferramenta que não apareça no jogo.
- Sessão nova para cada parte.

## 8. Riscos e o que fazer

| Risco | Plano |
|---|---|
| Música não agradar no chip do Mega Drive | Aprovar 1 música antes de converter as outras |
| Cores demais numa cena | Conversor otimiza por cena; ajuste à mão só onde a comparação acusar |
| Gente demais na Feira ou em batalha | Limite de 64 sprites e 16 por linha nesta largura de tela: mostrar só quem está na tela e simplificar quem está longe |
| Corrida e voo da Epoch (o SNES gira a imagem por hardware) | Pista por linhas e quadros prontos; pode ficar mais simples que o original |
| Passar de 4 MB | Troca de bancos do SGDK. Conferir cedo a convivência dela com o save |
| Funcionar no emulador e falhar no console | Testar num Mega Drive de verdade depois da sessão 4, se o autor tiver como |

A ROM e os dados do jogo são privados: nada é publicado.

