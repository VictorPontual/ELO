"""Dados dos dashboards, lidos do banco (app `projetos`) no formato de `contrato.py`."""

import unicodedata

from projetos.models import Fomento, Projeto

from . import indicadores as ind
from .contrato import DadosDashboard, DadosProjeto, ItemOrcamento

# Nível acadêmico exato, pelo detalhamento da classificação (ordem importa:
# "pós-doutorado" antes de "doutorado"). Trecho do nome normalizado -> nível.
NIVEIS_POR_SUBTIPO = [
    ('iniciacao', 'Iniciação científica'),
    ('- pic', 'PIC'),
    ('- pit', 'PIT'),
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

# Sem detalhamento, a classificação institucional dá só o grupo do nível
# ("pós-graduação" antes de "graduação", que é trecho dela).
GRUPOS_POR_TIPO = [
    ('pos-gradua', 'Pós-graduação (sem detalhe)'),
    ('gradua', 'Graduação (sem detalhe)'),
]

# Funções da equipe que respondem pelo projeto, na ordem de preferência.
FUNCOES_COORDENACAO = ['Coordenador', 'Pesquisador principal']
VINCULO_NAO_INFORMADO = 'Não informado'


def _norm(texto):
    texto = unicodedata.normalize('NFKD', texto or '').encode('ascii', 'ignore').decode()
    return texto.lower()


def niveis_academicos(tipo_pesq, sub_tipo_pesq):
    """Nível exato pelo detalhamento; sem ele, o grupo que a classificação indica."""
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
    fomentos = list(projeto.fomentos_projeto.all())
    return DadosProjeto(
        sig_id_projeto=projeto.sig_id_projeto,
        titulo=projeto.titulo,
        tipo_pesq=projeto.tipo_pesq,
        sub_tipo_pesq=projeto.sub_tipo_pesq or '',
        tipos_fomento=list(dict.fromkeys(f.tipo for f in fomentos)),
        patrocinado=any(f.tipo != Projeto.TIPO_PROPRIO for f in fomentos),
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
        hub_proponente=projeto.hub_proponente,
        provedor_fomento=' | '.join(dict.fromkeys(f.fonte_id for f in fomentos if f.fonte_id)),
        coordenacao=_coordenacao(participacoes),
        unidades=[u.nome_unidade for u in projeto.unidades.all()],
        participantes=[pa.pesquisador_id for pa in participacoes],
        # O vínculo é da pessoa (fase 3 da Proposta ELO), não da participação.
        vinculos=sorted({
            pa.pesquisador.vinculo_id for pa in participacoes
            if pa.pesquisador.vinculo_id and pa.pesquisador.vinculo_id != VINCULO_NAO_INFORMADO
        }),
        niveis_academicos=niveis_academicos(projeto.tipo_pesq, projeto.sub_tipo_pesq),
    )


def _projetos():
    projetos = Projeto.objects.prefetch_related(
        'classificacoes', 'hospitais_parceiros', 'unidades', 'fomentos_projeto',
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


def carregar():
    return DadosDashboard(_projetos(), _itens_orcamento())
