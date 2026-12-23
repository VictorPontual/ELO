# CEP e relatórios

Quando o ELO cobra o parecer do CEP, como calcula os relatórios devidos e o que acontece quando a UGPesq registra uma entrega ou envia uma cobrança.

Código: `elo/projetos/alertas.py` (cálculo), `elo/projetos/notificacoes.py` (envio das cobranças) e `elo/projetos/views.py` (registro das entregas).

## Parecer do CEP

O ELO mostra o alerta **Parecer do CEP pendente** quando as quatro condições valem ao mesmo tempo:

1. o alerta de CEP está ativo em [Ajustes](ajustes.md);
2. o projeto tem data de aprovação institucional;
3. o projeto não tem parecer registrado, ou seja, o campo **Parecer CEP** está vazio e a **Data do Parecer CEP** também;
4. o projeto não está marcado só como "Pesquisa QUE NÃO ENVOLVE seres humanos" no **Tipo de pesquisa**.

O alerta aparece a partir do dia em que se completam os meses do prazo (6 por padrão, em Ajustes) desde a aprovação institucional. Quando o mês final não tem o mesmo dia, vale o último dia do mês: 31/08 mais 6 meses é 28/02.

| Situação do projeto | Gera alerta de CEP? |
|---------------------|---------------------|
| Parecer CEP "Sim", ou data do parecer preenchida | não |
| Parecer CEP "N/A" (não se aplica) | não |
| Tipo de pesquisa "Pesquisa QUE NÃO ENVOLVE seres humanos" | não |
| **Sem tipo de pesquisa** | **sim**: sem a informação, o ELO conta como se envolvesse seres humanos, para não esconder uma pendência real |
| Sem data de aprovação institucional | não |

O alerta some sozinho quando o parecer é registrado na edição do projeto.

## Relatórios

### Calendário

A contagem começa na data de aprovação institucional e segue ciclos de 12 meses (o ciclo pode ser mudado em [Ajustes](ajustes.md)):

- em cada ciclo, um **relatório parcial** na metade (6 meses) e um **anual** no fim (12 meses), enquanto a coleta não termina;
- um **relatório final**, que vence 30 dias depois do fim da coleta.

Um parcial ou anual que vence depois do fim da coleta não é cobrado: no lugar dele, vale o final. Sem fim da coleta informado, os ciclos continuam sem limite e não há relatório final.

Exemplo: aprovação institucional em 10/03/2025 e fim da coleta em 20/11/2026.

| Relatório | Período | Vencimento |
|-----------|---------|------------|
| Parcial | 1º ciclo | 10/09/2025 |
| Anual | 1º ciclo | 10/03/2026 |
| Parcial | 2º ciclo | 10/09/2026 |
| Final | Fim da coleta | 20/12/2026 |

O anual do 2º ciclo venceria em 10/03/2027, depois do fim da coleta: não entra.

Numa **prorrogação**, quando o fim da coleta muda, o calendário é recalculado com a data nova.

### Quando o relatório é cobrado

Um relatório gera o alerta **Relatório pendente** quando:

- o alerta de relatório está ativo em Ajustes;
- o vencimento já passou (no próprio dia do vencimento ainda não é pendente);
- o vencimento é igual ou posterior à data **Cobrar relatórios que vencem a partir de**, de Ajustes;
- não há entrega registrada para aquele relatório.

A data de corte existe porque as entregas anteriores ao uso do ELO não foram anotadas. Sem ela, todo projeto antigo apareceria com relatórios atrasados. Os relatórios que venceram antes da data de corte aparecem na aba Acompanhamento como **Não cobrado**.

Cada projeto tem no máximo um alerta de relatório na lista de projetos: o do relatório pendente mais antigo. Se houver mais de um, o alerta diz quantos mais estão pendentes.

### Situações na aba Acompanhamento

| Situação | Quando |
|----------|--------|
| A vencer | o vencimento é hoje ou depois. A aba mostra os que vencem nos próximos 180 dias |
| Pendente | venceu, depois da data de corte, e não tem entrega |
| Não cobrado | venceu antes da data de corte, e não tem entrega |
| Entregue | tem entrega registrada. Se a data de entrega é posterior ao vencimento, aparece "(com atraso)" |

### Entrega

A entrega é registrada pela UGPesq, na lista de projetos (botão **Registrar entrega** no alerta) ou na aba **Acompanhamento** do projeto. O passo a passo está no [manual](../manual/relatorios.md).

- A entrega identifica o relatório pelo **tipo** e pelo **período** (por exemplo, "Parcial, 2º ciclo"), não pela data de vencimento. Por isso, corrigir depois a data de aprovação institucional não desfaz uma entrega: ela continua registrada, e se não bater mais com o calendário novo, aparece como uma linha à parte.
- A data de entrega não pode estar no futuro.
- Registrar de novo o mesmo relatório substitui a data e a observação anteriores.
- Remover a entrega (botão ✕) faz o relatório voltar à situação que teria sem ela: **Pendente** se venceu depois da data de corte, **Não cobrado** se venceu antes, **A vencer** se ainda não venceu.
- Cada entrega e cada remoção ficam no [histórico do projeto](cadastro-de-projeto.md#historico).

## Cobranças

Uma cobrança é um e-mail ao **líder do projeto**: o pesquisador principal ou, se não houver, o primeiro membro incluído na equipe (`obter_lider`, em `elo/projetos/notificacoes.py`). Sem ninguém na equipe, não há para quem cobrar. Ela é enviada pela UGPesq no botão **Enviar cobrança** do alerta.

- O assunto e a mensagem vêm de [Ajustes](ajustes.md) e podem ser editados antes do envio, só para aquela cobrança.
- A cobrança vai sempre por e-mail, mesmo que o pesquisador tenha escolhido WhatsApp como preferência.
- Cada cobrança fica registrada na aba **Avisos** do projeto, em "Avisos Enviados", com o resultado.
- Uma cobrança conta como último aviso do projeto: depois dela, o aviso periódico daquele projeto só volta a sair quando passar o intervalo (ver [Tarefas agendadas](../operacao/tarefas-agendadas.md)).
- Enviar a cobrança não apaga o alerta. O alerta só some quando o parecer ou a entrega são registrados.

## Aviso periódico

Diferente da cobrança, o aviso periódico é enviado sozinho pelo servidor, pelo comando `enviar_avisos`, ao líder de cada projeto (o mesmo da cobrança), pelo canal que ele preferir (e-mail, WhatsApp ou os dois). O texto e o intervalo ficam na aba **Avisos** da edição de qualquer projeto e valem para todos. Os detalhes estão em [Fluxos → Avisos](../arquitetura/fluxos.md#avisos) e em [Tarefas agendadas](../operacao/tarefas-agendadas.md).

## Onde as regras aparecem no painel

O painel usa as mesmas funções: os "Sem parecer do CEP" de **Mais indicadores** seguem a regra do alerta, e os "Vencidos sem entrega" de **Relatórios** são os mesmos relatórios do alerta. Ver [Indicadores do painel](indicadores.md).

## Divergências conhecidas

- O texto da tela **Ajustes** diz que o alerta de relatório depende do parecer do CEP. Não depende: ele conta da aprovação institucional, como descrito acima ([#38](https://github.com/VictorPontual/ELO/issues/38)).
