# Indicadores do painel

A definição de cada número e gráfico do painel (menu **Dashboard**): o que conta, de qual campo vem e o que fica de fora. Como usar as telas está no [manual](../manual/painel.md).

Código: as contas estão em `elo/dashboard/indicadores.py`, os campos vêm de `elo/dashboard/dados_banco.py` e as telas são montadas em `elo/dashboard/views.py`. Para criar um indicador novo, veja o [guia](../desenvolvimento/guias/indicador.md).

## Regras que valem para todo o painel

- **Só dados do cadastro.** Nenhum número é digitado à parte ou vem de exemplo. Um bloco cujo campo ainda não foi preenchido em nenhum projeto (níveis acadêmicos, hospitais parceiros, papel do HUB) não aparece.
- **Retratos.** O painel lê um retrato, uma cópia dos dados num momento. Ao abrir o painel, o ELO grava um retrato novo se algo mudou desde o último. No seletor **Dados de**, dá para abrir um retrato antigo: as contas são refeitas com os dados e a data daquele dia. Os parâmetros de [Ajustes](ajustes.md) (prazo do CEP, ciclo dos relatórios, data de corte) são sempre os de hoje: se eles mudaram, um retrato antigo não mostra os mesmos números de quando foi gravado. O comando `atualizar_indicadores` também grava retratos (ver [Tarefas agendadas](../operacao/tarefas-agendadas.md)). Código: `elo/dashboard/retratos.py`.
- **"Hoje".** No retrato atual, é a data de hoje. Num retrato antigo, é a data em que ele foi gravado.
- **Tempos em dias úteis**, de segunda a sexta. Feriados não são descontados. Conta-se do dia seguinte à primeira data até a segunda, inclusive.
- **Mediana:** o valor do meio. **P90:** 9 em cada 10 estudos levaram até esse tempo (método do posto mais próximo).
- **Percentuais** são arredondados para inteiro.
- **"Ver os números"**, abaixo de cada gráfico, mostra a tabela com os valores do gráfico.

Nomes que confundem:

| Na tela | Campo do projeto | No código do painel |
|---------|------------------|---------------------|
| Classificação institucional | Classificação institucional (graduação, pós-graduação, pesquisa clínica...) | `tipo_pesq` |
| Tipo de pesquisa | Tipo de pesquisa (envolvimento de seres humanos) | `classificacoes` |

## Painel

Filtro: **Ano** de aprovação institucional. Os anos da lista são os que têm alguma aprovação. O padrão é o mais recente.

| Número | Definição |
|--------|-----------|
| Aprovações institucionais | projetos com data de aprovação institucional, de todos os anos. Abaixo, o ano da primeira aprovação |
| Em andamento | projetos aprovados e com o fim da coleta vazio ou ainda não passado. Não depende do ano escolhido |
| Aprovadas em _ano_ | projetos com aprovação institucional no ano escolhido |
| Multicêntricas | entre as aprovadas no ano, as marcadas como multicêntricas |
| Desenvolvimento tecnológico | entre as aprovadas no ano, as com desenvolvimento tecnológico "Sim" ("Em dúvida" não conta) |

### Fluxo dos estudos

Cada indicador conta projetos pela data indicada. Agrupa por ano, por trimestre ou bimestre do ano escolhido, ou em acumulado até cada ano. No trimestre ou bimestre em curso, a barra fica mais clara.

| Indicador | Data que conta |
|-----------|----------------|
| Entradas no SIG | data de entrada no SIG |
| Aprovações institucionais | data de aprovação institucional |
| Coletas iniciadas | início da coleta, se já passou |
| Coletas encerradas | fim da coleta, se já passou |
| Estudos em andamento | início da coleta, para os que já começaram e não terminaram |

