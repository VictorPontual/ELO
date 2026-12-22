# Criar uma migration

Quando um model muda (campo novo, campo removido, tabela nova), o Django precisa de uma migration para levar a mudança ao banco. No servidor, as migrations rodam sozinhas a cada subida do contêiner (`migrate --noinput` no `docker-compose.yml`). Por isso, uma migration errada chega ao banco institucional assim que a versão é instalada.

Os comandos abaixo rodam na pasta `elo/`, com o [ambiente local](../../primeiros-passos/ambiente-local.md) de pé. Com Docker, ponha `docker compose -f docker-compose.dev.yml exec web` antes de cada `python manage.py` e rode da raiz do repositório.

## Mudança de estrutura

1. **Altere o model.** Exemplo fictício, um campo opcional em `elo/projetos/models.py`:

    ```python
    class TipoProduto(_ListaDeDominio):
        descricao = models.CharField(max_length=255, blank=True, default='')
    ```

    Campo novo em tabela que já tem dados precisa de `default` ou `null=True`. Sem isso, o `makemigrations` pergunta o que pôr nas linhas existentes.

2. **Gere a migration**, com um nome que diga o que ela faz:

    ```bash
    python manage.py makemigrations projetos --name tipo_produto_descricao
    ```

    Aparece `projetos/migrations/00NN_tipo_produto_descricao.py`.

3. **Leia o arquivo gerado.** Confira se só tem o que você mudou. Um `RemoveField` ou `DeleteModel` inesperado quer dizer que o model foi alterado sem querer.

4. **Aplique no banco local:**

    ```bash
    python manage.py migrate
    python manage.py showmigrations projetos
    ```

5. **Rode os testes** ([Testes](../testes.md)). Os testes criam o banco do zero aplicando todas as migrations, então uma migration quebrada aparece aqui.

6. **Gere a referência de novo**, porque o modelo de dados mudou. Na raiz do repositório:

    ```bash
    python scripts/gerar_referencia_docs.py
    ```

**Como conferir:** `python manage.py makemigrations --check --dry-run` responde `No changes detected`: não há mudança de model sem migration. O `showmigrations` mostra a migration nova com `[X]`.

**Para desfazer, só no banco local:** volte para a migration anterior e apague o arquivo.

```bash
python manage.py migrate projetos 00NN_anterior
```

Depois de apagar o arquivo, desfaça a mudança no model. Nunca apague nem edite uma migration que já foi para a `main`: o banco do servidor já a aplicou. Para corrigir, crie outra.

## Migration de dados

Para preencher ou converter dados existentes (por exemplo, semear uma lista nova ou converter valores antigos), crie uma migration vazia:

```bash
python manage.py makemigrations projetos --empty --name semear_tipos_novos
```

E escreva a função com `RunPython`:

```python
from django.db import migrations


def semear(apps, schema_editor):
    # Use apps.get_model, nunca o model importado: a migration precisa ver o
    # model como ele era neste ponto da história, não como está hoje.
    TipoProduto = apps.get_model('projetos', 'TipoProduto')
    for nome in ['Exemplo A', 'Exemplo B']:
        TipoProduto.objects.get_or_create(nome=nome)


class Migration(migrations.Migration):
    dependencies = [('projetos', '00NN_anterior')]
    operations = [migrations.RunPython(semear, migrations.RunPython.noop)]
```

- **Sempre dê a volta.** `RunPython.noop` quando não há o que desfazer. Sem a volta, a migration não pode ser desaplicada nem no banco local.
- **Seja aditivo.** `get_or_create`, nunca apagar o que a equipe cadastrou. Os exemplos do projeto estão em `0039_semear_acompanhamento.py` e `0031_converter_classificacao_institucional.py`.
- **Teste a conversão.** Para converter dados, escreva um `TransactionTestCase` que aplica a migration anterior, cria dados no formato antigo, aplica a nova e confere o resultado. Modelo: `MigracaoClassificacaoTests` em `elo/tests/projetos/test_unitarios.py`.

## Migration que não volta

Algumas mudanças apagam informação: remover um campo, juntar dois campos, converter valores. Elas até têm a volta no código, mas o dado apagado não volta.

- Diga no PR que a migration é irreversível e o que ela apaga.
- Antes de instalar no servidor, a infra faz o backup do banco. Se der errado, o rollback é a restauração do backup, e perde-se o que foi cadastrado depois dele. Ver [Atualização e rollback](../../operacao/atualizacao.md).

## Problemas comuns

`You are trying to add a non-nullable field ... without a default`
:   Campo obrigatório em tabela com dados. Ponha `default=` ou `null=True`, ou responda à pergunta com um valor fixo.

`Conflicting migrations detected`
:   Duas branches criaram migrations com o mesmo número. Atualize a sua branch com a `dev` e rode `python manage.py makemigrations --merge`, ou renumere a sua migration antes do merge, se ela ainda não saiu da sua máquina.

O `makemigrations` gera uma migration que você não esperava
:   Mudar `verbose_name`, `help_text`, `choices` ou `default` também gera migration. Ela não muda as tabelas, mas precisa ir no mesmo PR, senão o `makemigrations --check` acusa mudança pendente.
