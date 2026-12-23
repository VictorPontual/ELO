# Backup e restauração

Como copiar o banco do ELO e como voltar a ele. Tudo o que o ELO guarda está no banco PostgreSQL: o servidor Docker não tem dados, só o código e o `.env`.

!!! warning "A conferir pela infra"
    Os comandos foram executados num banco descartável pelo workflow **Operação** (ver [Como estes roteiros são conferidos](index.md#como-estes-roteiros-sao-conferidos)), não no PostgreSQL do hospital. Na primeira vez, peça à infra que confira cada passo.

## O que guardar

| Item | Onde está | Como guardar |
|------|-----------|--------------|
| Banco do ELO | PostgreSQL institucional | `pg_dump`, nesta página |
| `.env` da instalação | pasta da instalação no servidor | cópia segura feita pela infra: tem senhas |
| Código | GitHub e pasta da instalação | não precisa: qualquer versão pode ser gerada de novo pelo `VERSAO` |

## Política de backup

A frequência, o local, a retenção e o responsável são decididos pela infra do hospital, junto com o backup dos outros bancos. Este site não registra o local nem quem faz, porque é público: **pedir à infra do hospital**.

Sugestão mínima, a confirmar com a infra e com a UGPesq e registrar aqui quando decidida:

- **Um backup por dia útil.** O ELO é atualizado pela UGPesq ao longo do dia; perder um dia de cadastro é o pior caso aceitável.
- **Um backup logo antes de cada atualização** com migration e de cada [carga da planilha](carga-planilha.md). Esse é o que permite o [rollback](atualizacao.md#rollback).
- **Retenção de pelo menos 30 dias**, para recuperar um dado apagado sem que ninguém tenha percebido na hora.
- **Guardado fora do servidor do banco**, com acesso restrito. O backup tem dados pessoais (ver [Dados pessoais](../seguranca/dados-pessoais.md)): quem pode ler o backup pode ler tudo o que o ELO guarda.
- **Um teste de restauração por semestre**, seguindo [Testar um backup](#testar-um-backup).

## Fazer um backup

De uma máquina com acesso ao banco e com o cliente do PostgreSQL na mesma versão do servidor ou mais nova:

```bash
pg_dump -h <DB_HOST> -U <DB_USER> -d <DB_NAME> -Fc -f elo_AAAAMMDD.dump
```

Os valores de `<DB_HOST>`, `<DB_USER>` e `<DB_NAME>` estão no `.env` da instalação. A senha é pedida na hora; para um backup agendado, use um arquivo `~/.pgpass` legível só pelo usuário que roda o agendamento.

O `-Fc` gera o formato próprio do PostgreSQL: compactado e restaurável com `pg_restore`.

**Como conferir:** o arquivo lista as tabelas do ELO.

```bash
pg_restore --list elo_AAAAMMDD.dump | grep "TABLE DATA public auth_user"
```

Esperado: uma linha. Um arquivo vazio ou que dá erro aqui não serve como backup.

## Restaurar

Restaurar **apaga** tudo o que foi gravado depois do backup. Avise a UGPesq antes e combine o que vai ser cadastrado de novo.

O jeito seguro é apagar o banco e criá-lo de novo antes de restaurar. Com `pg_restore --clean` no banco que já existe, as tabelas criadas depois do backup por uma migration ficam no banco, e a próxima atualização para aquela versão falha com `relation already exists`.

Apagar e criar o banco exige um usuário com essa permissão no PostgreSQL, que em geral é da infra, e não o `DB_USER` do ELO.

1. **Pare o ELO**, na pasta da instalação:

    ```bash
    sudo docker compose down
    ```

2. **Apague e crie o banco de novo**, como dono o `DB_USER` do ELO:

    ```bash
    dropdb -h <DB_HOST> -U <usuario-da-infra> --force <DB_NAME>
    createdb -h <DB_HOST> -U <usuario-da-infra> -O <DB_USER> <DB_NAME>
    ```

    O `--force` derruba as conexões abertas (PostgreSQL 13 ou mais novo).

3. **Restaure** com o usuário do ELO:

    ```bash
    pg_restore -h <DB_HOST> -U <DB_USER> -d <DB_NAME> --no-owner elo_AAAAMMDD.dump
    ```

4. **Suba o ELO** com a versão do código que corresponde ao backup. Num rollback, é a versão anterior (ver [Atualização e rollback](atualizacao.md#rollback)).

    ```bash
    sudo docker compose up -d --build
    ```

**Como conferir:**

- `sudo docker compose exec web python manage.py showmigrations` mostra todas as migrations com `[X]`. Uma migration com `[ ]` indica que o código é mais novo que o backup: ela vai ser aplicada na próxima subida;
- a UGPesq abre o ELO e encontra os projetos cadastrados até a hora do backup.

**Se não der certo:** o backup continua intacto. Repita os passos 2 e 3 com ele, ou com o backup anterior.

## Testar um backup

Restaure numa máquina descartável, nunca no servidor de produção. Com Docker:

```bash
docker run -d --name elo-restauracao -e POSTGRES_PASSWORD=teste postgres:16
docker cp elo_AAAAMMDD.dump elo-restauracao:/tmp/
docker exec elo-restauracao createdb -U postgres elo
docker exec elo-restauracao pg_restore -U postgres -d elo --no-owner /tmp/elo_AAAAMMDD.dump
docker exec elo-restauracao psql -U postgres -d elo -c "select count(*) from projetos_projeto;"
```

Use a mesma versão principal do PostgreSQL do servidor no lugar de `16`. **Como conferir:** o número de projetos bate com o que a UGPesq vê no ELO na data do backup.

Depois, apague tudo, porque o contêiner tem os dados pessoais do backup:

```bash
docker rm -f elo-restauracao
```
