#!/usr/bin/env bash
# Executa os roteiros da seção Operação do site num servidor descartável:
# instalação, backup, atualização, rollback com restauração do banco, falha na
# atualização e tarefas agendadas. Roda no workflow "Operação" e precisa de
# Docker, PowerShell (pwsh), unzip e git. Não usar num servidor de verdade:
# cria e apaga contêineres, a rede traefik_proxy e um banco de teste.
#
# Páginas conferidas (se mudar um comando nelas, mude aqui também):
#   docs/operacao/instalacao.md, atualizacao.md, backup.md, tarefas-agendadas.md
#
# Uso, na raiz do repositório, com tudo commitado:
#   bash scripts/testar_operacao.sh
#
# Diferenças em relação ao servidor do hospital, todas por falta de infra:
#   - o PostgreSQL roda num contêiner (banco-teste) na rede traefik_proxy;
#   - a rede traefik_proxy é criada aqui e não há Traefik: o site é acessado
#     de dentro do contêiner, com os cabeçalhos que o Traefik mandaria;
#   - a instalação fica numa pasta temporária, não em /opt/elo, e sem sudo.
set -euo pipefail
# Atenção: com pipefail, não use "| grep -q": ele fecha a entrada na primeira
# linha encontrada e o comando da esquerda falha com SIGPIPE.

RAIZ="$(git rev-parse --show-toplevel)"
cd "$RAIZ"
TRABALHO="$(mktemp -d)"
INSTALACAO="$TRABALHO/opt/elo"
BACKUP="$TRABALHO/backup"
SENHA_BANCO=senha-banco-teste
SITE=elo.hospital.example
mkdir -p "$TRABALHO/opt" "$BACKUP"

# Cada passo fica num resumo que, no GitHub Actions, vira uma anotação do job
# (visível na aba Checks do PR, sem precisar abrir o log).
RESUMO=""
passo() { echo; echo "=== $* ==="; RESUMO="$RESUMO$(date +%T) $*%0A"; }
nota() { echo "    $*"; RESUMO="$RESUMO    $*%0A"; }
falhar() {
  echo "FALHOU: $*" >&2
  [ -n "${GITHUB_ACTIONS:-}" ] && echo "::error title=testar_operacao::$*"
  exit 1
}

limpar() {
  local status=$?
  set +e
  if [ -n "${GITHUB_ACTIONS:-}" ]; then
    echo "::notice title=testar_operacao (saída $status)::${RESUMO}$(date +%T) fim"
  fi
  [ -d "$INSTALACAO" ] && (cd "$INSTALACAO" && docker compose down --rmi local >/dev/null 2>&1)
  docker rm -f banco-teste elo-restauracao >/dev/null 2>&1
  docker network rm traefik_proxy >/dev/null 2>&1
  if [ -n "$BRANCH_ORIGEM" ]; then
    git -C "$RAIZ" switch -q "$BRANCH_ORIGEM" 2>/dev/null
  else
    git -C "$RAIZ" switch -q --detach "$ORIGEM" 2>/dev/null
  fi
  for b in teste-operacao-a teste-operacao-b teste-operacao-c; do
    git -C "$RAIZ" branch -q -D "$b" 2>/dev/null
  done
  rm -rf "$RAIZ/dist" "$TRABALHO"
}
ORIGEM="$(git rev-parse HEAD)"
BRANCH_ORIGEM="$(git symbolic-ref --short -q HEAD || true)"
trap limpar EXIT

# Ferramentas do PostgreSQL rodam num contêiner na mesma rede, como rodariam
# numa máquina com acesso ao banco: pg() <comando> <argumentos>.
pg() {
  docker run --rm --network traefik_proxy -e PGPASSWORD="$SENHA_BANCO" \
    -v "$BACKUP:/backup" -w /backup postgres:16 "$@"
}
sql() { docker exec banco-teste psql -U elo -d elo -tAc "$1"; }
# Como no hospital, o DB_USER do ELO (elo) não é superusuário: apagar e criar o
# banco é feito pelo usuário da infra (infra).
dc() { (cd "$INSTALACAO" && docker compose "$@"); }
django() { dc exec -T web python manage.py "$@"; }
usuarios() { django shell -c "from django.contrib.auth.models import User; print(' '.join(sorted(User.objects.values_list('username', flat=True))))" | tail -1; }

