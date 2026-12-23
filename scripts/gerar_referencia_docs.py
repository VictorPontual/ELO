"""Gera a referência técnica do site a partir do código, para ela não desatualizar.

Escreve em docs/referencia/:

- modelo-de-dados.md: diagrama ER e dicionário de dados, lidos do `_meta` dos models;
- rotas.md: todas as rotas, com a área e o nível de acesso exigidos
  (`contas/acesso.py`) e o que o superusuário recebe num GET (`CATALOGO` de
  `elo/tests/apoio.py`), mais a matriz de permissões por área;
- variaveis.md: variáveis do .env.example, com o padrão de cada uma no código;
- listas.md: listas de domínio de `projetos/forms.py` e `projetos/acompanhamento.py`
  e as regras de `projetos/classificacao.py`.

Uso, na raiz do repositório, com requirements.txt instalado:

    python scripts/gerar_referencia_docs.py           # reescreve os arquivos
    python scripts/gerar_referencia_docs.py --check   # só confere

Com --check, sai com código 1 se algum arquivo estiver diferente do que o código
gera hoje. O workflow da documentação roda o --check em todo PR.

Não precisa de banco: usa elo.settings_localtest e só lê metadados.
"""

import argparse
import inspect
import os
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DESTINO = RAIZ / 'docs' / 'referencia'
CABECALHO = (
    '<!-- Gerado por scripts/gerar_referencia_docs.py. Não edite à mão: '
    'rode o script (docs/referencia/index.md). -->\n'
)
APPS = ['contas', 'projetos', 'dashboard']


def preparar_django():
    sys.path.insert(0, str(RAIZ / 'elo'))
    # Um .env local com LDAP não deve mudar a saída nem exigir python-ldap.
    os.environ['AUTH_LDAP_SERVER_URI'] = ''
    os.environ['DJANGO_SETTINGS_MODULE'] = 'elo.settings_localtest'
    import django
    django.setup()


# --- Utilidades de Markdown ------------------------------------------------------------


def celula(texto):
    """Texto seguro dentro de uma célula de tabela Markdown."""
    texto = ' '.join(str(texto).split())
    return texto.replace('|', '\\|') or '—'


def ancora(nome):
    return nome.lower()


def tabela(cabecalho, linhas):
    saida = ['| ' + ' | '.join(cabecalho) + ' |',
             '|' + '|'.join('---' for _ in cabecalho) + '|']
    saida += ['| ' + ' | '.join(linha) + ' |' for linha in linhas]
    return '\n'.join(saida)


# --- Modelo de dados -------------------------------------------------------------------


def descricao_do_model(model):
    """Primeiro parágrafo da docstring, sem a docstring automática do Django."""
    doc = inspect.getdoc(model) or ''
    if doc.startswith(f'{model.__name__}('):
        return ''
    return ' '.join(doc.split('\n\n')[0].split())


def tipo_do_campo(campo, nomes_locais):
    if campo.is_relation:
        alvo = campo.related_model
        if alvo._meta.label in nomes_locais:
            ligacao = f'[{alvo.__name__}](#{ancora(alvo.__name__)})'
        else:
            ligacao = f'`{alvo._meta.label}`'
        tipo = {'ForeignKey': 'FK', 'OneToOneField': '1:1', 'ManyToManyField': 'N:N'}
        return f'{tipo.get(campo.get_internal_type(), campo.get_internal_type())} → {ligacao}'
    tipo = campo.get_internal_type()
    if getattr(campo, 'max_length', None) and tipo == 'CharField':
        tipo += f'({campo.max_length})'
    return f'`{tipo}`'


def padrao_do_campo(campo):
    from django.db.models import NOT_PROVIDED

    if campo.default is NOT_PROVIDED:
        return '—'
    if callable(campo.default):
        return f'`{campo.default.__name__}()`'
    texto = repr(campo.default)
    if len(texto) > 30:
        texto = texto[:27] + '…'
    return f'`{texto}`'


