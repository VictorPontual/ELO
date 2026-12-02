from datetime import date

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from projetos.models import ConfiguracaoAlertas

from . import dados_mock, indicadores, retratos

# Os dados vêm de um retrato (`retratos.carregar`): o atual, lido do banco, ou um
# antigo escolhido no seletor. O que ainda não existe no banco usa o exemplo
# (`dados_mock`) e aparece marcado na tela; quando o dado passar a existir, a
# troca é automática (`_sem_dado`).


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


def _sem_dado(dados):
    """Blocos de dados que ainda não existem no banco (usam o exemplo)."""
    projetos = dados.projetos
    return {
        'eventos': not dados.eventos,
        'relatorios': not dados.relatorios,
        'orcamento_detalhado': not any(i.rubrica for i in dados.itens_orcamento),
        'hospital': not any(p.hospital for p in projetos),
        'tcle': not any(p.tcle for p in projetos),
        'centros': not any(p.centros for p in projetos),
        'trl': not any(p.trl for p in projetos),
        'produtos': not any(p.produtos_esperados or p.produtos_gerados for p in projetos),
        'extensoes': all(p.extensoes_prazo is None for p in projetos),
        'acesso': not any(p.dias_acessos is not None or p.dias_pedido_base is not None for p in projetos),
        'vinculos': not any(p.vinculos for p in projetos),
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
    sem = _sem_dado(dados)

    anos_disponiveis = indicadores.anos_aprovacao(dados.projetos)
    ano_padrao = anos_disponiveis[0] if anos_disponiveis else hoje.year
    ano_selecionado = _safe_int(request.GET.get('ano'), ano_padrao)
    if anos_disponiveis and ano_selecionado not in anos_disponiveis:
        ano_selecionado = ano_padrao

    painel = indicadores.painel(dados.projetos, dados.eventos, ano_selecionado, hoje)
    if sem['hospital']:
        exemplo = dados_mock.carregar(hoje)
        hospital = indicadores.painel(exemplo.projetos, exemplo.eventos, ano_selecionado, hoje)['barras']['hospital']
    else:
        hospital = painel['barras']['hospital']
    perfil = indicadores.perfil_cadastro(dados.projetos)
    context = {
        'aba': 'painel',
        **contexto_retrato,
        'exemplo': sem,
        'anos_disponiveis': anos_disponiveis,
        'ano_selecionado': ano_selecionado,
        'ano_atual': hoje.year,
        'kpis': painel['kpis'],
        'pares': painel['pares'],
        'total_unidades': perfil['total_unidades'],
        'charts': {
            'periodo': painel['periodo'],
            **painel['barras'],
            'hospital': hospital,
            'fluxo': indicadores.fluxo_por_ano(dados.projetos, hoje),
            'unidades': perfil['unidades'],
            'instituicoes': perfil['instituicoes'],
        },
    }
    return render(request, 'dashboard/dashboard.html', context)


@login_required
def mais_indicadores(request):
    dados, hoje, contexto_retrato = _retrato(request)
    sem = _sem_dado(dados)
    mais = indicadores.mais_indicadores(dados.projetos, dados.eventos, dados.relatorios, hoje)

    if any(sem.values()):
        exemplo = dados_mock.carregar(hoje)
        ex = indicadores.mais_indicadores(exemplo.projetos, exemplo.eventos, exemplo.relatorios, hoje)
        # Cada bloco sem dado no banco vem do exemplo.
        if sem['eventos']:
            mais['kpis'], mais['taxa_devolucao'], mais['motivos'] = ex['kpis'], ex['taxa_devolucao'], ex['motivos']
            for chave in ('cep_mediana', 'cep_p90', 'cep_pct_prazo'):
                mais['etica'][chave] = ex['etica'][chave]
        if sem['tcle']:
            mais['etica']['dispensas_tcle'] = ex['etica']['dispensas_tcle']
        if sem['centros']:
            for chave in ('multicentricos', 'centros', 'centros_tcle_vigente', 'anuencia_mediana'):
                mais['etica'][chave] = ex['etica'][chave]
        if sem['trl']:
            mais['inovacao'], mais['trl'] = ex['inovacao'], ex['trl']
        if sem['acesso']:
            mais['acesso'] = ex['acesso']
        if sem['produtos']:
            mais['produtos_esperados'] = ex['produtos_esperados']
            mais['execucao']['produtos_gerados'] = ex['execucao']['produtos_gerados']
        if sem['relatorios']:
            for chave in ('pct_no_prazo', 'mediana_analise', 'coleta_vencida_sem_relatorio', 'pct_conclusao'):
                mais['execucao'][chave] = ex['execucao'][chave]
        if sem['extensoes']:
            mais['execucao']['extensoes_prazo'] = ex['execucao']['extensoes_prazo']
        if sem['vinculos']:
            mais['vinculos'] = ex['vinculos']

    cadastro = indicadores.execucao_cadastro(
        dados.projetos, hoje, ConfiguracaoAlertas.carregar().prazo_cep_meses
    )
    context = {
        'aba': 'mais',
        **contexto_retrato,
        'exemplo': sem,
        **mais,
        'cadastro': cadastro,
        'charts': {
            'taxa_devolucao': mais['taxa_devolucao'],
            'motivos': mais['motivos'],
            'vinculos': mais['vinculos'],
            'especialidades': mais['especialidades'],
            'trl': mais['trl'],
            'produtos_esperados': mais['produtos_esperados'],
            'encerradas_por_ano': cadastro['encerradas_por_ano'],
            'duracao_coleta': cadastro['duracao_coleta'],
            'tecnologico_por_especialidade': cadastro['tecnologico_por_especialidade'],
            'pessoas_por_projetos': cadastro['pessoas_por_projetos'],
        },
    }
    return render(request, 'dashboard/mais.html', context)


@login_required
def tempo_por_etapa(request):
    dados, hoje, contexto_retrato = _retrato(request)
    sem = _sem_dado(dados)
    projetos, filtro = _filtro_tipo(request, dados.projetos)
    marcos = indicadores.tempo_entre_marcos(projetos, hoje)
    if sem['eventos']:
        # Sem eventos no banco: as etapas vêm do exemplo (sem o filtro, que é dos tipos reais).
        exemplo = dados_mock.carregar(hoje)
        etapas = indicadores.tempo_por_etapa(exemplo.projetos, exemplo.eventos)
    else:
        etapas = indicadores.tempo_por_etapa(projetos, dados.eventos)
    context = {
        'aba': 'tempo',
        **contexto_retrato,
        'exemplo': sem,
        **filtro,
        'marcos': marcos,
        **etapas,
        'charts': {'tempo_por_ano': marcos['por_ano']},
    }
    return render(request, 'dashboard/tempo.html', context)


@login_required
def financeiro(request):
    dados, hoje, contexto_retrato = _retrato(request)
    sem = _sem_dado(dados)
    projetos, filtro = _filtro_tipo(request, dados.projetos)
    fin = indicadores.financeiro(projetos, dados.itens_orcamento)
    if sem['orcamento_detalhado'] or sem['hospital']:
        # O cadastro só tem o valor total de cada fomento: rubrica, custo e
        # ressarcimento do HU vêm do exemplo (sem o filtro, que é dos tipos reais).
        exemplo = dados_mock.carregar(hoje)
        fin_exemplo = indicadores.financeiro(exemplo.projetos, exemplo.itens_orcamento)
        if sem['orcamento_detalhado']:
            for chave in ('custo_hu', 'ressarcimento', 'saldo_hu'):
                fin['kpis'][chave] = fin_exemplo['kpis'][chave]
            fin['barras']['rubrica'] = fin_exemplo['barras']['rubrica']
        fin['barras']['custo_hospital'] = fin_exemplo['barras']['custo_hospital']
    cadastro = indicadores.financeiro_cadastro(projetos, dados.itens_orcamento)
    context = {
        'aba': 'financeiro',
        **contexto_retrato,
        'exemplo': sem,
        **filtro,
        **fin,
        'cadastro': cadastro,
        'charts': {**fin['barras'], 'provedores': cadastro['provedores']},
    }
    return render(request, 'dashboard/financeiro.html', context)


@login_required
def relatorios(request):
    dados, hoje, contexto_retrato = _retrato(request)
    sem = _sem_dado(dados)
    filtro = request.GET.get('situacao', 'todos')
    if sem['relatorios']:
        exemplo = dados_mock.carregar(hoje)
        rel = indicadores.relatorios(exemplo.projetos, exemplo.relatorios, hoje, filtro)
    else:
        rel = indicadores.relatorios(dados.projetos, dados.relatorios, hoje, filtro)
    context = {
        'aba': 'relatorios',
        **contexto_retrato,
        'exemplo': sem,
        **rel,
        'terminando': indicadores.coletas_terminando(dados.projetos, hoje),
    }
    return render(request, 'dashboard/relatorios.html', context)
