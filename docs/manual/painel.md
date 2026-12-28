# Painel

O menu **Dashboard** abre o painel com os indicadores da pesquisa no hospital. Todos os números vêm do cadastro de projetos do ELO: se um número parece errado, o caminho é corrigir o cadastro do projeto. Você precisa de "Ver" na área Dashboard. O painel é só para consulta: nada se altera nele.

A definição exata de cada número, com a fórmula e o campo de onde vem, está em [Indicadores do painel](../regras/indicadores.md).

![Painel, com o seletor de ano, as abas e os números do ano](img/painel.png)

## Como a tela é organizada

- **Abas:** **Painel**, **Mais indicadores**, **Tempo por etapa**, **Financeiro** e **Relatórios**.
- **Dados de:** a data dos dados que você está vendo. O padrão é o mais recente, marcado "(atual)". Escolha uma data anterior para ver o painel como estava naquele dia, por exemplo para repetir um número de um relatório antigo. A escolha vale para todas as abas, enquanto você navegar entre elas. A lista mostra só as 30 datas mais recentes, e os parâmetros de Ajustes aplicados são sempre os de hoje.
- **Números em destaque**, no alto de cada aba, com uma frase curta explicando o que contam.
- **Gráficos com escolhas no título.** Clique na palavra sublinhada do título (por exemplo "ano") para trocar o agrupamento, e nas bolhas abaixo do título para ligar ou desligar séries. Com mais de uma série ligada, as barras aparecem lado a lado.
- **Ver os números**, abaixo de cada gráfico, abre a tabela com os valores exatos.

Um bloco cujo dado ainda não foi preenchido em nenhum projeto não aparece.

## Painel

**Ano**, no alto à direita, escolhe o ano de aprovação institucional. Os números "Aprovadas em", "Multicêntricas" e "Desenvolvimento tecnológico" e o recorte "aprovadas em _ano_" dos gráficos seguem esse ano. "Aprovações institucionais" e "Em andamento" não dependem do ano.

- **Fluxo dos estudos:** entradas no SIG, aprovações e coletas ao longo do tempo. Agrupe por ano, por trimestre ou bimestre do ano escolhido, ou em acumulado.
- **Perfil dos projetos:** escolha a dimensão (situação, classificação, metodologia, fomento, instituição...) e compare as aprovadas no ano com todos os projetos.

O "Em andamento" do gráfico "Situação dos estudos" não é contado do mesmo jeito que o número em destaque ([#39](https://github.com/VictorPontual/ELO/issues/39)).

## Mais indicadores

![Aba Mais indicadores](img/painel-mais.png)

Ética (pareceres do CEP), execução, pesquisadores ativos e produtos, de todos os anos. O bloco **Ética** separa os projetos com parecer, os que não precisam de parecer e os atrasados. O gráfico **Equipe e execução** mostra especialidades, duração da coleta, pessoas por número de projetos, vínculos e produtos.

## Tempo por etapa

![Aba Tempo por etapa](img/painel-tempo.png)

Quanto tempo os projetos levam entre as datas do cadastro: da entrada no SIG à liberação, à aprovação institucional, ao parecer do CEP e à assinatura do instrumento. Os tempos são em **dias úteis**.

- **Classificação institucional**, no alto, restringe a conta a um tipo de projeto.
- **Mediana:** metade dos projetos levou até esse tempo. **P90:** 9 em cada 10 levaram até esse tempo.
- A tabela **Tempo entre as datas do cadastro** mostra cada intervalo, quantos projetos entraram na conta e quantos ficaram de fora por ter as datas fora de ordem. Um projeto "fora de ordem" quase sempre é uma data digitada errada: vale corrigir no cadastro.
- O **tempo líquido institucional** desconta os dias em que o projeto ficou devolvido ao pesquisador (ver [Devolver ao pesquisador](projetos.md#devolver-ao-pesquisador)).

## Financeiro

![Aba Financeiro](img/painel-financeiro.png)

Orçamento informado nos fomentos dos projetos, e, para os patrocinados, o valor estimado contra o captado (GRU e aquisições lançadas no financeiro realizado). Também filtra por **Classificação institucional**.

## Relatórios

![Aba Relatórios](img/painel-relatorios.png)

Quantos relatórios vencem nos próximos 30, 90 e 180 dias, quantos estão vencidos sem entrega e quantas entregas foram no prazo. A lista no fim mostra os vencidos e os que vencem nos próximos 90 dias, com o projeto e a coordenação: um bom ponto de partida para as cobranças da semana.

Os vencidos sem entrega são os mesmos do alerta da lista de projetos. Para tirar um relatório da lista, registre a entrega (ver [Relatórios](relatorios.md)).
