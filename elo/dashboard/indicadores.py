"""Cálculo dos indicadores dos dashboards.

Cada função recebe listas de objetos de `contrato.py` (projetos e itens de
orçamento) e devolve dados prontos para o template e o Chart.js. As views só
montam o contexto. Só há contas sobre dados que existem no cadastro: o que
falta está nas issues do repositório no GitHub.

Séries para gráfico seguem o formato {'labels': [...], 'values': [...]}.
Tempos são em dias úteis (segunda a sexta; feriados não são descontados).
"""

import math
from collections import Counter, defaultdict
from datetime import timedelta
from decimal import Decimal
from statistics import median

from datetime import date

from projetos.alertas import (
    FINAL, adicionar_meses, nao_envolve_humanos,
    relatorios_previstos as calendario_relatorios,
)

FONTES_EXTERNAS = (
    # Tipos de fonte do cadastro que contam como recurso externo. Ficam de fora
    # "PRÓPRIO PESQUISADOR", "OUTRA" e os fomentos sem tipo (NAO_INFORMADO).
    'EDITAL DE AGÊNCIAS DE FOMENTO', 'PÚBLICO NACIONAL', 'PÚBLICO INTERNACIONAL',
    'PRIVADO NACIONAL', 'PRIVADO INTERNACIONAL',
)

NAO_INFORMADO = 'Não informado'
OUTROS = 'Outros'

# Barras com muitas categorias mostram as primeiras e somam o resto em "Outros".
LIMITE_PARCEIROS = 8
LIMITE_UNIDADES = 10
LIMITE_INSTITUICOES = 8

MESES_SEM_PARECER_CEP = 6  # igual ao padrão do alerta do app de projetos
JANELAS_RELATORIO = (30, 90, 180)  # dias corridos até o vencimento
JANELA_LISTA_RELATORIO = 90
FAIXAS_DURACAO_COLETA = [  # (rótulo, meses até)
    ('Até 6 meses', 6), ('6 a 12 meses', 12), ('12 a 24 meses', 24), ('24 meses ou mais', None),
]
FAIXAS_ORCAMENTO = [  # (rótulo, valor até)
    ('Até R$ 1 mil', 1_000), ('R$ 1 mil a 10 mil', 10_000), ('R$ 10 mil a 100 mil', 100_000),
    ('R$ 100 mil a 1 mi', 1_000_000), ('Acima de R$ 1 mi', None),
]
FAIXAS_PROJETOS_POR_PESSOA = [  # (rótulo, projetos até)
    ('1 projeto', 1), ('2 projetos', 2), ('3 projetos', 3), ('4 a 5', 5), ('6 a 10', 10), ('Mais de 10', None),
]


# ---------------------------------------------------------------------------
# Utilitários
# ---------------------------------------------------------------------------

def dias_uteis(inicio, fim):
    """Dias úteis de `inicio` (exclusive) até `fim` (inclusive). 0 se fim <= inicio."""
    if not inicio or not fim or fim <= inicio:
        return 0
    semanas, resto = divmod((fim - inicio).days, 7)
    total = semanas * 5
    dia_semana = inicio.weekday()
    for i in range(1, resto + 1):
        if (dia_semana + i) % 7 < 5:
            total += 1
    return total


def mediana(valores):
    valores = list(valores)
    return round(median(valores), 1) if valores else None


def percentil(valores, p):
    """Percentil pelo método do posto mais próximo (nearest-rank)."""
    valores = sorted(valores)
    if not valores:
        return None
    posto = max(1, math.ceil(p / 100 * len(valores)))
    return valores[posto - 1]


def percentual(parte, total):
    return round(100 * parte / total) if total else None


def serie(contagem, limite=None):
    """Counter -> {'labels', 'values'} em ordem decrescente."""
    itens = contagem.most_common(limite)
    return {
        'labels': [str(rotulo) for rotulo, _ in itens],
        'values': [float(v) if isinstance(v, Decimal) else v for _, v in itens],
    }


def serie_com_outros(contagem, limite):
    """Como `serie`, mas soma as categorias além do limite em "Outros" (no fim)."""
    itens = contagem.most_common()
    resto = sum(v for _, v in itens[limite:])
    serie_ = serie(Counter(dict(itens[:limite])))
    if resto:
        serie_['labels'].append(OUTROS)
        serie_['values'].append(float(resto) if isinstance(resto, Decimal) else resto)
    return serie_


def serie_ordenada(contagem, ordem):
    """Série na ordem dada (inclui categorias zeradas)."""
    return {
        'labels': [str(rotulo) for rotulo in ordem],
        'values': [contagem[rotulo] for rotulo in ordem],
    }


def parse_linhas_pesquisa(texto_linhas):
    if not texto_linhas:
        return []
    texto_normalizado = texto_linhas.replace(';', ',').replace('\n', ',')
    return [item.strip() for item in texto_normalizado.split(',') if item.strip()]


def contar(projetos, categorias_fn, limite=None):
    """Conta categorias (uma lista por projeto) e devolve a série."""
    contagem = Counter()
    for projeto in projetos:
        for categoria in categorias_fn(projeto):
            if categoria:
                contagem[categoria] += 1
    return serie(contagem, limite)


