# Runbook — Deploy presencial no HUB

Guia da instalação no host Docker do HUB (visita presencial). Sem acesso
remoto: chegue com tudo pronto e siga na ordem.

---

## Decisões fixas deste deploy
- **TLS:** o container termina o SSL (nginx do compose). Certificado fornecido pela infra.
- **Rede:** macvlan — o container tem IP próprio; portas 80/443 livres no host.
- **Auth:** exclusivamente via Active Directory (sem senha local em produção).
- **Banco:** Postgres institucional externo.

---

## A) Antes de ir (em casa) — checklist

- [ ] `docker compose build web` roda sem erro (JÁ VALIDADO ✅)
- [ ] Projeto pronto para levar (pendrive ou acesso ao git no host)
- [ ] `.env` pré-preenchido com o que já se sabe (deixar em branco só o que a infra dá no dia)
- [ ] Este runbook impresso ou salvo offline
- [ ] Valores da infra coletados por e-mail, se possível (ver seção B)

## B) Valores que a infra precisa entregar (colete antes ou pegue no dia)

| Item | Onde entra |
|---|---|
| `fullchain.pem` + `privkey.pem` | pasta `certs/` |
| FQDN do certificado (ex.: `elo.hub.local`) | `.env` ALLOWED_HOSTS/CSRF |
| IP do container + sub-rede + gateway + interface pai | `docker-compose.macvlan.yml` |
| (ou) nome da rede macvlan, se a infra a criou | `docker-compose.macvlan.yml` |
| AD: URI, conta de serviço (bind), base de busca, DNs dos grupos | `.env` AUTH_LDAP_*/LDAP_* |
| Postgres: host, porta, banco, usuário, senha, sslmode | `.env` DB_* |

---

## C) No host — passo a passo

### 1. Colocar o código no host
Via pendrive ou `git clone` (se houver rede). Entrar na pasta do projeto.

### 2. Colocar o certificado
```
certs/fullchain.pem   <- certificado + cadeia
certs/privkey.pem     <- chave privada
```

### 3. Preencher o `.env`
Editar e preencher os blocos DB_*, AUTH_LDAP_*/LDAP_* e os hosts:
```
DJANGO_ALLOWED_HOSTS=<FQDN>,<IP do container>
DJANGO_CSRF_TRUSTED_ORIGINS=https://<FQDN>
```

### 4. Preencher a rede no `docker-compose.macvlan.yml`
Substituir os 4 valores marcados com `<--` (IP, parent, subnet, gateway).

### 5. Subir
```bash
docker compose -f docker-compose.yml -f docker-compose.macvlan.yml up -d --build
```

### 6. Criar um superusuário de emergência (opcional, antes do AD)
Se quiser validar o app antes do AD, deixe `AUTH_LDAP_SERVER_URI` vazio,
suba, crie o superuser e teste; depois preencha o AD e reinicie.
```bash
docker compose exec web python manage.py createsuperuser
```

---

## D) Validação (na ordem)

**1. Containers de pé**
```bash
docker compose ps
docker compose logs -f web
```

**2. Banco (o migrate roda no start)**
Nos logs do `web`, confirmar que as migrações aplicaram sem erro de conexão.
Teste manual:
```bash
docker compose exec web python manage.py showmigrations
```

**3. LDAP / AD** (com AUTH_LDAP_SERVER_URI preenchido)
```bash
docker compose exec web python manage.py shell -c "from django.contrib.auth import authenticate; u=authenticate(username='SEU_LOGIN_AD', password='SUA_SENHA'); print(u, getattr(u,'is_staff',None))"
```
Esperado: imprime o usuário e `True` (se estiver no grupo de admins).

**4. HTTPS pelo FQDN** (de outra máquina na rede do HUB)
```bash
curl -I https://<FQDN>
```
Esperado: `HTTP/… 302` ou `200`, com o cadeado válido no navegador.

---

## E) Troubleshooting rápido

