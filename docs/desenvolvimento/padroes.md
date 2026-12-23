# Padrões de código e de interface

Convenções que o código já segue. Siga-as numa mudança nova, para quem vier depois achar tudo no mesmo lugar.

## Idioma

- **Português** em nomes de models, campos, funções, variáveis, mensagens, comentários, docstrings, commits e documentação: `Projeto`, `calcular_alertas`, `prazo_cep_meses`.
- Inglês só onde o Django ou a biblioteca exigem (`Meta`, `save`, `get_queryset`) e em siglas já consagradas.
- Textos na tela com acentos e com a grafia de quem usa: "Ver e editar", "Registro de Ações".

## Python e Django

- **Uma regra, um lugar.** Regras de negócio ficam em módulos próprios, sem depender de request: `projetos/alertas.py`, `projetos/classificacao.py`, `dashboard/indicadores.py`. As views só juntam as peças. Assim a regra é testada sem subir telas.
- **Módulos sem Django quando possível.** `classificacao.py` e `hospitais_rede.py` não importam o Django, porque são usados também pela carga da planilha e por migrations.
- **Views em funções**, com `@login_required` (as exceções são as telas de login e de cadastro de pesquisador, em classes). Ações que só gravam usam `@require_POST`, menos as três remoções do bug conhecido em [Testes](testes.md#bugs-encontrados). Respostas AJAX são `JsonResponse`, só para POST com o cabeçalho `X-Requested-With: XMLHttpRequest`.
- **Mensagens ao usuário** com `django.contrib.messages` (`messages.success`, `messages.error`), depois de um `redirect`.
- **Formulários** em `forms.py`. O cadastro e a edição de projeto compartilham a mesma base.
- **Listas de domínio** com botão de criar herdam de `_ListaDeDominio` (o nome é a chave) e têm os valores iniciais em `forms.py`, criados quando faltam e nunca apagados. Ver [Listas de domínio](../referencia/listas.md).
- **Configurações globais** são models de um registro só (`ConfiguracaoAviso`, `ConfiguracaoAlertas`): `save()` fixa `pk = 1` e `carregar()` devolve o registro, criando se faltar.
- **Imports no topo**, menos quando evitam import circular entre `contas` e `projetos` (ver [Arquitetura](../arquitetura/index.md#dependencias-entre-as-apps)).
- **Configuração por variável de ambiente**, lida em `settings.py` com `os.environ.get` e listada no `.env.example`. Ver [Variáveis de ambiente](../primeiros-passos/variaveis.md).
- **Datas:** o banco guarda em UTC. Para "hoje", use `timezone.localdate()`, que respeita `America/Sao_Paulo`.
- **Sem dados reais** no código, nos testes e nas migrations: nomes, e-mails e projetos de exemplo são fictícios (`exemplo.org`, `P-1`).
- Não há formatador nem linter configurado. Mantenha o estilo do arquivo: 4 espaços e aspas simples. Linhas passam de 100 caracteres em alguns pontos; evite piorar.

## Banco e migrations

- Uma migration por mudança, com nome que diga o que faz (`0039_semear_acompanhamento`).
- Migrations de dados com `RunPython` usam `apps.get_model`, nunca o model importado, e têm a volta (`RunPython.noop` quando não há o que desfazer).
- O passo a passo está no [guia de migration](guias/migration.md).

## Templates e interface

- Toda página estende `templates/base.html` e preenche os blocos `title`, `content`, `extra_css` e `extra_js`.
- Templates de cada app ficam em `<app>/templates/<app>/`. Pedaços incluídos por outras páginas começam com `_` (`_campos_projeto.html`, `_modais_projeto.html`).
- CSS e JS de cada app em `<app>/static/<app>/css/` e `<app>/static/<app>/js/`, um arquivo por tela ou componente. O comum fica em `elo/static/`.
- JavaScript sem framework e sem build: arquivos `.js` simples, carregados no bloco `extra_js`.
- Dados para gráficos vão do Python ao JavaScript com o filtro `json_script`, nunca montados à mão no template.
- Os gráficos do painel usam o Chart.js, e a montagem de cada gráfico fica em `dashboard/static/dashboard/js/dashboard.js`.
- O menu (`base.html`) mostra cada área só para quem pode vê-la, pela variável `areas_visiveis` do context processor `contas.context_processors.navegacao_acesso`.
- Bloco do painel sem dado preenchido fica escondido, em vez de mostrar zero. Ver `_tem_dado` em `dashboard/views.py`.

## Testes

- Todos em `elo/tests/<app>/`: `test_unitarios.py` para regras e `test_endpoints.py` para rotas.
- Use os auxiliares de `elo/tests/apoio.py` (usuários por perfil, cenário, catálogo de rotas).
- Bug conhecido e ainda não corrigido vira teste com `@unittest.expectedFailure`, que descreve o comportamento certo.
- Nenhum teste acessa a rede: e-mail usa a caixa de saída do Django e o WhatsApp é substituído por mock.

Detalhes em [Testes](testes.md).

## Documentação

- Toda mudança de comportamento atualiza a página correspondente deste site no mesmo PR.
- Exemplos com valores fictícios: domínios `.example`, IPs `192.0.2.x`.
- Diagramas em Mermaid, dentro do Markdown.
- Ver [Como editar a documentação](documentacao.md).
