# Logs e incidentes

Onde o ELO escreve o que acontece, como saber se ele está no ar e o que fazer quando algo dá errado.

!!! warning "A conferir pela infra"
    Os comandos de log foram executados num servidor descartável pelo workflow **Operação**. O monitoramento e a rotação de logs dependem das ferramentas da infra do hospital, que este site não descreve: **pedir à infra**.

## Onde estão os logs

O ELO não grava arquivo de log. Tudo vai para a saída do contêiner `web`, que o Docker guarda:

| O que | Exemplo de linha |
|-------|------------------|
| Cada requisição (log de acesso do gunicorn) | `192.0.2.5 - - [23/Dec/2026:09:15:02 -0300] "GET /projetos/ HTTP/1.1" 200 ...` |
| Erro 500, com o traceback | `Internal Server Error: /projetos/editar/...` seguido de `Traceback (most recent call last):` |
| Endereço fora de `DJANGO_ALLOWED_HOSTS` | `Invalid HTTP_HOST header: '...'` |
| Falha de envio feito pela tela: cobrança de CEP ou de relatório, aviso ao NIS | `Falha ao enviar e-mail de aviso`, `Falha ao enviar WhatsApp de aviso` ou `Falha ao enviar o aviso ao NIS`, com o traceback |
| Login pelo AD (com `LDAP_DEBUG=True`, tudo; sem, só o essencial) | linhas do `django_auth_ldap` |
| Migrations e arquivos estáticos, a cada subida | `Applying contas.00..._... OK`, `... static files copied` |

Os 404 não entram, para o log não encher com robôs procurando páginas. Avisos de segurança do Django entram, como `Forbidden (CSRF cookie not set.)`.