O ELO não sabe se as datas de coleta são previstas ou reais ([#14](https://github.com/VictorPontual/ELO/issues/14)): uma data de início que já passou conta como coleta iniciada.

### Perfil dos projetos

Um gráfico com uma **dimensão** escolhida e dois **recortes**: "aprovadas em _ano_" e "todos os projetos". Cada barra é um número de projetos.

| Dimensão | O que conta |
|----------|-------------|
| Situação dos estudos | **Concluídos:** fim da coleta já passou. **Em andamento:** coleta iniciada e não terminada. **Aguardando início:** aprovado, coleta não iniciada. **Em tramitação:** sem aprovação institucional e sem coleta iniciada. Um projeto sem aprovação, mas com coleta iniciada, conta como em andamento ou concluído ([#39](https://github.com/VictorPontual/ELO/issues/39)) |
| Classificação institucional | a classificação de cada projeto; sem ela, "Não informado". As 10 mais frequentes |
| Tipo de pesquisa | cada tipo marcado conta |
| Metodologia | a metodologia; sem ela, "Não informada" |
| Linhas de pesquisa | as 12 mais frequentes. Um projeto com várias linhas conta em cada uma |
| Níveis acadêmicos | pelo detalhamento da classificação (TCC, PIC, mestrado...). Sem detalhamento, o grupo que a classificação indica: "Graduação (sem detalhe)" ou "Pós-graduação (sem detalhe)" |
| Desenvolvimento tecnológico | "Sim" contra o resto |
| Multicêntrico ou unicêntrico | a pergunta "Multicêntrico" |
| Com outro HU da rede Ebserh | a pergunta "Envolve outro HU da rede"; projetos sem resposta ficam em "Sem informação" |
| Integração HU–IES | a pergunta "Parceria HUB/UnB" |
| HU proponente | a instituição proponente é o HUB |
| Equipe com membro do HU | alguém da equipe tem um vínculo que conta como membro do HU (ver [Cadastro de projeto → Equipe](cadastro-de-projeto.md#equipe-e-pesquisador)). Projetos sem equipe ficam em "Sem informação" |
| Tipo de fomento | cada tipo de fomento marcado conta; sem fomento, "Não informado" |
| Instituição proponente | as 8 mais frequentes; o resto soma em "Outros". As unidades da UnB aparecem como "UnB – _unidade_" |
| Unidades do hospital envolvidas | as 10 mais frequentes |
| Hospitais parceiros | só nos multicêntricos; os 8 mais frequentes e "Outros" |
| Papel do HUB nos multicêntricos | coordenador, coparticipante ou participante |

Nos pares sim/não, a nota do gráfico dá o percentual de "sim" entre os projetos que têm a informação.

O "Em andamento" deste gráfico não é o mesmo do número em destaque. Ver [#39](https://github.com/VictorPontual/ELO/issues/39).

## Mais indicadores

Sem filtro: todos os projetos, de todos os anos.

| Número | Definição |
|--------|-----------|
| Com parecer do CEP | Parecer CEP "Sim" ou data do parecer preenchida |
| Sem parecer do CEP | a mesma regra do [alerta de CEP](cep-e-relatorios.md#parecer-do-cep), com o prazo de Ajustes |
| Em andamento | igual ao do Painel |
| Pesquisadores ativos | pessoas nas equipes dos projetos em andamento, cada uma contada uma vez. Abaixo, quantas têm vínculo que conta como membro do HU |
| Produtos gerados | produtos científicos com situação "gerado" |
| Coletas encerradas | projetos com fim da coleta já passado |
| Desenvolvimento tecnológico | projetos com "Sim", de todos os anos |

**Ética:**

| Linha | Definição |
|-------|-----------|
| Projetos com parecer do CEP | Parecer "Sim" ou data do parecer preenchida |
| Parecer do CEP não se aplica | Parecer "N/A" |
| Não envolvem seres humanos | tipo de pesquisa só "QUE NÃO ENVOLVE seres humanos" |
| Aprovados sem parecer do CEP há mais de _N_ meses | igual ao número "Sem parecer do CEP". Abaixo, quantos deles estão sem tipo de pesquisa |
| Projetos sem tipo de pesquisa | nenhum tipo de pesquisa marcado |

**Gráfico "Equipe e execução"**, uma dimensão por vez:

| Dimensão | O que conta |
|----------|-------------|
| Estudos por especialidade | as 10 especialidades proponentes com mais projetos |
| Desenvolvimento tecnológico por especialidade | só projetos com desenvolvimento tecnológico "Sim"; as 8 primeiras |
| Duração planejada da coleta | do início ao fim da coleta, em faixas: até 6 meses, 6 a 12, 12 a 24, 24 ou mais. Um mês vale 30,44 dias |
| Pessoas por número de projetos | quantas pessoas estão em 1, 2, 3, 4 a 5, 6 a 10 ou mais de 10 projetos |
| Equipe por tipo de vínculo | projetos com pelo menos uma pessoa de cada vínculo; "Não informado" fica de fora |
| Pesquisadores ativos por formação e vínculo | cada pessoa ativa uma vez, pelo par formação · vínculo. Os 12 pares mais frequentes |
| Produtos científicos gerados por tipo | produtos "gerado", por tipo |

## Tempo por etapa

Filtro: **Classificação institucional** (todas, ou uma). Cada intervalo só conta os projetos com as duas datas preenchidas, com a segunda data já passada e em ordem. Se a segunda data vem antes da primeira, o projeto fica fora da conta e entra na coluna "Fora de ordem".

| Intervalo | Da data | Até a data |
|-----------|---------|------------|
| Entrada no SIG → liberação para análise | entrada no SIG | liberação para análise |
| Liberação → aprovação institucional | liberação para análise | aprovação institucional |
| Entrada no SIG → aprovação institucional | entrada no SIG | aprovação institucional |
| Aprovação institucional → parecer do CEP | aprovação institucional | data do parecer do CEP |
| Aprovação institucional → início da coleta | aprovação institucional | início da coleta |
| Entrada no SIG → parecer do CEP (tempo total até a ética) | entrada no SIG | data do parecer do CEP |
| Parecer do CEP → assinatura do instrumento | data do parecer do CEP | data de assinatura do instrumento jurídico |
| Tempo líquido institucional | liberação para análise | aprovação institucional, **menos** os dias úteis em que o projeto esteve devolvido ao pesquisador dentro desse intervalo |

Os números em destaque são as medianas de seis desses intervalos. O gráfico mostra a mediana ou o P90 de cada intervalo por ano, pelo ano da segunda data.

As devoluções ao pesquisador são as [pendências](cadastro-de-projeto.md#pendencias-com-o-pesquisador) da aba Acompanhamento. Uma pendência ainda aberta conta até hoje.

## Financeiro

Filtro: **Classificação institucional**.

| Número | Definição |
|--------|-----------|
| Orçamento total | soma dos valores informados nos fomentos dos projetos. Abaixo, quantos projetos têm algum valor |
| Recursos externos | a mesma soma, só dos fomentos com fonte de edital de agência de fomento ou pública ou privada, nacional ou internacional. Ficam de fora "Próprio pesquisador", "Outra" e os fomentos sem fonte informada |
| Mediana por estudo | mediana do total de fomento de cada projeto com valor |
| Orçamento estimado (patrocinados) | soma do **valor global estimado** dos projetos patrocinados que o têm preenchido. Patrocinado é o projeto com algum fomento que não é do próprio pesquisador, incluindo "Outra". Por isso, esta regra é diferente da de "Recursos externos" |
| Captado | soma dos lançamentos de GRU e de aquisições, no financeiro realizado dos projetos patrocinados. Abaixo, o percentual do estimado |
| A captar | estimado menos captado |

O "Orçamento total" vem dos valores dos fomentos. O "Orçamento estimado" vem do bloco de orçamento do patrocínio (ver [Cadastro de projeto → Fomento](cadastro-de-projeto.md#fomento-patrocinio-e-orcamento)). São campos diferentes, e os dois números não precisam bater.

O gráfico mostra o valor ou o número de projetos com orçamento, agrupado pela fonte, pela classificação institucional ou pela fonte de fomento. A tabela **Orçamento por faixa de valor** distribui os projetos pelo total de fomento. **Estudos com maior orçamento** lista os 8 maiores.

## Relatórios

Sem filtro. Usa o ciclo e a data de corte de [Ajustes](ajustes.md) e o [calendário dos relatórios](cep-e-relatorios.md#calendario).

| Número | Definição |
|--------|-----------|
| Vencem em até 30, 90 e 180 dias | relatórios sem entrega com vencimento de hoje até daqui a 30, 90 ou 180 dias. Abaixo, quantos são finais |
| Vencidos sem entrega | relatórios vencidos a partir da data de corte, sem entrega: os mesmos do alerta da lista de projetos, mas contando todos os pendentes de cada projeto, não só o mais antigo |
| Entregues no prazo | entregas registradas com data de entrega até o vencimento, de todas as épocas. Abaixo, o percentual sobre o total de entregas |
| Entregues com atraso | entregas registradas depois do vencimento |

O gráfico agrupa os relatórios sem entrega por tipo ou por prazo. A lista mostra os vencidos e os que vencem nos próximos 90 dias, por data de vencimento, com a coordenação do projeto (a pessoa com função "Coordenador" ou, sem ela, "Pesquisador principal").

## O que ainda não está no painel

Indicadores da Proposta ELO que dependem de dado que o ELO ainda não guarda estão nas issues [#22](https://github.com/VictorPontual/ELO/issues/22) (TCLE, TRL, propriedade intelectual), [#23](https://github.com/VictorPontual/ELO/issues/23) (prorrogações) e [#24](https://github.com/VictorPontual/ELO/issues/24) (devoluções e etapas da tramitação).
