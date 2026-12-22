# Referência

Páginas geradas a partir do código por `scripts/gerar_referencia_docs.py`. Elas mudam junto com o código, e o workflow da documentação falha se ficarem velhas. Como gerar: [Como editar a documentação › Referência gerada do código](../desenvolvimento/documentacao.md#referencia-gerada-do-codigo).

| Página | O que tem | De onde vem |
|---|---|---|
| [Modelo de dados](modelo-de-dados.md) | diagrama ER por app e cada campo de cada model | `_meta` dos models de `contas`, `projetos` e `dashboard` |
| [Rotas e permissões](rotas.md) | cada rota com a view, a área, o nível exigido e o status esperado nos testes, e a matriz de permissões por área | `urls.py`, `contas/acesso.py` e o `CATALOGO` de `elo/tests/apoio.py` |
| [Variáveis de ambiente](variaveis.md) | finalidade, padrão no código e obrigatoriedade de cada variável | `.env.example`, `elo/elo/settings.py` e `docker-compose.yml` |
| [Listas de domínio](listas.md) | classificação institucional e detalhamento, e os valores iniciais de cada lista | `projetos/classificacao.py`, `projetos/forms.py` e `projetos/acompanhamento.py` |

Não edite esses arquivos à mão: a próxima geração desfaz a edição. Para mudar o texto, mude o script.
