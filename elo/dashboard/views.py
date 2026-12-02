from datetime import date

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from . import dados_banco, dados_mock, indicadores

# Cada tela usa o banco (dados_banco) no que o cadastro já tem e o mock
# (dados_mock) no resto; o template marca o que é "dados de exemplo".


def _safe_int(value, fallback):
    try:
        return int(value)
    except (TypeError, ValueError):
        return fallback


def _filtro_tipo(request, projetos):
    """Aplica o filtro ?tipo= (tipo de estudo) e devolve o contexto do seletor."""
    tipos = indicadores.tipos_de_estudo(projetos)
    tipo = request.GET.get('tipo', '')
    if tipo not in tipos:
        tipo = ''
    if tipo:
        projetos = [p for p in projetos if p.tipo_pesq == tipo]
    return projetos, {'tipos': tipos, 'tipo_selecionado': tipo}


@login_required
def dashboard(request):
    """Painel: aprovações, andamento e perfil dos estudos aprovados no ano."""
    hoje = date.today()
    dados = dados_banco.carregar()
    exemplo = dados_mock.carregar(hoje)

    anos_disponiveis = indicadores.anos_aprovacao(dados.projetos)
    ano_padrao = anos_disponiveis[0] if anos_disponiveis else hoje.year
    ano_selecionado = _safe_int(request.GET.get('ano'), ano_padrao)
    if anos_disponiveis and ano_selecionado not in anos_disponiveis:
        ano_selecionado = ano_padrao

    painel = indicadores.painel(dados.projetos, dados.eventos, ano_selecionado, hoje)
    painel_exemplo = indicadores.painel(exemplo.projetos, exemplo.eventos, ano_selecionado, hoje)
    context = {
        'aba': 'painel',
        'anos_disponiveis': anos_disponiveis,
        'ano_selecionado': ano_selecionado,
        'ano_atual': hoje.year,
        'kpis': painel['kpis'],
        'pares': painel['pares'],
        'charts': {
            'periodo': painel['periodo'],
            **painel['barras'],
            # Ainda sem campo no cadastro.
            'hospital': painel_exemplo['barras']['hospital'],
            'niveis': painel_exemplo['barras']['niveis'],
        },
    }
    return render(request, 'dashboard/dashboard.html', context)


@login_required
def mais_indicadores(request):
    hoje = date.today()
    dados = dados_banco.carregar()
    exemplo = dados_mock.carregar(hoje)
    real = indicadores.mais_indicadores(dados.projetos, dados.eventos, dados.relatorios, hoje)
    # Quase tudo depende de tramitação, relatórios e campos que o cadastro ainda
    # não tem: vem do exemplo, e só o que existe no banco é trocado.
    mais = indicadores.mais_indicadores(exemplo.projetos, exemplo.eventos, exemplo.relatorios, hoje)
    for chave in ('com_parecer', 'parecer_na'):
        mais['etica'][chave] = real['etica'][chave]
    mais['execucao']['coleta_vencida'] = real['execucao']['coleta_vencida']
    mais['especialidades'] = real['especialidades']
    context = {
        'aba': 'mais',
        **mais,
        'charts': {
            'taxa_devolucao': mais['taxa_devolucao'],
            'motivos': mais['motivos'],
            'vinculos': mais['vinculos'],
            'especialidades': mais['especialidades'],
            'trl': mais['trl'],
            'produtos_esperados': mais['produtos_esperados'],
        },
    }
    return render(request, 'dashboard/mais.html', context)


@login_required
def tempo_por_etapa(request):
    dados = dados_mock.carregar()
    projetos, filtro = _filtro_tipo(request, dados.projetos)
    context = {
        'aba': 'tempo',
        **filtro,
        **indicadores.tempo_por_etapa(projetos, dados.eventos),
    }
    return render(request, 'dashboard/tempo.html', context)


@login_required
def financeiro(request):
    dados = dados_banco.carregar()
    exemplo = dados_mock.carregar()
    projetos, filtro = _filtro_tipo(request, dados.projetos)
    fin = indicadores.financeiro(projetos, dados.itens_orcamento)
    # O cadastro só tem o valor total de cada fomento: rubrica, custo e
    # ressarcimento do HU vêm do exemplo (sem o filtro, que é dos tipos reais).
    fin_exemplo = indicadores.financeiro(exemplo.projetos, exemplo.itens_orcamento)
    for chave in ('custo_hu', 'ressarcimento', 'saldo_hu'):
        fin['kpis'][chave] = fin_exemplo['kpis'][chave]
    for chave in ('rubrica', 'custo_hospital'):
        fin['barras'][chave] = fin_exemplo['barras'][chave]
    context = {
        'aba': 'financeiro',
        **filtro,
        **fin,
        'charts': fin['barras'],
    }
    return render(request, 'dashboard/financeiro.html', context)


@login_required
def relatorios(request):
    hoje = date.today()
    dados = dados_mock.carregar(hoje)
    context = {
        'aba': 'relatorios',
        **indicadores.relatorios(dados.projetos, dados.relatorios, hoje, request.GET.get('situacao', 'todos')),
    }
    return render(request, 'dashboard/relatorios.html', context)