def par_sim_nao(projetos, valor_fn, rotulo_sim, rotulo_nao):
    """Par sim/não: contagens, rótulos e percentual do 'sim'.

    `valor_fn` pode devolver None (não informado): esses projetos ficam fora do
    par e aparecem em `sem_info`."""
    valores = [valor_fn(p) for p in projetos]
    sim = sum(1 for v in valores if v)
    sem_info = sum(1 for v in valores if v is None)
    nao = len(valores) - sim - sem_info
    return {
        'rotulo_sim': rotulo_sim, 'sim': sim,
        'rotulo_nao': rotulo_nao, 'nao': nao,
        'sem_info': sem_info,
        'pct_sim': percentual(sim, sim + nao),
    }


def dos_projetos(objetos, projetos):
    """Restringe itens de orçamento aos projetos informados (ex.: filtro por tipo)."""
    ids = {p.sig_id_projeto for p in projetos}
    return [o for o in objetos if o.projeto_id in ids]


def tipos_de_estudo(projetos):
    """Classificações institucionais presentes (para o filtro do painel)."""
    return sorted({p.tipo_pesq for p in projetos if p.tipo_pesq})


def _faixa(valor, faixas, inclusivo=False):
    """Rótulo da primeira faixa cujo limite é maior que o valor (ou igual, se
    `inclusivo`); a última faixa não tem limite."""
    for rotulo, ate in faixas:
        if ate is None or valor < ate or (inclusivo and valor == ate):
            return rotulo
    return faixas[-1][0]


# ---------------------------------------------------------------------------
# Gráficos dinâmicos
# ---------------------------------------------------------------------------
# Cada gráfico tem controles (o usuário escolhe o que ver) e uma "visão"
# pré-calculada para cada combinação de escolhas. A chave da visão é o valor de
# cada controle, na ordem dos controles, unidos por "|". O dashboard.js monta
# os controles e troca a visão; o template só põe o card.
#
# Um controle `multiplo` vira uma fileira de bolhas: o usuário liga várias
# opções e o gráfico mostra uma série por opção ligada (a visão de cada uma,
# lado a lado). Só faz sentido quando as visões das opções dividem o mesmo eixo
# (ex.: indicadores por período). As visões continuam uma por opção.

def controle(nome, rotulo, opcoes, antes='', depois='', padrao=None, multiplo=False):
    """`opcoes`: (valor, rótulo) ou (valor, rótulo, grupo). `antes`/`depois`
    são o texto da frase do título em volta do controle. Com `multiplo`,
    `padrao` é a lista das opções que começam ligadas."""
    lista = [{'valor': o[0], 'rotulo': o[1], 'grupo': o[2] if len(o) > 2 else ''} for o in opcoes]
    if padrao is None:
        padrao = lista[0]['valor'] if lista else ''
        if multiplo:
            padrao = [padrao] if padrao else []
    return {
        'nome': nome, 'rotulo': rotulo, 'antes': antes, 'depois': depois, 'opcoes': lista,
        'padrao': padrao, 'multiplo': multiplo,
    }


def visao(serie_, titulo, nota='', formato='num', orientacao='h', destaque=None, rodape='',
          tipo='barra', nome_serie='', total=None):
    """`orientacao`: 'h' (barras horizontais) ou 'v' (colunas). `destaque`:
    índice da barra realçada (período em curso). `tipo`: 'barra' ou 'linha'.
    `nome_serie`: nome da série quando várias dividem o gráfico. `total`: base
    para mostrar em percentual quando as séries têm tamanhos diferentes."""
    return {
        'titulo': titulo, 'nota': nota, 'formato': formato, 'orientacao': orientacao,
        'labels': serie_['labels'], 'values': serie_['values'],
        'destaque': destaque, 'rodape': rodape, 'tipo': tipo, 'serie': nome_serie, 'total': total,
    }


def grafico(controles, visoes, inicio=''):
    """`visoes`: {(valor de cada controle, ...): visao}. `inicio`: texto fixo
    que abre a frase do título, antes dos controles."""
    return {
        'inicio': inicio,
        'controles': controles,
        'visoes': {'|'.join(chave): v for chave, v in visoes.items()},
    }


def milhar(n):
    return f'{n:,.0f}'.replace(',', '.')


# ---------------------------------------------------------------------------
# Painel
# ---------------------------------------------------------------------------

def aprovados(projetos):
    return [p for p in projetos if p.data_aprovacao_inst]


def _coleta_iniciada(projeto, hoje):
    return bool(projeto.inicio_coleta) and projeto.inicio_coleta <= hoje


def em_andamento(projetos, hoje):
    """Pesquisas em andamento (Proposta ELO): aprovadas e com o fim da coleta
    ainda não passado (ou sem fim informado)."""
    return [p for p in projetos if p.data_aprovacao_inst and (not p.fim_coleta or p.fim_coleta >= hoje)]


def pesquisadores_ativos(projetos, hoje):
    """Pessoas nas equipes das pesquisas em andamento."""
    return {pessoa for p in em_andamento(projetos, hoje) for pessoa in p.participantes}


def anos_aprovacao(projetos):
    return sorted({p.data_aprovacao_inst.year for p in aprovados(projetos)}, reverse=True)


def situacao_estudos(projetos, hoje):
    """Concluídos, em andamento, aguardando início e em tramitação."""
    contagem = Counter({
        'Concluídos': 0, 'Em andamento': 0, 'Aguardando início': 0, 'Em tramitação': 0,
    })
    for p in projetos:
        if p.fim_coleta and p.fim_coleta < hoje:
            contagem['Concluídos'] += 1
        elif _coleta_iniciada(p, hoje):
            contagem['Em andamento'] += 1
        elif p.data_aprovacao_inst:
            contagem['Aguardando início'] += 1
        else:
            contagem['Em tramitação'] += 1
    return serie(contagem)


