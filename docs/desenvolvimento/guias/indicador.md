# Criar um indicador

Os indicadores do painel são funções puras em `elo/dashboard/indicadores.py`: recebem a lista de projetos no formato de `contrato.py` e devolvem números ou séries. Elas não acessam o banco. O caminho completo dos dados está em [Fluxos › Dados do painel](../../arquitetura/fluxos.md#dados-do-painel-e-retratos).

O exemplo cria um cartão fictício no Painel, "Patrocinadas", com o número de projetos aprovados no ano com fomento patrocinado. Os comandos rodam na pasta `elo/` com `DJANGO_SETTINGS_MODULE=elo.settings_localtest`, como em [Testes](../testes.md#como-rodar).

## 1. O dado já está no contrato?

Abra `elo/dashboard/contrato.py` e procure o campo de que o indicador precisa. No exemplo, `DadosProjeto.patrocinado` já existe: vá para o passo 2.

Se o dado ainda não está lá:

1. **Contrato:** acrescente o campo à dataclass, **sempre com valor padrão** (`= False`, `= ''`, `field(default_factory=list)`). Retratos antigos não têm o campo e abrem com esse padrão.
2. **Leitura do banco:** preencha o campo em `elo/dashboard/dados_banco.py` (função `_projeto`, para projetos). Se ele vem de uma tabela relacionada, inclua-a no `prefetch_related` da função `_projetos`, para não fazer uma consulta por projeto.
3. **Retratos:** para renomear um campo, registre o nome antigo em `CAMPOS_RENOMEADOS`, senão os retratos antigos perdem o valor. Aumente `VERSAO` em `elo/dashboard/retratos.py`, com uma linha de comentário dizendo o que mudou. Se o campo for data ou decimal, inclua o nome em `CAMPOS_DATA` ou `CAMPOS_DECIMAL`, para ele voltar do JSON com o tipo certo.
4. **Dado que ninguém preencheu ainda:** esconda o bloco enquanto não houver dado, como faz `_tem_dado` em `elo/dashboard/views.py`.
5. Se o dado também não existe no cadastro, é preciso criar o campo no model antes: [Criar uma migration](migration.md).

## 2. Escreva o cálculo

Em `elo/dashboard/indicadores.py`, dentro de `painel()`:

```python
return {
    # ... os que já existem
    'patrocinadas': sum(1 for p in aprovados_ano if p.patrocinado),
}
```

Para um cálculo maior, escreva uma função própria com docstring dizendo a regra (o que entra, o que fica de fora e por quê) e chame-a de `painel()` ou de outra função de tela (`mais_indicadores`, `tempo_entre_marcos`, `financeiro`). Use os auxiliares que já existem: `aprovados`, `em_andamento`, `contar`, `serie`, `par_sim_nao`, `mediana`, `percentil`, `dias_uteis`.

## 3. Teste o cálculo

Em `elo/tests/dashboard/test_unitarios.py`, na classe `PainelTests`, que monta projetos fictícios com `_projeto(...)` e não usa banco (`SimpleTestCase`):

```python
def test_patrocinadas(self):
    self.projetos[0].patrocinado = True
    self.assertEqual(ind.painel(self.projetos, 2026, HOJE)['patrocinadas'], 1)
```

Teste também os casos de borda da regra: projeto sem data, fora do ano, sem o dado preenchido.

```bash
python manage.py test tests.dashboard
```

## 4. Mostre na tela

No template da tela (no exemplo, `elo/dashboard/templates/dashboard/dashboard.html`), um cartão igual aos vizinhos:

```django
<article class="kpi-card accent-slate">
    <p class="kpi-label">Patrocinadas</p>
    <h3>{{ kpis.patrocinadas }}</h3>
    <p class="kpi-footnote">entre as aprovadas em {{ ano_selecionado }}</p>
</article>
```

Para um gráfico, devolva a série no dicionário `charts` da view: ele vai ao navegador pelo `json_script` de `_base.html`, e o desenho fica em `elo/dashboard/static/dashboard/js/dashboard.js`.

## 5. Documente a regra

A fórmula de cada indicador fica em Regras de negócio. Descreva a nova lá no mesmo PR: o que conta, de que campo vem e o que fica de fora. Peça à **UGPesq** para validar a regra antes do merge.

**Como conferir:** os testes passam, e no ambiente local o cartão aparece em <http://localhost:8000/dashboard/> com o valor esperado para os dados cadastrados. Abra um retrato antigo pelo seletor e confira se a tela continua abrindo.

**Para desfazer:** um indicador que só calcula não deixa nada no banco: basta reverter o commit. Se você mudou o contrato, os retratos gravados com a versão nova continuam abrindo depois da reversão, porque campos a mais são ignorados.
