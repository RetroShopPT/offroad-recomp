# Atualizar a Ultimate Mac Edition com o Sparkle

[Voltar à edição Mac](https://github.com/RetroShopPT/offroad-recomp) · [English](#english)

**O Sparkle já vem na aplicação a partir da build 173.** Não precisas de instalar o Sparkle à parte, abrir ficheiros XML ou descarregar pacotes `.delta` manualmente.

> **28 de dezembro de 2026** · O catálogo público ainda está vazio. Testámos a passagem direta da build 173 para a 1.2 (build 177, Sparkle 2.11.1) com um catálogo local assinado. Se tens a 173 e não aparece a 1.2, não precisas de reinstalar o Sparkle.

## Atualizar em três passos

1. **Guarda o progresso e fecha o jogo.** Abre **Super Off Road Ultimate Mac Edition** a partir de Aplicações. Fica na janela onde escolhes a edição.
2. **Clica em Procurar atualizações…** ou prime **⌘U**. Se aparecer uma versão nova, lê as novidades e confirma a instalação. Mantém o Mac ligado à Internet até terminar.
3. **Deixa a aplicação reabrir.** Confirma a versão no topo da janela e escolhe a mesma edição em que estavas a jogar. Arcade, Track-Pak, SNES e NES usam perfis separados, incluindo as variantes regionais.

Para receber avisos, marca **Procurar atualizações automaticamente**. Esta opção autoriza a consulta periódica do catálogo. Para ficar nas versões estáveis, deixa **Canal beta** desmarcado, se aparecer.

## Se a atualização não aparecer

| O que vês | Como proceder |
| --- | --- |
| «Está atualizado» ou “You’re up to date!” | O catálogo não oferece uma versão mais recente para o teu canal. Uma versão em teste pode ainda não ter sido publicada. |
| Não existe o botão de atualização | Confirma que estás na janela inicial. Se a tua cópia é anterior à build 173, usa o ZIP privado com Sparkle. |
| Falha de ligação | Confirma a ligação à Internet e volta a tentar mais tarde. Podes jogar offline. |
| Erro de assinatura ou de integridade | Cancela a instalação e mantém a cópia atual. Comunica o erro e o número da versão a quem te forneceu a aplicação. |
| Não encontras o progresso | Escolhe a edição e região anteriores. A partir da versão 1.0, usa **Abrir gravações** para consultar a pasta desse perfil. |

## Instalação manual e cópia de segurança

Com o jogo fechado, no Finder prime **⇧⌘G**, cola o caminho abaixo e prime Return.

```text
~/Library/Application Support/Super Off Road HD/
```

Antes de substituir a aplicação, copia a pasta para um local privado. Pode conter dados pessoais e ficheiros do jogo. Na versão 1.0 e seguintes, a pasta `Backups` também guarda até cinco cópias automáticas por edição, criadas antes de jogar quando há dados a copiar.

Descomprime o ZIP privado e arrasta **Super Off Road Ultimate Mac Edition.app** para **Aplicações**. Substitui apenas a aplicação. Conserva a pasta de dados e confirma o progresso antes de remover a tua cópia de segurança.

## English

1. Save your progress, quit the game and reopen the app from Applications. Stay on the edition selector.
2. Choose **Procurar atualizações…** (Check for Updates, **⌘U**). Review the release notes and confirm installation if an update is offered.
3. Let the app relaunch. Check the version and choose the same edition and region to continue your save.

As of 28 December 2026, the public feed has no releases. We tested a direct upgrade from build 173 to version 1.2 (build 177, Sparkle 2.11.1) using a signed local feed. “You’re up to date” means no newer build is offered on your channel. Leave **Canal beta** unchecked for stable releases.

For builds older than 173, back up the data folder shown above and replace only the app using the private ZIP. If signature verification fails, cancel the update and keep your current copy. Never install a delta file manually.
