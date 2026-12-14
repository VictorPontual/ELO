# Cadastro de projeto e pesquisador segundo a "Proposta ELO"

Data: 14/12/2026 · Branch de origem: `feat-nova_organizacao_de_infos`

## 1. Intenção

A "Proposta ELO" (PDF revisado com o cliente, o HUB) define as informações que o
cadastro de projeto e de pesquisador precisa guardar. Ela **substitui** as
decisões de 02/12/2026 onde houver conflito:

- o financeiro (orçamento, ressarcimentos, GRU) entra no ELO;
- podem ser criadas colunas que não existem nos CSVs da planilha;
- o ELO passa a registrar a entrega dos relatórios.

Continua valendo: quem preenche o ELO é a equipe da UGPesq; o pesquisador não usa
o sistema. Cada HU terá a própria instância, então não há configuração "por
hospital" numa instância.

Princípios da proposta que guiam as decisões abaixo:

- **Um dado, um lugar.** Totais e indicadores são calculados, nunca digitados.
- **O formulário se adapta.** As perguntas-chave abrem ou escondem blocos.
- **Trilha de eventos.** Toda mudança fica registrada com data, hora e autor.

## 2. Objetivos, não-objetivos e anti-objetivos

**Objetivos**

- Cadastro com todos os campos da proposta, conforme decidido na seção 5.
- Converter os projetos já cadastrados para a estrutura nova, sem perder dados.
- Aba Acompanhamento, histórico por projeto e os indicadores da seção 4 do PDF.

**Não-objetivos**

- Etapas e prazos configuráveis por hospital da rede.
- Área de acesso para o pesquisador.
- Criação automática dos produtos esperados (a tela de ajustes é só sugestão por
  enquanto).

**Anti-objetivos** (falha mesmo que funcione)

- Dados antigos sumindo ou ficando invisíveis depois da conversão.
- Centenas de relatórios antigos aparecendo como atrasados.
- Totais digitados à mão que divergem dos lançamentos.

## 3. Restrições

- Stack atual: Django, Postgres (Supabase em produção) e SQLite local. Toda
  mudança de dado vem por migration, incluindo as conversões.
- Os formulários atuais são `ProjetoForm` e `ProjetoEditForm`, em
  `elo/projetos/views.py`. Os templates são `cadastro_projeto.html` e
  `editar_projeto.html`.
- O painel lê os projetos por `dashboard/dados_banco.py` →
  `dashboard/contrato.py` → `dashboard/indicadores.py`. Os alertas ficam em
  `projetos/alertas.py`.
- "Administrador" = `is_staff` ou `is_superuser`, o mesmo teste de
  `_somente_admin` em `projetos/views.py`.
- Fluxo de deploy: branches dev, main e demo, com o pacote zip para a infra.

## 4. Abordagens consideradas

**Formulário**

- **A) Uma página com blocos que abrem e fecham.** Escolhida pelo usuário. A
  equipe da UGPesq conhece os campos e edita mais do que cadastra.
- B) Passo a passo, com uma etapa por tela. Descartada: corrigir um campo exige
  navegar entre etapas.

**Entrega**

- **Em 5 fases**, cada uma testada e publicada separadamente. Escolhida.
- Tudo de uma vez numa branch. Descartada: migração grande demais e risco
  concentrado.

## 5. Decisões, por bloco

### 5.1 Identificação

- **Apelido do estudo.** Texto de até 100 caracteres, opcional. Aparece depois
  do título na lista e no detalhe, e entra na busca. Os projetos antigos ficam
  vazios.
- **Destroca dos nomes.** Os rótulos atuais estão trocados.
  - O campo hoje chamado "Tipo de pesquisa" (`tipo_pesq`, `TipoPesquisa`) passa a
    se chamar **Classificação institucional**.
  - O campo hoje chamado "Classificação institucional" (`classificacoes`, M2M) passa
    a se chamar **Tipo de pesquisa**.
  - Na tela muda só o rótulo. Renomear os modelos e campos no código fica a
    critério do construtor, desde que a migration preserve os dados.
- **Tipo de pesquisa** (seres humanos). Mantém as 3 opções atuais e aceita
  **uma opção só**, como o formulário já funciona hoje:
  - Pesquisa com seres humanos SEM intervenção;
  - Pesquisa com seres humanos COM intervenção;
  - Pesquisa QUE NÃO ENVOLVE seres humanos.
- **Classificação institucional.** 6 opções:
  - Graduação;
  - Pós-graduação;
  - Pesquisa clínica patrocinada;
  - Pesquisa clínica;
  - Desenvolvimento tecnológico;
  - Outros.
- **Detalhamento da classificação.** Mostra só as opções da classificação
  escolhida e tem o botão de criar. Uma opção criada vale só para a classificação
  em que foi criada.

