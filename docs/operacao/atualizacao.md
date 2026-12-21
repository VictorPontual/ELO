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

No Windows, na raiz do repositório:

1. Leve o que vai para produção para a `main`:

    ```bash
    git switch main
    git pull
    git merge dev
    git push
    ```

2. Gere o pacote:

    ```powershell
    powershell -ExecutionPolicy Bypass -File scripts\gerar_pacote.ps1
    ```

**Como conferir:** o script termina com `OK: ...\dist\elo-AAAAMMDD-<hash>.zip` e mostra a versão.

O script só aceita a `main` sem alterações pendentes e igual à do GitHub, para que o pacote corresponda ao que está publicado. Ele usa `git archive`, então só leva arquivos versionados: o `.env`, os certificados e os dados locais nunca entram. Os itens marcados com `export-ignore` no `.gitattributes` também ficam de fora (importação da planilha, arquivos da demo, ferramentas de desenvolvimento e o site de documentação). Antes de terminar, o script confere que o zip não tem arquivos proibidos e tem os obrigatórios.

## 2. Combinar o backup do banco

O pacote troca o código, mas o banco é o PostgreSQL institucional. Se a versão nova tiver migrations, elas alteram o banco ao subir, e voltar o código **não** volta o banco.

Antes de mandar o pacote, peça à infra um backup do banco do ELO feito logo antes da atualização, ou faça você mesmo, se tiver acesso:

```bash
pg_dump -h <DB_HOST> -U <DB_USER> -d <DB_NAME> -Fc -f elo_antes_atualizacao.dump
```

Para saber se a versão nova tem migrations, compare as pastas `migrations/` entre a versão instalada e a nova: `git diff --stat <hash-instalado> main -- '*/migrations/*'`. O hash instalado está no arquivo `VERSAO` do servidor.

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

Se o `web` não subir, o próprio script para e imprime os comandos para voltar. São estes, com a data no lugar de `<data>`:

```bash
cd /opt/elo && docker compose down
mv /opt/elo /opt/elo.falhou-<data> && mv /opt/elo.anterior-<data> /opt/elo
cd /opt/elo && docker compose up -d --build
```

### Quando o problema aparece depois

Se a versão nova subiu, mas não funciona como deveria, use os mesmos três comandos, com a pasta `.anterior-<data>` da última atualização.

**Se a versão nova tinha migrations**, restaure também o backup do passo 2 antes de subir a versão anterior. Sem isso, o código antigo encontra um banco com estrutura nova e pode falhar. Tudo o que foi cadastrado depois do backup se perde.

```bash
pg_restore -h <DB_HOST> -U <DB_USER> -d <DB_NAME> --clean elo_antes_atualizacao.dump
```

**Como conferir:** `cat /opt/elo/VERSAO` mostra a versão anterior, e o site abre.

## Limpeza

Depois de alguns dias com a versão nova funcionando, apague as pastas antigas:

```bash
sudo rm -rf /opt/elo.anterior-<data>
```

Mantenha pelo menos a pasta da última atualização até ter certeza de que não vai precisar voltar.
