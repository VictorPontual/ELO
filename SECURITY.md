# Política de segurança

## Versões cobertas

Só a versão que está na branch `main`, que é a que roda nos hospitais. A branch `demo` usa dados inventados e não recebe correção à parte: ela é atualizada a partir da `dev`.

## Como relatar uma vulnerabilidade

**Não abra uma issue pública.** Use o relato privado do GitHub:

1. Abra a aba **Security** do repositório: <https://github.com/VictorPontual/ELO/security>.
2. Clique em **Report a vulnerability**.
3. Descreva:
    - o que a falha permite fazer, e quem conseguiria (qualquer pessoa, uma conta com acesso só de "ver", um superusuário...);
    - os passos para reproduzir, de preferência no [ambiente local](https://victorpontual.github.io/ELO/primeiros-passos/ambiente-local/);
    - a versão: o hash do commit ou o conteúdo do arquivo `VERSAO` da instalação.

Só quem mantém o repositório vê o relato. A conversa e a correção acontecem ali, em privado, até a correção ser publicada.

**Não inclua dados reais**: nada de nomes, e-mails, celulares ou títulos de projetos de um hospital, nem endereços, senhas ou trechos do `.env` de uma instalação. Se a falha envolver esses dados, descreva o tipo de dado ("o e-mail de um pesquisador") e não o valor.

Se o botão **Report a vulnerability** não aparecer, abra uma issue pedindo um contato para um relato de segurança, **sem nenhum detalhe da falha**.

## O que acontece depois

1. Quem mantém confirma o recebimento e avalia o impacto.
2. A correção é feita numa branch privada do relato e entra na `main` como uma versão nova.
3. Os hospitais recebem o pacote novo pelo roteiro de atualização de sempre.
4. Se dados pessoais podem ter sido expostos, o hospital é avisado para seguir o próprio processo de incidente da LGPD.

## Fora do escopo

- A infraestrutura de cada hospital (Traefik, AD, PostgreSQL, servidor de e-mail): relate à infra do hospital.
- O CallMeBot, o jsDelivr e o Google Fonts, que são serviços de terceiros.
- Problemas já listados como bugs conhecidos em [Testes](https://victorpontual.github.io/ELO/desenvolvimento/testes/), que já têm teste e aguardam correção.