| Classificação | Detalhamento |
|---|---|
| Graduação | Projeto de graduação – TCC · PIC · PIT |
| Pós-graduação | Especialização lato sensu · Residência · Mestrado · Doutorado · Pós-doutorado |
| Pesquisa clínica patrocinada | *(sem detalhamento; o campo some)* |
| Pesquisa clínica | Pesquisa de iniciativa dos colaboradores · Pesquisa de iniciativa de docentes |
| Desenvolvimento tecnológico | Pesquisa de iniciativa dos colaboradores · Pesquisa de iniciativa de docentes |
| Outros | Outros |

- **Conversão dos projetos existentes.** É feita por migration.

| Valor antigo de `tipo_pesq` | Classificação nova | Detalhamento |
|---|---|---|
| Graduação (IC, PIT, TC) | Graduação | do subtipo da planilha (2022–23), se bater com a lista; senão vazio |
| Pós Graduação latu senso | Pós-graduação | idem (especialização / residência) |
| Pós Graduação strictu senso | Pós-graduação | idem (mestrado / doutorado / pós-doc) |
| Iniciativa de colaboradores | Pesquisa clínica | Pesquisa de iniciativa dos colaboradores |
| Iniciativa de docentes | Pesquisa clínica | Pesquisa de iniciativa de docentes |
| pesquisa clínica patrocinada | Pesquisa clínica patrocinada | — |
| outros | Outros | Outros |

### 5.2 Perguntas-chave

- **Desenvolvimento tecnológico** (sim / não / em dúvida). Já existe. A pergunta-chave,
  a classificação "Desenvolvimento tecnológico" e a metodologia "Desenvolvimento
  tecnológico" são **independentes**, sem regra entre elas.
- **NIS.**
  - A pergunta "Enviar para avaliação pelo Núcleo de Inovação (UGITS/NIS)?
    (Sim / N/A)" aparece só quando o desenvolvimento tecnológico for Sim ou Em
    dúvida.
  - Ao salvar com "Sim", o ELO envia um e-mail ao NIS **uma única vez**, pelo
    servidor de e-mail já usado nos avisos.
  - O e-mail leva: código SIG, título, apelido, classificação, pesquisador
    principal e o e-mail dele, natureza do desenvolvimento (se houver) e data de
    entrada no SIG.
  - O endereço do NIS fica em Ajustes. O envio fica no histórico. Há um botão
    "Reenviar ao NIS".
- **Multicêntrico, papel do HUB, outro HU da rede, parceria HUB/UnB.** Já
  existem, sem mudança de comportamento.
- **Lista de HUs da rede.**
  - Vem pré-carregada com os 42 hospitais das páginas oficiais do HU Brasil, no
    formato "SIGLA – Nome": 6 do Centro-Oeste, 16 do Nordeste, 5 do Norte, 10 do
    Sudeste e 5 do Sul.
  - O HUB-UnB fica fora da seleção.
  - Continua o botão de criar, porque faltam 4 dos 46 hospitais que a página cita.
  - Os nomes já digitados são convertidos para a lista quando a correspondência
    for clara. O resto fica como está.
  - Fontes: gov.br/hubrasil/pt-br/hospitais-universitarios e as subpáginas por
    região.
- **Instituição e especialidade proponente.** Sem mudança. A caixinha "HUB
  proponente" (`HUB_proponente`) **sai**. O valor passa a ser calculado: a
  instituição proponente é HUB/EBSERH.

### 5.3 Metodologia (seção 2 do PDF)

- **Uma metodologia por projeto.** É obrigatória no cadastro novo. Nos projetos
  antigos fica vazia, não trava a edição e aparece como "metodologia não
  informada".
- Cada metodologia abre os campos abaixo. Só são obrigatórios os que o PDF marca
  como obrigatórios.

| Metodologia | Campos |
|---|---|
| Observacional | Desenho do estudo (uma opção da lista do PDF + criar) — obrig. · Direção temporal (prospectivo / retrospectivo / ambispectivo) — obrig. · Fontes dos dados (várias: prontuário eletrônico, questionário, entrevista, amostra biológica, base secundária) — obrig. |
| Ensaio clínico / intervenção | Fase (I, II, III, IV, procedimento, dispositivo, não se aplica) — obrig. · Intervenção testada (lista do PDF + criar, com descrição) — obrig. · Possui registro? sim/não; se sim: base (ReBEC, ClinicalTrials.gov, outra) + número |
| Qualitativo | Técnica de coleta (lista do PDF + criar) |
| Dados secundários / revisão | Natureza (lista do PDF) — obrig. |
| Desenvolvimento tecnológico | Natureza (lista do PDF) — obrig. |
| Ensino, serviço e gestão | Finalidade (lista) · Público (lista) |
| Outra | Texto livre |

### 5.4 Fomento, patrocínio e orçamento

