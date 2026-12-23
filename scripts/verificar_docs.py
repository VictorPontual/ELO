"""Procura informação que não pode ir ao site público de documentação.

O site e o repositório são públicos (ver docs/decisoes/0001-gerador-zensical.md).
Este script lê as páginas que o Zensical publica (docs/, menos o que está em
`exclude_docs` no zensical.toml) e falha se achar:

- endereço IPv4 de rede privada (10.x, 172.16-31.x, 192.168.x);
- domínio interno do hospital;
- e-mail fora dos domínios reservados para exemplo.

Uso, na raiz do repositório e com requirements-docs.txt instalado:

    python scripts/verificar_docs.py

Sai com código 0 se não achar nada e 1 se achar, listando arquivo e linha.
"""

import re
import sys
import tomllib
from pathlib import Path

import pathspec

RAIZ = Path(__file__).resolve().parent.parent

# Arquivos fora de docs/ que também são documentação pública.
EXTRAS = ['zensical.toml', 'README.md', '.env.example', 'docker-compose.dev.yml',
          'CONTRIBUTING.md', 'SECURITY.md', 'CHANGELOG.md']

EMAIL_PERMITIDO = re.compile(
    r'@([a-z0-9-]+\.)*(example|example\.(com|org|net)|exemplo\.(org|gov\.br))$',
    re.IGNORECASE,
)

# Endereços que aparecem no código mas não são caixas reais.
EMAILS_DO_CODIGO = {
    'avisos@elo.local',  # padrão de DEFAULT_FROM_EMAIL em elo/elo/settings.py
}

PADROES = [
    ('IP de rede privada', re.compile(
        r'\b(10\.\d{1,3}\.\d{1,3}\.\d{1,3}'
        r'|172\.(1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}'
        r'|192\.168\.\d{1,3}\.\d{1,3})\b')),
    ('domínio interno', re.compile(r'\.ebserh\b|\bhub-unb\b')),
    ('e-mail', re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')),
]


def arquivos_publicados():
    """Páginas de docs/ que o Zensical publica, mais os EXTRAS que existirem."""
    config = tomllib.loads((RAIZ / 'zensical.toml').read_text(encoding='utf-8'))['project']
    docs_dir = RAIZ / config.get('docs_dir', 'docs')
    excluidos = pathspec.PathSpec.from_lines(
        'gitwildmatch', config.get('exclude_docs', '').splitlines())
    for caminho in sorted(docs_dir.rglob('*')):
        relativo = caminho.relative_to(docs_dir).as_posix()
        if caminho.is_file() and not excluidos.match_file(relativo):
            yield caminho
    for nome in EXTRAS:
        if (RAIZ / nome).is_file():
            yield RAIZ / nome


def problemas(caminho):
    try:
        texto = caminho.read_text(encoding='utf-8')
    except UnicodeDecodeError:
        return  # imagem ou outro binário
    for numero, linha in enumerate(texto.splitlines(), start=1):
        for descricao, padrao in PADROES:
            for achado in padrao.finditer(linha):
                if descricao == 'e-mail' and (EMAIL_PERMITIDO.search(achado.group())
                                              or achado.group() in EMAILS_DO_CODIGO):
                    continue
                yield numero, descricao, achado.group()


def main():
    achados = 0
    for caminho in arquivos_publicados():
        for numero, descricao, trecho in problemas(caminho):
            achados += 1
            print(f'{caminho.relative_to(RAIZ).as_posix()}:{numero}: {descricao}: {trecho}')
    if achados:
        print(f'\n{achados} ocorrência(s). Troque por valores fictícios '
              '(domínios .example, IPs 192.0.2.x) ou diga a quem pedir.')
        return 1
    print('Nenhuma informação não pública encontrada.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