def obrigatorio(campo):
    if campo.primary_key and campo.auto_created:
        return 'automático'
    if getattr(campo, 'auto_now', False) or getattr(campo, 'auto_now_add', False):
        return 'automático'
    return 'não' if campo.blank else 'sim'


def descricao_do_campo(campo):
    partes = []
    rotulo = str(campo.verbose_name)
    if rotulo and rotulo != campo.name.replace('_', ' '):
        partes.append(rotulo[0].upper() + rotulo[1:] + '.')
    if campo.primary_key:
        partes.append('Chave primária.')
    if campo.help_text:
        partes.append(str(campo.help_text))
    if campo.choices and not campo.is_relation:
        opcoes = ', '.join(f'`{valor}`' for valor, _ in campo.flatchoices)
        partes.append(f'Valores: {opcoes}.')
    return ' '.join(partes)


def relacoes_mermaid(model):
    """Linhas do erDiagram: o model aponta (muitos) para o alvo (um)."""
    linhas = []
    for campo in model._meta.fields + model._meta.many_to_many:
        if not campo.is_relation or campo.auto_created:
            continue
        alvo = campo.related_model.__name__
        tipo = campo.get_internal_type()
        if tipo == 'ManyToManyField':
            simbolo = '}o--o{'
        elif tipo == 'OneToOneField':
            simbolo = '|o--o|' if campo.null else '||--o|'
        else:
            simbolo = '|o--o{' if campo.null else '||--o{'
        linhas.append(f'    {alvo} {simbolo} {model.__name__} : "{campo.name}"')
    return linhas


def gerar_modelo_de_dados():
    from django.apps import apps

    models_por_app = {app: list(apps.get_app_config(app).get_models()) for app in APPS}
    nomes_locais = {m._meta.label for lista in models_por_app.values() for m in lista}
    total = len(nomes_locais)

    saida = [CABECALHO, '# Modelo de dados\n']
    saida.append(
        f'O ELO tem {total} models em três apps: `contas`, `projetos` e `dashboard`. '
        'Esta página é gerada a partir deles: o diagrama mostra as ligações e o '
        'dicionário mostra cada campo.\n')
    saida.append(
        'Os usuários vêm do `auth.User` do Django, criado no primeiro login pelo AD. '
        'Tabelas do próprio Django (sessões, permissões, admin) não aparecem aqui.\n')
    saida.append(
        '**Como ler o dicionário:** "Obrigatório" diz se o formulário exige o campo '
        '(`blank=False`). "Automático" é preenchido pelo sistema.\n')

    for app, lista in models_por_app.items():
        saida.append(f'## App `{app}`\n')
        relacoes = [linha for model in lista for linha in relacoes_mermaid(model)]
        if relacoes:
            saida.append(f'```mermaid\nerDiagram\n' + '\n'.join(relacoes) + '\n```\n')
        for model in lista:
            meta = model._meta
            saida.append(f'### {model.__name__}\n')
            info = [f'**{str(meta.verbose_name).capitalize()}** · tabela `{meta.db_table}`']
            descricao = descricao_do_model(model)
            if descricao:
                info.append(descricao)
            saida.append('\n\n'.join(info) + '\n')
            linhas = []
            for campo in meta.fields + meta.many_to_many:
                linhas.append([
                    f'`{campo.name}`', tipo_do_campo(campo, nomes_locais), obrigatorio(campo),
                    padrao_do_campo(campo), celula(descricao_do_campo(campo)),
                ])
            saida.append(tabela(['Campo', 'Tipo', 'Obrigatório', 'Padrão', 'Descrição'], linhas) + '\n')
            restricoes = [', '.join(f'`{c}`' for c in grupo) for grupo in meta.unique_together]
            if restricoes:
                saida.append('Únicos em conjunto: ' + '; '.join(restricoes) + '.\n')
    return '\n'.join(saida)