- **Tipo de fomento** vira **seleção múltipla**, e cada tipo marcado tem a sua
  própria **fonte de fomento** (o antigo "provedor"). O modelo `Fomento`, que já
  existe, é o lugar natural para isso. O valor atual de `tipo_fomento` e
  `provedor_fomento` vira o primeiro par de cada projeto.
- **Patrocinado** = tem pelo menos um tipo de fomento diferente de "Próprio
  pesquisador". Só nesse caso aparecem os blocos abaixo.
- **Intermediação por CRO/ARO.** Sim ou não. Se sim: tipo (CRO ou ARO) e
  organização (lista com botão de criar).
- **Formalização de instrumento jurídico.** Sim ou não. Se sim, abre:
  - **Tipo de instrumento:** Contrato de Pesquisa Clínica, Acordo de Parceria para
    PD&I, Convênio de PD&I, Acordo de Cooperação Técnica, ou Outros com botão de
    criar.
  - **Fundação interveniente:** FINATEC, FUNDMED, ou outra com botão de criar.
  - **Contratualização:** data de assinatura, data final da vigência e o número da
    publicação no DOU (texto). Aparece também no bloco Cronograma.
- **Orçamento.** Valores em R$.
  - Campos digitados: valor por paciente, número previsto de participantes, taxas
    para o HUB, ressarcimento estimado para o HUB, DOA para o HUB e DOA para a
    fundação. Os dois DOAs são **em reais**.
  - **Total por inclusões** (calculado) = valor por paciente × número de
    participantes.
  - **Valor global estimado** (calculado) = total por inclusões + taxas +
    ressarcimento + DOA do HUB. O DOA da fundação não entra na soma, seguindo o
    PDF.

### 5.5 Linha de pesquisa e unidades

Sem mudança. A linha é escolhida de uma lista padronizada. As unidades aceitam
várias e têm o botão de criar.

### 5.6 Equipe e pesquisador

- **Função no projeto.** Continua em cada participação. Ganha a opção "Bolsista".
- **Vínculo.**
  - Sai da participação e passa a ser um dado do **pesquisador**, informado na
    página de cadastro dele.
  - Na conversão, cada pesquisador recebe o vínculo da participação mais recente.
  - Mudar o vínculo de alguém muda o que aparece em todos os projetos e
    indicadores dessa pessoa, inclusive os antigos. Isso foi aceito.
- **Lista de vínculos.** É a da seção 3 do PDF. Cada vínculo tem a marcação
  "conta como membro do HU":
  - **Sim:** Servidor HUB; Docente da UnB com atuação no HU; Residente do HUB;
    Profissional do HUB com outro vínculo.
  - **Não:** Docente da UnB sem atuação no HUB; Pós-graduando; Graduando;
    Pesquisador de outra instituição; Voluntário ou outro.
- **Pesquisador.**
  - Ganha **ORCID** (opcional, validado no formato 0000-0000-0000-000X) e o
    **vínculo**.
  - **Mantém** formação, celular e WhatsApp.

### 5.7 Cronograma

- Início e fim da coleta, aprovação institucional, CEP (N/A ou entregue; vazio
  quer dizer pendente) e a data do parecer já existem.
- **Prorrogação.**
  - Ao alterar um fim de coleta que já estava preenchido, o ELO registra a data
    antiga, a nova, quem alterou, quando e o motivo (opcional).
  - O projeto mostra a etiqueta "Prorrogado".
  - Os prazos dos relatórios passam a contar pela data nova.

### 5.8 Pendências com o pesquisador

- Botão "Devolver ao pesquisador", que registra a data de envio e o motivo.
  Depois se registra a data de retorno.
- Um projeto pode ter várias pendências.
- Enquanto houver uma pendência aberta, o projeto mostra "Aguardando
  pesquisador".

### 5.9 Aba Acompanhamento (separada, na edição)

