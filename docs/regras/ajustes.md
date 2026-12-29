# Ajustes

Os parâmetros que a UGPesq muda pelas telas, sem programador, e o efeito de cada um. Todos valem para o sistema inteiro, não para um projeto.

Para abrir as telas de **Ajustes**, a conta precisa de "ver" na área Ajustes. Para salvar, de "editar" (ver [Permissões](../seguranca/permissoes.md)). Como usar a tela está no [manual](../manual/administracao.md#ajustes).

## Tela Ajustes

Código: `ConfiguracaoAlertas` em `elo/projetos/models.py`, usada por `elo/projetos/alertas.py` e `elo/projetos/notificacoes.py`.

| Parâmetro | Padrão | Efeito |
|-----------|--------|--------|
| Ativar alerta de parecer do CEP | ligado | desligado, a lista de projetos não mostra alertas de CEP. O número "Sem parecer do CEP" do painel continua sendo calculado |
| Prazo do parecer do CEP (meses após aprovação institucional) | 6 | quantos meses depois da aprovação o projeto sem parecer gera alerta. Vale também para o painel ([regra](cep-e-relatorios.md#parecer-do-cep)) |
| Assunto e mensagem do alerta de CEP | texto padrão | o e-mail da cobrança de CEP. Variáveis: `{nome}`, `{titulo}`, `{sig_id}`, `{data_aprovacao}`, `{prazo_cep}` |
| Ativar alerta de relatório | ligado | desligado, a lista de projetos não mostra alertas de relatório. O painel de Relatórios continua calculando |
| Ciclo dos relatórios (meses após a aprovação institucional) | 12 | o tamanho do ciclo. O parcial vence na metade dele ([calendário](cep-e-relatorios.md#calendario)). Mudar o ciclo muda o calendário de todos os projetos, inclusive o passado |
| Cobrar relatórios que vencem a partir de | o dia em que a configuração foi criada | relatórios que venceram antes desta data não geram alerta e aparecem como "Não cobrado" |
| Assunto e mensagem do alerta de relatório | texto padrão | o e-mail da cobrança de relatório. Variáveis: `{nome}`, `{titulo}`, `{sig_id}`, `{data_aprovacao}`, `{tipo_relatorio}`, `{vencimento_relatorio}`, `{prazo_relatorio}` |
| E-mail do Núcleo de Inovação (UGITS/NIS) | vazio | para onde vai o aviso dos projetos com desenvolvimento tecnológico marcados para avaliação. Vazio, o aviso não é enviado e o ELO avisa na tela |

Nas mensagens, cada variável entre chaves é trocada pelo dado do projeto no momento do envio: `{nome}` é o nome do pesquisador principal, `{titulo}` o título do projeto, `{sig_id}` o código SIG.

**Cuidado ao mudar o ciclo:** as entregas já registradas são identificadas pelo tipo e pelo período ("Parcial, 2º ciclo"). Com outro ciclo, o 2º ciclo cai em outra data, e as entregas antigas podem passar a responder por um relatório diferente do que foi entregue. Mude o ciclo só com a UGPesq de acordo e confira alguns projetos depois.

## Aviso periódico

Fica na aba **Avisos** da edição de qualquer projeto, e não em Ajustes, mas vale para todos os projetos. Código: `ConfiguracaoAviso` em `elo/projetos/models.py`, usada pelo comando `enviar_avisos`.

| Parâmetro | Padrão | Efeito |
|-----------|--------|--------|
| Assunto (usado no e-mail) | "Aviso sobre seu projeto de pesquisa" | o assunto do aviso |
| Mensagem do aviso | texto padrão | o texto. Variáveis: `{nome}`, `{titulo}`, `{sig_id}` |
| Intervalo entre avisos (dias) | 30 | um projeto só recebe outro aviso quando o último aviso ou cobrança dele tem mais dias que isso |
| Envio de avisos ativo | ligado | desligado, o comando não envia nada (a não ser com `--force`) |

Salvar essa aba exige "editar" em Projetos.

## Produtos esperados

**Ajustes › Produtos esperados por detalhamento.** Para cada detalhamento da classificação (TCC, mestrado, pesquisa clínica de iniciativa de docentes...), os tipos de produto científico que se esperam do projeto.

É só uma sugestão: na aba Acompanhamento de um projeto com aquele detalhamento, aparecem botões "+ _tipo_ como esperado". Nada é criado sem alguém clicar. Mudar a sugestão não muda os produtos já registrados.

Código: `SugestaoProdutoEsperado` em `elo/projetos/models.py` e `produtos_esperados` em `elo/projetos/views_acompanhamento.py`.

## Listas de opções

As opções dos campos do projeto e do pesquisador (unidades, especialidades, instituições, funções, fontes de fomento, detalhamentos) não ficam em Ajustes. Novas opções são criadas pelos botões "+ Nova..." do próprio formulário. As listas iniciais e a regra de cada uma estão em [Listas de domínio](../referencia/listas.md).

Uma opção criada não pode ser apagada pelas telas do ELO nem pelo `/admin/`. Só quem tem acesso ao servidor apaga.

Quais vínculos contam como membro do HU não exige versão nova: o superusuário muda no `/admin/` (campo `conta_como_membro_hu` de cada vínculo).

## O que não se muda pelas telas

Ficam no código e precisam de uma versão nova do ELO para mudar:

- o relatório final vencer 30 dias depois do fim da coleta (`DIAS_RELATORIO_FINAL` em `elo/projetos/alertas.py`);
- as classificações institucionais e os detalhamentos fixos (`elo/projetos/classificacao.py`);
- as faixas e os limites dos gráficos do painel (`elo/dashboard/indicadores.py`).
