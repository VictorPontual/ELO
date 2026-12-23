# Cadastro de projeto

Regras do cadastro de projeto e de pesquisador, definidas pela "Proposta ELO" com a UGPesq. O porquê das escolhas está no [ADR 0002](../decisoes/0002-cadastro-proposta-elo.md).

!!! note "Conferida com o código, falta a UGPesq"
    Esta página vem da especificação de 14/12/2026 e foi conferida com o código em 23/12/2026. Falta a validação da UGPesq, na [issue #12](https://github.com/VictorPontual/ELO/issues/12). Os campos que a especificação pede como obrigatórios e o código deixa opcionais estão na [#28](https://github.com/VictorPontual/ELO/issues/28).

Código: os campos estão em `elo/projetos/models.py` e `elo/projetos/forms.py`; a classificação em `elo/projetos/classificacao.py`; as telas em `elo/projetos/views.py` e `elo/projetos/views_acompanhamento.py`; o histórico em `elo/projetos/historico.py`.

## Identificação

- **Apelido do estudo:** texto opcional de até 100 caracteres. Aparece depois do título na lista e no detalhe, e entra na busca.
- **Tipo de pesquisa:** uma opção só, entre pesquisa com seres humanos **sem** intervenção, **com** intervenção, ou que **não envolve** seres humanos.
- **Classificação institucional** e **detalhamento:** o detalhamento mostra só as opções da classificação escolhida. Uma opção criada pelo botão de criar vale só para a classificação em que foi criada.

| Classificação institucional | Detalhamento |
|-----------------------------|--------------|
| Projeto de graduação | TCC · PIC · PIT |
| Projeto de pós-graduação | especialização lato sensu · residência · mestrado · doutorado · pós-doutorado |
| Pesquisa clínica patrocinada | sem detalhamento (o campo some) |
| Pesquisa clínica | iniciativa dos colaboradores · iniciativa de docentes |
| Pesquisa de desenvolvimento tecnológico | iniciativa dos colaboradores · iniciativa de docentes |
| Outros | Outros |

Fonte: `CLASSIFICACOES` e `DETALHAMENTOS` em `elo/projetos/classificacao.py`. Os projetos antigos foram convertidos pela função `converter` do mesmo arquivo. Um valor antigo sem correspondência fica como está, para não perder dado.

## Perguntas-chave

- **Desenvolvimento tecnológico** (sim, não, em dúvida). É independente da classificação "Pesquisa de desenvolvimento tecnológico" e da metodologia de mesmo nome: não há regra entre elas.
- **Avaliação pelo Núcleo de Inovação (UGITS/NIS)** (sim, N/A). Aparece só quando o desenvolvimento tecnológico for "sim" ou "em dúvida". Ao salvar com "sim", o ELO envia **um único** e-mail ao NIS, com código SIG, título, apelido, classificação, pesquisador principal e e-mail dele, natureza do desenvolvimento e data de entrada no SIG. O endereço do NIS é definido em **Ajustes**. O envio fica no histórico, e há um botão "Reenviar ao NIS". Se o envio falhar, ou se o endereço do NIS estiver vazio, o ELO avisa na tela e tenta de novo no próximo salvamento do projeto.
- **Multicêntrico, papel do HUB, outro HU da rede, parceria HUB/UnB:** perguntas que abrem os blocos correspondentes.
- **Lista de HUs da rede:** vem pré-carregada com os hospitais das páginas oficiais do HU Brasil, no formato "SIGLA – Nome", sem o próprio hospital. Hospitais que faltarem entram pelo botão de criar.
- **Instituição proponente:** não há caixa "HUB proponente". O valor é calculado a partir da instituição proponente.

## Metodologia

Uma metodologia por projeto, obrigatória no cadastro novo. Nos projetos antigos fica vazia, aparece como "metodologia não informada" e não trava a edição. Cada metodologia abre campos próprios:

| Metodologia | Campos |
|-------------|--------|
| Observacional | desenho do estudo (obrigatório) · direção temporal: prospectivo, retrospectivo ou ambispectivo (obrigatório) · fontes dos dados, várias (obrigatório) |
| Ensaio clínico ou intervenção | fase (obrigatório) · intervenção testada, com descrição (obrigatório) · registro: sim ou não; se sim, base (ReBEC, ClinicalTrials.gov, outra) e número |
| Qualitativo | técnica de coleta |
| Dados secundários ou revisão | natureza (obrigatório) |
| Desenvolvimento tecnológico | natureza (obrigatório) |
| Ensino, serviço e gestão | finalidade · público |
| Outra | texto livre |

## Fomento, patrocínio e orçamento

- **Tipo de fomento:** seleção múltipla. Cada tipo marcado tem a sua **fonte de fomento**.
- **Patrocinado:** projeto com pelo menos um tipo de fomento diferente de "Próprio pesquisador". Só nesse caso aparecem os blocos abaixo.
- **Intermediação por CRO/ARO:** sim ou não. Se sim, tipo (CRO ou ARO) e organização.
- **Formalização de instrumento jurídico:** sim ou não. Se sim, tipo de instrumento, fundação interveniente e contratualização (data de assinatura, fim da vigência e número da publicação no DOU). A contratualização aparece também no Cronograma.
- **Orçamento,** em reais:
    - digitados: valor por paciente, número previsto de participantes, taxas para o HUB, ressarcimento estimado para o HUB, DOA para o HUB e DOA para a fundação;
    - **total por inclusões** = valor por paciente × número de participantes;
    - **valor global estimado** = total por inclusões + taxas + ressarcimento + DOA do HUB. O DOA da fundação não entra na soma.

## Equipe e pesquisador

- **Função no projeto:** registrada em cada participação. Inclui "Bolsista".
- **Vínculo:** é um dado do **pesquisador**, não da participação. Mudar o vínculo de alguém muda o que aparece em todos os projetos e indicadores dessa pessoa, inclusive os antigos.
- **Vínculos que contam como membro do HU:** servidor do HUB; docente da UnB com atuação no HU; residente do HUB; profissional do HUB com outro vínculo. **Não contam:** docente da UnB sem atuação no HUB; pós-graduando; graduando; pesquisador de outra instituição; voluntário ou outro.
- **ORCID:** opcional, no formato `0000-0000-0000-000X`.

## Cronograma e prorrogação

- Datas: início e fim da coleta, aprovação institucional, CEP (N/A ou entregue; vazio quer dizer pendente) e data do parecer.
- **Prorrogação:** ao alterar um fim de coleta já preenchido, o ELO registra a data antiga, a nova, quem alterou, quando e o motivo (opcional). O projeto ganha a etiqueta "Prorrogado", e os prazos dos relatórios passam a contar pela data nova.

## Pendências com o pesquisador

- O botão "Devolver ao pesquisador" registra a data de envio e o motivo. Depois se registra a data de retorno.
- Um projeto pode ter várias pendências. Enquanto houver uma aberta, o projeto mostra "Aguardando pesquisador".

## Aba Acompanhamento

- **Relatórios:** lista dos relatórios devidos (parcial, anual e final), com o vencimento calculado em `elo/projetos/alertas.py`. A equipe registra a data de entrega e uma observação. Só os relatórios que vencem a partir da data de corte de **Ajustes** ("Cobrar relatórios que vencem a partir de") geram alerta e contam como pendentes. Os anteriores aparecem como "não cobrado". O alerta fica aceso até a entrega ser registrada.
- **Demandas ao centro de pesquisa:** seleção múltipla, com botão de criar.
- **Produtos científicos:** cada produto tem tipo, título, data, link ou DOI opcional, e a situação **esperado** ou **gerado**. Qualquer conta com "editar" em Projetos inclui produtos, como esperado ou gerado, e marca um esperado como gerado. Em **Ajustes › Produtos esperados**, quem tem "editar" em Ajustes define quais produtos se esperam para cada detalhamento. Essa tela é só uma sugestão: nada é criado automaticamente (ver [Ajustes](ajustes.md#produtos-esperados)).
- **Financeiro realizado** (só projetos patrocinados): lançamentos com data, valor ou quantidade e observação, para recrutamento, aquisições e equipamentos, ressarcimentos, resíduos e rendimentos devolvidos, e valor captado por GRU. Os totais são calculados a partir dos lançamentos.

## Histórico

- Cada projeto tem a aba "Histórico", que registra cada campo alterado, com o valor antigo e o novo, quem alterou e quando.
- Registra também eventos: envio ao NIS, prorrogação, pendência aberta e fechada, entrega de relatório e parecer registrado.
- O histórico fica na edição do projeto, que exige "editar" em Projetos. Os projetos antigos começam com o histórico vazio.
- As entradas e saídas da equipe ficam como texto ("Fulano entrou na equipe"), e o texto continua lá mesmo se a pessoa for apagada (ver [Dados pessoais](../seguranca/dados-pessoais.md)).

## Indicadores

A definição de cada indicador do painel, com a fórmula e o campo de onde vem, está em [Indicadores do painel](indicadores.md). As regras dos alertas de CEP e de relatório estão em [CEP e relatórios](cep-e-relatorios.md).
