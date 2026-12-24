# ChronoTriggerGenesis: como usar

Motor em C (SGDK) e ferramentas em Python para portar o Chrono Trigger (SNES) para o Mega Drive.

**Você precisa da sua própria cópia do jogo.** O motor e as ferramentas não trazem ROM, gráfico, música, texto nem tabela de jogo nenhum. Os conversores geram tudo no seu PC, a partir da cópia tirada do seu cartucho. Não publique o que eles geram.

## 1. O que instalar

| O quê | Versão usada | Onde pôr |
|---|---|---|
| Windows | 11 (o 10 deve funcionar, não testado) | |
| [Python](https://www.python.org) | 3.14 foi a usada. Precisa do 3.12 ou mais novo (o `converter.py` usa f-strings do 3.12); 3.12 e 3.13 não testados | o instalador de 64 bits (os núcleos dos emuladores são de 64 bits), no PATH. Depois: `pip install numpy pillow` |
| [Git for Windows](https://gitforwindows.org) | qualquer | pelo Git Bash, que roda os testes `.sh` (`testes\cadeias.sh`...). Não precisa para montar e jogar |
| Java | 8 ou mais novo | no PATH (o SGDK usa para o som) |
| [SGDK](https://github.com/Stephane-D/SGDK/releases) | 2.11, o pacote para Windows | `ferramentas\SGDK-2.11\` (dentro dela ficam `bin`, `inc`, `lib`...) |
| [Núcleos libretro](https://buildbot.libretro.com/nightly/windows/x86_64/latest/) | `snes9x_libretro.dll` e `genesis_plus_gx_libretro.dll`, 64 bits. Testado com o Snes9x 1.63 (f79edac) e o Genesis Plus GX 1.7.4 (51348f6); SHA-1 dos arquivos testados: `f11612f50d841710b5b03a44bbe37c00f913e617` e `beb7fceea870cc5d0c3de7f82c96278ce4ad2a89`. O link tem as versões mais recentes, que podem ser mais novas. Vêm em `.zip`: extraia o `.dll` | `ferramentas\emulador-teste\` (os conversores e os testes rodam as duas ROMs por eles, sem janela) |
| [BlastEm](https://www.retrodev.com/blastem/) | 0.6.2, win32 | `ferramentas\blastem\blastem-win32-0.6.2\` (para jogar) |

Baixe a pasta com `git clone https://github.com/martinsomorg-cpu/ChronoTriggerGenesis C:\ctg` (ou, no GitHub, Code → Download ZIP, e extraia). Use um caminho curto, sem espaço nem acento, como `C:\ctg\` (caminho com espaço não foi testado). A pasta fica assim:

```
ctg\
  COMO_USAR.md   PLANO.md
  ferramentas\   SGDK-2.11\  emulador-teste\  blastem\      <- você instala
  referencia\gabarito\                                      <- suas capturas do original (passo 3)
  jogo\          src\  ferramentas\  motor_som\  compilar.cmd ...
```

## 2. Onde pôr a sua ROM

`jogo\dados_privados\rom.sfc` (crie a pasta `dados_privados`: ela não vem no repositório)

Sem cabeçalho de copiador, 4.194.304 bytes, versão norte-americana. Os endereços das ferramentas são dessa versão. O SHA-256 da que foi usada começa com `06D1C2B0`:

```powershell
Get-FileHash jogo\dados_privados\rom.sfc
```

As ferramentas conferem sozinhas e param com uma mensagem clara se a versão estiver errada ou se tiver cabeçalho. Para conferir só a ROM, da pasta `jogo\`:

```powershell
python ferramentas\rom_confere.py
```

Se disser que a ROM tem cabeçalho de 512 bytes, `python ferramentas\rom_confere.py --strip-header` tira e guarda uma cópia da original.

## 3. As capturas do original

Nem tudo dá para ler direto da ROM. Algumas telas o conversor aprende **olhando o jogo original rodar**: ele abre um estado salvo do snes9x, lê a memória de vídeo e converte. Esses estados têm gráfico do jogo dentro, então não vêm aqui: você faz os seus, uma vez.

**O jeito fácil:** um comando faz todas. Da pasta `jogo\`, depois dos passos 1 e 2 (alguns minutos):

```powershell
python ferramentas\make_captures.py
```

Ele liga a sua ROM no núcleo `snes9x_libretro.dll`, sem janela, e joga o prólogo sozinho por um caminho fixo: aperta os botões, vence as lutas e salva cada captura onde os conversores procuram. O emulador é determinístico: a mesma ROM sempre dá as mesmas capturas, com as versões dos núcleos do passo 1. Os estados de trabalho ficam em `jogo\out\capturas\` (apague a pasta para recomeçar); `--list` mostra as etapas e `--from NOME` recomeça numa delas.

**À mão, em vez disso:** os estados são do mesmo núcleo (o conteúdo cru de `retro_serialize`). `jogo\ferramentas\original.py` roda o original e salva: `open(arquivo, "wb").write(o.estado())`. `jogo\ferramentas\passeio.py` anda pelo jogo por script. O `make_captures.py` mostra o caminho e o quadro de cada captura.

Para ver o que falta, a qualquer momento:

```powershell
python jogo\ferramentas\conferir_entradas.py
```

| Arquivo | O que é |
|---|---|
| `referencia/gabarito/mao.png` | recorte da mãozinha das perguntas, de uma tela do original com uma escolha aberta |
| `referencia/gabarito/feira.sta` | estado: jogador livre na praça da feira (efeitos sonoros) |
| `referencia/gabarito/mapa_entrada.sta` | estado: chegada ao primeiro mapa do mundo, saindo de casa (as cores da água, em `mundo.py`) |
| `referencia/gabarito/mapa1000.sta` | estado: jogador livre no primeiro mapa do mundo (mapa e gravação de músicas) |
| `referencia/gabarito/mapa600_entrada.sta` | estado: chegada ao mapa do mundo da segunda época |
| `referencia/gabarito/fim_nome.sta` | estado: logo depois de confirmar o primeiro nome (o voo da abertura) |
| `referencia/gabarito/nome_hero2.sta` | estado: tela de nome da segunda personagem aberta |
| `referencia/gabarito/nome_hero3.sta` | estado: tela de nome da terceira personagem aberta |
| `referencia/gabarito/nome_hero5.sta` | estado: tela de nome do espadachim aberta |
| `referencia/gabarito/menu/` | pasta: um estado por tela do menu e da loja, e em `desc/` um por descrição de item e de técnica (os nomes estão em `menu_jogo.py`) |
| `jogo/out/snes_bt/` | pasta: fotos 256x224 de uma luta no original, por número de quadro (os quadros estão em `batalha.py`) |
| `jogo/out/ef30/` | pasta: o efeito de cada técnica, gravado quadro a quadro de uma luta do original (os nomes estão em `efeitos_tec.py`) |
| `jogo/out/snes_tun/e12720.sta` | estado: começo do túnel do tempo (cena sem jogador; ver `cenas_fita.py`) |
| `jogo/dados_privados/som/abertura_gaivotas.wav` | gravação do original: a música da abertura no mar, com as gaivotas (ver `abertura()`, em `musica.py`) |
| `jogo/ferramentas/batalha_glifos.npy` | as letras da batalha, tiradas da memória de vídeo do original (ver `batalha.py`) |
| `jogo/ferramentas/fases_portal.pkl` (opcional) | gerado por `fases_portal.py` depois da primeira compilação; sem ele o jogo compila e calcula o portal na hora |


O que **não** precisa de captura (sai só da ROM): cenários, colisão, personagens, roteiros, falas, baús, inimigos, técnicas e a maior parte das músicas. As músicas gravadas inteiras o `musica.py` grava sozinho, e os efeitos saem de três comandos (passo 4).

## 4. Gravar os efeitos sonoros

Da pasta `jogo\`, uma vez, para gravar os efeitos sonoros do original (alguns minutos). O primeiro grava um por um na Feira; os outros dois gravam os que a abertura e o voo usam, com a música calada:

```powershell
python ferramentas\gravar_efeitos.py tudo
```

```powershell
python ferramentas\so_efeitos.py demo
```

```powershell
python ferramentas\so_efeitos.py voo
```

## 5. Compilar

Da pasta `jogo\`. Converte tudo e monta a ROM. A primeira vez demora (a escolha das cores e as cenas sem jogador ficam guardadas em `out\` para as próximas):

```powershell
.\compilar.cmd
```

Sai `jogo\jogo.bin`. Para só recompilar o C, sem refazer os dados:

```powershell
.\monta.cmd
```

## 6. Jogar

```powershell
.\Jogar.cmd
```

No teclado do BlastEm: setas andam, `A` fala e confirma, `S` segurado corre, `Q` abre o menu (o botão X do Mega Drive; precisa do controle de 6 botões, o padrão do BlastEm), `Enter` é o START. No menu, `S` volta e fecha. Segurando `S` ao ligar abre a tela de sons. O `Jogar.cmd` toca o `jogo.bin`, que o `compilar.cmd` e o `monta.cmd` atualizam.

## 7. Como continuar

- **Para seguir depois do prólogo:** o passo a passo está no [CONTINUING.md](CONTINUING.md) (em inglês): de onde vêm as próximas cenas, como acrescentar cenas, comandos de roteiro, capturas, música, batalha e as conferências.
- **Leia o [ROADMAP.md](ROADMAP.md)** (em inglês): o que falta, onde mexer e como conferir cada item.
- **Leia o `PLANO.md`.** A seção 0 tem as bases e a tabela de receitas: para música, efeito, cenário, roteiro e cena inteira já existe um caminho pronto, com o conferidor de cada um. As seções 3 e 4 guardam o que já se aprendeu sobre o aparelho, o som e o cartucho.
- **O método é sempre o mesmo:** roda o original e a sua ROM com os mesmos botões (`original.py`, `testar.py`, `passeio.py`), compara imagem, posição e som, corrige na receita e repete.
- **Cena nova:** acrescente o número dela em `GRUPOS`, no `converter.py`.
- **Música nova:** `python ferramentas\receita.py N`.
- **Mudança interna que não devia aparecer:** `python ferramentas\igual_rom.py velha.bin nova.bin`.
- `jogo\LEIA-ME.md` diz o que cada arquivo faz.

## Se der errado

| Mensagem ou sintoma | O que fazer |
| --- | --- |
| `wrong ROM` ou `copier header` | Passo 2: só a versão americana funciona; `rom_confere.py --strip-header` tira o cabeçalho |
| `ModuleNotFoundError: numpy` (ou `PIL`) | `pip install numpy pillow` |
| `conferir_entradas.py` diz que falta algo | Siga a linha que ele mostra: um programa (passo 1), uma captura (passo 3) ou os efeitos (passo 4) |
| A montagem para dizendo que não acha o `java` | Instale o Java e ponha no PATH (o SGDK usa para o som) |
| `cartucho: over 16 MB` | A ROM passou de 16 MB: veja o CONTINUING.md, seção 1 |
| Outra coisa | Abra uma issue no GitHub com o passo, o comando e as últimas linhas do erro. Nunca anexe a ROM, estados salvos ou capturas |

## O que foi conferido nesta pasta

Em 17/12/2026 esta pasta foi copiada para um lugar vazio e recebeu só o SGDK, os dois núcleos e a ROM, sem captura nenhuma. O `make_captures.py` fez sozinho todas as capturas do passo 3, a partir do jogo ligado do zero, em 3 min 16 s. O `conferir_entradas.py` não achou falta. Os três comandos de efeitos do passo 4 e o `compilar.cmd` (36 min, num PC de 28 núcleos) montaram uma ROM de 15,9 MB que roda.

Ela não sai byte a byte igual à nossa, nem pode sair. As gravações do chip de som (os efeitos gravados na Feira, a música da abertura com as gaivotas, a música 33) dependem da história do chip, e outro caminho muda um pouco essa história. As telas do menu saem de um estado com a mesma cena e o mesmo grupo, mas com HP diferente (sorteio das lutas). O `fases_portal.pkl` não é feito aqui (veja o ROADMAP.md). O `igual_rom.py` contra a nossa ROM: a imagem é igual em 12.449 de 12.480 quadros da demonstração e em 4.747 de 4.980 até o quarto. Os quadros diferentes são de duas cenas sem controle que a nossa pasta guarda num cache antigo; as mesmas cenas saem iguais com estas capturas e com as nossas. O som difere 1,6 a 2,0 dB em média.


O mesmo teste foi repetido em 17/12/2026, de cópias novas dos commits `b55240b` e `2557ce0` (a conferência da ROM e depois as correções de uma revisão independente): mesmo resultado nas duas, com o `compilar.cmd` levando 25 e 24 minutos, e a ROM saiu igual byte a byte à da primeira vez (16.646.144 bytes, SHA-1 `d5c65b2def817c02ce58f4a16680eabb77ba35e7`; para ver o da sua, no PowerShell, na pasta `jogo\`: `Get-FileHash -Algorithm SHA1 jogo.bin`): duas montagens do zero no mesmo PC, com as versões dos núcleos do passo 1, dão a mesma ROM. Com outras versões dos núcleos a ROM pode sair diferente (não testado). Depois, `bash testes/cadeias.sh` jogou o prólogo inteiro sozinho (2 min 42 s).

## Créditos

- A [licença MIT](LICENSE) deste repositório vale só para o nosso código. Não vale para o jogo nem para a ROM, nem para o que se gera a partir dela.
- [SGDK](https://github.com/Stephane-D/SGDK), de Stephane Dallongeville, licença MIT. `jogo\motor_som\` é uma cópia modificada do motor de som XGM2 dele, e `jogo\src\boot\` vem do modelo dele.
- Os nomes de personagens e lugares do jogo de origem foram trocados por nomes neutros (`hero1`, `chefe1`...), na maior parte dos comentários e no plano. O projeto não tem ligação com os donos de nenhum jogo nem com os fabricantes dos consoles.
