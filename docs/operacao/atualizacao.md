# Atualização e rollback

Como levar uma versão nova do ELO para o servidor do hospital e como voltar à anterior se algo der errado.

A atualização é feita por um pacote `.zip`, gerado por quem desenvolve e aplicado pela infra. Quem aplica não precisa de acesso ao GitHub. As instruções para a infra também vão dentro do pacote, no arquivo [`ATUALIZAR.txt`](https://github.com/VictorPontual/ELO/blob/dev/deploy/ATUALIZAR.txt). Se mudar o procedimento, atualize os dois.

```mermaid
flowchart LR
    dev[branch dev] -- merge --> main[branch main]
    main -- scripts/gerar_pacote.ps1 --> zip[elo-AAAAMMDD-hash.zip]
    zip -- infra --> script[deploy/atualizar.sh<br/>no servidor]
```

As branches são `dev` (desenvolvimento) e `main` (o que roda no hospital). A demo pública fica na branch `demo`, que nunca vai para a `main`.

## 1. Gerar o pacote

Na raiz do repositório, no Windows ou no Linux:

1. Leve o que vai para produção para a `main`:

    ```bash
    git switch main
    git pull
    git merge dev
    git push
    ```

2. Gere o pacote:

    === "Windows (PowerShell)"

        ```powershell
        powershell -ExecutionPolicy Bypass -File scripts\gerar_pacote.ps1
        ```

    === "Linux"

        O script é de PowerShell e roda no `pwsh`, o PowerShell para Linux. Se ele ainda não estiver instalado, no Ubuntu:

        ```bash
        sudo snap install powershell --classic
        ```

        Depois:

        ```bash
        pwsh -NoProfile -File scripts/gerar_pacote.ps1
        ```

**Como conferir:** o script termina com `OK: .../dist/elo-AAAAMMDD-<hash>.zip` e mostra a versão.

O script só aceita a `main` sem alterações pendentes e igual à do GitHub, para que o pacote corresponda ao que está publicado. Ele usa `git archive`, então só leva arquivos versionados: o `.env`, os certificados e os dados locais nunca entram. Os itens marcados com `export-ignore` no `.gitattributes` também ficam de fora (importação da planilha, arquivos da demo, ferramentas de desenvolvimento e o site de documentação). Antes de terminar, o script confere que o zip não tem arquivos proibidos e tem os obrigatórios.

## 2. Combinar o backup do banco

O pacote troca o código, mas o banco é o PostgreSQL institucional. Se a versão nova tiver migrations, elas alteram o banco ao subir, e voltar o código **não** volta o banco.

Para saber se a versão nova tem migrations, compare as pastas `migrations/` entre a versão instalada e a nova:

```bash
git diff --stat <hash-instalado> main -- '*/migrations/*'
```

O hash instalado é o segundo campo do arquivo `VERSAO` do servidor. Sem saída, não há migration nova: o rollback é só trocar as pastas.

Se houver migration, peça à infra um backup do banco feito logo antes da atualização, ou faça você mesmo, se tiver acesso, como em [Fazer um backup](backup.md#fazer-um-backup):

```bash
pg_dump -h <DB_HOST> -U <DB_USER> -d <DB_NAME> -Fc -f elo_antes_atualizacao.dump
```

**Como conferir:** `pg_restore --list elo_antes_atualizacao.dump | grep "TABLE DATA public auth_user"` mostra uma linha.

Combine com a UGPesq a hora da atualização: o que for cadastrado entre o backup e um eventual rollback se perde.

## 3. Aplicar no servidor

Mande o zip para a infra. O essencial do `ATUALIZAR.txt` é:

```bash
cd /tmp && unzip elo-AAAAMMDD-xxxxxxx.zip
sudo bash elo/deploy/atualizar.sh /opt/elo
```

Troque `/opt/elo` pela pasta da instalação. O script `deploy/atualizar.sh`:

1. confere que o destino é uma instalação do ELO (tem `.env`) e que o pacote não traz `.env`;
2. monta a versão nova em `/opt/elo.novo` e copia para ela, da instalação atual, o que é do servidor: `.env`, `certs/`, os overrides do compose e o que estiver listado, um caminho por linha, em `/opt/elo/.preservar`;
3. troca as pastas: a atual vira `/opt/elo.anterior-<data>` e a nova assume `/opt/elo`;
4. sobe com `docker compose up -d --build` e espera o `web` ficar de pé.

**Como conferir:**

- a última mensagem é `OK: ELO atualizado para ...`;
- `cat /opt/elo/VERSAO` mostra a data e o hash do pacote;
- o site abre e o login funciona.

Se a instalação usa mais de um arquivo de compose, exporte `COMPOSE_FILE` antes de rodar o script, com os arquivos separados por `:`.

## Rollback

### Quando o script falha

Se o `web` não subir, o próprio script para e imprime os comandos para voltar. São estes, com a data no lugar de `<data>` (aqui com `sudo`, como no resto da página):

```bash
cd /opt/elo && sudo docker compose down
sudo mv /opt/elo /opt/elo.falhou-<data> && sudo mv /opt/elo.anterior-<data> /opt/elo
cd /opt/elo && sudo docker compose up -d --build
```

Depois, veja onde foi a falha. Se o erro apareceu antes de `==> Aguardando o serviço web...`, a versão nova nem chegou a rodar e o banco não mudou. Se o `web` chegou a subir e caiu, as migrations da versão nova podem ter rodado. Se ela tinha migrations, a versão anterior agora está no ar com o banco da nova: pare de novo (`cd /opt/elo && sudo docker compose down`), restaure o backup como em [Restaurar](backup.md#restaurar), passos 2 a 4, e suba (`cd /opt/elo && sudo docker compose up -d --build`).

### Quando o problema aparece depois

Se a versão nova subiu, mas não funciona como deveria, e **não tinha migrations**, use os mesmos três comandos, com a pasta `.anterior-<data>` da última atualização.

**Se a versão nova tinha migrations**, o código antigo vai encontrar um banco com a estrutura nova e pode falhar. Uma migration pode até ser desfeita com `migrate <app> <migration-anterior>`, mas só se todas as operações dela tiverem volta, e as que alteram dados em geral não têm (ver [Migration que não volta](../desenvolvimento/guias/migration.md#migration-que-nao-volta)). Por isso, o rollback com migration é sempre pela restauração do backup do passo 2. Tudo o que foi cadastrado depois do backup se perde.

A ordem importa:

1. Pare a versão nova:

    ```bash
    cd /opt/elo && sudo docker compose down
    ```

2. Restaure o backup do passo 2 apagando e criando o banco de novo, como em [Restaurar](backup.md#restaurar), passos 2 a 4. Não use `pg_restore --clean` no banco que já existe: as tabelas criadas pela versão nova ficariam lá, e a próxima tentativa de atualização falharia.

3. Troque as pastas e suba a versão anterior:

    ```bash
    sudo mv /opt/elo /opt/elo.falhou-<data> && sudo mv /opt/elo.anterior-<data> /opt/elo
    cd /opt/elo && sudo docker compose up -d --build
    ```

**Como conferir:**

- `cat /opt/elo/VERSAO` mostra a versão anterior, e o site abre;
- `sudo docker compose exec web python manage.py showmigrations` mostra todas com `[X]`;
- a UGPesq encontra os dados até a hora do backup.

Corrigida a versão nova, a atualização pode ser feita de novo do passo 1, com um backup novo.

## Limpeza

Depois de alguns dias com a versão nova funcionando, apague as pastas antigas:

```bash
sudo rm -rf /opt/elo.anterior-<data>
```

Mantenha pelo menos a pasta da última atualização até ter certeza de que não vai precisar voltar.
