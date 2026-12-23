<#
Gera o pacote .zip de atualização do ELO para o servidor do HUB.

Uso (na raiz do repositório):
    Windows: powershell -ExecutionPolicy Bypass -File scripts\gerar_pacote.ps1
    Linux:   pwsh -NoProfile -File scripts/gerar_pacote.ps1

O pacote sai da branch main já publicada no GitHub, com `git archive`. Esse
comando só leva arquivos versionados, então .env, certs e dados locais nunca
entram. Os itens marcados com export-ignore no .gitattributes também ficam de
fora (importação, demo/Vercel, scripts de dev).

Saída: dist/elo-AAAAMMDD-<hash>.zip. Mande esse arquivo para a infra junto com
as instruções de deploy/ATUALIZAR.txt, que também vão dentro do zip.
#>
param(
    [string]$Branch = 'main',
    # Só para testar o script em outra branch sem publicar.
    [switch]$PermitirNaoPublicado
)

$ErrorActionPreference = 'Stop'
$raiz = (git rev-parse --show-toplevel).Trim()
Set-Location $raiz

function Parar($msg) { Write-Host "ERRO: $msg" -ForegroundColor Red; exit 1 }

if (git status --porcelain --untracked-files=no) {
    Parar 'há alterações não commitadas. Faça commit ou descarte antes de gerar o pacote.'
}

$local = (git rev-parse --verify --quiet $Branch)
if (-not $local) { Parar "a branch $Branch não existe neste repositório." }
$local = $local.Trim()

# Com -PermitirNaoPublicado a branch pode nem existir no GitHub (teste local).
if (-not $PermitirNaoPublicado) {
    git fetch --quiet origin $Branch
    if ($LASTEXITCODE -ne 0) { Parar "não foi possível buscar origin/$Branch." }
    $remoto = (git rev-parse "origin/$Branch").Trim()
    if ($local -ne $remoto) {
        Parar "$Branch local ($($local.Substring(0,7))) difere de origin/$Branch ($($remoto.Substring(0,7))). Faça push/pull antes, para que o pacote corresponda ao que está no GitHub."
    }
}

$hash  = $local.Substring(0, 7)
$data  = Get-Date -Format 'yyyyMMdd'
$dist  = Join-Path $raiz 'dist'
$saida = Join-Path $dist "elo-$data-$hash.zip"
New-Item -ItemType Directory -Force $dist | Out-Null
if (Test-Path $saida) { Remove-Item $saida -Force }

$versao = "$data $hash ($Branch) $((git log -1 --format=%s $local).Trim())"
# GetTempPath, e não $env:TEMP, que não existe no Linux.
$tmp = Join-Path ([IO.Path]::GetTempPath()) "elo-versao-$hash"
New-Item -ItemType Directory -Force $tmp | Out-Null
[IO.File]::WriteAllText((Join-Path $tmp 'VERSAO'), "$versao`n", (New-Object Text.UTF8Encoding $false))

# VERSAO entra como arquivo extra dentro de elo/; ATUALIZAR.txt também vai
# para a raiz do zip, para a infra ver as instruções assim que abrir.
# Atenção: o último --prefix também vale para a árvore, por isso elo/ vem depois.
git archive --format=zip `
    --prefix= --add-file="deploy/ATUALIZAR.txt" `
    --prefix=elo/ --add-file="$(Join-Path $tmp 'VERSAO')" `
    -o $saida $local
if ($LASTEXITCODE -ne 0) { Parar 'git archive falhou.' }
Remove-Item -Recurse -Force $tmp

# Conferência: nada de segredo ou dado pessoal no pacote.
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zip = [IO.Compression.ZipFile]::OpenRead($saida)
try {
    $nomes = $zip.Entries | ForEach-Object { $_.FullName }
} finally { $zip.Dispose() }

# O .env.example (modelo sem valores reais) vai no pacote para a primeira instalação.
$proibidos = $nomes | Where-Object {
    ($_ -match '(^|/)\.env($|\.)' -and $_ -notmatch '(^|/)\.env\.example$') -or
    $_ -match '\.(pem|key|sql|csv|dump|sqlite3)$' -or
    $_ -match '^elo/(importacao|api)/' -or $_ -match '^elo/vercel\.json$'
}
if ($proibidos) {
    Remove-Item $saida -Force
    Parar "o pacote teria arquivos proibidos e foi apagado:`n  $($proibidos -join "`n  ")"
}
foreach ($obrigatorio in 'elo/VERSAO', 'elo/deploy/atualizar.sh', 'elo/docker-compose.yml', 'elo/Dockerfile', 'elo/.env.example', 'ATUALIZAR.txt') {
    if ($nomes -notcontains $obrigatorio) { Remove-Item $saida -Force; Parar "falta $obrigatorio no pacote." }
}

$tamanho = [math]::Round((Get-Item $saida).Length / 1KB)
Write-Host "OK: $saida ($tamanho KB, $($nomes.Count) arquivos)" -ForegroundColor Green
Write-Host "Versão: $versao"
Write-Host 'Mande o zip para a infra. As instruções estão em ATUALIZAR.txt, na raiz do zip.'
