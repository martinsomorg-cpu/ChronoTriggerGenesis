# Como usar

In English: [HOW_TO_USE.md](HOW_TO_USE.md).

Bem-vindo! Este guia leva você do zero até jogar, um passo de cada vez. Não é preciso saber programar: quase tudo é soltar um arquivo em cima de outro e esperar. Se tiver curiosidade de saber o que acontece enquanto isso, o [COMO_FUNCIONA.md](COMO_FUNCIONA.md) conta a história toda.

Você precisa de um PC com Windows 10 ou 11 (64 bits), uns 6 GB livres, internet na primeira instalação e **a sua própria cópia do *Chrono Trigger* de SNES, versão americana** (4.194.304 bytes, SHA-1 `de5822f4f2f7a55acb8926d4c0eaa63d5d989312`). As ferramentas não trazem nada do jogo: tudo sai da sua cópia.

## 1. Pegue os arquivos

Baixe o **[ChronoTriggerGenesis.zip](https://github.com/martinsomorg-cpu/ChronoTriggerGenesis/releases/latest/download/ChronoTriggerGenesis.zip)**, o único arquivo do projeto de que você precisa, e extraia num caminho curto, sem espaço e sem acento, por exemplo `C:\ctg`. O compilador não aceita outros caminhos.

Quer conferir o arquivo antes? A [página da versão](https://github.com/martinsomorg-cpu/ChronoTriggerGenesis/releases/latest) (em inglês) tem o resultado dele no VirusTotal e o hash, e mostra como comparar com o do seu PC.

## 2. Instale tudo

Instale o [Python 3.12 ou mais novo, 64 bits](https://www.python.org/downloads/windows/) e marque **Add python.exe to PATH**. Depois abra um terminal na pasta e rode:

```
.\install.cmd
```

Ele baixa o compilador (SGDK 2.11), o Java se o PC não tiver, os dois núcleos de emulador e o BlastEm, tudo dentro de `ferramentas\`, e confere cada arquivo. Nada é instalado no Windows. Se faltar algo, ele diz o quê, e rodar de novo continua de onde parou. `.\install.cmd --check` só confere. As mensagens dos programas são em inglês.

## 3. Monte o jogo

Arraste o arquivo da ROM para cima do `install.cmd`, ou rode:

```
.\install.cmd C:\caminho\da\sua\rom.sfc
```

Isso confere a ROM (tira o cabeçalho de copiador; outra versão é recusada, com o motivo), copia para `jogo\dados_privados\rom.sfc` e monta. A primeira vez levou de 60 a 90 minutos no PC do autor (Intel Core i7-14700KF, 20 núcleos, 64 GB de memória); com menos núcleos demora mais. As seguintes refazem só o que mudou. Para montar de novo depois:

```
.\build.cmd
```

| | |
| --- | --- |
| O jogo | `jogo\out\rom.bin` (15 MB) |
| O mesmo jogo para cartucho regravável e BlastEm | `jogo\out\rom_everdrive.bin` |
| Mensagens de cada passo | `jogo\out\build\` |

Se um passo falhar, a montagem para ali, mostra o motivo e o comando que continua daquele passo.

## 4. Jogue

`play.cmd` abre o jogo no BlastEm. Serve qualquer emulador com troca de bancos: o Genesis Plus GX, ou o RetroArch com esse núcleo, usam `rom.bin`. O BlastEm e os cartuchos regraváveis usam `rom_everdrive.bin`.

**Som nos emuladores.** O Mega Drive de verdade tem um filtro na saída de som que amacia os agudos. O BlastEm imita esse filtro. No RetroArch com o Genesis Plus GX ele vem desligado: ligue em *Core Options > Audio > Audio Filter > Low-Pass*, senão fica um chiado leve e agudo em algumas músicas.

Cartuchos regraváveis, pelos números do fabricante: o jogo tem exatamente 15 MB, que é o limite do Mega EverDrive X7 e fica abaixo dos 16 MB do Pro. Não cabe no X3, no X5 e no Core (7 MB). Um jogador publicou uma foto da tela de título rodando num Sega Nomad com o Pro. **Ainda não temos relato do jogo inteiro num cartucho.**

**O jogo não abre no RetroArch?** Atualize o núcleo Genesis Plus GX (no menu, *Online Updater > Update Installed Cores*). As versões antigas dele recusam jogos com mais de 10 MB, e este tem 15.

**Já tinha outra versão?** Descompacte esta numa pasta nova e vazia. A montagem guarda cenas convertidas em `jogo\out`, e as velhas acabariam na sua ROM. Vale também para quem mexer no `converter.py`, no `fino.py` ou no `rom.py`: apague antes os `jogo\out\grupo_*.pkl`.

| Controle de 6 botões | Controle de 3 botões | Ação |
| --- | --- | --- |
| A | A | Falar, confirmar |
| B (segurar) | B (segurar) | Correr; voltar nos menus |
| X | C | Menu |
| Y | Start + A | Trocar o grupo |
| Mode | Start + B | Select: o seletor de épocas e o mapa |
| Z, C | Start + Esquerda, Start + Direita | L e R |
| L + R juntos | Start + C | Fugir da luta |
| L + R juntos, depois A | Start + C, depois A | A senha da porta do Arris Dome |
| Start | Start sozinho | Pausa |
| Start + Mode + Z + C | A + B + C + Start | Reiniciar o jogo |

**No teclado, no BlastEm** (dá para trocar as teclas no menu dele, `Esc`):

| Tecla | Botão | No jogo |
| --- | --- | --- |
| Setas | Direcional | Andar |
| A | A | Falar, confirmar |
| S (segurar) | B | Correr; voltar nos menus |
| Q | X | Abrir o menu |
| W | Y | Trocar o grupo |
| F | Mode | O seletor de épocas e o mapa |
| E, D | Z, C | L e R; os dois juntos fogem da luta |
| Enter | Start | Pausa |

Para começar em qualquer cena, em testes, segure C ao ligar: para cima e para baixo escolhem a linha, os lados mudam o número, A e B pulam 16, Start começa. B ao ligar abre a lista de músicas e sons.

O jogo grava na memória do cartucho, nos pontos de salvar e no mapa-múndi, como no original. O BlastEm grava o seu jogo salvo no disco quando você fecha a janela dele, então feche no X em vez de encerrar o programa.

## Se der errado

- **A mensagem diz que arquivo falta ou está errado.** Rode `.\install.cmd --check`.
- **Um passo da montagem falhou.** Leia as últimas linhas que ele mostrou, conserte a causa e use o comando que ele escreveu (`.\build.cmd --from N`).
- **Quer pedir ajuda.** Dê dois cliques em `report.cmd` e anexe o ZIP que ele faz à issue. Vão as mensagens, as versões e as conferências, sem o seu nome de usuário, sem a ROM e sem nada do jogo.
- **O jogo para numa tela preta que começa com o nome de um erro.** Tire uma foto da tela e anexe à issue. Ela diz a versão, qual é a ROM, a cena, o ponto da história e onde o programa estava.
- **O antivírus barra o compilador.** Libere a pasta `ferramentas\SGDK-2.11`.

## O que foi testado, e o que não foi

Comparado por programa, em emuladores: 501 cenas, 383 sem diferença acima dos limites e 118 com alguma. Personagens na tela iguais em 4210 de 4336 conferências. Músicas e efeitos pedidos pelas cenas iguais em 611 de 618 casos. Esses números são da versão 1.0, e parte da comparação foi repetida na 1.0.2 e na 1.0.3: em 1.828 lugares do jogo, o cenário está tão perto do SNES na 1.0.3 quanto estava na 1.0.2 (1.298 deles com no máximo 5% de diferença, nas duas). A montagem só foi testada no PC do autor. No teste da 1.0.1, o instalador partiu de uma pasta vazia e baixou todas as ferramentas. Na 1.0.3, todos os passos da montagem foram rodados numa pasta vazia, com os arquivos desta página e as ferramentas já baixadas (66 minutos); depois das últimas mudanças no motor, os passos que elas tocam foram rodados ali de novo, e a ROM saiu igual à do autor, byte por byte. Só o download do BlastEm 1.0.0 não foi rodado.

Não testado por nós: aparelho de verdade, cartucho regravável, outro PC, Linux ou macOS, a história inteira de uma vez. De um aparelho de verdade temos uma foto da tela de título, publicada por um jogador.