O aviso periódico não aparece aqui: o `enviar_avisos` roda pelo `cron` num processo à parte, e as falhas dele, com `[FALHA]`, vão para o log do `cron` (ver [Tarefas agendadas](tarefas-agendadas.md#conferir-se-rodaram)).

Na pasta da instalação:

```bash
sudo docker compose logs --tail 100 web          # as últimas 100 linhas
sudo docker compose logs -f web                  # ao vivo; Ctrl+C para sair
sudo docker compose logs --since 2h web          # as últimas 2 horas
sudo docker compose logs --since 2h web | grep -A 30 "Internal Server Error"
```

O nível do log do gunicorn vem da variável `GUNICORN_LOG_LEVEL` do `.env` (padrão `info`).

O log das [tarefas agendadas](tarefas-agendadas.md) fica no arquivo indicado no `crontab`.

**Como conferir que os erros chegam ao log:** de dentro do contêiner, peça uma página com um endereço que não está liberado:

```bash
sudo docker compose exec web python -c "import urllib.request as u; u.urlopen(u.Request('http://localhost:8000/contas/', headers={'Host': 'invalido.example', 'X-Forwarded-Proto': 'https'}))"
sudo docker compose logs --since 5m web | grep invalido.example
```

O primeiro comando termina com `HTTP Error 400: Bad Request`, de propósito. Esperado no segundo: `Invalid HTTP_HOST header: 'invalido.example'`.

### O que os logs contêm

No log de acesso, o IP no começo da linha é o do Traefik, não o de quem acessou: o gunicorn recebe as conexões do proxy. Para saber quem fez uma alteração, use o [Registro de ações](../seguranca/auditoria.md), que guarda a conta.

O log tem a hora e o caminho de cada página aberta, que inclui o código SIG do projeto, e os tracebacks podem trazer dados do cadastro. Por isso o acesso ao log deve ser restrito a quem opera o servidor (ver [Dados pessoais](../seguranca/dados-pessoais.md)).

### Rotação

O Docker guarda o log do contêiner até ele ser recriado, e a cada atualização o contêiner é recriado: o log da versão anterior se perde. Se a infra precisa guardar logs por mais tempo, ou limitar o tamanho, isso é feito na configuração do Docker do servidor (`/etc/docker/daemon.json`, opções `max-size` e `max-file`) ou pela ferramenta de coleta de logs da infra. **Pedir à infra** a política do hospital.

Antes de uma atualização ou de um rollback, se houver um incidente em andamento, guarde o log:

```bash
sudo docker compose logs web > elo-log-AAAAMMDD.txt
```

Esse arquivo tem dados pessoais: guarde com acesso restrito e apague quando não precisar mais.

## Saber se o ELO está no ar

O jeito mais simples é pedir a tela de login pelo endereço do site, de uma máquina da rede do hospital:

```bash
curl -s -o /dev/null -w "%{http_code}\n" https://elo.hospital.example/contas/
```

Troque pelo endereço real. Esperado: `200`. Qualquer outra resposta, ou nenhuma, quer dizer que o usuário não está conseguindo entrar.

Se a infra tem ferramenta de monitoramento, cadastre esse endereço com essa resposta esperada. O ELO não tem uma rota própria de saúde.

## Incidentes

Para todos os casos: anote a hora em que o problema começou, guarde o log como acima e avise a UGPesq do que está acontecendo.

### O site não abre

1. `sudo docker compose ps` na pasta da instalação. O `web` precisa estar `running`.
2. Se não estiver, `sudo docker compose logs --tail 100 web` mostra o motivo. Os mais comuns estão em [Instalação → Problemas comuns](instalacao.md#problemas-comuns).
3. Se o `web` está `running` e o site não abre, o problema está antes do ELO: Traefik, rede ou DNS. **Pedir à infra.**
4. Se o problema começou logo depois de uma atualização, faça o [rollback](atualizacao.md#rollback).

### Erro 500 numa tela

1. Guarde a hora e a tela.
2. `sudo docker compose logs --since 1h web | grep -A 40 "Internal Server Error"` mostra o traceback.
3. Abra uma issue no GitHub com o traceback **sem** dados pessoais: troque nomes, e-mails e títulos de projeto por `...` antes de colar.

### Ninguém consegue entrar

1. Todos ou só alguns? Se só alguns, o mais provável é a pessoa fora do grupo do ELO no AD, ou sem nenhuma área liberada (ver [Permissões](../seguranca/permissoes.md)).
2. Se todos: o AD pode estar fora, ou a senha da conta de serviço (`AUTH_LDAP_BIND_PASSWORD`) pode ter vencido. Ligue `LDAP_DEBUG=True` no `.env`, rode `sudo docker compose up -d` e tente entrar: o log mostra em que passo falha. Desligue depois.
3. Se o AD vai ficar fora por muito tempo, veja [Conta de emergência](../seguranca/autenticacao.md#conta-de-emergencia).

### Os avisos não chegaram

1. `sudo tail -n 50 /var/log/elo-tarefas.log`: a tarefa rodou? Teve `[FALHA]`?
2. Na aba **Avisos** de um projeto, "Avisos Enviados" mostra cada tentativa com o resultado.
3. Falha de e-mail para todos: servidor de e-mail ou senha do `EMAIL_HOST_PASSWORD`. **Pedir à infra.**
4. Falha de WhatsApp: a chave do CallMeBot do pesquisador pode ter expirado, ou o serviço estar fora. O ELO não controla o CallMeBot.

### Dados sumiram ou estão errados

1. Não tente corrigir direto no banco.
2. No ELO, o histórico do projeto mostra quem alterou o quê e quando, e o superusuário vê o **Registro de ações** (ver [Auditoria](../seguranca/auditoria.md)).
3. Se foi engano de cadastro, a UGPesq corrige pela tela.
4. Se foi perda maior, compare com o último backup numa máquina descartável ([Testar um backup](backup.md#testar-um-backup)) antes de decidir restaurar. Restaurar apaga tudo o que foi feito depois do backup.

### Suspeita de vazamento ou de acesso indevido

Um incidente com dados pessoais tem regras próprias na LGPD, com prazo para comunicar.

1. Não apague nada: logs, registros e backups são a evidência.
2. Avise no mesmo dia a infra do hospital e o encarregado de dados (DPO) do hospital. Os contatos não ficam neste site: **pedir à UGPesq**.
3. Se uma senha ou chave pode ter vazado, troque-a como em [Segredos](../seguranca/segredos.md).
4. Se a falha é no código do ELO, relate como em [Relatar uma vulnerabilidade](../seguranca/vulnerabilidades.md), nunca numa issue pública.
