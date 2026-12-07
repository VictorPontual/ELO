"""Dados dos dashboards, lidos do banco (app `projetos`) no formato de `contrato.py`."""

import unicodedata

from projetos.models import EntregaRelatorio as Entrega, Fomento, Projeto

from . import indicadores as ind
from .contrato import DadosDashboard, DadosProjeto, EntregaRelatorio, ItemOrcamento

# Nível acadêmico exato, pelo subtipo de pesquisa (ordem importa: "pós-doutorado"
# antes de "doutorado"). Trecho do nome normalizado -> nível.
NIVEIS_POR_SUBTIPO = [
    ('inicia', 'Iniciação científica'),
    ('tcc', 'TCC'),
    ('extens', 'Extensão'),
    ('resid', 'Residência'),
    ('especializ', 'Especialização'),
    ('pos-dout', 'Pós-doutorado'),
    ('pos dout', 'Pós-doutorado'),
    ('pos-doc', 'Pós-doutorado'),
    ('pos doc', 'Pós-doutorado'),
    ('posdoc', 'Pós-doutorado'),
    ('mestrad', 'Mestrado'),
    ('doutorad', 'Doutorado'),
]

# Sem subtipo, o tipo de pesquisa da planilha dá só o grupo do nível.
GRUPOS_POR_TIPO = [
    ('strictu', 'Stricto sensu (sem detalhe)'),
    ('stricto', 'Stricto sensu (sem detalhe)'),
    ('latu', 'Lato sensu (sem detalhe)'),
    ('lato', 'Lato sensu (sem detalhe)'),
    ('gradua', 'Graduação (sem detalhe)'),
]

# Funções da equipe que respondem pelo projeto, na ordem de preferência.
FUNCOES_COORDENACAO = ['Coordenador', 'Pesquisador principal']
VINCULO_NAO_INFORMADO = 'Não informado'


def _norm(texto):
    texto = unicodedata.normalize('NFKD', texto or '').encode('ascii', 'ignore').decode()
    return texto.lower()


def niveis_academicos(tipo_pesq, sub_tipo_pesq):
    """Nível exato pelo subtipo; sem ele, o grupo que o tipo de pesquisa indica."""
    sub = _norm(sub_tipo_pesq)
    if sub:
        for trecho, nivel in NIVEIS_POR_SUBTIPO:
            if trecho in sub:
                return [nivel]
    tipo = _norm(tipo_pesq)
    for trecho, grupo in GRUPOS_POR_TIPO:
        if trecho in tipo:
            return [grupo]
    return []


def _coordenacao(participacoes):
    for funcao in FUNCOES_COORDENACAO:
        for pa in participacoes:
            if pa.funcao_id == funcao:
                user = pa.pesquisador.user
                return user.get_full_name() or user.username
    return ''


def _projeto(projeto):
    participacoes = list(projeto.participacao_set.all())
    return DadosProjeto(
        sig_id_projeto=projeto.sig_id_projeto,
        titulo=projeto.titulo,
        tipo_pesq=projeto.tipo_pesq,
        sub_tipo_pesq=projeto.sub_tipo_pesq or '',
        tipo_fomento=projeto.tipo_fomento,
        multicentrico=projeto.multicentrico,
        desenvolvimento_tecnologico=projeto.desenvolvimento_tecnologico,
        parceria_HUB_UNB=projeto.parceria_HUB_UNB,
        envolve_outro_hu=projeto.envolve_outro_hu,
        papel_hub=projeto.get_papel_HUB_multi_display() if projeto.papel_HUB_multi else '',
        hospitais_parceiros=sorted(h.nome_hospital for h in projeto.hospitais_parceiros.all()),
        linhas_pesq=projeto.linhas_pesq or '',
        especialidade_proponente=projeto.especialidade_proponente,
        classificacoes=[c.nome_classificacao for c in projeto.classificacoes.all()],
        data_ent_sig=projeto.data_ent_sig,
        data_lib_analise=projeto.data_lib_analise,
        data_aprovacao_inst=projeto.data_aprovacao_inst,
        inicio_coleta=projeto.inicio_coleta,
        fim_coleta=projeto.fim_coleta,
        parecer_cep=projeto.parecer_cep,
        data_parecer_cep=projeto.data_parecer_cep,
        instituicao_proponente=projeto.instituicao_proponente or '',
        hub_proponente=projeto.HUB_proponente,
        provedor_fomento=projeto.provedor_fomento or '',
        coordenacao=_coordenacao(participacoes),
        unidades=[u.nome_unidade for u in projeto.unidades.all()],
        participantes=[pa.pesquisador_id for pa in participacoes],
        vinculos=sorted({
            pa.vinculo_id for pa in participacoes
            if pa.vinculo_id and pa.vinculo_id != VINCULO_NAO_INFORMADO
        }),
        niveis_academicos=niveis_academicos(projeto.tipo_pesq, projeto.sub_tipo_pesq),
    )


def _projetos():
    projetos = Projeto.objects.prefetch_related(
        'classificacoes', 'hospitais_parceiros', 'unidades',
        'participacao_set__pesquisador__user',
    ).order_by('sig_id_projeto')
    return [_projeto(p) for p in projetos]


def _itens_orcamento():
    """Um valor por fomento; a fonte é o tipo de fonte (próprio pesquisador,
    público nacional...)."""
    return [
        ItemOrcamento(f.projeto_id, f.tipo_fonte or ind.NAO_INFORMADO, f.valor)
        for f in Fomento.objects.order_by('projeto_id', 'id')
    ]


def _entregas_relatorio():
    return [
        EntregaRelatorio(e.projeto_id, e.tipo, e.periodo, e.vencimento, e.data_entrega)
        for e in Entrega.objects.order_by('projeto_id', 'vencimento')
    ]


def carregar():
    return DadosDashboard(_projetos(), _itens_orcamento(), _entregas_relatorio())