# O site responde com a tela de login, como pelo Traefik (HTTPS e Host).
esperar_site() {
  for _ in $(seq 1 60); do
    if dc exec -T web python -c "
import urllib.request
r = urllib.request.Request('http://localhost:8000/contas/', headers={'Host': '$SITE', 'X-Forwarded-Proto': 'https'})
assert urllib.request.urlopen(r, timeout=5).status == 200
" >/dev/null 2>&1; then
      return 0
    fi
    sleep 2
  done
  dc logs --tail 50 web >&2 || true
  falhar "o site não respondeu"
}

# Gera o pacote com o script de verdade, a partir de uma branch local.
# pacote <branch> -> caminho do zip
pacote() {
  git switch -q "$1"
  rm -rf "$RAIZ/dist"
  TMPDIR="$TRABALHO" pwsh -NoProfile -File scripts/gerar_pacote.ps1 -Branch "$1" -PermitirNaoPublicado >&2
  ls "$RAIZ"/dist/elo-*.zip
}

# Extrai o pacote numa pasta temporária própria, como no /tmp do servidor.
extrair() {
  local destino="$TRABALHO/tmp-$2"
  rm -rf "$destino" && mkdir -p "$destino"
  unzip -q "$1" -d "$destino"
  echo "$destino"
}

passo "Preparar as três versões"
# A: a versão atual. B: A com uma migration irreversível (cria tabela, cria
# coluna e roda código sem volta). C: A com um Dockerfile que não monta.
git -c advice.detachedHead=false switch -q --detach "$ORIGEM"
git branch -q -f teste-operacao-a "$ORIGEM"
git switch -q -c teste-operacao-b "$ORIGEM"
ULTIMA="$(basename "$(ls elo/contas/migrations/0*.py | sort | tail -1)" .py)"
cat > elo/contas/migrations/9999_teste_operacao.py <<EOF
from django.db import migrations, models


