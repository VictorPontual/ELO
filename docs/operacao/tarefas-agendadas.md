# Tarefas agendadas

Comandos que o ELO espera que rodem sozinhos, todo dia ou toda semana. O contêiner não tem agendador: quem agenda é o servidor, com o `cron`, chamando o comando dentro do contêiner `web`.

!!! warning "A conferir pela infra"
    O repositório não sabe se essas tarefas já estão agendadas no servidor do hospital. **Pedir à infra do hospital** a lista do `crontab` do servidor e, se faltar alguma, agendar como nesta página. Os comandos foram executados num servidor descartável pelo workflow **Operação**; o `crontab` não.

## As tarefas

| Comando | O que faz | Frequência sugerida | Se não rodar |
|---------|-----------|---------------------|--------------|
| `enviar_avisos` | manda o aviso periódico ao líder de cada projeto (o pesquisador principal ou, sem ele, o primeiro membro da equipe), por e-mail ou WhatsApp, conforme a preferência dele | todo dia útil, de manhã | os pesquisadores não recebem o aviso periódico |
| `atualizar_indicadores` | grava um retrato dos dados do painel, se algo mudou desde o último | todo dia, de madrugada | o histórico do painel só ganha retrato quando alguém abre o painel |
| `clearsessions` | apaga do banco as sessões de login vencidas | toda semana | a tabela `django_session` cresce sem parar |

O `enviar_avisos` respeita a configuração do aviso periódico, que fica na aba **Avisos** da edição de qualquer projeto e vale para todos: só envia se o aviso estiver ativo, e só para projetos cujo último aviso foi há mais dias que o intervalo configurado. Rodar todo dia não manda aviso todo dia. Os detalhes estão em [Fluxos → Avisos](../arquitetura/fluxos.md#avisos).

As cobranças de CEP e de relatório não são agendadas: são enviadas pela UGPesq, pelo botão na tela do projeto. Uma cobrança também conta como último aviso do projeto: depois dela, o aviso periódico daquele projeto só volta a sair quando passar o intervalo.

## Agendar

No servidor, no `crontab` do root (o mesmo usuário que roda o `docker` com `sudo` nas outras páginas):

```bash
sudo crontab -e
```

e acrescente, trocando `/opt/elo` pela pasta da instalação:

```cron
# ELO: avisos periódicos, dias úteis às 8h
0 8 * * 1-5  cd /opt/elo && docker compose exec -T web python manage.py enviar_avisos >> /var/log/elo-tarefas.log 2>&1
# ELO: retrato do painel, todo dia às 2h
0 2 * * *    cd /opt/elo && docker compose exec -T web python manage.py atualizar_indicadores >> /var/log/elo-tarefas.log 2>&1
# ELO: sessões vencidas, domingo às 3h
0 3 * * 0    cd /opt/elo && docker compose exec -T web python manage.py clearsessions >> /var/log/elo-tarefas.log 2>&1
```

O `-T` é obrigatório no `cron`, que não tem terminal. O `cd` é necessário porque o `docker compose` procura o `docker-compose.yml` na pasta atual. A pasta continua a mesma depois de cada atualização, porque o `atualizar.sh` troca o conteúdo e mantém o nome.

O horário do `cron` é o do servidor. O do ELO é `America/Sao_Paulo`.

### O arquivo de log tem dados pessoais

O `enviar_avisos` escreve no log uma linha por envio, com o nome do pesquisador e o e-mail ou celular para onde foi o aviso. O arquivo `/var/log/elo-tarefas.log` é, portanto, um registro de dados pessoais (ver [Dados pessoais](../seguranca/dados-pessoais.md)). Criado pelo `cron` do root, ele em geral fica legível por qualquer usuário do servidor. Antes de agendar, crie o arquivo só para o root:

```bash
sudo install -m 600 -o root -g root /dev/null /var/log/elo-tarefas.log
```

e configure a rotação, para ele não crescer nem guardar contatos por tempo indefinido. Em `/etc/logrotate.d/elo-tarefas`:

```text
/var/log/elo-tarefas.log {
    monthly
    rotate 6
    compress
    missingok
    notifempty
    create 0600 root root
}
```

Seis meses é uma sugestão: o prazo segue a decisão de retenção em [Dados pessoais → Retenção](../seguranca/dados-pessoais.md#retencao).

**Como conferir:** `sudo ls -l /var/log/elo-tarefas.log` mostra `-rw-------` e dono `root`; `sudo logrotate -d /etc/logrotate.d/elo-tarefas` não mostra erro.

**Como conferir que ficou agendado:**

```bash
sudo crontab -l | grep ELO
```

Esperado: as três linhas de comentário.

**Para desfazer:** `sudo crontab -e` e apague as linhas do ELO. Apague também `/etc/logrotate.d/elo-tarefas` e, se não for mais precisar, o próprio log.

## Rodar à mão

Na pasta da instalação. Útil para testar o agendamento ou para mandar os avisos fora de hora:

```bash
sudo docker compose exec web python manage.py enviar_avisos
sudo docker compose exec web python manage.py atualizar_indicadores
sudo docker compose exec web python manage.py clearsessions
```

Opções do `enviar_avisos`:

| Opção | Efeito |
|-------|--------|
| `--projeto <SIG>` | só o projeto com esse código SIG |
| `--force` | ignora o intervalo e a opção "ativo" da configuração: **manda para todos os projetos de novo** |

Opções do `atualizar_indicadores`: `--descricao "texto"` guarda uma anotação no retrato, e `--forcar` grava mesmo sem mudança nos dados.

## Conferir se rodaram

| Tarefa | Onde ver |
|--------|----------|
| `enviar_avisos` | a última linha no log do `cron` é `Concluído. Projetos com aviso: N \| Envios com sucesso: N \| Falhas: N.` Cada envio, com sucesso ou não, também fica gravado no banco e aparece na aba **Avisos** do projeto, em "Avisos Enviados" |
| `atualizar_indicadores` | no painel, a lista de retratos mostra um retrato com a data da madrugada, ou o log diz `Os dados não mudaram desde o retrato N` |
| `clearsessions` | não escreve nada; o log do `cron` fica sem erro |

```bash
sudo tail -n 20 /var/log/elo-tarefas.log
```

Uma linha `service "web" is not running` no log quer dizer que o ELO estava parado na hora: veja [Logs e incidentes](logs-e-incidentes.md).

Se o aviso periódico estiver desativado na configuração, a saída é só `Envio de avisos desativado na configuração. Use --force para ignorar.`, sem a linha `Concluído.`: não é falha.

Fora esse caso, se o log terminar sem a linha `Concluído.`, o comando parou no meio, e os projetos seguintes ficaram sem aviso. Hoje isso acontece quando o CallMeBot conecta mas demora a responder (bug conhecido 5 em [Testes](../desenvolvimento/testes.md)). Rode o comando de novo à mão: quem já recebeu o aviso não recebe outro, por causa do intervalo.

Falhas de envio aparecem com `[FALHA]` e o motivo, por exemplo `Pesquisador sem e-mail cadastrado.` ou o erro do servidor de e-mail. Um aumento repentino de falhas costuma ser problema no servidor de e-mail ou no CallMeBot, não no ELO.

Uma tentativa com `[FALHA]` também conta para o intervalo: o projeto só é tentado de novo no ciclo seguinte. Corrigido o motivo, para mandar na hora a um projeto: `enviar_avisos --projeto <SIG> --force`.
