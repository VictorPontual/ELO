# Projetos

Tudo o que se faz com um projeto: cadastrar, encontrar, editar, acompanhar e consultar o que mudou. Para fazer qualquer mudança, você precisa de "Ver e editar" na área Projetos. As regras de cada campo estão em [Cadastro de projeto](../regras/cadastro-de-projeto.md).

## A lista de projetos

No menu, **Projetos**.

![Lista de projetos com os alertas no alto](img/lista-projetos.png)

- No alto ficam os dois quadros de alertas, **Parecer do CEP pendente** e **Relatório pendente**, com o número de projetos em cada um. Como agir sobre eles está em [Alertas, cobranças e avisos](alertas-e-avisos.md).
- Abaixo, a busca, os filtros e a tabela com todos os projetos.
- Na coluna **Alerta**, ⚠️ indica parecer do CEP pendente e 📄 indica relatório pendente.
- Etiquetas ao lado do título: **Prorrogado** (o fim da coleta foi alterado), **Aguardando pesquisador** (há uma devolução em aberto) e **metodologia não informada**.

## Encontrar um projeto

1. Na caixa **Buscar**, digite parte do título, do apelido, do nome do pesquisador principal ou da classificação. A tabela filtra enquanto você digita.
2. Para filtrar por outro campo, clique em **Filtros**, escolha o **Campo** e o **Valor** e clique em **Aplicar filtro**.

![Filtro por classificação aplicado e o painel de filtros aberto](img/filtros.png)

Os filtros se somam: cada um aplicado vira uma etiqueta abaixo da busca. Para tirar um filtro, clique no ✕ da etiqueta.

**Como conferir:** ao lado de **Filtros**, o contador mostra quantos projetos aparecem, por exemplo "21 de 120 projeto(s)".

Os filtros valem só enquanto a página está aberta: ao sair da lista, eles se perdem.

## Ver os dados de um projeto

Na linha do projeto, clique no botão **+** da coluna **Ações**. Abre uma janela com todos os dados do projeto, só para leitura.

![Janela de detalhes de um projeto](img/detalhes-projeto.png)

Para mudar algo, clique em **Editar**, no alto da janela.

## Cadastrar um projeto

1. Na lista de projetos, clique em **+ Novo Projeto**.
2. Preencha os campos. São obrigatórios o **SIG ID do Projeto**, o **Título do Projeto** e a **Metodologia** (com os campos que ela pede, marcados com *).
3. O **SIG ID do Projeto** é o código do projeto no SIG e identifica o projeto no ELO: um código repetido é recusado. Confira antes de salvar: depois ele não pode ser corrigido, e não há botão para apagar o projeto.
4. Clique em **Cadastrar Projeto**, no fim da página.

![Início do formulário de cadastro](img/cadastro-projeto.png)

**Como conferir:** a lista de projetos abre com a mensagem "Projeto cadastrado com sucesso!", e o projeto aparece na busca.

