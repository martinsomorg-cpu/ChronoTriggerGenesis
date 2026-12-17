# GenesisPortKit: como usar

Motor em C (SGDK) e ferramentas em Python para portar um RPG de SNES para o Mega Drive.

**Aqui não há jogo.** Não vem ROM, gráfico, música, texto nem tabela de jogo nenhum. Você usa a sua própria cópia, tirada do seu cartucho, e os conversores geram tudo no seu PC. Não publique o que eles geram.

## 1. O que instalar

| O quê | Versão usada | Onde pôr |
|---|---|---|
| Windows | 10 ou 11 | |
| [Python](https://www.python.org) | 3.14 | no PATH. Depois: `pip install numpy pillow` |
| Java | 8 ou mais novo | no PATH (o SGDK usa para o som) |
| [SGDK](https://github.com/Stephane-D/SGDK/releases) | 2.11, o pacote para Windows | `ferramentas\SGDK-2.11\` (dentro dela ficam `bin`, `inc`, `lib`...) |
| [Núcleos libretro](https://buildbot.libretro.com/nightly/windows/x86_64/latest/) | `snes9x_libretro.dll` e `genesis_plus_gx_libretro.dll`, 64 bits | `ferramentas\emulador-teste\` (os conversores e os testes rodam as duas ROMs por eles, sem janela) |
| [BlastEm](https://www.retrodev.com/blastem/) | 0.6.2, win32 | `ferramentas\blastem\blastem-win32-0.6.2\` (para jogar) |

A pasta fica assim:

```
GenesisPortKit\
  COMO_USAR.md   PLANO.md
  ferramentas\   SGDK-2.11\  emulador-teste\  blastem\      <- você instala
  referencia\gabarito\                                      <- suas capturas do original (passo 3)
  jogo\          src\  ferramentas\  motor_som\  compilar.cmd ...
```

## 2. Onde pôr a sua ROM

`jogo\dados_privados\rom.sfc`

Sem cabeçalho de copiador, 4.194.304 bytes, versão norte-americana. Os endereços das ferramentas são dessa versão. O SHA-256 da que foi usada começa com `06D1C2B0`:

```powershell
Get-FileHash jogo\dados_privados\rom.sfc
```

## 3. As capturas do original

Nem tudo dá para ler direto da ROM. Algumas telas o conversor aprende **olhando o jogo original rodar**: ele abre um estado salvo do snes9x, lê a memória de vídeo e converte. Esses estados têm gráfico do jogo dentro, então não vêm aqui: você faz os seus, uma vez.

Os estados são do núcleo `snes9x_libretro.dll` (o conteúdo cru de `retro_serialize`). `jogo\ferramentas\original.py` roda o original e salva: `open(arquivo, "wb").write(o.estado())`. `jogo\ferramentas\passeio.py` anda pelo jogo por script.

Para ver o que falta, a qualquer momento:

```powershell
python jogo\ferramentas\conferir_entradas.py
```

| Arquivo | O que é |
|---|---|
| `referencia/gabarito/mao.png` | recorte da mãozinha das perguntas, de uma tela do original com uma escolha aberta |
| `referencia/gabarito/feira.sta` | estado: jogador livre na praça da feira (efeitos sonoros) |
| `referencia/gabarito/mapa1000.sta` | estado: jogador livre no primeiro mapa do mundo (mapa e gravação de músicas) |
| `referencia/gabarito/mapa600_entrada.sta` | estado: chegada ao mapa do mundo da segunda época |
| `referencia/gabarito/fim_nome.sta` | estado: logo depois de confirmar o primeiro nome (o voo da abertura) |
| `referencia/gabarito/nome_hero2.sta` | estado: tela de nome da segunda personagem aberta |
| `referencia/gabarito/nome_hero3.sta` | estado: tela de nome da terceira personagem aberta |
| `referencia/gabarito/nome_hero5.sta` | estado: tela de nome do espadachim aberta |
| `referencia/gabarito/menu/` | pasta: um estado por tela do menu e da loja, e em `desc/` um por descrição de item e de técnica (os nomes estão em `menu_jogo.py`) |
| `jogo/out/snes_bt/` | pasta: fotos 256x224 de uma luta no original, por número de quadro (os quadros estão em `batalha.py`) |
| `jogo/out/snes_tun/e12720.sta` | estado: começo do túnel do tempo (cena sem jogador; ver `cenas_fita.py`) |
| `jogo/dados_privados/som/abertura_gaivotas.wav` | gravação do original: a música da abertura no mar, com as gaivotas (ver `abertura()`, em `musica.py`) |
| `jogo/ferramentas/batalha_glifos.npy` | as letras da batalha, tiradas da memória de vídeo do original (ver `batalha.py`) |
| `jogo/ferramentas/fases_portal.pkl` (opcional) | gerado por `fases_portal.py` depois da primeira compilação; sem ele o jogo compila e calcula o portal na hora |


O que **não** precisa de captura (sai só da ROM): cenários, colisão, personagens, roteiros, falas, baús, inimigos, técnicas e a maior parte das músicas. As músicas gravadas inteiras o `musica.py` grava sozinho, e os efeitos saem de um comando (passo 4).

## 4. Converter

Da pasta `jogo\`, uma vez, para gravar os efeitos sonoros do original (alguns minutos):

```powershell
python ferramentas\gravar_efeitos.py tudo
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

No teclado do BlastEm: setas andam, `A` ou `D` fala e confirma, `S` segurado corre, `Enter` é o START. Segurando `B` ao ligar abre a tela de sons.

## 7. Como continuar

- **Leia o `PLANO.md`.** A seção 0 tem as bases e a tabela de receitas: para música, efeito, cenário, roteiro e cena inteira já existe um caminho pronto, com o conferidor de cada um. As seções 3 e 4 guardam o que já se aprendeu sobre o aparelho, o som e o cartucho.
- **O método é sempre o mesmo:** roda o original e a sua ROM com os mesmos botões (`original.py`, `testar.py`, `passeio.py`), compara imagem, posição e som, corrige na receita e repete.
- **Cena nova:** acrescente o número dela em `GRUPOS`, no `converter.py`.
- **Música nova:** `python ferramentas\receita.py N`.
- **Mudança interna que não devia aparecer:** `python ferramentas\igual_rom.py velha.bin nova.bin`.
- `jogo\LEIA-ME.md` diz o que cada arquivo faz.

## O que foi conferido nesta pasta

Em 16/12/2026 esta pasta foi copiada para um lugar vazio e recebeu só o SGDK, os dois núcleos, a ROM e as capturas do passo 3. Os efeitos foram gravados, todos os conversores rodaram do zero, o `compilar.cmd` montou uma ROM de 15,5 MB e ela ligou no Genesis Plus GX. A primeira conversão levou cerca de uma hora e pouco num PC de 28 núcleos que fazia outras coisas ao mesmo tempo.

As capturas usadas no teste já existiam. O passo 3 feito do zero por outra pessoa não foi testado.


## Créditos

- A [licença MIT](LICENSE) deste repositório vale só para o nosso código. Não vale para o jogo nem para a ROM, nem para o que se gera a partir dela.
- [SGDK](https://github.com/Stephane-D/SGDK), de Stephane Dallongeville, licença MIT. `jogo\motor_som\` é uma cópia modificada do motor de som XGM2 dele, e `jogo\src\boot\` vem do modelo dele.
- Os nomes de personagens e lugares do jogo de origem foram trocados por nomes neutros (`hero1`, `chefe1`...), inclusive nos comentários e no plano. O projeto não tem ligação com os donos de nenhum jogo nem com os fabricantes dos consoles.