def painel(projetos, ano, hoje):
    """KPIs do Painel. `ano` recorta as aprovações do ano."""
    todos_aprovados = aprovados(projetos)
    aprovados_ano = [p for p in todos_aprovados if p.data_aprovacao_inst.year == ano]
    return {
        'aprovados_acumulado': len(todos_aprovados),
        'primeiro_ano': min((p.data_aprovacao_inst.year for p in todos_aprovados), default=None),
        'em_andamento': len(em_andamento(projetos, hoje)),
        'aprovados_ano': len(aprovados_ano),
        'multicentricos': sum(1 for p in aprovados_ano if p.multicentrico),
        'tecnologicos': sum(1 for p in aprovados_ano if p.desenvolvimento_tecnologico == 'sim'),
    }


# Ao longo do tempo: (chave, rótulo, data de cada projeto que entra na conta).
INDICADORES_TEMPO = [
    ('entradas', 'Entradas no SIG', lambda p, hoje: p.data_ent_sig),
    ('aprovacoes', 'Aprovações institucionais', lambda p, hoje: p.data_aprovacao_inst),
    ('iniciadas', 'Coletas iniciadas',
     lambda p, hoje: p.inicio_coleta if _coleta_iniciada(p, hoje) else None),
    ('encerradas', 'Coletas encerradas',
     lambda p, hoje: p.fim_coleta if p.fim_coleta and p.fim_coleta < hoje else None),
    ('andamento', 'Estudos em andamento',
     lambda p, hoje: p.inicio_coleta if _coleta_iniciada(p, hoje) and (not p.fim_coleta or p.fim_coleta >= hoje)
     else None),
]
ROTULOS_PERIODO = {
    'trimestre': ['1º tri', '2º tri', '3º tri', '4º tri'],
    'bimestre': ['jan–fev', 'mar–abr', 'mai–jun', 'jul–ago', 'set–out', 'nov–dez'],
}
MESES_PERIODO = {'trimestre': 3, 'bimestre': 2}
NOTAS_TEMPO = {
    'iniciadas': 'Pela data de início da coleta que já passou.',
    'encerradas': 'Pela data de fim da coleta que já passou.',
    'andamento': 'Coleta iniciada e sem encerramento, contada pela data de início da coleta.',
}


