"""Cálculo dos alertas de CEP e relatório exibidos no quadrante da Main page.

Regras (decididas com a UGPesq):
- CEP: projeto aprovado institucionalmente que, decorrido o prazo configurado
  (padrão 6 meses) desde a aprovação, ainda não tem parecer do CEP registrado.
  Não entram os projetos com parecer "não se aplica" nem os que não envolvem
  seres humanos (o CEP só é exigido quando há seres humanos).
- Relatório: a contagem começa na aprovação institucional. Em cada ciclo
  (padrão 12 meses) há um relatório parcial na metade e um anual no fim,
  enquanto a coleta não termina; o final vence 30 dias depois do fim da coleta.
  Como o ELO ainda não registra a entrega, o alerta mostra só o relatório que
  venceu há até 30 dias: é a hora de cobrar.
"""

from calendar import monthrange
from datetime import date, timedelta

from .models import ConfiguracaoAlertas

PARCIAL = 'Parcial'
ANUAL = 'Anual'
FINAL = 'Final'
DIAS_RELATORIO_FINAL = 30  # o final vence 30 dias depois do fim da coleta
JANELA_ALERTA_RELATORIO = 30  # dias depois do vencimento em que o alerta aparece

CLASSIFICACAO_SEM_HUMANOS = 'NÃO ENVOLVE'  # "Pesquisa QUE NÃO ENVOLVE seres humanos"


def adicionar_meses(data_base, meses):
    """Retorna data_base + `meses`, ajustando o dia para o fim do mês quando preciso."""
    total = data_base.month - 1 + meses
    ano = data_base.year + total // 12
    mes = total % 12 + 1
    dia = min(data_base.day, monthrange(ano, mes)[1])
    return date(ano, mes, dia)


def _tem_parecer_cep(projeto):
    return projeto.parecer_cep in ('sim', 'na') or projeto.data_parecer_cep is not None


def nao_envolve_humanos(classificacoes):
    """True quando o projeto tem classificação e nenhuma envolve seres humanos.

    Sem classificação (planilhas de 2022 e 2023) não dá para saber: conta como
    se envolvesse, para não esconder uma pendência real."""
    nomes = [c.upper() for c in classificacoes]
    return bool(nomes) and all(CLASSIFICACAO_SEM_HUMANOS in n for n in nomes)


def _classificacoes(projeto):
    return [c.nome_classificacao for c in projeto.classificacoes.all()]


def relatorios_previstos(aprovacao, fim_coleta, ate, ciclo_meses=12):
    """Relatórios previstos de um projeto com vencimento até `ate`.

    Devolve [{'tipo', 'prazo', 'periodo'}] em ordem de prazo. Parciais e anuais
    só enquanto a coleta não termina; o final vence 30 dias após o fim da coleta.
    """
    if not aprovacao or ciclo_meses < 1:
        return []
    meio = max(1, ciclo_meses // 2)
    previstos = []
    ciclo = 0
    while True:
        inicio = adicionar_meses(aprovacao, ciclo * ciclo_meses)
        if inicio > ate or (fim_coleta and inicio >= fim_coleta):
            break
        rotulo = f'{ciclo + 1}º ciclo'
        for tipo, meses in ((PARCIAL, meio), (ANUAL, ciclo_meses)):
            prazo = adicionar_meses(aprovacao, ciclo * ciclo_meses + meses)
            if prazo > ate or (fim_coleta and prazo > fim_coleta):
                break
            previstos.append({'tipo': tipo, 'prazo': prazo, 'periodo': rotulo})
        ciclo += 1
    if fim_coleta:
        prazo_final = fim_coleta + timedelta(days=DIAS_RELATORIO_FINAL)
        if prazo_final <= ate:
            previstos.append({'tipo': FINAL, 'prazo': prazo_final, 'periodo': 'Fim da coleta'})
    return previstos


def ultimo_relatorio_vencido(projeto, ciclo_meses, hoje):
    """O relatório previsto mais recente já vencido (ou None)."""
    previstos = relatorios_previstos(
        projeto.data_aprovacao_inst, projeto.fim_coleta, hoje, ciclo_meses
    )
    return previstos[-1] if previstos else None


def calcular_alertas(projetos, config=None, hoje=None):
    """Retorna a lista de alertas para os projetos informados.

    Cada alerta é um dict: {projeto, tipo, titulo, descricao, data_limite,
    dias_atraso}.
    """
    if config is None:
        config = ConfiguracaoAlertas.carregar()
    if hoje is None:
        hoje = date.today()

    alertas = []
    for projeto in projetos:
        # --- Alerta de parecer do CEP ---
        if (
            config.cep_ativo
            and projeto.data_aprovacao_inst
            and not _tem_parecer_cep(projeto)
            and not nao_envolve_humanos(_classificacoes(projeto))
        ):
            limite = adicionar_meses(projeto.data_aprovacao_inst, config.prazo_cep_meses)
            if hoje >= limite:
                alertas.append({
                    'projeto': projeto,
                    'tipo': 'cep',
                    'titulo': 'Parecer do CEP pendente',
                    'descricao': (
                        f'Aprovado institucionalmente em '
                        f'{projeto.data_aprovacao_inst.strftime("%d/%m/%Y")} e sem parecer '
                        f'do CEP há mais de {config.prazo_cep_meses} meses.'
                    ),
                    'data_limite': limite,
                    'dias_atraso': (hoje - limite).days,
                })

        # --- Alerta de relatório ---
        if config.relatorio_ativo and projeto.data_aprovacao_inst:
            rel = ultimo_relatorio_vencido(projeto, config.prazo_relatorio_meses, hoje)
            if rel and (hoje - rel['prazo']).days <= JANELA_ALERTA_RELATORIO:
                alertas.append({
                    'projeto': projeto,
                    'tipo': 'relatorio',
                    'titulo': f'Relatório {rel["tipo"].lower()} pendente',
                    'descricao': (
                        f'Relatório {rel["tipo"].lower()} ({rel["periodo"]}) venceu em '
                        f'{rel["prazo"].strftime("%d/%m/%Y")}. Contagem a partir da aprovação '
                        f'institucional em {projeto.data_aprovacao_inst.strftime("%d/%m/%Y")}.'
                    ),
                    'data_limite': rel['prazo'],
                    'dias_atraso': (hoje - rel['prazo']).days,
                })

    # Mais atrasados primeiro.
    alertas.sort(key=lambda a: a['dias_atraso'], reverse=True)
    return alertas