# --- Rotas e permissões ----------------------------------------------------------------


def rotas_do_projeto():
    """(caminho, url_name, view) de todas as rotas, sem as do admin do Django."""
    from django.urls import URLPattern, URLResolver, get_resolver

    rotas = []

    def percorrer(padroes, prefixo):
        for p in padroes:
            if isinstance(p, URLResolver):
                if p.app_name == 'admin':
                    continue
                percorrer(p.url_patterns, prefixo + str(p.pattern))
            elif isinstance(p, URLPattern):
                rotas.append(('/' + prefixo + str(p.pattern), p.name, p.callback))

    percorrer(get_resolver().url_patterns, '')
    return rotas


def nome_da_view(callback):
    classe = getattr(callback, 'view_class', None)
    alvo = classe or callback
    return f'{alvo.__module__}.{alvo.__qualname__}'


def so_superusuario(callback):
    try:
        fonte = inspect.getsource(inspect.unwrap(callback))
    except (OSError, TypeError):
        return False
    cabeca = fonte.split('def ', 1)[0]
    return 'is_superuser' in cabeca


def gerar_rotas():
    from contas import acesso
    from tests import apoio

    rotulos_area = dict(acesso.AREAS)
    rotulos_nivel = dict(acesso.NIVEIS)
    rotas = rotas_do_projeto()
    status = {200: '200', 302: '302 (redireciona)', 405: '405 (só POST)', None: 'apaga (ver nota)'}

    linhas = []
    for caminho, nome, callback in rotas:
        area = acesso.URL_AREA.get(nome)
        superusuario = so_superusuario(callback)
        if superusuario:
            abrir = enviar = 'só superusuário'
        elif area is None:
            abrir = enviar = 'sem login' if nome == 'login' else 'conta logada'
        else:
            abrir = rotulos_nivel[acesso.NIVEL_EDITAR if nome in acesso.URLS_SEMPRE_EDITAR else acesso.NIVEL_VER]
            enviar = rotulos_nivel[acesso.NIVEL_EDITAR]
            if area in acesso.AREAS_SOMENTE_LEITURA:
                enviar = 'não aceita'
        notas = []
        if nome.endswith('_ajax'):
            notas.append('AJAX: POST com `X-Requested-With`, responde JSON.')
        if nome in apoio.REMOCOES_POR_GET:
            notas.append('Bug conhecido: hoje também apaga num GET, até para quem só tem "ver".')
        if nome in apoio.ROTAS_LIVRES and not superusuario:
            notas.append('Fora do controle por página de propósito.')
        if superusuario and area:
            notas.append('Liberar a área na tela Acessos não basta: a view exige superusuário.')
        catalogo = apoio.CATALOGO.get(nome)
        linhas.append([
            f'`{caminho}`', f'`{nome}`', f'`{nome_da_view(callback)}`',
            rotulos_area.get(area, '—'), abrir, enviar,
            status.get(catalogo[1], str(catalogo[1])) if catalogo else 'fora do catálogo',
            celula(' '.join(notas)),
        ])

    saida = [CABECALHO, '# Rotas e permissões\n']
    saida.append(
        f'O ELO tem {len(rotas)} rotas, fora as do admin do Django em `/admin/`. '
        'Esta página é gerada a partir de `elo/*/urls.py`, de `contas/acesso.py` e do '
        '`CATALOGO` de `elo/tests/apoio.py`.\n')
    saida.append(
        'Toda rota exige uma conta administrativa logada (`is_staff`), menos a de login. '
        'O superusuário passa em tudo. Para as outras contas, a coluna "Para abrir" '
        'diz o nível exigido num GET e "Para enviar" o nível exigido num POST. '
        'O fluxo completo está em [Controle de acesso](../arquitetura/fluxos.md#controle-de-acesso).\n')
    saida.append(
        'A coluna "GET do superusuário" é o que os testes esperam '
        '(`tests/test_controle_acesso.py`).\n')
    saida.append('## Todas as rotas\n')
    saida.append(tabela(
        ['Caminho', 'Nome', 'View', 'Área', 'Para abrir', 'Para enviar', 'GET do superusuário', 'Notas'],
        linhas) + '\n')

    saida.append('## Matriz de permissões por área\n')
    saida.append(
        'O superusuário define, na tela **Acessos**, o nível de cada conta em cada área: '
        'sem acesso, ver, ou ver e editar. Sem registro, vale "sem acesso". '
        'Áreas marcadas como só leitura não aceitam "editar". Uma tela que abre com "ver" '
        'continua exigindo "ver e editar" para salvar o formulário dela (POST).\n')
    matriz = []
    for area, rotulo in acesso.AREAS:
        da_area = [(nome, cb) for _, nome, cb in rotas if acesso.URL_AREA.get(nome) == area]
        telas = [n for n, _ in da_area if apoio.CATALOGO.get(n, (None, None))[1] == 200]
        acoes = [n for n, _ in da_area if n not in telas]
        com_ver = [n for n in telas if n not in acesso.URLS_SEMPRE_EDITAR]
        com_editar = [n for n in telas if n in acesso.URLS_SEMPRE_EDITAR]
        leitura = area in acesso.AREAS_SOMENTE_LEITURA
        nota = ' (a view exige superusuário)' if any(so_superusuario(cb) for _, cb in da_area) else ''
        lista = lambda nomes: celula(', '.join(f'`{n}`' for n in nomes))  # noqa: E731
        matriz.append([
            f'{rotulo} (`{area}`){nota}',
            'sim' if leitura else 'não',
            f'`{acesso.AREA_URL[area]}`',
            lista(com_ver),
            'não se aplica' if leitura else lista(com_editar),
            'não se aplica' if leitura else lista(acoes),
        ])
    saida.append(tabela(
        ['Área', 'Só leitura', 'Página de entrada', 'Telas que abrem com "ver"',
         'Telas que exigem "ver e editar"', 'Ações (exigem "ver e editar" no POST)'],
        matriz) + '\n')
    saida.append(
        'Quem não tem acesso à página pedida vai para a primeira área liberada, na ordem '
        'da tabela. Sem nenhuma área liberada, a sessão é encerrada.\n')
    saida.append(
        '**Bug conhecido, remoções por GET:** `remover_pesquisador`, `remover_unidade` e '
        '`remover_hospital` não exigem POST. Um GET (abrir o link) também apaga, e o '
        'controle de acesso só barra escrita em POST, então até quem só tem "ver" consegue '
        'apagar. Os testes `RemocaoPorGetTests` (`tests/test_controle_acesso.py`) descrevem '
        'o comportamento certo e estão marcados como falha esperada até a correção.\n')
    return '\n'.join(saida)


