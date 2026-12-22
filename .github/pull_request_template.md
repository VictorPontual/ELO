## O que muda

<!-- Uma ou duas frases. Por que a mudança é necessária. -->

Closes #

<!-- Use "Refs #N" se a issue ainda depende de algo fora deste PR. -->

## Como testar

<!-- Passos para quem revisa conferir o resultado: tela, dados de teste, comando. -->

1.

## Conferência

- [ ] Tem teste para o comportamento novo ou para o bug corrigido, e a suíte passa.
- [ ] Mudou model: tem migration e ela foi aplicada num banco local.
- [ ] Criou rota: está no `CATALOGO` de `elo/tests/apoio.py` e em `URL_AREA` de `elo/contas/acesso.py` (ou em `ROTAS_LIVRES`).
- [ ] Criou variável de ambiente: está no `.env.example`.
- [ ] **A documentação foi atualizada:** a mudança de comportamento está na página correspondente do site (`docs/`).
- [ ] Mudou model, rota ou `.env.example`: rodei `python scripts/gerar_referencia_docs.py`.
- [ ] Não há dado real, senha nem endereço interno no código, nos testes ou na documentação.

<!-- Itens que não se aplicam podem ser riscados com ~~texto~~. Ver CONTRIBUTING.md. -->