| Sintoma | Causa provável | Ação |
|---|---|---|
| Loop de redirect / "too many redirects" | header `X-Forwarded-Proto` | já tratado no nginx; conferir `DJANGO_SECURE_SSL=True` |
| `DisallowedHost` no log | FQDN/IP fora do ALLOWED_HOSTS | incluir FQDN e IP em `DJANGO_ALLOWED_HOSTS` |
| Erro de conexão no migrate | DB_HOST/porta/firewall | conferir alcance do IP do container até o Postgres (5432) |
| Login AD falha p/ todos | bind/base/filtro errados | conferir `AUTH_LDAP_BIND_*`, `LDAP_USER_SEARCH_BASE`, filtro |
| Login AD ok mas "só admin" barra | ninguém no grupo staff | preencher `LDAP_STAFF_GROUP_DN` e por a pessoa no grupo AD |
| Cert não confia | cadeia incompleta | usar `fullchain.pem` (cert + intermediárias), não só o cert |
| nginx não sobe / porta ocupada | ports herdados no macvlan | conferir `ports: !reset []` no override macvlan |

---

## F) Carga da planilha de projetos (opcional, uma vez)

Arquivo: `importacao/carga_planilha.sql` (gerado em casa por `importacao/limpar_csvs.py` +
`importacao/gerar_sql.py`; contém dados pessoais — levar no pendrive, não versionar).
O script é idempotente: não apaga nada, ignora projetos cujo SIG já está cadastrado e pode ser
reexecutado sem duplicar. Nos projetos que já existem, ele só **preenche campos vazios** que a
planilha traz (subtipo/nível acadêmico de 2022–2023 e "envolve outro HU da Rede Ebserh");
o que já foi preenchido no ELO não é sobrescrito.

**Banco que já recebeu a carga antiga:** gere o `carga_planilha.sql` de novo com os scripts
atuais e aplique depois da atualização (seção G). Ele não duplica projetos; só completa esses
dois campos.

1. **Backup antes** (obrigatório):
   ```bash
   pg_dump -h <DB_HOST> -U <DB_USER> -d <DB_NAME> -Fc -f elo_antes_carga.dump
   ```
2. Garantir que as migrações já rodaram (o `web` faz isso ao subir).
3. Aplicar:
   ```bash
   psql -h <DB_HOST> -U <DB_USER> -d <DB_NAME> -v ON_ERROR_STOP=1 -f carga_planilha.sql
   ```
   Saída esperada no fim: `NOTICE: Projetos completados: subtipo em N, envolve outro HU em M`,
   `NOTICE: Projetos novos: N (de 636 na planilha) ...` e `COMMIT`. Numa segunda execução
   os dois números ficam em 0.
   Qualquer erro desfaz a carga inteira (nada fica pela metade).
4. Conferir: abrir a lista de projetos no ELO.
5. Se precisar desfazer: `pg_restore -h <DB_HOST> -U <DB_USER> -d <DB_NAME> --clean elo_antes_carga.dump`.

---

## G) Atualizar a versão (depois da instalação)

Fluxo de branches: `dev` (desenvolvimento) → `main` (o que roda no HUB). A demo
(Vercel) fica na branch `demo` e nunca vem para a main.

1. Em casa, publicar o que vai para produção:
   ```bash
   git switch main && git merge dev && git push
   ```
2. Gerar o pacote (Windows, na raiz do repo):
   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\gerar_pacote.ps1
   ```
   Sai `dist\elo-AAAAMMDD-<hash>.zip`. O script só aceita a `main` limpa e igual
   ao GitHub. O zip não leva `.env`, `certs/`, `importacao/` nem os arquivos da demo.
3. Mandar o zip para a infra. Dentro dele, `ATUALIZAR.txt` traz as instruções, e
   o essencial é:
   ```bash
   unzip elo-AAAAMMDD-xxxxxxx.zip && sudo bash elo/deploy/atualizar.sh /opt/elo
   ```
   O script mantém `.env`, `certs/` e os overrides do compose. Também aceita uma
   lista extra em `/opt/elo/.preservar`. A versão anterior fica guardada em
   `/opt/elo.anterior-<data>`, e o script sobe os containers e confere o `web`.
   Se algo falhar, ele imprime os comandos de rollback.
4. Para saber qual versão está no ar: `cat /opt/elo/VERSAO`.

---

## H) Comandos úteis
```bash
docker compose logs -f nginx        # logs do proxy TLS
docker compose logs -f web          # logs do app
docker compose restart web          # aplicar mudança no .env
docker compose down                 # derrubar tudo
```