# --- Listas de domínio -----------------------------------------------------------------

LISTA_LONGA = 15


def models_das_listas(fonte):
    """Lista -> model que ela alimenta, lido das chamadas em projetos/forms.py."""
    mapa = {}
    for model, lista in re.findall(r"_garantir_valores\((\w+),\s*'\w+',\s*([A-Z_]+)\)", fonte):
        mapa[lista] = model
    for model, lista in re.findall(r'\((\w+),\s*([A-Z_]+_(?:INICIAIS|FIXAS))\)', fonte):
        mapa[lista] = model
    mapa.setdefault('VINCULOS_INICIAIS', 'VinculoPesquisador')
    mapa.setdefault('DEMANDAS_INICIAIS', 'DemandaCentro')
    mapa.setdefault('TIPOS_PRODUTO_INICIAIS', 'TipoProduto')
    return mapa


def bloco_lista(nome, modulo, valores, model):
    destino = f'[{model}](modelo-de-dados.md#{ancora(model)})' if model else '—'
    cabeca = f'### `{nome}`\n\nArquivo `{modulo}` · alimenta {destino} · {len(valores)} valores.\n'
    if valores and isinstance(valores[0], tuple):
        corpo = tabela(['Vínculo', 'Conta como membro do HU'],
                       [[celula(v), 'sim' if m else 'não'] for v, m in valores])
    else:
        corpo = '\n'.join(f'- {v}' for v in valores)
    if len(valores) > LISTA_LONGA:
        recuado = '\n'.join('    ' + linha if linha else '' for linha in corpo.split('\n'))
        corpo = f'??? note "Ver os {len(valores)} valores"\n\n{recuado}'
    return f'{cabeca}\n{corpo}\n'


