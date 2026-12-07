"""Formato dos dados que os dashboards usam.

`dados_banco.py` lê o banco e devolve estes objetos; `retratos.py` os guarda e
reabre; `indicadores.py` faz as contas. Só entram aqui dados que existem no
cadastro. O que ainda falta (tramitação, TCLE, TRL...)
está listado em docs/PENDENCIAS_DASHBOARD.md.

Campo novo deve ter valor padrão: retratos antigos, gravados antes dele,
continuam abrindo com esse padrão.
"""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal


@dataclass
class DadosProjeto:
    sig_id_projeto: str
    titulo: str
    tipo_pesq: str | None = None
    sub_tipo_pesq: str = ''
    tipo_fomento: str | None = None
    multicentrico: bool = False
    desenvolvimento_tecnologico: str | None = None
    parceria_HUB_UNB: bool = False
    envolve_outro_hu: bool | None = None  # None: não informado (planilhas antes de 2024)
    papel_hub: str = ''  # papel do HUB no multicêntrico
    hospitais_parceiros: list = field(default_factory=list)
    linhas_pesq: str = ''
    especialidade_proponente: str | None = None
    classificacoes: list = field(default_factory=list)
    data_ent_sig: date | None = None  # entrada no SIG
    data_lib_analise: date | None = None  # liberação para análise
    data_aprovacao_inst: date | None = None  # aprovação institucional (data da anuência)
    inicio_coleta: date | None = None
    fim_coleta: date | None = None
    parecer_cep: str | None = None  # 'sim', 'na' ou vazio
    data_parecer_cep: date | None = None
    instituicao_proponente: str = ''
    hub_proponente: bool = False
    provedor_fomento: str = ''
    coordenacao: str = ''
    unidades: list = field(default_factory=list)  # unidades do hospital envolvidas
    participantes: list = field(default_factory=list)  # ids das pessoas da equipe
    vinculos: list = field(default_factory=list)  # vínculos informados (sem "Não informado")
    niveis_academicos: list = field(default_factory=list)


@dataclass
class ItemOrcamento:
    projeto_id: str
    fonte: str  # tipo da fonte (próprio pesquisador, público nacional...)
    valor: Decimal


@dataclass
class EntregaRelatorio:
    projeto_id: str
    tipo: str  # Parcial, Anual ou Final
    periodo: str  # "1º ciclo", "Fim da coleta"...
    vencimento: date
    data_entrega: date


@dataclass
class DadosDashboard:
    projetos: list
    itens_orcamento: list
    entregas_relatorio: list = field(default_factory=list)
