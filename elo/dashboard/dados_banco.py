"""Dados reais dos dashboards, lidos do banco (app `projetos`).

Entrega os mesmos objetos de `dados_mock.py` (é o contrato que `indicadores.py`
usa), mas só com o que o cadastro tem hoje: os projetos e o valor de fomento.
Eventos de tramitação, relatórios de andamento e orçamento detalhado ainda não
existem no banco: voltam vazios, e as telas usam o mock nesses pontos.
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


def _niveis(tipo_pesq):
    tipo = (tipo_pesq or '').lower()
    for trecho, nivel in NIVEIS_POR_TIPO:
        if trecho in tipo:
            return [nivel]
    return []


def _projeto(projeto):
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
        niveis_academicos=_niveis(projeto.tipo_pesq),
    )


def carregar():
    projetos = Projeto.objects.prefetch_related('classificacoes', 'hospitais_parceiros')
    # Um valor de orçamento por fomento, sem rubrica; a fonte é o tipo de fonte
    # (próprio pesquisador, público nacional...), que tem poucas categorias.
    itens = [
        ItemOrcamentoMock(f.projeto_id, '', f.tipo_fonte or ind.NAO_INFORMADO, f.valor)
        for f in Fomento.objects.all()
    ]
    return DadosDashboard([_projeto(p) for p in projetos], [], itens, [])