def gerar_listas():
    from projetos import acompanhamento, classificacao, forms

    fonte = (RAIZ / 'elo' / 'projetos' / 'forms.py').read_text(encoding='utf-8')
    mapa = models_das_listas(fonte)

    saida = [CABECALHO, '# Listas de domínio e classificação\n']
    saida.append(
        'Valores que o sistema cria quando faltam, ao abrir os formulários. Ele nunca '
        'apaga: valores vindos da carga da planilha ou criados pela equipe continuam. '
        'A equipe pode criar novos valores pelo botão "+" dos formulários.\n')

    saida.append('## Classificação institucional e detalhamento\n')
    saida.append(
        'Regras de `projetos/classificacao.py`. O detalhamento só aceita as opções da '
        'classificação escolhida. Sem opções, o projeto fica sem detalhamento. '
        'Ver também [Cadastro de projeto](../regras/cadastro-de-projeto.md).\n')
    saida.append(tabela(
        ['Classificação institucional', 'Detalhamentos aceitos'],
        [[celula(c), celula('; '.join(classificacao.DETALHAMENTOS[c]) or 'sem detalhamento')]
         for c in classificacao.CLASSIFICACOES]) + '\n')

    saida.append('## Listas iniciais\n')
    for modulo, objeto in (('elo/projetos/forms.py', forms),
                           ('elo/projetos/acompanhamento.py', acompanhamento)):
        for nome, valor in vars(objeto).items():
            if re.fullmatch(r'[A-Z_]+_(INICIAIS|FIXAS)', nome) and isinstance(valor, list):
                saida.append(bloco_lista(nome, modulo, valor, mapa.get(nome)))
    saida.append(
        'A lista de hospitais da Rede HU Brasil fica em `elo/projetos/hospitais_rede.py` '
        'e é carregada por migração.\n')
    return '\n'.join(saida)


# --- Variáveis de ambiente -------------------------------------------------------------

OBRIGATORIA = re.compile(r'^Obrigatória(?P<quando>[^.]*)\.\s*')


def variaveis_do_modelo():
    """(seção, nome, comentário, exemplo) de cada variável do .env.example.

    O comentário logo acima de uma variável vale para ela e para as seguintes
    sem comentário próprio (ex.: DB_NAME a DB_PORT)."""
    secao, comentario, pendente = '', '', []
    variaveis = []
    for linha in (RAIZ / '.env.example').read_text(encoding='utf-8').splitlines():
        linha = linha.strip()
        titulo = re.fullmatch(r'#\s*---\s*(.+?)\s*---', linha)
        if titulo:
            secao, comentario, pendente = titulo.group(1), '', []
        elif linha.startswith('#'):
            pendente.append(linha.lstrip('#').strip())
        elif '=' in linha:
            if pendente:
                comentario, pendente = ' '.join(pendente), []
            nome, exemplo = linha.split('=', 1)
            variaveis.append((secao, nome, comentario, exemplo))
        elif not linha:
            pendente = []
    return variaveis


