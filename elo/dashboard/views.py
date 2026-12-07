from datetime import date

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from projetos.models import ConfiguracaoAlertas

from . import indicadores, retratos

# Os dados vêm de um retrato (`retratos.carregar`): o atual, lido do banco, ou um
# antigo escolhido no seletor. Só aparecem blocos com dado real; um bloco cujo
# dado ainda não foi preenchido por ninguém fica escondido (`_tem_dado`).


def _safe_int(value, fallback):
    try:
        return int(value)
    except (TypeError, ValueError):
        return fallback


def _retrato(request):
    """Dados, o "hoje" das contas e o contexto do seletor de retratos."""
    dados, retrato, atual = retratos.carregar(_safe_int(request.GET.get('retrato'), None))
    hoje = date.today() if atual else retrato.criado_em_brasilia.date()
    return dados, hoje, {
        'retrato': retrato,
        'retrato_atual': atual,
        'retratos': retratos.listar(),
        'retrato_qs': '' if atual else f'retrato={retrato.pk}',
    }


def _tem_dado(projetos):
    """Campos que existem no cadastro mas podem ainda não ter sido preenchidos."""
    return {
        'parceiros': any(p.hospitais_parceiros for p in projetos),
        'papel_hub': any(p.papel_hub for p in projetos),
        'vinculos': any(p.vinculos for p in projetos),
        'niveis': any(p.niveis_academicos for p in projetos),
    }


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
    dados, hoje, contexto_retrato = _retrato(request)

    anos_disponiveis = indicadores.anos_aprovacao(dados.projetos)
    ano_padrao = anos_disponiveis[0] if anos_disponiveis else hoje.year
    ano_selecionado = _safe_int(request.GET.get('ano'), ano_padrao)
    if anos_disponiveis and ano_selecionado not in anos_disponiveis:
        ano_selecionado = ano_padrao

    painel = indicadores.painel(dados.projetos, ano_selecionado, hoje)
    perfil = indicadores.perfil_cadastro(dados.projetos)
    context = {
        'aba': 'painel',
        **contexto_retrato,
        'tem': _tem_dado(dados.projetos),
        'anos_disponiveis': anos_disponiveis,
        'ano_selecionado': ano_selecionado,
        'ano_atual': hoje.year,
        'kpis': painel['kpis'],
        'pares': painel['pares'],
        'total_unidades': perfil['total_unidades'],
        'charts': {
            'periodo': painel['periodo'],
            **painel['barras'],
            'fluxo': indicadores.fluxo_por_ano(dados.projetos, hoje),
            'unidades': perfil['unidades'],
            'instituicoes': perfil['instituicoes'],
        },
    }
    return render(request, 'dashboard/dashboard.html', context)


@login_required
def mais_indicadores(request):
    dados, hoje, contexto_retrato = _retrato(request)
    mais = indicadores.mais_indicadores(
        dados.projetos, hoje, ConfiguracaoAlertas.carregar().prazo_cep_meses
    )
    context = {
        'aba': 'mais',
        **contexto_retrato,
        'tem': _tem_dado(dados.projetos),
        **mais,
        'charts': {
            chave: mais[chave] for chave in (
                'vinculos', 'especialidades', 'encerradas_por_ano', 'duracao_coleta',
                'tecnologico_por_especialidade', 'pessoas_por_projetos',
            )
        },
    }
    return render(request, 'dashboard/mais.html', context)


@login_required
def tempo_por_etapa(request):
    dados, hoje, contexto_retrato = _retrato(request)
    projetos, filtro = _filtro_tipo(request, dados.projetos)
    marcos = indicadores.tempo_entre_marcos(projetos, hoje)
    context = {
        'aba': 'tempo',
        **contexto_retrato,
        **filtro,
        'marcos': marcos,
        'charts': {'tempo_por_ano': marcos['por_ano']},
    }
    return render(request, 'dashboard/tempo.html', context)


@login_required
def financeiro(request):
    dados, hoje, contexto_retrato = _retrato(request)
    projetos, filtro = _filtro_tipo(request, dados.projetos)
    fin = indicadores.financeiro(projetos, dados.itens_orcamento)
    context = {
        'aba': 'financeiro',
        **contexto_retrato,
        **filtro,
        **fin,
        'charts': fin['barras'],
    }
    return render(request, 'dashboard/financeiro.html', context)


@login_required
def relatorios(request):
    dados, hoje, contexto_retrato = _retrato(request)
    config = ConfiguracaoAlertas.carregar()
    rel = indicadores.relatorios(
        dados.projetos, hoje, config.prazo_relatorio_meses,
        dados.entregas_relatorio, config.relatorio_cobrar_desde,
    )
    context = {
        'aba': 'relatorios',
        **contexto_retrato,
        **rel,
        'charts': {'por_tipo': rel['por_tipo']},
    }
    return render(request, 'dashboard/relatorios.html', context)
