<!-- Gerado por scripts/gerar_referencia_docs.py. Não edite à mão: rode o script (docs/referencia/index.md). -->

# Variáveis de ambiente

Tabela gerada do [`.env.example`](https://github.com/VictorPontual/ELO/blob/dev/.env.example) e dos valores padrão de `elo/elo/settings.py` e do `docker-compose.yml`. Como usar o arquivo: [Variáveis de ambiente](../primeiros-passos/variaveis.md).

**Obrigatória:** "sim" vale sempre; "em produção" vale no servidor do hospital; "com AD" vale quando `AUTH_LDAP_SERVER_URI` está preenchida. **Padrão no código:** o valor usado quando a variável não existe; "vazio" é texto vazio e "—" é nenhum valor.

## Django

| Variável | Obrigatória | Padrão no código | Para que serve |
|---|---|---|---|
| `DJANGO_SECRET_KEY` | sim | — | Chave que assina sessões e formulários. Gere uma com: python -c "import secrets; print(secrets.token_urlsafe(50))" |
| `DJANGO_DEBUG` | não | `False` | Só "True" liga o modo de depuração. Em produção, False. |
| `DJANGO_ALLOWED_HOSTS` | em produção | vazio | Nomes pelos quais o site é acessado, separados por vírgula. |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | em produção | vazio | Origens HTTPS confiáveis para formulários (com o esquema), separadas por vírgula. |
| `DJANGO_SECURE_SSL` | não | `False` | True quando há TLS na frente (proxy reverso). Liga redirect HTTPS, HSTS e cookies seguros. |

## Banco de dados (PostgreSQL)

| Variável | Obrigatória | Padrão no código | Para que serve |
|---|---|---|---|
| `DB_NAME` | sem DATABASE_URL | — | Nome, usuário, senha, servidor e porta do banco. |
| `DB_USER` | sem DATABASE_URL | — | Nome, usuário, senha, servidor e porta do banco. |
| `DB_PASSWORD` | sem DATABASE_URL | — | Nome, usuário, senha, servidor e porta do banco. |
| `DB_HOST` | sem DATABASE_URL | — | Nome, usuário, senha, servidor e porta do banco. |
| `DB_PORT` | sem DATABASE_URL | — | Nome, usuário, senha, servidor e porta do banco. |
| `DB_SSLMODE` | não | vazio | TLS da conexão: vazio (sem TLS), require ou verify-full. |
| `DB_SSLROOTCERT` | não | vazio | Certificado da CA do banco, usado com verify-full. Caminho dentro do contêiner. |
| `DATABASE_URL` | não | vazio | Alternativa usada só na demo: URL completa do banco. Se preenchida, substitui os DB_*. |
| `DATABASE_SSL_REQUIRE` | não | `True` | Com DATABASE_URL: exige TLS na conexão. False só para um banco local sem TLS. |

## Login pelo Active Directory (LDAP)

| Variável | Obrigatória | Padrão no código | Para que serve |
|---|---|---|---|
| `AUTH_LDAP_SERVER_URI` | em produção | vazio | Vazio: login local do Django (desenvolvimento). Preenchido: login só pelo AD. |
| `AUTH_LDAP_BIND_DN` | com AD | vazio | Conta de serviço (e senha) usada para buscar usuários. |
| `AUTH_LDAP_BIND_PASSWORD` | com AD | vazio | Conta de serviço (e senha) usada para buscar usuários. |
| `LDAP_USER_SEARCH_BASE` | com AD | vazio | Onde procurar os usuários. |
| `LDAP_USER_FILTER` | não | `(sAMAccountName=%(user)s)` | Filtro que acha o usuário pelo login. AD: (sAMAccountName=%(user)s) OpenLDAP: (uid=%(user)s) |
| `LDAP_ATTR_FIRST_NAME` | não | `givenName` | Atributos do AD copiados para o nome, o sobrenome e o e-mail do usuário a cada login. |
| `LDAP_ATTR_LAST_NAME` | não | `sn` | Atributos do AD copiados para o nome, o sobrenome e o e-mail do usuário a cada login. |
| `LDAP_ATTR_EMAIL` | não | `mail` | Atributos do AD copiados para o nome, o sobrenome e o e-mail do usuário a cada login. |
| `LDAP_TLS_CACERT` | não | vazio | Certificado da CA do domínio, para validar o ldaps://. Caminho dentro do contêiner. |
| `LDAP_TLS_NO_VERIFY` | não | `False` | True desliga a validação do certificado do AD. Só para diagnóstico, nunca em produção. |
| `LDAP_GROUP_SEARCH_BASE` | com AD | vazio | Onde procurar os grupos. Vazio desliga os três *_GROUP_DN abaixo, e aí ninguém do AD entra. |
| `LDAP_GROUP_FILTER` | não | `(objectClass=group)` | Filtro que identifica os grupos. |
| `LDAP_GROUP_TYPE` | não | `ad` | Tipo de servidor: ad ou openldap. |
| `LDAP_REQUIRE_GROUP_DN` | não | vazio | Só quem está neste grupo entra (opcional). |
| `LDAP_STAFF_GROUP_DN` | com AD | vazio | Grupo que vira conta administrativa (is_staff). Sem ele, ninguém do AD entra. |
| `LDAP_SUPERUSER_GROUP_DN` | não | vazio | Grupo que vira superusuário. |
| `LDAP_DEBUG` | não | `False` | True mostra no log o passo a passo do login pelo AD. |

## E-mail dos avisos

| Variável | Obrigatória | Padrão no código | Para que serve |
|---|---|---|---|
| `EMAIL_HOST` | não | vazio | Vazio: os e-mails são escritos no log em vez de enviados (desenvolvimento). |
| `EMAIL_PORT` | não | `587` | Porta, conta, senha e TLS do servidor SMTP. |
| `EMAIL_HOST_USER` | não | vazio | Porta, conta, senha e TLS do servidor SMTP. |
| `EMAIL_HOST_PASSWORD` | não | vazio | Porta, conta, senha e TLS do servidor SMTP. |
| `EMAIL_USE_TLS` | não | `True` | Porta, conta, senha e TLS do servidor SMTP. |
| `DEFAULT_FROM_EMAIL` | não | `avisos@elo.local` | Remetente dos avisos. |

## Servidor de aplicação (docker-compose.yml)

| Variável | Obrigatória | Padrão no código | Para que serve |
|---|---|---|---|
| `GUNICORN_LOG_LEVEL` | não | `info` | Nível de log do gunicorn: debug, info, warning, error. |
