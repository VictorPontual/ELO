# Instalação no servidor

Como instalar o ELO pela primeira vez no servidor Docker do hospital. Para instalar uma versão nova numa instalação que já existe, veja [Atualização e rollback](atualizacao.md).

!!! warning "A conferir pela infra"
    Os comandos desta página dependem do servidor do hospital e não puderam ser executados por quem a escreveu. Na primeira instalação feita a partir dela, peça à infra que confira cada passo e corrija a página no mesmo PR.

## Como a instalação funciona

```mermaid
flowchart LR
    usuario[Navegador na rede do hospital] -- HTTPS --> traefik[Traefik da infra]
    traefik -- "HTTP, rede traefik_proxy" --> web[Contêiner web<br/>gunicorn + Django]
    web --> banco[(PostgreSQL<br/>institucional)]
    web --> ad[Active Directory]
    web --> smtp[Servidor de e-mail]
```

- **Proxy e TLS:** o Traefik da infra recebe as conexões HTTPS e repassa ao contêiner `web` pela rede Docker externa `traefik_proxy`. O certificado é configurado no Traefik, não no ELO. O `web` não publica porta no servidor.
- **Endereço do site:** definido pelo label `traefik.http.routers.elo.rule` no `docker-compose.yml`. Para instalar com outro endereço, troque o `Host(...)` desse label.
- **Login:** só pelo Active Directory. Com o AD configurado, o Django não aceita senhas locais.
- **Banco:** PostgreSQL institucional, fora do Docker. As migrations rodam sozinhas a cada subida do `web`.
- **Modo de produção:** o `docker-compose.yml` força `DJANGO_DEBUG=False` e `DJANGO_SECURE_SSL=True`, qualquer que seja o valor no `.env`.

## O que pedir à infra antes

| Item | Onde entra |
|------|------------|
| Pasta da instalação no servidor (nesta página, `/opt/elo`) | onde o pacote é copiado |
| Confirmação de que a rede Docker `traefik_proxy` existe e o Traefik está ativo | passo 3 |
| Endereço (FQDN) do ELO, já apontado para o Traefik | label do `docker-compose.yml` e `.env` |
| AD: URI, conta de serviço, bases de busca e DNs dos grupos | `.env`, `AUTH_LDAP_*` e `LDAP_*` |
| PostgreSQL: servidor, porta, banco, usuário, senha e modo TLS | `.env`, `DB_*` |
| Servidor de e-mail para os avisos | `.env`, `EMAIL_*` |

O significado de cada variável está em [Variáveis de ambiente](../primeiros-passos/variaveis.md).

## Passo a passo

### 1. Gerar o pacote e copiá-lo para o servidor

Gere o pacote da `main` como em [Atualização, passo 1](atualizacao.md#1-gerar-o-pacote) e copie o `.zip` para uma pasta temporária do servidor, por exemplo `/tmp`. Depois:

```bash
cd /tmp && unzip elo-AAAAMMDD-xxxxxxx.zip
sudo cp -a /tmp/elo /opt/elo
cd /opt/elo
```

### 2. Criar o `.env`

```bash
sudo cp .env.example .env
sudo nano .env
```

Preencha com os valores da infra. Para validar o app antes do AD, deixe `AUTH_LDAP_SERVER_URI` vazio por enquanto (passo 5).

O `.env` contém senhas: deixe-o legível só pelo administrador, com `sudo chmod 600 .env`.

### 3. Conferir a rede do Traefik

```bash
docker network ls --filter name=traefik_proxy
```

**Como conferir:** a rede aparece na lista. Se não aparecer, pare aqui e peça à infra: sem ela o `web` não sobe.

### 4. Subir

```bash
sudo docker compose up -d --build
```

### 5. Criar um superusuário de emergência (opcional)

Só funciona enquanto `AUTH_LDAP_SERVER_URI` estiver vazio, porque com o AD ativo o login local é desligado.

```bash
sudo docker compose exec web python manage.py createsuperuser
```

Entre com esse usuário, confira o sistema, preencha o bloco do AD no `.env` e aplique com `sudo docker compose up -d`. A partir daí, o login é só pelo AD.

## Validação

Faça na ordem.

**1. Contêiner de pé**

```bash
sudo docker compose ps
sudo docker compose logs --tail 50 web
```

Esperado: `web` com estado `running`, e no log as migrations aplicadas e o gunicorn escutando na porta 8000, sem erro de conexão com o banco.

**2. Migrations**

```bash
sudo docker compose exec web python manage.py showmigrations
```

Esperado: todas marcadas com `[X]`.

**3. Login pelo AD** (com `AUTH_LDAP_SERVER_URI` preenchido)

```bash
sudo docker compose exec web python manage.py shell -c "import getpass; from django.contrib.auth import authenticate; u = authenticate(username=input('Login: '), password=getpass.getpass('Senha: ')); print(u, getattr(u, 'is_staff', None))"
```

Esperado: o nome do usuário e `True`, se ele estiver no grupo de `LDAP_STAFF_GROUP_DN`. A senha é digitada sem aparecer na tela e não fica no histórico do terminal.

**4. HTTPS pelo endereço**, de outra máquina da rede do hospital:

```bash
curl -I https://elo.hospital.example
```

Troque pelo endereço real. Esperado: `HTTP/2 302` ou `200`, e o cadeado válido no navegador.

## Problemas comuns

| Sintoma | Causa provável | O que fazer |
|---------|----------------|-------------|
| `network traefik_proxy declared as external, but could not be found` | a rede do Traefik não existe neste servidor | pedir à infra |
| `404 page not found` em texto puro | o Traefik não achou a rota: endereço diferente do label `Host(...)` ou `web` parado | conferir o label e `docker compose ps` |
| `Bad Gateway` | o `web` caiu ou não está na rede `traefik_proxy` | `docker compose logs --tail 50 web` |
| Redirecionamento infinito | o proxy não repassa `X-Forwarded-Proto` | pedir à infra para conferir o Traefik |
| `Bad Request (400)` | endereço fora de `DJANGO_ALLOWED_HOSTS` | incluir o endereço no `.env` e `docker compose up -d` |
| Erro de conexão no `migrate` | `DB_HOST`, porta, firewall ou `DB_SSLMODE` | conferir os `DB_*` com a infra |
| Login pelo AD falha para todos | conta de serviço, base ou filtro errados | conferir `AUTH_LDAP_BIND_*`, `LDAP_USER_SEARCH_BASE` e `LDAP_USER_FILTER`; ligar `LDAP_DEBUG=True` e ver o log |
| Login pelo AD funciona, mas o ELO recusa a entrada | usuário fora do grupo de equipe | preencher `LDAP_STAFF_GROUP_DN` e incluir a pessoa nesse grupo no AD |

## Comandos úteis

Na pasta da instalação:

```bash
sudo docker compose logs -f web       # log do app, ao vivo
sudo docker compose up -d             # aplicar mudança no .env (recria o contêiner)
sudo docker compose restart web       # reiniciar o app sem recriar
sudo docker compose down              # parar o ELO
cat VERSAO                            # versão instalada
```
