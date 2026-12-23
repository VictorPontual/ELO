# Ambiente local

Como rodar o ELO na sua máquina para desenvolver ou testar. Há dois caminhos: **com Docker**, que não exige instalar Python nem PostgreSQL, e **sem Docker**.

Nenhum dos dois é a instalação de produção. Para o servidor do hospital, veja [Instalação no servidor](../operacao/instalacao.md).

## Com Docker

Você precisa de Git e do Docker com o Compose v2.24 ou mais novo (Docker Desktop no Windows e no macOS).

1. Clone o repositório e entre na pasta:

    ```bash
    git clone https://github.com/VictorPontual/ELO.git
    cd ELO
    ```

2. Suba o ambiente:

    ```bash
    docker compose -f docker-compose.dev.yml up --build
    ```

    O arquivo `docker-compose.dev.yml` sobe dois contêineres: `db`, um PostgreSQL 16 descartável, e `web`, o Django com `runserver`. As migrations rodam sozinhas na subida. Não é preciso criar `.env`: banco, chave e modo de depuração já vêm definidos no arquivo.

3. Em outro terminal, crie o seu usuário administrador:

    ```bash
    docker compose -f docker-compose.dev.yml exec web python manage.py createsuperuser
    ```

4. Abra <http://localhost:8000> e entre com esse usuário.

**Como conferir:** a tela de login abre, e depois do login aparece a lista de projetos, vazia.

O repositório inteiro é montado dentro do contêiner. Uma alteração em `elo/` aparece ao recarregar a página, sem refazer a imagem. Só é preciso `--build` de novo quando mudar o `Dockerfile` ou os `requirements*.txt`.

**Para parar:** ++ctrl+c++ no terminal do `up`, ou `docker compose -f docker-compose.dev.yml down`.

**Para apagar o banco e começar do zero:**

```bash
docker compose -f docker-compose.dev.yml down -v
```

O `-v` apaga o volume do PostgreSQL de desenvolvimento, com todos os dados que você cadastrou nele.

### Com e-mail ou login pelo AD

Sem configuração, os e-mails dos avisos são escritos no log do contêiner em vez de enviados, e o login usa as contas do próprio Django. Para testar envio de e-mail ou login por LDAP, copie o `.env.example` para `.env` e preencha só o bloco que vai usar. O `docker-compose.dev.yml` lê esse `.env`, mas mantém os próprios valores de banco e de depuração. Todas as variáveis estão em [Variáveis de ambiente](variaveis.md).

## Sem Docker

Você precisa de Git, Python 3.13 ou mais novo e PostgreSQL 16 instalados.

1. Clone o repositório, como no passo 1 acima.

2. Crie um banco e um usuário no PostgreSQL. Por exemplo, no `psql` como administrador:

    ```sql
    CREATE USER elo WITH PASSWORD 'elo_dev';
    CREATE DATABASE elo OWNER elo;
    ```

3. Crie o `.env` a partir do modelo e ajuste para desenvolvimento:

    ```bash
    cp .env.example .env
    ```

    No `.env`, deixe assim as linhas abaixo e **apague os valores** dos blocos de LDAP (`AUTH_LDAP_SERVER_URI=` vazio) e de e-mail (`EMAIL_HOST=` vazio):

    ```ini
    DJANGO_SECRET_KEY=dev-apenas-local
    DJANGO_DEBUG=True
    DJANGO_ALLOWED_HOSTS=
    DJANGO_CSRF_TRUSTED_ORIGINS=
    DJANGO_SECURE_SSL=False
    DB_NAME=elo
    DB_USER=elo
    DB_PASSWORD=elo_dev
    DB_HOST=localhost
    DB_PORT=5432
    DB_SSLMODE=
    ```

4. Crie o ambiente virtual e instale as dependências:

    === "Windows (PowerShell)"

        ```powershell
        python -m venv .venv
        .venv\Scripts\Activate.ps1
        pip install -r requirements.txt
        ```

    === "Linux e macOS"

        ```bash
        python3 -m venv .venv
        source .venv/bin/activate
        pip install -r requirements.txt
        ```

    O `requirements.txt` não inclui o pacote de LDAP, que precisa de bibliotecas do sistema para compilar. Só instale o `requirements-ldap.txt` se for testar o login pelo AD.

5. Crie as tabelas e o seu usuário, e suba o servidor:

    ```bash
    cd elo
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver
    ```

6. Abra <http://localhost:8000>.

**Como conferir:** igual ao caminho com Docker.

**Para desfazer:** apague a pasta `.venv` e, no `psql`, `DROP DATABASE elo;` e `DROP USER elo;`.

## Problemas comuns

`password authentication failed` ao subir com Docker
:   O volume do banco foi criado antes, com outra senha. Apague-o com `docker compose -f docker-compose.dev.yml down -v` e suba de novo. Isso apaga os dados de desenvolvimento.

`Bind for 127.0.0.1:8000 failed: port is already allocated`
:   Outro programa usa a porta 8000, por exemplo um `runserver` fora do Docker ou o `zensical serve`. Pare esse programa e suba de novo.

`Bad Request (400)` ao abrir a página, sem Docker
:   O `.env` está com valores de produção (`DJANGO_DEBUG=False` ou `DJANGO_ALLOWED_HOSTS` sem `localhost`). Use os valores do passo 3.

A página redireciona para `https://` e não abre
:   `DJANGO_SECURE_SSL=True` no `.env`. Em desenvolvimento, use `False`.

`could not connect to server` no `migrate`, sem Docker
:   O PostgreSQL não está rodando, ou `DB_HOST` e `DB_PORT` não batem com ele.