- **Relatórios.**
  - Lista dos relatórios devidos (parcial, anual e final), com o vencimento
    calculado pela regra atual em `projetos/alertas.py`.
  - A equipe registra a data de entrega e uma observação.
  - **Data de corte: 01/03/2027, definida em Ajustes** ("Cobrar relatórios que
    vencem a partir de", campo que já existia na main desde 06/12/2026). Só os
    relatórios que vencem a partir dela geram alerta e contam como pendentes.
    Os anteriores aparecem como "não cobrado".
  - O registro de entrega é o da main (`EntregaRelatorio` por tipo e período),
    na aba Acompanhamento e no aviso da tela de projetos.
  - O alerta deixa de ter a janela de 30 dias: fica aceso até a entrega ser
    registrada.
- **Demandas ao centro de pesquisa.** Seleção múltipla com as 8 opções do PDF e o
  botão de criar.
- **Produtos científicos.**
  - Cada produto é uma linha com tipo (lista de 22 do PDF + criar), título, data
    e link ou DOI opcional.
  - Cada produto tem a situação **esperado** ou **gerado**. Só administradores
    criam um produto como esperado ou mudam a situação. A equipe registra os
    gerados.
  - **Ajustes › Produtos esperados:** os administradores definem quais produtos se
    esperam para cada detalhamento da classificação. Por enquanto a tela é só
    **sugestão**: aparece quando o administrador cadastra os esperados de um
    projeto. Nada é criado automaticamente.
- **Financeiro realizado** (só projetos patrocinados).
  - Cada item é uma lista de lançamentos com data, valor ou quantidade e
    observação: recrutamento (pacientes incluídos), aquisições e equipamentos
    (com o item), ressarcimentos, resíduos e rendimentos devolvidos, e valor
    captado por GRU.
  - Os totais são calculados a partir dos lançamentos.

### 5.10 Histórico (trilha de eventos)

- Aba "Histórico" em cada projeto. Registra cada campo alterado, com o valor
  antigo e o novo, quem alterou e quando.
- Registra também os eventos: envio ao NIS, prorrogação, pendência aberta e
  fechada, entrega de relatório e parecer registrado.
- Quem pode ver o projeto pode ver o histórico.
- Os projetos antigos começam com o histórico vazio.

### 5.11 Indicadores

Visões: ano, trimestre, bimestre e acumulado.

| Indicador | Origem |
|---|---|
| Aprovação institucional | data da aprovação institucional |
| Pesquisas em andamento | aprovado e com fim da coleta ainda não passado (ou vazio) |
| Tipo de pesquisa / Classificação institucional / Metodologia / Linhas | os campos de mesmo nome |
| Desenvolvimento tecnológico / Multicêntrico / HUB com outro HU | as perguntas-chave |
| Integração HU e universidade | parceria HUB/UnB + vínculos que contam como membro do HU |
| Tipo de fomento | cada tipo marcado conta |
| Pesquisadores ativos | pessoas em projetos em andamento |
| Características dos pesquisadores | formação × vínculo |
| Produtos gerados | produtos com situação "gerado", por tipo |
| Tempo por etapa | diferença entre datas vizinhas: entrada SIG → liberação → aprovação institucional → parecer CEP → assinatura do instrumento |
| Tempo total até o parecer de ética | da entrada no SIG ao parecer do CEP |
| Tempo líquido institucional | da **liberação para análise** à **aprovação institucional**, menos os dias de pendência com o pesquisador nesse intervalo |
| Orçamento total estimado | soma dos valores globais estimados |
| Recursos estimados a captar / diferença | estimado × (GRU + aquisições lançadas) |
| Pareceres entregues / pendentes | CEP |
| Relatórios no prazo / em atraso | entregas registradas; pendentes a partir da data de corte de Ajustes |

### 5.12 Notificações

- Os alertas de CEP e de relatório continuam. O de relatório passa a ser
  apagado pela entrega registrada.
- O e-mail ao NIS está descrito em 5.2.

## 6. Fases de entrega

1. Destroca de nomes, classificação e detalhamento, apelido, metodologia e a
   conversão dos projetos.
2. Perguntas-chave com NIS, lista de HUs, fomento múltiplo, patrocínio, CRO/ARO,
   instrumento e contratualização, orçamento, e a retirada de `HUB_proponente`.
3. Pesquisador: vínculo na pessoa, lista de vínculos, ORCID e função
   "Bolsista".
4. Acompanhamento (relatórios, demandas, produtos, financeiro realizado),
   pendências, prorrogação e histórico.
5. Indicadores novos e ajustes dos alertas.

Cada fase atualiza também o painel e a importação, quando eles leem o campo
alterado.

## 7. Decisões deixadas ao construtor (marcadas como sugestão minha)

- Nomes de modelos e campos, e se os modelos de domínio atuais serão renomeados
  ou não.
- Valores antigos de subtipo ou de hospital que não batem com as listas novas
  são mantidos como estão e mostrados como "valor antigo" até alguém corrigir.
- O detalhamento é obrigatório quando a classificação tiver opções, exceto nos
  projetos antigos.
- A lista de organizações CRO/ARO e a de fundações são do mesmo tipo de cadastro
  das outras listas (tabela simples com botão de criar).
- Como o histórico é gravado (sinais do Django ou no `save` dos formulários),
  contanto que nenhuma alteração feita pela tela fique sem registro.
- Valores em `DecimalField` com 2 casas decimais, exibidos no formato brasileiro.

## 8. Pendências externas

- Endereço de e-mail do NIS: a equipe informa em Ajustes.
- Os 4 HUs da rede que faltam: entram pelo botão de criar quando a lista
  oficial chegar.
- A tabela de "Perfis" do PDF está em branco. Os acessos continuam como hoje,
  por página.
