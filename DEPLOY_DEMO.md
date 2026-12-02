# Demo — Vercel + Supabase (branch `demo`)

Versão de apresentação: código da `dev` mais `api/index.py` e `vercel.json`.
Nunca faça merge da `demo` para `dev` nem para `main`. O fluxo é só `dev → demo`.

```bash
git switch demo && git merge dev && git push   # o Vercel publica sozinho
```

> ⚠️ **Dados reais (LGPD).** O banco da demo é um clone do banco do HUB, com
> nomes e e-mails de pesquisadores de um hospital EBSERH. Antes de subir:
> - tenha autorização da instituição para guardar essa base no Supabase/Vercel;
> - ative **Deployment Protection** no Vercel (Settings → Deployment Protection:
>   *Vercel Authentication* ou *Password Protection*), para que o link não fique aberto;
> - **nunca** configure `EMAIL_HOST` na demo: os avisos iriam para pessoas reais.

---

## 1. Supabase
1. Crie o projeto e anote as duas strings de conexão (Project → Connect):
   - **Transaction pooler** (porta **6543**): é a que o Vercel usa.
   - **Session pooler** (porta **5432**): é a que se usa para restaurar o dump e rodar `migrate`.

## 2. Clonar o banco do HUB
O Postgres do HUB só é acessível na rede interna, então o dump é feito pela infra:
```bash
pg_dump -h <DB_HOST> -U <DB_USER> -d <DB_NAME> -Fc --no-owner --no-privileges -f elo_demo.dump
```
Com o arquivo em mãos (pela mesma via segura que você usa para o pacote):
```bash
pg_restore --no-owner --no-privileges --clean --if-exists \
  -d "postgresql://postgres.<ref>:<senha>@<host-pooler>:5432/postgres" elo_demo.dump

# Derruba as sessões copiadas do HUB.
psql "<mesma URL>" -c "DELETE FROM django_session;"
```
Depois, no seu computador (com a URL do session pooler):
```powershell
$env:DATABASE_URL="postgresql://postgres.<ref>:<senha>@<host-pooler>:5432/postgres"
$env:DJANGO_SECRET_KEY="qualquer"
cd elo
python manage.py migrate          # aplica migrações da dev que a produção ainda não tem
python manage.py createsuperuser  # usuário demo (login local)
```
Os usuários reais vieram do AD e não têm senha local, por isso não conseguem
entrar na demo. Só os usuários criados com `createsuperuser` entram.

Para **atualizar os dados**, repita esta seção. O `--clean` substitui tudo, e é
preciso recriar o usuário demo.

## 3. Vercel
1. Importe o repositório e escolha **Production Branch = `demo`** (Settings → Git).
   O `vercel.json` já desliga o deploy das outras branches.
2. Variáveis de ambiente (Production):

| Variável | Valor |
|---|---|
| `DATABASE_URL` | URL do **transaction pooler** (porta 6543) |
| `DJANGO_SECRET_KEY` | chave nova (não use a do HUB) |
| `DJANGO_ALLOWED_HOSTS` | `<projeto>.vercel.app` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://<projeto>.vercel.app` |
| `DJANGO_SECURE_SSL` | `True` |

   **Não** defina `AUTH_LDAP_SERVER_URI`, porque sem ela o login é local. **Não** defina `EMAIL_HOST`.
3. Deploy. O `requirements.txt` da raiz não tem LDAP, então instala sem compilar
   nada. Os estáticos são servidos pelo WhiteNoise.