def preencher(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [('contas', '$ULTIMA')]
    operations = [
        migrations.CreateModel(name='TesteOperacao', fields=[
            ('id', models.AutoField(primary_key=True, serialize=False)),
            ('nome', models.CharField(max_length=20)),
        ]),
        migrations.AddField(model_name='registroacao', name='campo_teste',
                            field=models.CharField(max_length=20, null=True)),
        migrations.RunPython(preencher),
    ]
EOF
git add elo/contas/migrations/9999_teste_operacao.py
git -c user.name=teste -c user.email=teste@exemplo.org commit -q -m "teste: versão B"
git switch -q -c teste-operacao-c "$ORIGEM"
echo 'RUN false' >> Dockerfile
git -c user.name=teste -c user.email=teste@exemplo.org commit -q -am "teste: versão C"

ZIP_A="$(pacote teste-operacao-a)"; cp "$ZIP_A" "$TRABALHO/"; ZIP_A="$TRABALHO/$(basename "$ZIP_A")"
ZIP_B="$(pacote teste-operacao-b)"; cp "$ZIP_B" "$TRABALHO/"; ZIP_B="$TRABALHO/$(basename "$ZIP_B")"
ZIP_C="$(pacote teste-operacao-c)"; cp "$ZIP_C" "$TRABALHO/"; ZIP_C="$TRABALHO/$(basename "$ZIP_C")"
git switch -q --detach "$ORIGEM"
echo "A: $ZIP_A"; echo "B: $ZIP_B"; echo "C: $ZIP_C"

passo "Infra simulada: rede traefik_proxy e banco"
docker network create traefik_proxy >/dev/null
docker run -d --name banco-teste --network traefik_proxy \
  -e POSTGRES_USER=infra -e POSTGRES_PASSWORD="$SENHA_BANCO" \
  --health-cmd "pg_isready -U infra" --health-interval 2s postgres:16 >/dev/null
for _ in $(seq 1 30); do
  [ "$(docker inspect -f '{{.State.Health.Status}}' banco-teste)" = healthy ] && break
  sleep 2
done
sleep 2
docker exec banco-teste psql -U infra -qc "create role elo login password '$SENHA_BANCO';"
docker exec banco-teste createdb -U infra -O elo elo
[ "$(sql "select rolsuper from pg_roles where rolname = current_user")" = f ] || falhar "elo não deveria ser superusuário"

passo "Instalação (instalacao.md, passos 1 a 5)"
PACOTE_A="$(extrair "$ZIP_A" a)"
cp -a "$PACOTE_A/elo" "$INSTALACAO"
cp "$INSTALACAO/.env.example" "$INSTALACAO/.env"
python3 - "$INSTALACAO/.env" <<EOF
import re, sys
valores = {
    'DJANGO_SECRET_KEY': 'chave-de-teste-operacao', 'DJANGO_ALLOWED_HOSTS': '$SITE',
    'DJANGO_CSRF_TRUSTED_ORIGINS': 'https://$SITE', 'DB_NAME': 'elo', 'DB_USER': 'elo',
    'DB_PASSWORD': '$SENHA_BANCO', 'DB_HOST': 'banco-teste', 'DB_PORT': '5432',
    'DB_SSLMODE': '', 'AUTH_LDAP_SERVER_URI': '', 'EMAIL_HOST': '',
}
caminho = sys.argv[1]
texto = open(caminho, encoding='utf-8').read()
for nome, valor in valores.items():
    texto, n = re.subn(rf'^{nome}=.*$', f'{nome}={valor}', texto, flags=re.MULTILINE)
    assert n == 1, nome
open(caminho, 'w', encoding='utf-8').write(texto)
EOF
chmod 600 "$INSTALACAO/.env"
docker network ls --filter name=traefik_proxy | grep traefik_proxy >/dev/null || falhar "rede traefik_proxy"
dc up -d --build
esperar_site
dc exec -T -e DJANGO_SUPERUSER_PASSWORD=senha-de-teste-ci web \
  python manage.py createsuperuser --noinput --username admin --email admin@hospital.example
MIGRATIONS="$(django showmigrations)"
echo "$MIGRATIONS" | grep '\[X\]' >/dev/null || falhar "showmigrations sem migrations aplicadas"
echo "$MIGRATIONS" | grep '\[ \]' >/dev/null && falhar "migration pendente na instalação"
nota "instalada: $(cat "$INSTALACAO/VERSAO")"

passo "Tarefas agendadas (tarefas-agendadas.md)"
django enviar_avisos | tee "$TRABALHO/avisos.txt"
grep "^Concluído\." "$TRABALHO/avisos.txt" >/dev/null || falhar "enviar_avisos não terminou com Concluído."
django atualizar_indicadores | grep -E "Retrato [0-9]+ gravado|Nada gravado" >/dev/null \
  || falhar "atualizar_indicadores"
django clearsessions
dc logs --since 10m web | grep "GET /contas/" >/dev/null || falhar "log de acesso do gunicorn"

passo "Erros chegam ao log (logs-e-incidentes.md)"
dc exec -T web python -c "
import urllib.request, urllib.error
r = urllib.request.Request('http://localhost:8000/contas/', headers={'Host': 'invalido.example', 'X-Forwarded-Proto': 'https'})
try:
    urllib.request.urlopen(r, timeout=5)
except urllib.error.HTTPError as e:
    assert e.code == 400, e.code
"
dc logs --since 10m web | grep "Invalid HTTP_HOST header: 'invalido.example'" >/dev/null \
  || falhar "o erro não apareceu em docker compose logs web"
nota "erro do Django visível em docker compose logs web"

passo "Conta de emergência (seguranca/autenticacao.md)"
# Liga o LDAP com o endereço do .env.example (não existe: o AD está "fora").
backends() { django shell -c "from django.conf import settings; print(settings.AUTHENTICATION_BACKENDS)" | tail -1; }
sed -i 's|^AUTH_LDAP_SERVER_URI=.*|AUTH_LDAP_SERVER_URI=ldaps://ad.hospital.example|' "$INSTALACAO/.env"
dc up -d
esperar_site
backends | grep LDAPBackend >/dev/null || falhar "o LDAP não ligou"
# Os comandos da página, a partir daqui.
(cd "$INSTALACAO" && cp .env .env.antes-emergencia \
  && sed -i 's/^AUTH_LDAP_SERVER_URI=.*/AUTH_LDAP_SERVER_URI=/' .env)
dc up -d
esperar_site
backends | grep ModelBackend >/dev/null || falhar "o LDAP não desligou"
dc exec -T -e DJANGO_SUPERUSER_PASSWORD=senha-de-emergencia-ci web \
  python manage.py createsuperuser --noinput --username emergencia --email emergencia@hospital.example
django shell -c "from django.contrib.auth import authenticate; assert authenticate(username='emergencia', password='senha-de-emergencia-ci')"
django shell -c "from django.contrib.auth.models import User; print(User.objects.filter(username='emergencia').delete())"
(cd "$INSTALACAO" && mv .env.antes-emergencia .env)
dc up -d
esperar_site
backends | grep LDAPBackend >/dev/null || falhar "o LDAP não voltou com o .env restaurado"
[ "$(usuarios)" = admin ] || falhar "conta de emergência não foi apagada: $(usuarios)"
nota "conta de emergência: LDAP desligado, conta criada e usada, apagada, LDAP de volta"
# O resto do roteiro roda sem LDAP, como antes.
sed -i 's|^AUTH_LDAP_SERVER_URI=.*|AUTH_LDAP_SERVER_URI=|' "$INSTALACAO/.env"
dc up -d
esperar_site

passo "Trocar a DJANGO_SECRET_KEY (seguranca/segredos.md)"
NOVA_CHAVE="$(python3 -c "import secrets; print(secrets.token_urlsafe(50))")"
chave_no_conteiner() { dc exec -T web python -c "import os; print(os.environ['DJANGO_SECRET_KEY'])" | tail -1; }
sed -i "s|^DJANGO_SECRET_KEY=.*|DJANGO_SECRET_KEY=$NOVA_CHAVE|" "$INSTALACAO/.env"
dc restart web
esperar_site
[ "$(chave_no_conteiner)" != "$NOVA_CHAVE" ] || falhar "restart releu o .env: rever segredos.md"
dc up -d
esperar_site
[ "$(chave_no_conteiner)" = "$NOVA_CHAVE" ] || falhar "up -d não aplicou a chave nova"
nota "restart não relê o .env; up -d relê"
django sendtestemail admin@hospital.example | grep "Subject: Test email from" >/dev/null \
  || falhar "sendtestemail"

passo "Backup antes da atualização (backup.md)"
django shell -c "from django.contrib.auth.models import User; User.objects.create_user('antes')"
pg pg_dump -h banco-teste -U elo -d elo -Fc -f elo_antes_atualizacao.dump
pg pg_restore --list elo_antes_atualizacao.dump | grep "TABLE DATA public auth_user" >/dev/null \
  || falhar "o backup não tem a tabela de usuários"

passo "Testar um backup numa máquina descartável (backup.md)"
# Os comandos da página, colados em sequência (o until espera o PostgreSQL).
docker run -d --name elo-restauracao -e POSTGRES_PASSWORD=teste postgres:16 >/dev/null
timeout 120 bash -c 'until docker exec elo-restauracao pg_isready -U postgres; do sleep 1; done'
docker cp "$BACKUP/elo_antes_atualizacao.dump" elo-restauracao:/tmp/elo_AAAAMMDD.dump
docker exec elo-restauracao createdb -U postgres elo
docker exec elo-restauracao pg_restore -U postgres -d elo --no-owner --exit-on-error /tmp/elo_AAAAMMDD.dump
docker exec elo-restauracao psql -U postgres -d elo -c "select count(*) from projetos_projeto;"
[ "$(docker exec elo-restauracao psql -U postgres -d elo -tAc "select count(*) from auth_user")" \
  = "$(sql "select count(*) from auth_user")" ] || falhar "a cópia restaurada não tem os mesmos usuários"
# Por que a página manda apagar o banco: o --clean não remove tabela nova.
docker exec elo-restauracao psql -U postgres -d elo -qc "create table tabela_de_migration_nova (id int);"
docker exec elo-restauracao pg_restore -U postgres -d elo --no-owner --clean /tmp/elo_AAAAMMDD.dump
[ "$(docker exec elo-restauracao psql -U postgres -d elo -tAc "select to_regclass('public.tabela_de_migration_nova')")" = tabela_de_migration_nova ] \
  || falhar "o --clean apagou a tabela nova: rever a explicação em backup.md"
nota "pg_restore --clean manteve a tabela criada depois do backup"
docker rm -f elo-restauracao >/dev/null

passo "Atualização para B (atualizacao.md, passo 3)"
PACOTE_B="$(extrair "$ZIP_B" b)"
(cd "$PACOTE_B" && bash elo/deploy/atualizar.sh "$INSTALACAO") | tee "$TRABALHO/saida-b.txt"
grep -q "OK: ELO atualizado para" "$TRABALHO/saida-b.txt" || falhar "mensagem final"
esperar_site
grep -q "teste: versão B" "$INSTALACAO/VERSAO" || falhar "VERSAO depois da atualização"
cmp -s "$INSTALACAO/.env" "$(ls -d "$INSTALACAO".anterior-*)/.env" || falhar ".env não preservado"
django showmigrations contas | grep '\[X\] 9999_teste_operacao' >/dev/null || falhar "migration B não aplicada"
[ -n "$(sql "select to_regclass('public.contas_testeoperacao')")" ] || falhar "tabela de B"
django shell -c "from django.contrib.auth.models import User; User.objects.create_user('depois')"
[ "$(usuarios)" = "admin antes depois" ] || falhar "usuários antes do rollback: $(usuarios)"
nota "atualizada: $(cat "$INSTALACAO/VERSAO"); usuários: $(usuarios)"

passo "Rollback com restauração do banco (atualizacao.md e backup.md)"
ANTERIOR="$(ls -d "$INSTALACAO".anterior-*)"
CARIMBO="${ANTERIOR##*.anterior-}"
dc down
pg pg_restore --list elo_antes_atualizacao.dump | grep "TABLE DATA public auth_user" >/dev/null \
  || falhar "o backup a restaurar não tem a tabela de usuários"
pg pg_dump -h banco-teste -U elo -d elo -Fc -f elo_antes_restauracao.dump
pg dropdb -h banco-teste -U infra --force elo
pg createdb -h banco-teste -U infra -O elo elo
pg pg_restore -h banco-teste -U elo -d elo --no-owner --exit-on-error --single-transaction elo_antes_atualizacao.dump
mv "$INSTALACAO" "$INSTALACAO.falhou-$CARIMBO" && mv "$ANTERIOR" "$INSTALACAO"
dc up -d --build
esperar_site
grep -q "teste: versão B" "$INSTALACAO/VERSAO" && falhar "VERSAO continua a de B"
[ "$(usuarios)" = "admin antes" ] || falhar "usuários depois do rollback: $(usuarios)"
[ -z "$(sql "select to_regclass('public.contas_testeoperacao')")" ] || falhar "tabela de B ficou no banco"
[ "$(sql "select count(*) from django_migrations where name = '9999_teste_operacao'")" = 0 ] \
  || falhar "migration B ficou registrada"
nota "depois do rollback: $(cat "$INSTALACAO/VERSAO"); usuários: $(usuarios); tabela de B ausente"
rm -rf "$INSTALACAO.falhou-$CARIMBO"

passo "Atualizar de novo para B depois do rollback"
(cd "$PACOTE_B" && bash elo/deploy/atualizar.sh "$INSTALACAO") | tee "$TRABALHO/saida-b2.txt"
grep -q "OK: ELO atualizado para" "$TRABALHO/saida-b2.txt" || falhar "segunda atualização"
esperar_site
rm -rf "$INSTALACAO".anterior-*

passo "Atualização que falha (C) e volta pelos comandos do script"
PACOTE_C="$(extrair "$ZIP_C" c)"
if (cd "$PACOTE_C" && bash elo/deploy/atualizar.sh "$INSTALACAO") >"$TRABALHO/saida-c.txt" 2>&1; then
  falhar "a atualização para C deveria falhar"
fi
cat "$TRABALHO/saida-c.txt"
grep -q "NÃO subiu corretamente" "$TRABALHO/saida-c.txt" || falhar "mensagem de falha"
# Os três comandos que o script imprime, na ordem.
grep -A3 "Para voltar à anterior" "$TRABALHO/saida-c.txt" | tail -3 > "$TRABALHO/voltar.sh"
cat "$TRABALHO/voltar.sh"
bash -e "$TRABALHO/voltar.sh"
esperar_site
grep -q "teste: versão B" "$INSTALACAO/VERSAO" || falhar "não voltou para B"
nota "depois da falha de C: $(cat "$INSTALACAO/VERSAO")"

passo "Limpeza (atualizacao.md)"
rm -rf "$INSTALACAO".anterior-* "$INSTALACAO".falhou-*
ls -d "$TRABALHO"/opt/*

echo
echo "OK: instalação, backup, atualização, rollback com restauração, falha e tarefas agendadas conferidos."
