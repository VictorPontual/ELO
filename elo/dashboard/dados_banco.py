"""Dados reais dos dashboards, lidos do banco (app `projetos`).

Entrega os mesmos objetos de `dados_mock.py` (é o contrato que `indicadores.py`
usa). Cada fonte tem a sua função: quando um dado novo passar a existir no
banco (eventos de tramitação, relatórios, orçamento detalhado, campos novos do
projeto), basta preenchê-lo aqui no mesmo formato. As telas trocam sozinhas o
exemplo pelo dado real assim que ele aparece (ver `views._sem_dado`).
"""

from projetos.models import Fomento, Projeto

from . import indicadores as ind
from .dados_mock import DadosDashboard, ItemOrcamentoMock, ProjetoMock


# O tipo de pesquisa da planilha já diz o nível acadêmico, agrupado e um só por
# projeto. O nível exato (PIC, mestrado...) ainda não vem na carga.
NIVEIS_POR_TIPO = [
    ('strictu', 'Stricto sensu'),
    ('stricto', 'Stricto sensu'),
    ('latu', 'Lato sensu'),
    ('lato', 'Lato sensu'),
    ('gradua', 'Graduação'),
]

# Funções da equipe que respondem pelo projeto, na ordem de preferência.
FUNCOES_COORDENACAO = ['Coordenador', 'Pesquisador principal']
VINCULO_NAO_INFORMADO = 'Não informado'


def _niveis(tipo_pesq):
    tipo = (tipo_pesq or '').lower()
    for trecho, nivel in NIVEIS_POR_TIPO:
        if trecho in tipo:
            return [nivel]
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
    return ProjetoMock(
        sig_id_projeto=projeto.sig_id_projeto,
        titulo=projeto.titulo,
        tipo_pesq=projeto.tipo_pesq,
        tipo_fomento=projeto.tipo_fomento,
        multicentrico=projeto.multicentrico,
        desenvolvimento_tecnologico=projeto.desenvolvimento_tecnologico,
        parceria_HUB_UNB=projeto.parceria_HUB_UNB,
        com_outro_hu=bool(projeto.hospitais_parceiros.all()),
        linhas_pesq=projeto.linhas_pesq,
        especialidade_proponente=projeto.especialidade_proponente,
        classificacoes=[c.nome_classificacao for c in projeto.classificacoes.all()],
        data_aprovacao_inst=projeto.data_aprovacao_inst,
        inicio_coleta=projeto.inicio_coleta,
        fim_coleta=projeto.fim_coleta,
        parecer_cep=projeto.parecer_cep,
        coordenacao=_coordenacao(participacoes),
        vinculos=sorted({
            pa.vinculo_id for pa in participacoes
            if pa.vinculo_id and pa.vinculo_id != VINCULO_NAO_INFORMADO
        }),
        niveis_academicos=_niveis(projeto.tipo_pesq),
        data_ent_sig=projeto.data_ent_sig,
        data_lib_analise=projeto.data_lib_analise,
        data_parecer_cep=projeto.data_parecer_cep,
        instituicao_proponente=projeto.instituicao_proponente or '',
        hub_proponente=projeto.HUB_proponente,
        provedor_fomento=projeto.provedor_fomento or '',
        unidades=[u.nome_unidade for u in projeto.unidades.all()],
        participantes=[pa.pesquisador_id for pa in participacoes],
    )


def _projetos():
    projetos = Projeto.objects.prefetch_related(
        'classificacoes', 'hospitais_parceiros', 'unidades',
        'participacao_set__pesquisador__user',
    ).order_by('sig_id_projeto')
    return [_projeto(p) for p in projetos]


def _itens_orcamento():
    """Hoje: um valor por fomento, sem rubrica; a fonte é o tipo de fonte
    (próprio pesquisador, público nacional...), que tem poucas categorias.
    Quando houver orçamento detalhado, devolver um item por despesa com a
    rubrica e quem custeia (ver `indicadores.RUBRICAS` e `FONTES`)."""
    return [
        ItemOrcamentoMock(f.projeto_id, '', f.tipo_fonte or ind.NAO_INFORMADO, f.valor)
        for f in Fomento.objects.order_by('projeto_id', 'id')
    ]


def _eventos():
    """Eventos de tramitação (entrada, devolução, reenvio, conclusão, inativação
    em cada etapa). Ainda não existe tabela: quando existir, ler aqui no formato
    `EventoEtapaMock`."""
    return []


def _relatorios():
    """Relatórios de andamento (prazo, entrega, análise). Ainda não existe
    tabela: quando existir, ler aqui no formato `RelatorioMock`."""
    return []


def carregar():
    return DadosDashboard(_projetos(), _eventos(), _itens_orcamento(), _relatorios())
