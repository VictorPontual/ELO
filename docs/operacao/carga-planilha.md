# Carga da planilha

Como levar para o ELO os projetos da planilha que a UGPesq usava antes do sistema. A carga é feita uma vez, depois da instalação, e pode ser repetida sem duplicar nada.

!!! danger "Dados pessoais"
    Os CSVs da planilha e o SQL gerado contêm nomes e e-mails de pesquisadores. Eles ficam só na sua máquina, nas pastas `importacao/brutos/` e `importacao/limpos/`, que estão no `.gitignore`. Nunca os versione, nunca os anexe a uma issue e apague-os depois da carga. A planilha é pedida à **UGPesq**.

!!! warning "A conferir pela infra"
    Os passos 3 e 4 rodam no servidor do hospital. Esta página foi escrita a partir dos scripts e do roteiro usado na primeira carga, sem a planilha em mãos, então os passos 1 e 2 também não foram executados de novo. Na próxima carga, confira cada passo e corrija a página no mesmo PR.

## Como funciona

```mermaid
flowchart LR
    csv[CSVs por ano<br/>importacao/brutos/] -- limpar_csvs.py --> limpos[CSVs no formato do banco<br/>importacao/limpos/]
    limpos -- gerar_sql.py --> sql[carga_planilha.sql]
    sql -- aplicar_carga --> banco[(Banco do ELO)]
```

O SQL gerado:

- roda numa única transação: qualquer erro desfaz a carga inteira;
- não apaga nada e ignora inteiro o projeto cujo código SIG já está cadastrado;
- nos projetos que já existem, só preenche campos **vazios** que a planilha traz (subtipo e nível acadêmico, e "envolve outro HU da rede"). O que já foi preenchido no ELO não é trocado;
- pode ser executado de novo: a segunda execução não insere nada.

As regras de limpeza (SIG repetido, unificação de pessoas, conversão de funções) estão no início de `importacao/limpar_csvs.py`.

## 1. Gerar o SQL, na sua máquina

Exporte a planilha como um CSV por ano (`2022.CSV`, `2023.CSV`...), separado por `;`, e coloque os arquivos em `importacao/brutos/`. Na raiz do repositório:

```bash
python -I importacao/limpar_csvs.py importacao/brutos importacao/limpos
python -I importacao/gerar_sql.py importacao/limpos importacao/carga_planilha.sql
```

**Como conferir:** `importacao/limpos/relatorio.csv` lista cada valor corrigido ou descartado, com o motivo. Revise-o com a UGPesq antes de seguir. O arquivo `dominios_novos.csv` mostra valores que não existem nas listas do sistema.

## 2. Testar num banco descartável

Antes do servidor, aplique a carga num banco local com o ambiente de importação, que cria um PostgreSQL só para isso. Crie um `.env.import` na raiz, com os mesmos valores de banco do `docker-compose.import.yml`:

```ini
DJANGO_SECRET_KEY=dev-apenas-local
DJANGO_DEBUG=True
DB_NAME=elo_import
DB_USER=elo
DB_PASSWORD=elo_import_local
DB_HOST=db
DB_PORT=5432
```

Depois:

```bash
docker compose -f docker-compose.import.yml up -d db
docker compose -f docker-compose.import.yml run --rm web python manage.py migrate
docker compose -f docker-compose.import.yml run --rm -T web python manage.py aplicar_carga - --nome carga_planilha.sql < importacao/carga_planilha.sql
```

Rode o último comando duas vezes. **Como conferir:** na segunda vez, os números de projetos novos e completados ficam em 0.

Para apagar o banco de teste: `docker compose -f docker-compose.import.yml down -v`.

## 3. Fazer backup do banco de produção

Obrigatório. Peça à infra ou, com acesso ao banco:

```bash
pg_dump -h <DB_HOST> -U <DB_USER> -d <DB_NAME> -Fc -f elo_antes_carga.dump
```

## 4. Aplicar no servidor

Leve o `carga_planilha.sql` para o servidor por um meio combinado com a infra, sem e-mail nem pasta compartilhada aberta. Na pasta da instalação, com o ELO no ar (as migrations já rodaram na subida):

```bash
sudo docker compose exec -T web python manage.py aplicar_carga - --nome carga_planilha.sql < carga_planilha.sql
```

O comando lê o SQL pela entrada padrão, então o arquivo fica no servidor e não precisa entrar no contêiner.

**Como conferir:**

- a saída mostra os avisos da carga, como `Projetos novos: N de M` e `Projetos completados: ...`, e termina com `Carga aplicada. Retrato N gravado: ...`. O retrato é a fotografia dos dados que o painel usa para comparar períodos;
- a lista de projetos do ELO mostra os projetos da planilha.

Depois, apague o `carga_planilha.sql` do servidor e da sua máquina.

**Se precisar desfazer**, restaure o backup do passo 3 (`elo_antes_carga.dump`) como em [Restaurar](backup.md#restaurar): pare o ELO, apague e crie o banco de novo e restaure. Não use `pg_restore --clean` no banco que já existe (o motivo está naquela página). Tudo o que foi cadastrado depois do backup se perde.

## Banco que já recebeu uma carga antiga

Gere o `carga_planilha.sql` de novo com os scripts atuais e aplique depois da atualização. Ele não duplica projetos: só completa os campos vazios descritos em [Como funciona](#como-funciona).
