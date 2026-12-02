#!/usr/bin/env bash
# Atualiza a instalação do ELO no servidor do HUB a partir do pacote .zip.
#
# Uso (a partir da pasta onde o zip foi extraído):
#   sudo bash elo/deploy/atualizar.sh /caminho/da/instalacao
#
# O que faz:
#   1. Confere que o destino é uma instalação existente (tem .env).
#   2. Monta a versão nova em <destino>.novo, copiando do destino atual os
#      arquivos que pertencem ao servidor (.env, certs/, overrides do compose).
#   3. Troca as pastas: a atual vira <destino>.anterior-<data> e a nova
#      assume o nome do destino (o nome do projeto no compose não muda).
#   4. Sobe com docker compose up -d --build e confere se o web está rodando.
#
# Nada do servidor é sobrescrito: o pacote não contém .env nem certificados.
# Se a instalação usa vários arquivos de compose (-f ...), exporte
# COMPOSE_FILE antes, ex.: COMPOSE_FILE=docker-compose.yml:docker-compose.macvlan.yml
set -euo pipefail

# Itens que são do servidor e passam da instalação atual para a nova.
# Para preservar algo a mais, liste um caminho por linha em <destino>/.preservar
PRESERVAR=(.env certs docker-compose.override.yml docker-compose.macvlan.yml .preservar)

erro() { echo "ERRO: $*" >&2; exit 1; }

[ $# -eq 1 ] || erro "informe a pasta da instalação. Ex.: sudo bash elo/deploy/atualizar.sh /opt/elo"

PACOTE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DESTINO="$(cd "$1" 2>/dev/null && pwd)" || erro "pasta '$1' não existe."

[ "$PACOTE" != "$DESTINO" ] || erro "extraia o zip FORA da pasta da instalação."
[ -f "$DESTINO/.env" ] || erro "'$DESTINO' não tem .env — não parece a instalação do ELO. Nada foi alterado."
[ -f "$PACOTE/VERSAO" ] || erro "pacote incompleto (falta VERSAO). Gere de novo com scripts/gerar_pacote.ps1."
[ ! -e "$PACOTE/.env" ] || erro "o pacote contém um .env — não deveria. Nada foi alterado."
command -v docker >/dev/null || erro "docker não encontrado."

CARIMBO="$(date +%Y%m%d-%H%M%S)"
NOVO="$DESTINO.novo"
ANTERIOR="$DESTINO.anterior-$CARIMBO"

echo "==> Versão atual:  $(cat "$DESTINO/VERSAO" 2>/dev/null || echo 'desconhecida')"
echo "==> Versão nova:   $(cat "$PACOTE/VERSAO")"

rm -rf "$NOVO"
cp -a "$PACOTE" "$NOVO"

LISTA=("${PRESERVAR[@]}")
if [ -f "$DESTINO/.preservar" ]; then
  while IFS= read -r linha || [ -n "$linha" ]; do
    linha="${linha%%#*}"; linha="$(echo "$linha" | xargs)"
    [ -n "$linha" ] && LISTA+=("$linha")
  done < "$DESTINO/.preservar"
fi

for item in "${LISTA[@]}"; do
  if [ -e "$DESTINO/$item" ]; then
    mkdir -p "$(dirname "$NOVO/$item")"
    rm -rf "$NOVO/$item"
    cp -a "$DESTINO/$item" "$NOVO/$item"
    echo "    preservado: $item"
  fi
done

# Conferência final: o .env da nova pasta tem que ser idêntico ao atual.
cmp -s "$DESTINO/.env" "$NOVO/.env" || erro "falha ao copiar o .env. Nada foi trocado (ver $NOVO)."

echo "==> Trocando pastas (a atual fica em $ANTERIOR)"
mv "$DESTINO" "$ANTERIOR"
mv "$NOVO" "$DESTINO"

voltar() {
  cat >&2 <<EOF

A versão nova NÃO subiu corretamente. Para voltar à anterior:
  cd "$DESTINO" && docker compose down
  mv "$DESTINO" "$DESTINO.falhou-$CARIMBO" && mv "$ANTERIOR" "$DESTINO"
  cd "$DESTINO" && docker compose up -d --build
EOF
  exit 1
}

cd "$DESTINO"
echo "==> docker compose up -d --build"
docker compose up -d --build || voltar

echo "==> Aguardando o serviço web..."
for _ in $(seq 1 30); do
  if [ -n "$(docker compose ps --status running -q web 2>/dev/null)" ]; then
    sleep 5
    # Continua rodando depois de 5 s (migrate/collectstatic não derrubaram)?
    if [ -n "$(docker compose ps --status running -q web 2>/dev/null)" ]; then
      echo
      echo "OK: ELO atualizado para $(cat VERSAO)."
      echo "Versão anterior guardada em: $ANTERIOR (pode apagar depois de conferir)."
      exit 0
    fi
  fi
  sleep 2
done

docker compose logs --tail 50 web >&2 || true
voltar