def padroes_no_codigo():
    """Valor padrão de cada variável em settings.py e no docker-compose.yml."""
    padroes = {}
    settings = (RAIZ / 'elo' / 'elo' / 'settings.py').read_text(encoding='utf-8')
    # O grupo 2 vem com as aspas: '' (sem padrão) é diferente de "''" (texto vazio).
    for nome, padrao in re.findall(r"os\.environ\.get\(\s*'([A-Z0-9_]+)'\s*(?:,\s*('[^']*'))?\s*\)", settings):
        padroes.setdefault(nome, padrao[1:-1] if padrao else None)
    compose = (RAIZ / 'docker-compose.yml').read_text(encoding='utf-8')
    for nome, padrao in re.findall(r'\$\$?\{([A-Z0-9_]+):-([^}]*)\}', compose):
        padroes.setdefault(nome, padrao)
    return padroes


def gerar_variaveis():
    padroes = padroes_no_codigo()
    saida = [CABECALHO, '# Variáveis de ambiente\n']
    saida.append(
        'Tabela gerada do [`.env.example`](https://github.com/VictorPontual/ELO/blob/dev/.env.example) '
        'e dos valores padrão de `elo/elo/settings.py` e do `docker-compose.yml`. '
        'Como usar o arquivo: [Variáveis de ambiente](../primeiros-passos/variaveis.md).\n')
    saida.append(
        '**Obrigatória:** "sim" vale sempre; "em produção" vale no servidor do hospital; '
        '"com AD" vale quando `AUTH_LDAP_SERVER_URI` está preenchida. '
        '**Padrão no código:** o valor usado quando a variável não existe; "vazio" é texto '
        'vazio e "—" é nenhum valor.\n')
    secao_atual = None
    linhas = []

    def fechar():
        if linhas:
            saida.append(tabela(['Variável', 'Obrigatória', 'Padrão no código', 'Para que serve'], linhas) + '\n')
            linhas.clear()

    for secao, nome, comentario, _ in variaveis_do_modelo():
        if secao != secao_atual:
            fechar()
            saida.append(f'## {secao}\n')
            secao_atual = secao
        marca = OBRIGATORIA.match(comentario)
        if marca:
            quando = marca.group('quando').strip()
            obrigatoria = quando or 'sim'
            comentario = comentario[marca.end():]
        else:
            obrigatoria = 'não'
        padrao = padroes.get(nome)
        if padrao is None:
            texto_padrao = '—'
        elif padrao == '':
            texto_padrao = 'vazio'
        else:
            texto_padrao = f'`{celula(padrao)}`'
        linhas.append([f'`{nome}`', celula(obrigatoria), texto_padrao, celula(comentario)])
    fechar()
    return '\n'.join(saida)


# --- Principal -------------------------------------------------------------------------


def gerar():
    return {
        'modelo-de-dados.md': gerar_modelo_de_dados(),
        'rotas.md': gerar_rotas(),
        'listas.md': gerar_listas(),
        'variaveis.md': gerar_variaveis(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--check', action='store_true',
                        help='só confere; sai com 1 se a referência estiver desatualizada')
    args = parser.parse_args()

    preparar_django()
    arquivos = gerar()
    desatualizados = []
    for nome, conteudo in arquivos.items():
        caminho = DESTINO / nome
        conteudo = conteudo.rstrip('\n') + '\n'
        atual = caminho.read_text(encoding='utf-8') if caminho.exists() else None
        if atual == conteudo:
            continue
        if args.check:
            desatualizados.append(caminho.relative_to(RAIZ).as_posix())
        else:
            caminho.parent.mkdir(parents=True, exist_ok=True)
            caminho.write_text(conteudo, encoding='utf-8', newline='\n')
            print(f'atualizado: {caminho.relative_to(RAIZ).as_posix()}')

    if desatualizados:
        print('Referência desatualizada:', *desatualizados, sep='\n  ')
        print('Rode: python scripts/gerar_referencia_docs.py')
        return 1
    if args.check:
        print('Referência em dia.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
