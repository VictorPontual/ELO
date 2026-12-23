# Dados pessoais

Que dados pessoais o ELO guarda, para quê, para onde eles vão e por quanto tempo ficam. Esta página descreve o que o código faz. As decisões jurídicas (base legal, prazo de retenção, quem responde) são do hospital.

!!! warning "Pendente de validação pelo encarregado de dados"
    Esta página ainda não foi validada pelo encarregado de dados (DPO) do hospital, como a LGPD pede. Até lá, as seções marcadas com **a definir** são propostas, não regras. O contato do encarregado não fica neste site: **pedir à UGPesq**.

O ELO **não** guarda dados de pacientes nem dados de saúde: só dados dos projetos de pesquisa e das pessoas envolvidas neles.

## Inventário

### Pesquisadores

Pessoas que participam dos projetos. Elas não entram no ELO: são cadastradas pela UGPesq, ou vieram da [carga da planilha](../operacao/carga-planilha.md).

| Dado | Para quê |
|------|----------|
| Nome e sobrenome | identificar a pessoa no projeto e nos avisos |
| E-mail | mandar avisos e cobranças |
| Celular | mandar avisos por WhatsApp, se a pessoa preferir |
| Preferência de comunicação (e-mail, WhatsApp) | escolher o canal do aviso |
| Formação, vínculo com o hospital | indicadores do painel |
| ORCID | identificar a pessoa na produção científica |
| Chave do CallMeBot | autorizar o envio de WhatsApp para o celular dela |
| Projetos e função em cada um | gestão do portfólio de pesquisa |

### Equipe que usa o ELO

| Dado | Origem | Para quê |
|------|--------|----------|
| Login, nome, sobrenome e e-mail | AD, a cada login | identificar a conta |
| Se é equipe ou superusuário | grupos do AD | controle de acesso |
| Áreas liberadas | tela de Acessos | controle de acesso |
| Data do último login e da criação da conta | Django | administração |
| Sessão ativa | login | [sessão única](autenticacao.md#sessao-unica) |
| Ações de escrita, com hora e IP | [Registro de ações](auditoria.md) | auditoria |
| Quem registrou ou alterou cada informação de um projeto | histórico do projeto | auditoria |

### Onde mais esses dados aparecem

- **Avisos enviados:** cada aviso guarda o destino (e-mail ou celular), a mensagem (com o nome da pessoa e o título do projeto) e a resposta do serviço.
- **Retratos do painel:** guardam o nome de quem coordena cada projeto. O retrato não muda depois de gravado, então o nome continua lá mesmo se a pessoa for apagada.
- **Logs do contêiner:** caminho e hora de cada página aberta (ver [Logs e incidentes](../operacao/logs-e-incidentes.md#o-que-os-logs-contem)).
- **Backups do banco:** tudo o que está acima (ver [Backup e restauração](../operacao/backup.md)).

O modelo completo, campo por campo, está em [Modelo de dados](../referencia/modelo-de-dados.md).

## O que sai do ELO

| Para onde | O que vai | Quando |
|-----------|-----------|--------|
| Servidor de e-mail do hospital (`EMAIL_HOST`) | e-mail do pesquisador, assunto e mensagem com nome, título do projeto e código SIG | avisos periódicos e cobranças |
| E-mail do Núcleo de Inovação (configurado em Ajustes) | dados do projeto, nome e e-mail do pesquisador principal | projeto marcado para avaliação do Núcleo |
| **CallMeBot** (`api.callmebot.com`), serviço gratuito de terceiros, fora do hospital | celular do pesquisador, texto da mensagem (com nome, título e código SIG) e a chave dele | aviso a quem prefere WhatsApp |
| jsDelivr e Google Fonts | só o IP e o navegador de quem abre o ELO, para baixar a biblioteca de gráficos e as fontes | toda vez que uma tela abre |

Sobre o CallMeBot:

- o hospital não tem contrato com o serviço; o pesquisador cria a própria chave, mandando uma mensagem ao CallMeBot pelo WhatsApp dele, e é isso que autoriza o envio;
- o celular, a mensagem e a chave vão no endereço da requisição (HTTPS), que pode ficar registrado nos logs do serviço;
- a chave fica no banco do ELO sem criptografia. Quem tem a chave consegue mandar mensagens de WhatsApp para aquele celular pelo CallMeBot.

Se o hospital não autorizar o CallMeBot, basta ninguém escolher WhatsApp como preferência: sem isso, nada vai para lá.

Nada vai para o GitHub, para a demo ou para o desenvolvimento. A demo usa dados inventados. Ao abrir uma issue, troque nomes, e-mails e títulos por `...`.

## Finalidade e base legal

**A definir com o encarregado de dados.** O uso descrito no código é a gestão do portfólio de pesquisa do hospital pela UGPesq: acompanhar os projetos, cobrar relatórios e pareceres, e produzir indicadores.

## Retenção

**A definir com o encarregado de dados.** Hoje, o ELO não apaga nada sozinho:

| Dado | Fica até |
|------|----------|
| Pesquisadores e projetos | alguém apagar |
| Registro de ações e avisos enviados | sempre: não há rotina de limpeza |
| Retratos do painel | sempre |
| Sessões vencidas | a tarefa `clearsessions` rodar |
| Backups | a política de backup da infra |

Quando o prazo for decidido, a limpeza precisa virar uma tarefa agendada nova, com issue própria.

## Responsável

**A definir.** O controlador dos dados é o hospital. Os nomes do encarregado e de quem responde pelo ELO não ficam neste site: **pedir à UGPesq**.

## Pedidos dos titulares

Quando um pesquisador pede para ver, corrigir ou apagar os próprios dados:

| Pedido | Como atender |
|--------|--------------|
| Ver o que o ELO tem | a UGPesq abre o cadastro da pessoa em **Pesquisadores** e os projetos dela |
| Corrigir | a UGPesq edita em **Pesquisadores** |
| Parar de receber avisos | a UGPesq desmarca as preferências de comunicação da pessoa |
| Apagar | só o superusuário, em `/admin/`, **Usuários**: apagar a conta da pessoa apaga junto o cadastro, as participações nos projetos e os avisos enviados a ela |

Antes de apagar, confira com a UGPesq e com o encarregado: a participação some dos projetos e dos indicadores, e os retratos antigos do painel continuam com o nome de quem coordenava. Faça um backup antes.

## Antes de usar dados reais fora da produção

Copiar o banco de produção para outro lugar (demo, máquina de desenvolvimento, teste de restauração) leva todos os dados pessoais junto. Só com autorização do hospital, com acesso restrito, e apagando a cópia ao terminar.