def ao_longo_do_tempo(projetos, ano, hoje):
    """Entradas, aprovações e coletas por ano, ou por trimestre/bimestre de `ano`."""
    datas = {
        chave: [d for d in (data_fn(p, hoje) for p in projetos) if d]
        for chave, _, data_fn in INDICADORES_TEMPO
    }
    anos_com_dado = {d.year for lista in datas.values() for d in lista}
    anos = list(range(min(anos_com_dado), max(max(anos_com_dado), hoje.year) + 1)) if anos_com_dado else []

    visoes = {}
    for chave, rotulo, _ in INDICADORES_TEMPO:
        por_ano = Counter(d.year for d in datas[chave])
        s = serie_ordenada(por_ano, anos)
        s['labels'] = [str(a) for a in anos]
        visoes[(chave, 'ano')] = visao(
            s, f'{rotulo} por ano', orientacao='v', nota=NOTAS_TEMPO.get(chave, ''), nome_serie=rotulo,
            rodape=f'Total: {milhar(sum(s["values"]))}' if anos else '',
        )
        for gr, meses in MESES_PERIODO.items():
            valores = [0] * len(ROTULOS_PERIODO[gr])
            for d in datas[chave]:
                if d.year == ano:
                    valores[(d.month - 1) // meses] += 1
            atual = (hoje.month - 1) // meses if ano == hoje.year else None
            rotulos = [r + (' (em curso)' if i == atual else '') for i, r in enumerate(ROTULOS_PERIODO[gr])]
            visoes[(chave, gr)] = visao(
                {'labels': rotulos, 'values': valores},
                f'{rotulo} por {gr} de {ano}', orientacao='v', destaque=atual, nome_serie=rotulo,
                nota=' '.join(filter(None, [NOTAS_TEMPO.get(chave, ''),
                                            'Período em curso em tom mais claro.' if atual is not None else ''])),
                rodape=f'Total em {ano}: {milhar(sum(valores))}',
            )
        acumulado, soma = [], 0
        for v in s['values']:
            soma += v
            acumulado.append(soma)
        visoes[(chave, 'acumulado')] = visao(
            {'labels': list(s['labels']), 'values': acumulado}, f'{rotulo}: acumulado até cada ano',
            orientacao='v', nota=NOTAS_TEMPO.get(chave, ''), tipo='linha', nome_serie=rotulo,
            rodape=f'Total: {milhar(soma)}' if anos else '',
        )
    return grafico(
        [
            controle('indicador', 'Indicadores', [(c, r) for c, r, _ in INDICADORES_TEMPO],
                     padrao=['entradas', 'aprovacoes'], multiplo=True),
            controle('periodo', 'Agrupar por', [('ano', 'ano'), ('trimestre', 'trimestre'), ('bimestre', 'bimestre'),
                                                 ('acumulado', 'acumulado')],
                     antes='por'),
        ],
        visoes,
        inicio='Fluxo dos estudos',
    )


def _instituicao(nome):
    """Agrupa as variações de nome: HUB/Ebserh e as unidades da UnB."""
    if not nome:
        return NAO_INFORMADO
    if nome.upper().startswith('HUB'):
        return 'HUB/Ebserh'
    if nome.upper().startswith('UNB/'):
        return 'UnB – ' + nome[4:].strip()
    return nome


# Pares sim/não: (chave, título, valor de cada projeto, rótulo do sim, rótulo do não).
PARES = [
    ('tecnologico', 'Desenvolvimento tecnológico', lambda p: p.desenvolvimento_tecnologico == 'sim',
     'Desenvolvimento tecnológico', 'Sem desenv. tecnológico'),
    ('multicentrico', 'Multicêntrico ou unicêntrico', lambda p: p.multicentrico, 'Multicêntrico', 'Unicêntrico'),
    ('outro_hu', 'Com outro HU da rede Ebserh', lambda p: p.envolve_outro_hu, 'Com outro HU', 'Somente o HU'),
    ('integracao', 'Integração HU–IES', lambda p: p.parceria_HUB_UNB, 'Com integração', 'Sem integração'),
    ('hu_proponente', 'HU proponente', lambda p: p.hub_proponente, 'Proposto pelo HU', 'Por outra instituição'),
    ('membro_hu', 'Equipe com membro do HU', lambda p: p.membro_hu_na_equipe if p.participantes else None,
     'Com membro do HU', 'Sem membro do HU'),
]
SEM_METODOLOGIA = 'Não informada'
SEM_INFORMACAO = 'Sem informação'


def _serie_par(projetos, valor_fn, rotulo_sim, rotulo_nao):
    par = par_sim_nao(projetos, valor_fn, rotulo_sim, rotulo_nao)
    s = {'labels': [rotulo_sim, rotulo_nao], 'values': [par['sim'], par['nao']]}
    if par['sem_info']:
        s['labels'].append(SEM_INFORMACAO)
        s['values'].append(par['sem_info'])
    nota = f'{par["pct_sim"]}% {rotulo_sim.lower()}, entre os que têm a informação.' if par['pct_sim'] is not None else ''
    return s if any(s['values']) else {'labels': [], 'values': []}, nota


def perfil_projetos(projetos, ano, hoje, tem):
    """Distribuição dos projetos por dimensão, nas aprovadas em `ano` ou em todos.

    `tem`: campos que já têm dado (dimensões sem dado ficam de fora)."""
    recortes = {
        'ano': ('aprovadas em', [p for p in aprovados(projetos) if p.data_aprovacao_inst.year == ano]),
        'todos': ('todos os projetos', projetos),
    }

    def dimensoes(lista):
        multicentricos = [p for p in lista if p.multicentrico]
        unidades = contar(lista, lambda p: p.unidades, limite=LIMITE_UNIDADES)
        total_unidades = len({u for p in lista for u in p.unidades})
        d = [
            ('situacao', 'Situação dos estudos', 'Estudos', situacao_estudos(lista, hoje),
             'Concluído: fim da coleta já passou. Em tramitação: ainda sem aprovação institucional.'),
            ('tipo', 'Classificação institucional', 'Estudos',
             contar(lista, lambda p: [p.tipo_pesq or NAO_INFORMADO], limite=10), ''),
            ('classificacao', 'Tipo de pesquisa', 'Estudos', contar(lista, lambda p: p.classificacoes),
             'Envolvimento de seres humanos.'),
            ('metodologia', 'Metodologia', 'Estudos',
             contar(lista, lambda p: [p.metodologia or SEM_METODOLOGIA]),
             'Delineamento metodológico principal. Projetos antigos podem estar sem a informação.'),
            ('linhas', 'Linhas de pesquisa', 'Estudos',
             contar(lista, lambda p: parse_linhas_pesquisa(p.linhas_pesq), limite=12),
             'As 12 mais frequentes. Um projeto pode ter várias linhas.'),
        ]
        if tem.get('niveis'):
            d.append(('niveis', 'Níveis acadêmicos', 'Estudos', contar(lista, lambda p: p.niveis_academicos),
                      'Pelo detalhamento da classificação, quando informado; sem ele, o grupo que a '
                      'classificação institucional indica ("sem detalhe").'))
        for chave, titulo, valor_fn, sim, nao in PARES:
            s, nota = _serie_par(lista, valor_fn, sim, nao)
            d.append((chave, titulo, 'Características', s, nota))
        d.append(('fomento', 'Tipo de fomento', 'Financiamento',
                  contar(lista, lambda p: p.tipos_fomento or [NAO_INFORMADO], limite=10),
                  'Cada tipo marcado no estudo conta.'))
        d.append(('instituicoes', 'Instituição proponente', 'Instituições',
                  serie_com_outros(Counter(_instituicao(p.instituicao_proponente) for p in lista),
                                   LIMITE_INSTITUICOES),
                  'Quem propôs o estudo.'))
        d.append(('unidades', 'Unidades do hospital envolvidas', 'Instituições', unidades,
                  f'As {len(unidades["labels"])} que mais aparecem, de {total_unidades} unidades.'
                  if total_unidades else ''))
        if tem.get('parceiros'):
            d.append(('parceiros', 'Hospitais parceiros', 'Instituições',
                      serie_com_outros(Counter(h for p in multicentricos for h in p.hospitais_parceiros),
                                       LIMITE_PARCEIROS),
                      'Outros hospitais nos estudos multicêntricos.'))
        if tem.get('papel_hub'):
            d.append(('papel_hub', 'Papel do HUB nos multicêntricos', 'Instituições',
                      contar(multicentricos, lambda p: [p.papel_hub]),
                      'Coordenador, coparticipante ou participante.'))
        return d

    visoes, opcoes = {}, None
    for recorte, (texto, lista) in recortes.items():
        dims = dimensoes(lista)
        if opcoes is None:
            opcoes = [(chave, titulo, grupo) for chave, titulo, grupo, _, _ in dims]
        sufixo = f'{texto} {ano}' if recorte == 'ano' else texto
        for chave, titulo, _, s, nota in dims:
            visoes[(chave, recorte)] = visao(
                s, f'{titulo}: {sufixo}', nota=nota,
                rodape=f'{milhar(len(lista))} projetos no recorte.',
                nome_serie=sufixo, total=len(lista),
            )
    return grafico(
        [
            controle('dimensao', 'Dimensão', opcoes),
            controle('recorte', 'Recortes', [('ano', f'aprovadas em {ano}'), ('todos', 'todos os projetos')],
                     padrao=['ano'], multiplo=True),
        ],
        visoes,
    )


# ---------------------------------------------------------------------------
# Mais indicadores
# ---------------------------------------------------------------------------

def _tem_parecer(projeto):
    return projeto.parecer_cep in ('sim', 'na') or bool(projeto.data_parecer_cep)


def mais_indicadores(projetos, hoje, meses_sem_parecer=MESES_SEM_PARECER_CEP, pesquisadores=()):
    """Ética, execução, inovação, equipe e produtos, a partir do cadastro.

    `pesquisadores`: DadosPesquisador (formação e vínculo de cada pessoa)."""
    # Mesma regra do alerta: aprovado há mais do prazo, sem parecer e envolvendo
    # seres humanos (sem classificação conta como envolvendo).
    sem_parecer = [
        p for p in projetos
        if p.data_aprovacao_inst and adicionar_meses(p.data_aprovacao_inst, meses_sem_parecer) <= hoje
        and not _tem_parecer(p) and not nao_envolve_humanos(p.classificacoes)
    ]
    encerradas = Counter(p.fim_coleta.year for p in projetos if p.fim_coleta and p.fim_coleta < hoje)
    duracoes = Counter(
        _faixa((p.fim_coleta - p.inicio_coleta).days / 30.44, FAIXAS_DURACAO_COLETA)
        for p in projetos if p.inicio_coleta and p.fim_coleta and p.fim_coleta >= p.inicio_coleta
    )
    projetos_por_pessoa = Counter(pessoa for p in projetos for pessoa in set(p.participantes))
    pessoas = Counter(
        _faixa(n, FAIXAS_PROJETOS_POR_PESSOA, inclusivo=True) for n in projetos_por_pessoa.values()
    )
    maximo = max(projetos_por_pessoa.values(), default=0)
    tecnologicos = [p for p in projetos if p.desenvolvimento_tecnologico == 'sim']

    # Gráfico "Equipe e execução": (chave, título, série, nota).
    dimensoes = [
        ('especialidades', 'Estudos por especialidade',
         contar(projetos, lambda p: [p.especialidade_proponente], limite=10),
         'As 10 especialidades proponentes com mais estudos.'),
        ('tecnologico', 'Desenvolvimento tecnológico por especialidade',
         contar(tecnologicos, lambda p: [p.especialidade_proponente], limite=8),
         f'{len(tecnologicos)} projetos de desenvolvimento tecnológico, todos os anos.'),
        ('duracao', 'Duração planejada da coleta',
         serie_ordenada(duracoes, [r for r, _ in FAIXAS_DURACAO_COLETA]),
         'Do início ao fim da coleta informados no cadastro.'),
        ('pessoas', 'Pessoas por número de projetos',
         serie_ordenada(pessoas, [r for r, _ in FAIXAS_PROJETOS_POR_PESSOA]),
         f'{milhar(len(projetos_por_pessoa))} pessoas nas equipes; quem está em mais projetos '
         f'participa de {maximo}.'),
    ]
    if any(p.vinculos for p in projetos):
        dimensoes.append(('vinculos', 'Equipe por tipo de vínculo', contar(projetos, lambda p: p.vinculos),
                          'Projetos com pelo menos uma pessoa de cada vínculo (sem os "não informado").'))
    ativos = pesquisadores_ativos(projetos, hoje)
    por_id = {pe.id: pe for pe in pesquisadores}
    caracteristicas = Counter(
        f'{por_id[i].formacao or NAO_INFORMADO} · {por_id[i].vinculo or "vínculo não informado"}'
        for i in ativos if i in por_id
    )
    if caracteristicas:
        dimensoes.append(('caracteristicas', 'Pesquisadores ativos por formação e vínculo',
                          serie(caracteristicas, 12),
                          'Pessoas nas equipes das pesquisas em andamento, cada uma contada uma vez.'))
    produtos = Counter(t for p in projetos for t in p.produtos_gerados)
    if produtos:
        dimensoes.append(('produtos', 'Produtos científicos gerados por tipo', serie(produtos),
                          f'{milhar(sum(produtos.values()))} produtos gerados registrados na aba Acompanhamento.'))
    opcoes = [(chave, titulo) for chave, titulo, _, _ in dimensoes]
    visoes = {(chave,): visao(s, titulo, nota=nota) for chave, titulo, s, nota in dimensoes}

    return {
        'etica': {
            'com_parecer': sum(1 for p in projetos if p.parecer_cep == 'sim' or p.data_parecer_cep),
            'parecer_na': sum(1 for p in projetos if p.parecer_cep == 'na'),
            'sem_humanos': sum(1 for p in projetos if nao_envolve_humanos(p.classificacoes)),
            'sem_classificacao': sum(1 for p in projetos if not p.classificacoes),
            'sem_parecer_cep': len(sem_parecer),
            'sem_parecer_sem_classificacao': sum(1 for p in sem_parecer if not p.classificacoes),
            'meses_sem_parecer': meses_sem_parecer,
        },
        'execucao': {
            'coleta_encerrada': sum(encerradas.values()),
            'em_andamento': len(em_andamento(projetos, hoje)),
        },
        'tecnologicos': len(tecnologicos),
        'pessoas': len(projetos_por_pessoa),
        'pesquisadores_ativos': len(ativos),
        'membros_hu_ativos': sum(1 for i in ativos if i in por_id and por_id[i].membro_hu),
        'produtos_gerados': sum(produtos.values()),
        'maximo_projetos_pessoa': maximo,
        'grafico': grafico([controle('dimensao', 'Dimensão', opcoes)], visoes),
    }


# ---------------------------------------------------------------------------
# Tempo entre as datas do cadastro
# ---------------------------------------------------------------------------

# Intervalos entre datas do cadastro: (nome, data inicial, data final). A
# aprovação institucional é a data da carta de anuência, que vem antes do CEP.
# O 4º item, quando True, desconta os dias parados esperando o pesquisador.
MARCOS = [
    ('Entrada no SIG → liberação para análise', 'data_ent_sig', 'data_lib_analise', False),
    ('Liberação → aprovação institucional (anuência)', 'data_lib_analise', 'data_aprovacao_inst', False),
    ('Entrada no SIG → aprovação institucional (anuência)', 'data_ent_sig', 'data_aprovacao_inst', False),
    ('Aprovação institucional → parecer do CEP', 'data_aprovacao_inst', 'data_parecer_cep', False),
    ('Aprovação institucional → início da coleta', 'data_aprovacao_inst', 'inicio_coleta', False),
    ('Entrada no SIG → parecer do CEP (tempo total até a ética)', 'data_ent_sig', 'data_parecer_cep', False),
    ('Parecer do CEP → assinatura do instrumento', 'data_parecer_cep', 'data_assinatura_instrumento', False),
    ('Tempo líquido institucional (liberação → aprovação, sem as pendências)',
     'data_lib_analise', 'data_aprovacao_inst', True),
]
LIQUIDO = len(MARCOS) - 1


def dias_de_pendencia(projeto, inicio, fim, hoje):
    """Dias úteis parados com o pesquisador dentro de (inicio, fim]."""
    total = 0
    for devolvido, retornou in projeto.pendencias:
        a = max(date.fromisoformat(devolvido), inicio)
        b = min(date.fromisoformat(retornou) if retornou else hoje, fim)
        total += dias_uteis(a, b)
    return total


def _dias(projeto, inicio, fim, liquido, hoje):
    a, b = getattr(projeto, inicio), getattr(projeto, fim)
    dias = dias_uteis(a, b)
    if liquido:
        dias = max(0, dias - dias_de_pendencia(projeto, a, b, hoje))
    return dias


def _intervalo(projetos, inicio, fim, hoje, liquido=False):
    """Dias úteis entre duas datas, só quando estão em ordem e a final já passou.

    Devolve (tempos, fora_de_ordem)."""
    tempos, fora = [], 0
    for p in projetos:
        a, b = getattr(p, inicio), getattr(p, fim)
        if not a or not b or b > hoje:
            continue
        if b < a:
            fora += 1
        else:
            tempos.append(_dias(p, inicio, fim, liquido, hoje))
    return tempos, fora


def tempo_entre_marcos(projetos, hoje):
    """Tempo entre as datas que o cadastro tem."""
    linhas = []
    for nome, inicio, fim, liquido in MARCOS:
        tempos, fora = _intervalo(projetos, inicio, fim, hoje, liquido)
        linhas.append({
            'nome': nome, 'n': len(tempos), 'fora_de_ordem': fora,
            'mediana': mediana(tempos), 'p90': percentil(tempos, 90),
        })
    return {
        'marcos': linhas,
        'kpis': {
            'mediana_liberacao': linhas[0]['mediana'],
            'medidos_liberacao': linhas[0]['n'],
            'mediana_aprovacao': linhas[2]['mediana'],
            'medidos_aprovacao': linhas[2]['n'],
            'mediana_cep_pos': linhas[3]['mediana'],
            'medidos_cep_pos': linhas[3]['n'],
            'mediana_inicio': linhas[4]['mediana'],
            'medidos_inicio': linhas[4]['n'],
            'mediana_etica': linhas[5]['mediana'],
            'medidos_etica': linhas[5]['n'],
            'mediana_liquido': linhas[LIQUIDO]['mediana'],
            'medidos_liquido': linhas[LIQUIDO]['n'],
        },
        'grafico': tempo_por_ano(projetos, hoje),
    }


MEDIDAS_TEMPO = [('mediana', 'Mediana', mediana), ('p90', 'P90', lambda v: percentil(v, 90))]


def tempo_por_ano(projetos, hoje):
    """Mediana ou P90 de cada intervalo de `MARCOS`, pelo ano da data final."""
    visoes = {}
    for i, (nome, inicio, fim, liquido) in enumerate(MARCOS):
        por_ano = defaultdict(list)
        for p in projetos:
            a, b = getattr(p, inicio), getattr(p, fim)
            if a and b and a <= b <= hoje:
                por_ano[b.year].append(_dias(p, inicio, fim, liquido, hoje))
        anos = sorted(por_ano)
        n = sum(len(v) for v in por_ano.values())
        for medida, rotulo, fn in MEDIDAS_TEMPO:
            visoes[(medida, str(i))] = visao(
                {'labels': [str(a) for a in anos], 'values': [fn(por_ano[a]) for a in anos]},
                f'{rotulo} de {nome}, por ano', formato='dias', orientacao='v',
                tipo='linha', nome_serie=nome,
                nota='Dias úteis, pelo ano da segunda data. P90: 9 em cada 10 estudos levaram até esse tempo.'
                if medida == 'p90' else 'Dias úteis, pelo ano da segunda data.',
                rodape=f'{milhar(n)} estudos medidos.' if n else '',
            )
    return grafico(
        [
            controle('medida', 'Medida', [(m, r) for m, r, _ in MEDIDAS_TEMPO], depois='do tempo por ano'),
            controle('etapa', 'Etapas', [(str(i), nome) for i, (nome, _, _, _) in enumerate(MARCOS)],
                     padrao=['2'], multiplo=True),
        ],
        visoes,
    )


# ---------------------------------------------------------------------------
# Financeiro (valor de orçamento informado em cada estudo)
# ---------------------------------------------------------------------------

def _soma(itens):
    return sum((i.valor for i in itens), Decimal('0'))


def financeiro(projetos, itens_orcamento):
    projeto_por_id = {p.sig_id_projeto: p for p in projetos}
    itens = dos_projetos(itens_orcamento, projetos)
    por_projeto = defaultdict(list)
    for item in itens:
        por_projeto[item.projeto_id].append(item)

    agrupamentos = [  # (chave, rótulo, grupo de cada item)
        ('fonte', 'fonte', lambda item: item.fonte or NAO_INFORMADO),
        ('tipo', 'classificação institucional', lambda item: projeto_por_id[item.projeto_id].tipo_pesq or NAO_INFORMADO),
        ('provedor', 'fonte de fomento', lambda item: projeto_por_id[item.projeto_id].provedor_fomento or NAO_INFORMADO),
    ]
    visoes = {}
    for chave, rotulo, grupo_fn in agrupamentos:
        valor, estudos = Counter(), defaultdict(set)
        for item in itens:
            valor[grupo_fn(item)] += item.valor
            estudos[grupo_fn(item)].add(item.projeto_id)
        visoes[('valor', chave)] = visao(
            serie(valor), f'Orçamento por {rotulo}', formato='brl',
            nota='Soma do valor de orçamento informado em cada estudo.',
        )
        visoes[('estudos', chave)] = visao(
            serie(Counter({g: len(ids) for g, ids in estudos.items()})), f'Estudos com orçamento por {rotulo}',
            nota='Estudos com orçamento informado. Um estudo com mais de uma fonte conta em cada uma.'
            if chave == 'fonte' else 'Estudos com orçamento informado.',
        )

    totais = {pid: _soma(lista) for pid, lista in por_projeto.items()}
    maiores = sorted(
        (
            {
                'codigo': pid,
                'titulo': projeto_por_id[pid].titulo,
                'tipo': projeto_por_id[pid].tipo_pesq or NAO_INFORMADO,
                'total': total,
            }
            for pid, total in totais.items()
        ),
        key=lambda m: m['total'], reverse=True,
    )

    faixas_estudos, faixas_somas = Counter(), defaultdict(Decimal)
    for total in totais.values():
        faixa = _faixa(total, FAIXAS_ORCAMENTO)
        faixas_estudos[faixa] += 1
        faixas_somas[faixa] += total
    soma_geral = _soma(itens)
    anos = sorted(projeto_por_id[pid].data_ent_sig.year for pid in totais if projeto_por_id[pid].data_ent_sig)

    return {
        'kpis': {
            'total': soma_geral,
            'externos': _soma(i for i in itens if i.fonte in FONTES_EXTERNAS),
            'mediana_estudo': median(totais.values()) if totais else None,
            'com_orcamento': len(totais),
            'total_estudos': len(projetos),
        },
        'grafico': grafico(
            [
                controle('medida', 'Medida', [('valor', 'Orçamento em R$'), ('estudos', 'Estudos com orçamento')]),
                controle('agrupamento', 'Agrupar por', [(c, r) for c, r, _ in agrupamentos], antes='por'),
            ],
            visoes,
        ),
        'faixas': [
            {
                'faixa': rotulo, 'estudos': faixas_estudos[rotulo], 'soma': faixas_somas[rotulo],
                'pct_soma': round(100 * faixas_somas[rotulo] / soma_geral) if soma_geral else None,
            }
            for rotulo, _ in FAIXAS_ORCAMENTO
        ],
        'primeiro_ano_orcamento': anos[0] if anos else None,
        'maiores': maiores[:8],
        'patrocinio': patrocinio(projetos),
    }


def patrocinio(projetos):
    """Orçamento estimado × captado (GRU + aquisições lançadas), só dos patrocinados."""
    patrocinados = [p for p in projetos if p.patrocinado]
    com_orcamento = [p for p in patrocinados if p.orcamento_global is not None]
    estimado = sum((p.orcamento_global for p in com_orcamento), Decimal('0'))
    captado = sum((p.captado or Decimal('0') for p in patrocinados), Decimal('0'))
    return {
        'patrocinados': len(patrocinados),
        'com_orcamento': len(com_orcamento),
        'estimado': estimado,
        'captado': captado,
        'diferenca': estimado - captado,
        'pct_captado': round(100 * captado / estimado) if estimado else None,
    }


# ---------------------------------------------------------------------------
# Relatórios (calendário da UGPesq + entregas registradas na aba Acompanhamento)
# ---------------------------------------------------------------------------

def relatorios(projetos, hoje, ciclo_meses=12, entregas=(), cobrar_desde=None):
    """Vencimentos e entregas dos relatórios parciais, anuais e finais.

    A contagem começa na aprovação institucional (ver `projetos.alertas`). Os
    relatórios com entrega registrada saem da lista. Pendentes são os vencidos
    sem entrega a partir de `cobrar_desde` (a mesma regra do alerta da tela de
    projetos); os anteriores não foram anotados no ELO e ficam de fora.
    `entregas`: EntregaRelatorio do contrato (projeto, tipo, período e datas)."""
    entregue = {(e.projeto_id, e.tipo, e.periodo) for e in entregas}
    ate = hoje + timedelta(days=max(JANELAS_RELATORIO))
    previstos = []
    for p in aprovados(projetos):
        for rel in calendario_relatorios(p.data_aprovacao_inst, p.fim_coleta, ate, ciclo_meses):
            if (p.sig_id_projeto, rel['tipo'], rel['periodo']) in entregue:
                continue
            faltam = (rel['prazo'] - hoje).days
            if faltam >= 0 or cobrar_desde is None or rel['prazo'] >= cobrar_desde:
                previstos.append({**rel, 'projeto': p, 'faltam': faltam})

    a_vencer = [r for r in previstos if r['faltam'] >= 0]
    pendentes = [r for r in previstos if r['faltam'] < 0]
    lista = sorted(
        (r for r in previstos if r['faltam'] <= JANELA_LISTA_RELATORIO),
        key=lambda r: (r['prazo'], r['projeto'].sig_id_projeto),
    )
    no_prazo = sum(1 for e in entregas if e.data_entrega <= e.vencimento)
    return {
        'janelas': [
            {
                'dias': d,
                'n': sum(1 for r in a_vencer if r['faltam'] <= d),
                'finais': sum(1 for r in a_vencer if r['faltam'] <= d and r['tipo'] == FINAL),
            }
            for d in JANELAS_RELATORIO
        ],
        'janela_maxima': max(JANELAS_RELATORIO),
        'pendentes': len(pendentes),
        'cobrar_desde': cobrar_desde,
        'entregas': {
            'total': len(entregas),
            'no_prazo': no_prazo,
            'com_atraso': len(entregas) - no_prazo,
            'pct_no_prazo': percentual(no_prazo, len(entregas)) if entregas else None,
        },
        'janela_lista': JANELA_LISTA_RELATORIO,
        'ciclo_meses': ciclo_meses,
        'grafico': _grafico_relatorios(previstos, cobrar_desde),
        'lista': [
            {
                'codigo': r['projeto'].sig_id_projeto,
                'titulo': r['projeto'].titulo,
                'coordenacao': r['projeto'].coordenacao or '—',
                'tipo': r['tipo'],
                'periodo': r['periodo'],
                'prazo': r['prazo'],
                'faltam': r['faltam'],
                'venceu_ha': -r['faltam'] if r['faltam'] < 0 else None,
            }
            for r in lista
        ],
    }


FAIXAS_PRAZO_RELATORIO = [  # (rótulo, dias até o vencimento, até)
    ('Em atraso', -1),
    ('Vencem em até 30 d', 30),
    ('Em 31 a 90 d', 90),
    ('Em 91 a 180 d', 180),
]


def _grafico_relatorios(previstos, cobrar_desde=None):
    """Relatórios sem entrega por tipo ou por prazo (em atraso desde o corte e os que vencem em até 180 dias)."""
    por_prazo = Counter(_faixa(r['faltam'], [(rotulo, ate) for rotulo, ate in FAIXAS_PRAZO_RELATORIO],
                               inclusivo=True) for r in previstos)
    vazio = not previstos
    nota = (f'Sem entrega registrada: vencem nos próximos {max(JANELAS_RELATORIO)} dias ou estão em atraso'
            + (f' (vencidos a partir de {cobrar_desde:%d/%m/%Y}).' if cobrar_desde else '.'))
    return grafico(
        [controle('agrupamento', 'Agrupar por', [('tipo', 'tipo'), ('prazo', 'prazo')], antes='por')],
        {
            ('tipo',): visao(serie(Counter(r['tipo'] for r in previstos)), 'Relatórios pendentes por tipo',
                             nota=nota),
            ('prazo',): visao(
                {'labels': [], 'values': []} if vazio
                else serie_ordenada(por_prazo, [r for r, _ in FAIXAS_PRAZO_RELATORIO]),
                'Relatórios pendentes por prazo', nota=nota,
            ),
        },
        inicio='Relatórios pendentes',
    )
