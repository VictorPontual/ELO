# Segurança e privacidade

Como o ELO controla quem entra, o que cada pessoa pode fazer, que dados pessoais guarda, para onde eles vão e o que fica registrado.

## Resumo

| Tema | Como é hoje | Página |
|------|-------------|--------|
| Login | só pelo Active Directory do hospital; o ELO não guarda senha | [Autenticação](autenticacao.md) |
| Quem pode entrar | só contas de equipe (grupo do AD mapeado para `is_staff`) | [Autenticação](autenticacao.md#quem-pode-entrar) |
| Sessão | uma por conta: entrar em outro dispositivo derruba a anterior | [Autenticação](autenticacao.md#sessao-unica) |
| O que cada um faz | nível "ver" ou "editar" por área, definido pelo superusuário | [Permissões](permissoes.md) |
| Dados pessoais | pesquisadores (nome, e-mail, celular, ORCID) e contas da equipe | [Dados pessoais](dados-pessoais.md) |
| Serviços externos | servidor de e-mail do hospital e CallMeBot (WhatsApp) | [Dados pessoais](dados-pessoais.md#o-que-sai-do-elo) |
| Registro | ações de escrita por conta, histórico de cada projeto e avisos enviados | [Auditoria](auditoria.md) |
| Segredos | no `.env` do servidor, fora do repositório e do pacote | [Segredos](segredos.md) |
| Vulnerabilidades | relato privado pelo GitHub | [Relatar uma vulnerabilidade](vulnerabilidades.md) |

## Transporte

- **HTTPS** é feito pelo Traefik da infra. O `docker-compose.yml` força `DJANGO_SECURE_SSL=True` em produção, o que liga no Django:
    - redirecionamento de HTTP para HTTPS;
    - cookies de sessão e de CSRF só por HTTPS;
    - HSTS de um ano, com subdomínios e `preload`. Uma vez aceito pelo navegador, o endereço não abre mais por HTTP, nem que o HTTPS quebre.
- **Banco:** a conexão com o PostgreSQL usa TLS quando `DB_SSLMODE` está preenchido (`require` ou `verify-full`). Combine com a infra; vazio, a conexão vai sem criptografia pela rede.
- **AD:** use `ldaps://` com `LDAP_TLS_CACERT` apontando para a CA do domínio. `LDAP_TLS_NO_VERIFY=True` desliga a conferência do certificado e expõe as senhas de quem entra: só para diagnóstico, nunca em uso normal.
- **E-mail:** `EMAIL_USE_TLS=True` é o padrão.

## Pontos de atenção conhecidos

Problemas de segurança já conhecidos no código, com teste que falha de propósito até a correção (ver [Testes → bugs conhecidos](../desenvolvimento/testes.md)):

- três rotas de remoção aceitam GET, e uma conta só com "ver" consegue apagar pesquisadores, unidades e hospitais de um projeto;
- a cobrança redireciona para o endereço do campo `next` sem conferir o domínio;
- uma conta que perde o `is_staff` com a sessão aberta vê uma tela de erro uma vez antes de sair.

Outros pontos que estas páginas detalham:

- a sessão dura duas semanas e continua depois de fechar o navegador ([Autenticação](autenticacao.md#duracao-da-sessao));
- o IP do Registro de ações vem do cabeçalho `X-Forwarded-For`, que o cliente pode forjar ([Auditoria](auditoria.md#limites));
- nenhum dado é apagado automaticamente ([Dados pessoais](dados-pessoais.md#retencao));
- a chave do CallMeBot de cada pesquisador fica no banco sem criptografia e vai na URL do envio ([Dados pessoais](dados-pessoais.md#o-que-sai-do-elo)).