Junto com a mensagem de sucesso aparece também "Projeto criado, mas você não possui um perfil de pesquisador.". Pode ignorar: o projeto foi salvo ([#41](https://github.com/VictorPontual/ELO/issues/41)). Em seguida, edite o projeto e inclua o **pesquisador principal**, como em [Incluir pessoas na equipe](#incluir-pessoas-na-equipe). Sem ele, o projeto não recebe avisos nem cobranças.

Se esse aviso **não** aparecer, a sua conta tem um cadastro de pesquisador e o ELO incluiu você como pesquisador principal. Edite o projeto, tire você da equipe e inclua a pessoa certa.

Se o projeto foi marcado para avaliação do Núcleo de Inovação, o ELO envia o aviso ao NIS ao salvar e mostra o resultado no alto da tela.

## Editar um projeto

1. Encontre o projeto na lista, clique em **+** e depois em **Editar**.
2. A edição tem quatro abas: **Detalhes do Projeto**, **Acompanhamento**, **Histórico** e **Avisos**.
3. Na aba **Detalhes do Projeto**, mude o que precisar e clique em **Salvar Alterações**, no fim da página.

![Edição de projeto com as quatro abas](img/editar-projeto.png)

**Como conferir:** a mensagem "Projeto atualizado com sucesso!" aparece no alto, e a aba **Histórico** mostra cada campo alterado, com o valor antigo e o novo.

**Para desfazer:** edite de novo e volte o valor anterior, que está no **Histórico**.

### Prorrogar a coleta

Quando o **Fim da Coleta**, já preenchido, é alterado, aparece o campo **Motivo da prorrogação (opcional)**. Preencha o motivo e salve.

O ELO guarda a data antiga, a nova, quem alterou e quando. O projeto ganha a etiqueta **Prorrogado** na lista, e os prazos dos relatórios passam a contar pela data nova.

### Incluir pessoas na equipe

Na aba **Detalhes do Projeto**, bloco **Pesquisadores do Projeto**:

1. Em **Adicionar Pesquisador**, escolha a pessoa e a **Função no projeto**. O pesquisador principal é quem recebe avisos e cobranças. Sem ele, ninguém da equipe recebe.
2. Clique em **+ Adicionar Pesquisador**.

A pessoa precisa estar cadastrada antes (ver [Pesquisadores](pesquisadores.md)).

**Para desfazer:** clique no ✕ da linha da pessoa e confirme. A saída fica no histórico do projeto.

As **Unidades Organizacionais** e os **Hospitais Parceiros** funcionam do mesmo jeito, nos blocos seguintes.

Os botões **+ Nova...** ao lado de alguns campos criam uma opção nova na lista (uma especialidade, uma instituição, uma função). A opção fica disponível para todos os projetos e não pode ser apagada pelas telas (só por quem tem acesso ao servidor): confira se ela já não existe com outro nome antes de criar.

## Acompanhar um projeto

Aba **Acompanhamento** da edição do projeto. Cada bloco tem o seu botão de salvar.

![Aba Acompanhamento](img/acompanhamento.png)

### Devolver ao pesquisador

Quando o projeto volta ao pesquisador para correção:

1. Em **Pendências com o pesquisador**, informe a data em **Devolvido em** e o que precisa ser corrigido.
2. Clique em **Devolver ao pesquisador**.

O projeto passa a mostrar **Aguardando pesquisador** na lista. Quando o pesquisador responder:

1. Informe a data em **Retornou em**.
2. Clique em **Registrar retorno**.

Só cabe uma devolução aberta por vez. A tabela abaixo do bloco mostra todas as devoluções e os dias parados, em dias corridos. O "tempo líquido institucional" do painel desconta em dias úteis, e só os que caem entre a liberação para análise e a aprovação.

### Relatórios

Ver [Relatórios](relatorios.md).

### Demandas ao centro de pesquisa

Marque as demandas do projeto e clique em **Salvar demandas**.

### Produtos científicos

1. Escolha o **Tipo de produto**, informe o título, a data e o link ou DOI, se houver, e a **Situação**: esperado ou gerado.
2. Clique em **+ Incluir produto**.

Quando um produto esperado for entregue, clique em **Marcar como gerado** na linha dele. Se houver sugestões de produtos para o detalhamento do projeto (definidas em Ajustes), elas aparecem como botões "+ _tipo_ como esperado".

### Financeiro realizado

Só aparece para projetos patrocinados. Escolha a **Categoria**, a data e o valor (no recrutamento, o número de pacientes incluídos) e clique em **+ Incluir lançamento**. As categorias são: recrutamento realizado, aquisições e equipamentos, ressarcimentos realizados, resíduos e rendimentos devolvidos ao HUB, e valor captado pelo HUB (GRU). Os totais são somados sozinhos.

**Para desfazer** um produto ou lançamento: clique no ✕ da linha e confirme.

## Consultar o histórico

Aba **Histórico** da edição do projeto.

![Aba Histórico](img/historico.png)

Cada linha mostra quando, quem, o que mudou e o detalhe: campos alterados (valor antigo → novo), entregas de relatório, devoluções, prorrogações, envio ao NIS e mudanças na equipe. O histórico só começa a partir do uso do ELO: projetos que vieram da planilha começam vazios.

## Apagar um projeto

Não há botão para apagar um projeto. Se for preciso, peça a quem administra o ELO. Um projeto cancelado ou arquivado ainda não tem como ser marcado ([#15](https://github.com/VictorPontual/ELO/issues/15)).
