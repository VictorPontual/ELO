"""Cálculo dos alertas de CEP e relatório exibidos no quadrante da Main page.

Regras (decididas com a UGPesq):
- CEP: projeto aprovado institucionalmente que, decorrido o prazo configurado
  (padrão 6 meses) desde a aprovação, ainda não tem parecer do CEP registrado.
  Não entram os projetos com parecer "não se aplica" nem os que não envolvem
  seres humanos (o CEP só é exigido quando há seres humanos).
- Relatório: a contagem começa na aprovação institucional. Em cada ciclo
  (padrão 12 meses) há um relatório parcial na metade e um anual no fim,
  enquanto a coleta não termina; o final vence 30 dias depois do fim da coleta
  (a data atual: uma prorrogação muda o vencimento do final).
- A entrega é registrada na aba Acompanhamento (EntregaRelatorio). Só os
  relatórios que vencem a partir de DATA_CORTE_RELATORIOS geram alerta e contam
  como "no prazo" ou "em atraso"; o alerta fica aceso até a entrega ser
  registrada. Os anteriores ao corte sem entrega aparecem como "sem registro".
"""

from calendar import monthrange
from datetime import date, timedelta

from django.utils import timezone

from .models import ConfiguracaoAlertas

PARCIAL = 'Parcial'
ANUAL = 'Anual'
FINAL = 'Final'
DIAS_RELATORIO_FINAL = 30  # o final vence 30 dias depois do fim da coleta
DATA_CORTE_RELATORIOS = date(2027, 3, 1)

# Situação de cada relatório previsto.
ENTREGUE = 'entregue'
EM_ATRASO = 'em atraso'
SEM_REGISTRO = 'sem registro'
A_VENCER = 'a vencer'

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


def chave_relatorio(relatorio):
    """Identifica um relatório previsto. O final não leva a data, que muda com a prorrogação."""
    if relatorio['tipo'] == FINAL:
        return 'final'
    return f"{relatorio['tipo'].lower()}:{relatorio['prazo'].isoformat()}"


def situacao_relatorios(projeto, ciclo_meses, hoje):
    """Relatórios previstos até o próximo a vencer, cada um com a entrega e a situação.

    Devolve [{'tipo', 'prazo', 'periodo', 'chave', 'entrega', 'situacao', 'no_prazo'}]."""
    if not projeto.data_aprovacao_inst:
        return []
    entregas = {e.chave: e for e in projeto.entregas_relatorio.all()}
    horizonte = adicionar_meses(hoje, max(1, ciclo_meses))
    lista = []
    for rel in relatorios_previstos(projeto.data_aprovacao_inst, projeto.fim_coleta, horizonte, ciclo_meses):
        chave = chave_relatorio(rel)
        entrega = entregas.get(chave)
        if entrega:
            situacao = ENTREGUE
        elif rel['prazo'] > hoje:
            situacao = A_VENCER
        elif rel['prazo'] < DATA_CORTE_RELATORIOS:
            situacao = SEM_REGISTRO
        else:
            situacao = EM_ATRASO
        no_prazo = None
        if entrega and entrega.vencimento >= DATA_CORTE_RELATORIOS:
            no_prazo = entrega.entregue_em <= entrega.vencimento
        lista.append(dict(rel, chave=chave, entrega=entrega, situacao=situacao, no_prazo=no_prazo))
    # Mostra só o primeiro dos que ainda vão vencer.
    primeiro_futuro = next((i for i, r in enumerate(lista) if r['situacao'] == A_VENCER), None)
    if primeiro_futuro is not None:
        lista = [r for i, r in enumerate(lista) if r['situacao'] != A_VENCER or i == primeiro_futuro]
    return lista


def relatorios_em_atraso(projeto, ciclo_meses, hoje):
    """Relatórios vencidos a partir do corte e sem entrega, do mais antigo ao mais novo."""
    return [r for r in situacao_relatorios(projeto, ciclo_meses, hoje) if r['situacao'] == EM_ATRASO]


def relatorio_para_cobrar(projeto, ciclo_meses, hoje):
    """O relatório em atraso mais antigo (ou None): é o que a cobrança cita."""
    atrasados = relatorios_em_atraso(projeto, ciclo_meses, hoje)
    return atrasados[0] if atrasados else None


def calcular_alertas(projetos, config=None, hoje=None):
    """Retorna a lista de alertas para os projetos informados.

    Cada alerta é um dict: {projeto, tipo, titulo, descricao, data_limite,
    dias_atraso}.
    """
    if config is None:
        config = ConfiguracaoAlertas.carregar()
    if hoje is None:
        hoje = timezone.localdate()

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
            atrasados = relatorios_em_atraso(projeto, config.prazo_relatorio_meses, hoje)
            if atrasados:
                rel = atrasados[0]
                outros = len(atrasados) - 1
                alertas.append({
                    'projeto': projeto,
                    'tipo': 'relatorio',
                    'titulo': f'Relatório {rel["tipo"].lower()} pendente',
                    'descricao': (
                        f'Relatório {rel["tipo"].lower()} ({rel["periodo"]}) venceu em '
                        f'{rel["prazo"].strftime("%d/%m/%Y")} e não tem entrega registrada.'
                        + (f' Há mais {outros} relatório(s) em atraso.' if outros else '')
                        + f' Contagem a partir da aprovação institucional em '
                        f'{projeto.data_aprovacao_inst.strftime("%d/%m/%Y")}.'
                    ),
                    'data_limite': rel['prazo'],
                    'dias_atraso': (hoje - rel['prazo']).days,
                })

    # Mais atrasados primeiro.
    alertas.sort(key=lambda a: a['dias_atraso'], reverse=True)
    return alertas
