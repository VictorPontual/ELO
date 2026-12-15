# Testes automatizados

Os testes do ELO ficam todos em `elo/tests/`, separados por app. Rodam no contêiner `web`
com um banco SQLite descartável, então não mexem no Postgres do projeto.

## Como rodar

Na raiz do repositório:

```bash
docker compose run -T --rm --no-deps --user "$(id -u):$(id -g)" \
  -v "$PWD/elo":/app/elo -e DJANGO_SETTINGS_MODULE=elo.settings_localtest \
  web python manage.py test tests
```

- `-v "$PWD/elo":/app/elo` usa o código da máquina, sem precisar refazer a imagem.
- `elo.settings_localtest` troca o banco por SQLite e desliga o que exige HTTPS.
- `--no-deps` dispensa o contêiner `db`.

Para rodar só uma parte, troque `tests` pelo caminho do módulo:

```bash
... web python manage.py test tests.projetos                       # uma app
... web python manage.py test tests.projetos.test_endpoints        # um arquivo
... web python manage.py test tests.projetos.test_endpoints.AjaxTests   # uma classe
```

O resultado esperado hoje é `OK (expected failures=5)`. As cinco falhas esperadas são bugs
conhecidos, descritos mais abaixo.

## Cobertura

O `coverage` mede quais linhas do código os testes executam. Ele fica em
`requirements-dev.txt`, fora da imagem de produção, e é instalado no próprio contêiner a
cada execução:

```bash
docker compose run -T --rm --no-deps --user "$(id -u):$(id -g)" \
  -v "$PWD/elo":/app/elo -v "$PWD/requirements-dev.txt":/app/requirements-dev.txt \
  -e DJANGO_SETTINGS_MODULE=elo.settings_localtest -e HOME=/tmp \
  web sh -c 'pip install -q --user -r /app/requirements-dev.txt \
    && python -m coverage run manage.py test tests \
    && python -m coverage report'
```

Para ver linha a linha no navegador, troque `coverage report` por `coverage html` e abra
`elo/htmlcov/index.html`. A configuração fica em `elo/.coveragerc`: as migrations, os
settings e os próprios testes ficam fora da conta.

Em 15/12/2026 a cobertura era:

| | Só os testes de regra | Com os testes de endpoint |
|---|---|---|
| Total | 78% | 89% |
| `projetos/views.py` | 50% | 88% |
| `contas/views.py` | 70% | 95% |
| `contas/middleware.py` | 55% | 84% |
| `projetos/views_acompanhamento.py` | 77% | 88% |

## Organização

```
elo/tests/
  apoio.py                  usuários por perfil, cenário de dados e catálogo de rotas
  test_controle_acesso.py   login e permissão em todas as rotas
  contas/
    test_unitarios.py       formulário do pesquisador (vínculo, ORCID)
    test_endpoints.py       login, logout, sessão única, pesquisadores, registro de ações, acessos
  dashboard/
    test_unitarios.py       cálculo dos indicadores, retratos, leitura do banco
    test_endpoints.py       as cinco telas, filtros por querystring, retratos antigos
  projetos/
    test_unitarios.py       alertas, classificação, metodologia, fomento, NIS, histórico, migrations
    test_endpoints.py       lista, cadastro, edição, vínculos, avisos, ajustes, e-mails,
                            aba Acompanhamento e AJAX
```

Os arquivos `test_unitarios.py` são os antigos `tests.py` de cada app, movidos sem mudar o
conteúdo (só os imports). Alguns desses testes também fazem requisições às telas. O nome
indica o foco principal: regra de negócio.

### `apoio.py`

- **Usuários**: `criar_superusuario()`, `criar_comum()` (sem `is_staff`) e
  `criar_staff(nivel=...)`, uma conta administrativa com o mesmo nível (`'ver'` ou
  `'editar'`) em todas as áreas da tela de acessos.
- **Cenário**: `montar_cenario()` cria o projeto `P-1` com um item de cada tipo que as rotas
  recebem na URL (participação, unidade, hospital, produto, lançamento, pendência, entrega de
  relatório), mais um segundo projeto `P-2`, que serve para testar o acesso a um item de
  outro projeto. Todos os dados são fictícios.
- **Catálogo de rotas**: `CATALOGO` lista cada `url_name` do sistema com os argumentos da URL
  e o status que o superusuário recebe num GET. O `test_controle_acesso.py` percorre esse
  catálogo para testar login e permissões em todas as rotas de uma vez.

### Ao criar uma rota nova

Dois testes falham até que ela seja registrada:

1. `CatalogoTests.test_toda_rota_do_sistema_esta_no_catalogo` pede uma entrada no `CATALOGO`
   de `tests/apoio.py`.
