"""Classificação institucional e seu detalhamento (Proposta ELO, 14/12/2026).

Sem dependência do Django: é usado pelos formulários, pela migração que converte
os projetos antigos e por importacao/gerar_sql.py.

No banco, a classificação institucional fica em Projeto.tipo_pesq (modelo
TipoPesquisa) e o detalhamento em Projeto.sub_tipo_pesq (modelo SubTipoPesquisa).
Os nomes antigos foram mantidos para não quebrar a carga e o painel; na tela os
rótulos são "Classificação institucional" e "Detalhamento da classificação".
"""
import unicodedata

GRADUACAO = 'Projeto de graduação'
POS_GRADUACAO = 'Projeto de pós-graduação'
CLINICA_PATROCINADA = 'Pesquisa clínica patrocinada'
CLINICA = 'Pesquisa clínica'
DESENVOLVIMENTO = 'Pesquisa de desenvolvimento tecnológico'
OUTROS = 'Outros'

CLASSIFICACOES = [GRADUACAO, POS_GRADUACAO, CLINICA_PATROCINADA, CLINICA, DESENVOLVIMENTO, OUTROS]

TCC = 'Projeto de graduação - TCC'
PIC = 'Projeto de graduação - PIC'
PIT = 'Projeto de graduação - PIT'
ESPECIALIZACAO = 'Projeto de pós-graduação - especialização lato sensu'
RESIDENCIA = 'Projeto de pós-graduação - residência'
MESTRADO = 'Projeto de pós-graduação - mestrado'
DOUTORADO = 'Projeto de pós-graduação - doutorado'
POS_DOUTORADO = 'Projeto de pós-graduação - pós-doutorado'
INICIATIVA_COLABORADORES = 'Pesquisa de iniciativa dos colaboradores'
INICIATIVA_DOCENTES = 'Pesquisa de iniciativa de docentes'
DETALHE_OUTROS = 'Outros'

# Opções do detalhamento válidas para cada classificação (sem lista = sem detalhamento).
DETALHAMENTOS = {
    GRADUACAO: [TCC, PIC, PIT],
    POS_GRADUACAO: [ESPECIALIZACAO, RESIDENCIA, MESTRADO, DOUTORADO, POS_DOUTORADO],
    CLINICA_PATROCINADA: [],
    CLINICA: [INICIATIVA_COLABORADORES, INICIATIVA_DOCENTES],
    DESENVOLVIMENTO: [INICIATIVA_COLABORADORES, INICIATIVA_DOCENTES],
    OUTROS: [DETALHE_OUTROS],
}


def _norm(texto):
    texto = unicodedata.normalize('NFKD', str(texto or '')).encode('ascii', 'ignore').decode()
    return ' '.join(texto.lower().split())


# Tipo antigo (normalizado) -> (classificação nova, detalhamento implícito ou None).
_MAPA_TIPO_ANTIGO = {
    _norm('Graduação (IC, PIT, TC)'): (GRADUACAO, None),
    _norm('Pós Graduação latu senso (especialização e residência)'): (POS_GRADUACAO, None),
    _norm('Pós Graduação strictu senso (mestrado, doutorado e pós doc)'): (POS_GRADUACAO, None),
    _norm('Iniciativa de colaboradores'): (CLINICA, INICIATIVA_COLABORADORES),
    _norm('Iniciativa de docentes'): (CLINICA, INICIATIVA_DOCENTES),
    _norm('pesquisa clínica patrocinada'): (CLINICA_PATROCINADA, None),
    _norm('outros'): (OUTROS, DETALHE_OUTROS),
}

# Subtipo antigo (normalizado, vindo da planilha de 2022-2023) -> detalhamento novo.
_MAPA_SUBTIPO_ANTIGO = {
    _norm('Iniciação científica'): PIC,
    _norm('Residência'): RESIDENCIA,
    _norm('Especialização'): ESPECIALIZACAO,
    _norm('Mestrado'): MESTRADO,
    _norm('Doutorado'): DOUTORADO,
    _norm('Pós-doutorado'): POS_DOUTORADO,
}


def converter(tipo_antigo, sub_antigo):
    """Converte (tipo, subtipo) antigos para (classificação, detalhamento) novos.

    Valores que já estão no formato novo passam sem mudança. Um subtipo antigo sem
    correspondência é mantido como está ("valor antigo"), para não perder dado.
    """
    tipo = (tipo_antigo or '').strip() or None
    sub = (sub_antigo or '').strip() or None
    if tipo is None or tipo in CLASSIFICACOES:
        return tipo, sub

    classificacao, implicito = _MAPA_TIPO_ANTIGO.get(_norm(tipo), (tipo, None))
    if sub is None:
        return classificacao, implicito
    if sub in DETALHAMENTOS.get(classificacao, []):
        return classificacao, sub
    novo = _MAPA_SUBTIPO_ANTIGO.get(_norm(sub))
    if novo and novo in DETALHAMENTOS.get(classificacao, []):
        return classificacao, novo
    return classificacao, sub


def detalhamento_valido(classificacao, detalhamento):
    return detalhamento in DETALHAMENTOS.get(classificacao, [])
