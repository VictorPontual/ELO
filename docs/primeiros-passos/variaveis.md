# Variáveis de ambiente

O ELO lê a configuração de variáveis de ambiente, normalmente de um arquivo `.env` na raiz do repositório ou da instalação. O modelo é o [`.env.example`](https://github.com/VictorPontual/ELO/blob/dev/.env.example), reproduzido abaixo como está no repositório.

Ele lista todas as variáveis lidas em `elo/elo/settings.py` e no `docker-compose.yml`. O teste `tests.test_env_example` falha se o código passar a ler uma variável que não está no modelo, ou se o modelo tiver uma que o código não lê mais.

A tabela com a finalidade, o valor padrão e a obrigatoriedade de cada variável é gerada a partir desse arquivo: [Referência › Variáveis de ambiente](../referencia/variaveis.md).

## Como usar

1. Copie o modelo: `cp .env.example .env`.
2. Troque os valores de exemplo pelos reais. Os valores do servidor (banco, AD, e-mail, endereço do site) são pedidos à **infra do hospital**.
3. Variáveis opcionais podem ficar vazias. O comentário de cada uma diz o que acontece nesse caso.

O `.env` nunca é versionado (está no `.gitignore`) e não vai no pacote de atualização. No servidor, ele fica na pasta da instalação e é preservado a cada atualização.

**Como conferir:** depois de mudar o `.env` do servidor, aplique com `docker compose up -d` (o `restart` não relê o `.env`) e veja se o app sobe sem erro com `docker compose logs --tail 50 web`.

## Modelo

```ini
--8<-- ".env.example"
```

## Ao criar uma variável nova

1. Leia a variável em `elo/elo/settings.py` com `os.environ.get('NOME', 'padrão')`.
2. Inclua a variável no `.env.example`, com um comentário e um valor fictício. Se ela for obrigatória, comece o comentário com `Obrigatória.`, `Obrigatória em produção.` ou `Obrigatória com AD.`: é o que a tabela da referência mostra.
3. Rode `python manage.py test tests.test_env_example` e gere a referência de novo com `python scripts/gerar_referencia_docs.py`.
4. Se a instalação do hospital precisar do valor, diga isso na descrição do PR, para a infra incluí-lo no `.env` do servidor antes da atualização.
