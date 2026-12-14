"""Histórico do projeto (trilha de eventos).

Ponto único de gravação. As alterações feitas pela tela de edição são achadas
comparando uma "foto" do projeto antes e depois de salvar: assim nenhum campo
alterado fica sem registro, mesmo os que entrarem em fases futuras.
"""
from datetime import date, datetime
from decimal import Decimal

from .models import DelineamentoMetodologico, EventoProjeto, Projeto

# Campos que não são dados do projeto ou já têm evento próprio.
_IGNORAR = {'sig_id_projeto', 'nis_enviado_em'}
_CAMPOS_PARECER = {'parecer_cep', 'data_parecer_cep'}


def _texto(valor):
    if valor is None or valor == '':
        return ''
    if isinstance(valor, bool):
        return 'Sim' if valor else 'Não'
    if isinstance(valor, datetime):
        return valor.strftime('%d/%m/%Y %H:%M')
    if isinstance(valor, date):
        return valor.strftime('%d/%m/%Y')
    if isinstance(valor, Decimal):
        inteiro, _, centavos = f'{valor:,.2f}'.partition('.')
        return f"{inteiro.replace(',', '.')},{centavos}"
    return str(valor)


def _valor_campo(obj, campo):
    if campo.choices:
        return getattr(obj, f'get_{campo.name}_display')() if getattr(obj, campo.attname) not in (None, '') else ''
    if campo.is_relation:
        return getattr(obj, campo.attname)  # nome da lista de domínio (a chave é o nome)
    return getattr(obj, campo.attname)


def _rotulo(campo):
    from .forms import LABELS_PROJETO
    rotulo = LABELS_PROJETO.get(campo.name) or str(campo.verbose_name)
    rotulo = rotulo.rstrip(' *')
    return rotulo[:1].upper() + rotulo[1:]


def foto(projeto):
    """{rótulo do campo: valor em texto} com tudo o que a tela de edição altera."""
    projeto = Projeto.objects.get(pk=projeto.pk)  # sempre o que está gravado
    dados = {}
    for campo in Projeto._meta.concrete_fields:
        if campo.name in _IGNORAR:
            continue
        dados[(campo.name, _rotulo(campo))] = _texto(_valor_campo(projeto, campo))
    dados[('classificacoes', 'Tipo de pesquisa')] = ', '.join(
        sorted(c.nome_classificacao for c in projeto.classificacoes.all()))
    dados[('demandas', 'Demandas ao centro de pesquisa')] = ', '.join(
        sorted(d.nome for d in projeto.demandas.all()))
    dados[('fomentos', 'Fomento')] = '; '.join(
        f'{f.tipo} ({f.fonte_id})' if f.fonte_id else f.tipo
        for f in projeto.fomentos_projeto.order_by('id'))
    met = DelineamentoMetodologico.objects.filter(projeto=projeto).first()
    for campo in DelineamentoMetodologico._meta.concrete_fields:
        if campo.name == 'projeto':
            continue
        rotulo = 'Metodologia' if campo.name == 'metodologia' else f'Metodologia – {campo.verbose_name}'
        dados[('met_' + campo.name, rotulo)] = _texto(_valor_campo(met, campo)) if met else ''
    dados[('met_fontes_dados', 'Metodologia – fontes de dados')] = ', '.join(
        sorted(f.nome for f in met.fontes_dados.all())) if met else ''
    return dados


def registrar(projeto, tipo, descricao='', usuario=None, campo='', antigo='', novo=''):
    return EventoProjeto.objects.create(
        projeto=projeto, tipo=tipo, descricao=descricao, campo=campo,
        valor_antigo=antigo, valor_novo=novo,
        usuario=usuario if getattr(usuario, 'is_authenticated', False) else None,
    )


def registrar_diferencas(projeto, antes, usuario=None):
    """Grava um evento por campo que mudou desde a foto `antes`. Devolve quantos."""
    depois = foto(projeto)
    eventos = []
    for chave, novo in depois.items():
        antigo = antes.get(chave, '')
        if antigo == novo:
            continue
        nome, rotulo = chave
        tipo = 'parecer' if nome in _CAMPOS_PARECER else EventoProjeto.ALTERACAO
        eventos.append(EventoProjeto(
            projeto=projeto, tipo=tipo, campo=rotulo, valor_antigo=antigo, valor_novo=novo,
            usuario=usuario if getattr(usuario, 'is_authenticated', False) else None,
        ))
    EventoProjeto.objects.bulk_create(eventos)
    return len(eventos)
