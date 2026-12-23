# Criar uma rota

Uma rota nova é uma view, uma linha em `urls.py` e o registro dela em dois lugares que os testes conferem: a área de acesso e o catálogo de rotas. Sem esses dois registros, a suíte falha.

O exemplo cria uma tela fictícia de leitura, `/projetos/resumo/`, na área Projetos. Os comandos rodam na pasta `elo/` com `DJANGO_SETTINGS_MODULE=elo.settings_localtest`, como em [Testes](../testes.md#como-rodar).

## 1. Escreva a view

Em `elo/projetos/views.py`:

```python
@login_required
def resumo_projetos(request):
    """Tela de leitura com o total de projetos."""
    return render(request, 'projetos/resumo.html', {'total': Projeto.objects.count()})
```

- Toda view leva `@login_required`.
- Ação que só grava (salvar, remover) leva também `@require_POST`, de `django.views.decorators.http`. Sem ele, um GET (abrir o link) executa a ação e passa pelo controle de acesso como leitura: é o bug conhecido das três remoções em [Testes](../testes.md#bugs-encontrados).
- Endpoint AJAX responde `JsonResponse` e só aceita POST com o cabeçalho `X-Requested-With: XMLHttpRequest`, como os `criar_*_ajax`.

E o template `elo/projetos/templates/projetos/resumo.html`:

```django
{% extends "base.html" %}
{% block title %}Resumo - ELO{% endblock %}
{% block content %}<h2>Resumo</h2><p>{{ total }} projetos cadastrados.</p>{% endblock %}
```

## 2. Registre a URL

Em `elo/projetos/urls.py`, com um `name` único no sistema:

```python
path('resumo/', views.resumo_projetos, name='resumo_projetos'),
```

## 3. Ponha a rota numa área

Em `elo/contas/acesso.py`, no dicionário `URL_AREA`:

```python
'resumo_projetos': AREA_PROJETOS,
```

- Tela de criação ou edição, que só deve abrir para quem pode editar: inclua o nome também em `URLS_SEMPRE_EDITAR`.
- Rota que não deve passar pelo controle por área (raro: login, logout, a tela Acessos): não ponha em `URL_AREA` e inclua o nome em `ROTAS_LIVRES`, em `elo/tests/apoio.py`, com um comentário dizendo por quê.
- Área nova: inclua em `AREAS`, `AREA_URL` e no menu de `templates/base.html`, e diga no PR que o superusuário precisa liberá-la na tela Acessos.

## 4. Ponha a rota no catálogo dos testes

Em `elo/tests/apoio.py`, no dicionário `CATALOGO`: os argumentos da URL (a partir do cenário de `montar_cenario()`) e o status que o superusuário recebe num GET.

```python
'resumo_projetos': (lambda c: [], 200),
```

Para uma rota com o projeto na URL, use `P` (`lambda c: [c.projeto.pk]`). Para uma ação só POST, o status esperado é `405`.

Com isso, `tests/test_controle_acesso.py` passa a testar a rota sozinho: visitante sem login, conta sem `is_staff`, conta sem acesso, conta só com "ver" e superusuário.

## 5. Teste o comportamento

Os testes de acesso não conferem o que a tela faz. Escreva isso em `elo/tests/projetos/test_endpoints.py`:

```python
class ResumoTests(TestCase):
    def test_mostra_o_total(self):
        montar_cenario()
        self.client.force_login(criar_staff(nivel=acesso.NIVEL_VER))
        resposta = self.client.get(reverse('resumo_projetos'))
        self.assertContains(resposta, '2 projetos cadastrados')
```

Para uma ação, teste o caminho feliz (grava e redireciona), dados inválidos (não grava e mostra a mensagem), item inexistente (404) e item de outro projeto (404).

## 6. Rode os testes e gere a referência

```bash
python manage.py test tests.test_controle_acesso tests.projetos.test_endpoints
```

Na raiz do repositório:

```bash
python scripts/gerar_referencia_docs.py
```

**Como conferir:** os testes terminam em `OK` (as falhas esperadas são as dos bugs conhecidos) e a rota aparece em [Rotas e permissões](../../referencia/rotas.md) com a área e o nível certos.

## Opcional: nome legível na auditoria

O Registro de ações grava todo POST. Para aparecer uma frase em vez do `url_name`, inclua a rota em `ACOES_LEGIVEIS`, em `elo/contas/middleware.py`:

```python
'salvar_resumo': 'Salvou o resumo',
```

## Problemas comuns

`AssertionError: Items in the first set but not the second: 'resumo_projetos'` em `test_toda_rota_do_sistema_esta_no_catalogo`
:   Falta a entrada no `CATALOGO` (passo 4).

A mesma mensagem em `test_toda_rota_tem_area_de_acesso_ou_e_livre_de_proposito`
:   Falta o nome em `URL_AREA` (passo 3), ou em `ROTAS_LIVRES` se a rota for livre de propósito.

`SuperusuarioTests.test_get_em_toda_rota` falha com outro status
:   O status do `CATALOGO` não é o que a view devolve num GET. Uma ação com `@require_POST` devolve 405. Uma que redireciona devolve 302.

`NoReverseMatch`
:   O `name` da URL está diferente do usado em `reverse()`, no `CATALOGO` ou em `URL_AREA`.
