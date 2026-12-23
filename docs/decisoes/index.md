# Decisões (ADRs)

Um ADR (*Architecture Decision Record*, registro de decisão) explica uma escolha que afeta o projeto por muito tempo: o que foi decidido, por quê, quais alternativas foram descartadas e o que muda com isso. Serve para que quem chega depois entenda o motivo antes de alterar algo.

## Quando escrever um ADR

Escreva um ADR quando a decisão:

- for difícil ou cara de desfazer (banco de dados, forma de autenticação, forma de publicar);
- mudar como as equipes trabalham (branches, revisão, onde fica a documentação);
- descartar uma alternativa que alguém provavelmente vai sugerir de novo.

Correções e ajustes pequenos não precisam de ADR: a descrição do PR basta.

## Como registrar

1. Copie o [modelo](modelo.md) para `docs/decisoes/NNNN-titulo-curto.md`, com o próximo número livre.
2. Preencha as seções e deixe o status como **Proposta**.
3. Inclua a página no menu, em `zensical.toml`, dentro de **Decisões (ADRs)**, e na lista abaixo.
4. Abra o PR. Quando ele for aprovado, troque o status para **Aceita**.

Um ADR aceito não é editado para mudar a decisão. Se a decisão mudar, escreva um ADR novo e marque o antigo como **Substituída por NNNN**.

**Como conferir:** `zensical build --strict` termina sem aviso e o ADR aparece no menu.

## Lista

| Nº | Decisão | Status |
|----|---------|--------|
| [0001](0001-gerador-zensical.md) | Gerador do site e regra de informação pública | Aceita |
| [0002](0002-cadastro-proposta-elo.md) | Cadastro de projeto e pesquisador segundo a "Proposta ELO" | Aceita |
