# Operação

Como o ELO roda, em que ambientes, e onde está o roteiro de cada tarefa de quem publica e mantém o sistema.

## Quem faz o quê

| Papel | Faz | Precisa de |
|-------|-----|------------|
| Desenvolvimento | gera o pacote, combina a janela de atualização, escreve as migrations | acesso ao repositório |
| Infra do hospital | aplica o pacote, guarda o `.env`, faz o backup do banco, agenda as tarefas, olha os logs | acesso ao servidor Docker e ao PostgreSQL |
| UGPesq | confere o sistema depois de cada atualização e avisa quando algo parece errado | uma conta no ELO |

Quem aplica o pacote não precisa de acesso ao GitHub. Os nomes e contatos de cada papel não ficam neste site, que é público: **pedir à infra do hospital** ou **à UGPesq**.

## Ambientes

| | Local | Demo | Produção |
|-|-------|------|----------|
| Para quê | desenvolver e testar | apresentar o sistema | uso real pela UGPesq |
| Branch | qualquer uma | `demo` | `main` |
| Onde roda | computador de quem desenvolve | serviço de hospedagem na nuvem (Vercel) | servidor Docker do hospital |
| Como sobe | `docker-compose.dev.yml` ou `runserver` | o Vercel publica a cada push na `demo` | pacote `.zip` e `deploy/atualizar.sh` |
| Banco | PostgreSQL do `docker-compose.dev.yml`, ou SQLite nos testes | PostgreSQL gerenciado na nuvem (Supabase) | PostgreSQL institucional, fora do Docker |
| Dados | inventados | inventados, por `scripts/popular_demo.py` | reais |
| Login | conta local (`createsuperuser`) | conta local | Active Directory |
| HTTPS | não | sim, pelo Vercel | sim, pelo Traefik da infra |
| E-mail | escrito no console | desligado | servidor de e-mail do hospital |
| Configuração | `docker-compose.dev.yml` e `.env` opcional | variáveis no painel do Vercel | `.env` na pasta da instalação |

- **Local:** veja [Ambiente local](../primeiros-passos/ambiente-local.md).
- **Demo:** o código da `dev` mais dois arquivos do Vercel (`api/index.py` e `vercel.json`). O fluxo é só `dev → demo`: nunca faça merge da `demo` para a `dev` ou para a `main`. O roteiro está no [`DEPLOY_DEMO.md` da branch `demo`](https://github.com/VictorPontual/ELO/blob/demo/DEPLOY_DEMO.md). Na demo, nunca configure `EMAIL_HOST` e use os dados inventados. O `DEPLOY_DEMO.md` também descreve como copiar o banco de produção para a demo: isso só com autorização formal do hospital e com a proteção de acesso do Vercel ligada, porque o banco tem dados pessoais (ver [Dados pessoais](../seguranca/dados-pessoais.md)).
- **Produção:** uma instalação por hospital, com banco próprio. As páginas abaixo tratam dela.

## Roteiros

| Tarefa | Quando | Página |
|--------|--------|--------|
| Instalar | primeira vez num servidor | [Instalação no servidor](instalacao.md) |
| Atualizar e voltar | a cada versão nova | [Atualização e rollback](atualizacao.md) |
| Backup e restauração | antes de cada atualização e na rotina | [Backup e restauração](backup.md) |
| Agendar tarefas | depois da instalação | [Tarefas agendadas](tarefas-agendadas.md) |
| Ler logs e reagir a problemas | quando algo dá errado | [Logs e incidentes](logs-e-incidentes.md) |
| Carregar a planilha antiga | uma vez, depois da instalação | [Carga da planilha](carga-planilha.md) |
| Instalar em outro hospital | quando outro HU adotar o ELO | [Nova instância](nova-instancia.md) |

A segurança do sistema (login, permissões, dados pessoais e segredos) está em [Segurança e privacidade](../seguranca/index.md).

## Como estes roteiros são conferidos

O workflow **Operação** (`.github/workflows/operacao.yml`) executa, a cada PR, os comandos de instalação, backup, atualização, rollback com restauração do banco e tarefas agendadas num servidor descartável. O roteiro está em `scripts/testar_operacao.sh`. As diferenças em relação ao servidor do hospital são três: o banco roda num contêiner, não há Traefik e a pasta da instalação é temporária. Por isso a primeira execução de cada roteiro no hospital continua precisando da conferência da infra.

Se mudar um comando de uma dessas páginas, mude também o `scripts/testar_operacao.sh`.
