@echo off
rem Sobe o ambiente de DESENVOLVIMENTO (docker-compose.dev.yml) e abre o navegador.
rem Guia: https://victorpontual.github.io/ELO/primeiros-passos/ambiente-local/
setlocal

cd /d "%~dp0"

echo Subindo containers de desenvolvimento...
docker compose -f docker-compose.dev.yml up -d --build

if errorlevel 1 (
  echo Erro ao subir os containers.
  exit /b 1
)

echo Abrindo no navegador...
start "" "http://localhost:8000/"

echo Pronto. Para parar: docker compose -f docker-compose.dev.yml down