2. `CatalogoTests.test_toda_rota_tem_area_de_acesso_ou_e_livre_de_proposito` pede o
   `url_name` em `URL_AREA` de `contas/acesso.py`. Se a rota não deve passar pelo controle
   por página, ela vai em `ROTAS_LIVRES`, no `apoio.py`.

Com isso, a rota nova já passa pelos testes de visitante sem login, conta sem `is_staff`,
conta sem acesso, conta só de leitura e superusuário.

## O que os testes de endpoint verificam

**Controle de acesso** (`test_controle_acesso.py`), para cada rota do catálogo:

| Quem | Resultado esperado |
|---|---|
| Visitante sem login | termina na tela de login, em GET e em POST |
| Conta sem `is_staff` | é deslogada e vai para o login (hoje dá erro 500, ver bugs) |
| Conta administrativa sem nenhuma área | é deslogada nas rotas controladas |
| Conta sem a área pedida | vai para a primeira área que pode ver |
| Conta com "ver" | abre as telas de leitura, não abre telas de edição, nenhum POST passa |
| Superusuário | recebe o status do catálogo em GET (200 nas telas, 405 nas ações só POST) |

**Por rota** (`*/test_endpoints.py`): o caminho feliz (grava, registra no histórico,
redireciona para o lugar certo), dados inválidos (não grava e mostra a mensagem), item
inexistente (404), item de outro projeto (404) e, nos AJAX, os códigos 200, 400, 404 e 405
e a resposta JSON. E-mails usam a caixa de saída de teste do Django: nada é enviado de
verdade.

## Bugs encontrados

Cada bug tem um teste marcado com `@unittest.expectedFailure`, que descreve o comportamento
correto e falha enquanto o bug existir. Quando o bug for corrigido, o teste passa e a
execução acusa `unexpected success` (e sai como `FAILED`): aí é só tirar o decorador.

1. **Remoção por GET** (`RemocaoPorGetTests`, 2 testes). `remover_pesquisador`,
   `remover_unidade` e `remover_hospital` não têm `@require_POST`. As telas usam formulário
   POST, mas abrir o link da URL também apaga. Como o controle de acesso só barra escrita em
   POST, uma conta com acesso só de "ver" consegue apagar a equipe, as unidades e os hospitais
   de um projeto. Correção: `@require_POST` nas três views.
2. **Conta sem `is_staff` logada dá erro 500** (`ContaSemStaffTests`). O
   `AdminOnlyAccessMiddleware` chama `messages.error()`, mas o `MessageMiddleware` vem depois
   dele na lista `MIDDLEWARE` de `elo/settings.py`. Acontece quando alguém perde o `is_staff`
   com a sessão aberta. O mesmo vale para o `SessaoUnicaMiddleware`, embora esse caminho
   quase não seja alcançado com sessões no banco. Correção: subir o `MessageMiddleware` para
   antes dos middlewares de `contas`.
3. **Redirecionamento externo na cobrança** (`CobrancaTests.test_next_externo_nao_e_seguido`).
   `enviar_cobranca_alerta` redireciona para o campo `next` sem conferir o domínio. As
   entregas de relatório já conferem com `_voltar()` em `projetos/views.py`. Correção: usar a
   mesma checagem.
4. **`?detalhamento=abc` em Produtos esperados dá erro 500**
   (`AjustesTests.test_produtos_esperados_com_detalhamento_nao_numerico`). Um valor não
   numérico gera `ValueError` em vez de 404. É menor, só acontece com a URL digitada à mão.

Há ainda um comportamento a decidir, registrado como está hoje em
`StaffSoVerTests.test_registro_de_acoes_liberado_para_ver_ainda_exige_superusuario`: a tela
de acessos permite dar "ver" no Registro de Ações a uma conta comum, mas a view só aceita
superusuário. Ou a tela não deveria oferecer essa área, ou a view deveria aceitar quem tem o
acesso.

## O que ainda falta

- **Comandos de manutenção**: `aplicar_carga`, `atualizar_indicadores` e `enviar_avisos`
  estão com 0% de cobertura.
- **`projetos/notificacoes.py`** (60%): o aviso periódico ao líder e o envio por WhatsApp não
  são testados.
- **Testes unitários** dos pontos que a cobertura mostra descobertos em `forms.py`,
  `indicadores.py` e `models.py`.
- As linhas não cobertas em `projetos/views.py` são, em sua maioria, as checagens
  `if not (request.user.is_staff ...)` dentro das views. Os middlewares barram antes, então
  essas linhas só seriam alcançadas se o middleware fosse removido.
