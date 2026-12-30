# Off Road Studio 0.4

Menu independente para **Super Off Road** em Apple Silicon com macOS 13 ou posterior. Requer a aplicação `Super Off Road Ultimate Mac Edition.app` já instalada. O menu inclui ilustrações desenhadas em Swift e abre apenas este jogo.

## Como jogar

1. Abre **Off Road Studio**. Se aparecer **Localizar**, escolhe a aplicação do jogo. Podes mudar a localização no menu **…**.
2. Usa as setas, o direcional ou as teclas **1**, **2** e **3** para escolher o perfil. No comando, o botão X alterna entre edições.
3. Carrega em **Jogar**, **Return** ou **A**. Podes jogar logo durante a entrada. **Retomar** volta à partida em curso. Para aplicar outro perfil, fecha o jogo primeiro.

| Tecla | Perfil | Efeito |
| --- | --- | --- |
| 1 | Arcade HD | Arcade HD  ·  Cenários em alta definição |
| 2 | CRT | Metal  ·  Efeito de ecrã CRT |
| 3 | Original | Gráficos de origem |

**Menu original** abre o jogo sem parâmetros. **Gravações** mostra a pasta existente no Finder. As atualizações continuam a ser geridas pelo jogo. Este menu mantém preferências próprias e importa uma vez as escolhas aplicáveis da versão 0.1.

## Comparar perfis

Escolhe um perfil e observa a mudança na animação antes de carregar em **Jogar**. Para comparar exatamente a mesma jogada ou posição, carrega em **Espaço** e alterna entre **1**, **2** e **3**. Em pausa ou com **Reduzir movimento**, a imagem muda de imediato. A animação é uma ilustração do menu e não inicia o jogo.

**Arcade HD** acrescenta um horizonte de deserto à pista e trata as diagonais numa grelha de 640 × 228. **CRT** ilustra a grelha RGB e as linhas de varrimento. **Original** mostra os píxeis da ilustração sem filtros. A cena serve de exemplo nas sete edições e dispensa os ficheiros do pack HD.

## Pixel art

Três camiões disputam um salto diante das bancadas, com pneus na berma e poeira na aterragem. A ilustração parte de uma grelha de 320 × 114 píxeis. O título, o botão **Jogar** e o ícone do Dock usam a mesma linguagem gráfica. O desenho é próprio e dispensa ficheiros do jogo.

A mudança é exclusiva do menu. Os perfis, as gravações e a imagem durante o jogo mantêm-se.

## Movimento

A entrada dura 0,96 s e a transição de perfil dura 0,34 s. Usa **Espaço** ou o botão de pausa para parar a animação. O menu respeita **Reduzir movimento** do macOS e suspende o temporizador quando a janela fica oculta ou inativa. A transição usa uma passagem diagonal a 60 atualizações por segundo. Depois, o ritmo da animação depende do perfil. O ritmo do jogo é independente.

## Compilação e testes

A partir da raiz do projeto, com as ferramentas do Xcode e uma pasta de destino nova, executa

```sh
bash Studio/build.sh
swiftc -O Studio/Pixel.swift Studio/Scene.swift Studio/tests/Scenes.swift -o build/check-scene
build/check-scene
bash Studio/tests/handoff.sh
"build/Off Road Studio.app/Contents/MacOS/Studio" --check
"build/Off Road Studio.app/Contents/MacOS/Studio" --render /tmp/studio-offroad-preview --frames
```

O teste da cena compara 480 pares de fotogramas e verifica a opacidade e o movimento. A assinatura local é ad hoc. A opção `--check` verifica o destino, os controlos e as transições sem mostrar a janela. O teste de abertura envia 23 combinações de argumentos a uma aplicação temporária sem ativá-la. O teste também compara o campo visível dos três perfis em pausa e verifica uma transição interrompida. Com `--render`, usa `--profiles` para três imagens no mesmo instante, `--frames` para 72 imagens ou `--tour` para seis segundos a 30 imagens por segundo. A exportação usa dados de exemplo. O comando `node Studio/check.js` permite verificar o manifesto noutros sistemas.

## Teste do motor

Para testar as margens HD a partir da raiz do projeto, sem SDL nem dados de jogo, executa

```sh
c++ -O3 -std=c++20 -Wall -Wextra -Werror -I src/present tools/frame_diagnostics/test_hd_edges.cpp -o /tmp/offroad-edges
/tmp/offroad-edges bench
```

As 792 comparações de transparência, margens e preenchimento passaram no Mac com NEON, com o caminho escalar e com sanitizadores. O Linux x86-64 também passou. No M1 Pro, a mediana de nove séries de 120 silhuetas sintéticas de 156 × 112 desceu de 59,50 para 13,64 µs por imagem. Com ruído passou de 230,19 para 121,12 µs. A medição cobre apenas esta rotina. O jogo instalado mantém o motor anterior.
