"""Retratos dos dados do dashboard: coletar, guardar quando mudam e reabrir.

- `atualizar()` lê o banco (`dados_banco`), compara com o último retrato e grava
  um novo só se algo mudou. É chamado pelos comandos `atualizar_indicadores` e
  `aplicar_carga` e, a cada abertura do dashboard, com origem "automática".
- `carregar(retrato_id)` devolve os dados de um retrato antigo, no mesmo
  formato de `contrato.py` (o que `indicadores.py` usa).

O formato guardado tem `versao`: se o contrato mudar (campo novo, tabela nova),
os retratos antigos continuam abrindo, porque campo que falta fica com o valor
padrão da dataclass.
"""

import hashlib
import json
from dataclasses import asdict, fields
from datetime import date
from decimal import Decimal

from . import dados_banco
from .contrato import DadosDashboard, DadosPesquisador, DadosProjeto, EntregaRelatorio, ItemOrcamento
from .models import Retrato

# 2: sem eventos/relatórios de exemplo; projeto com subtipo, outro HU e parceiros.
# 3: entregas de relatório (retratos antigos abrem sem entregas).
# 4: Proposta ELO (metodologia, orçamento, captado, produtos, pendências e a
#    seção de pesquisadores).
VERSAO = 4
LIMITE_LISTA = 30

# Campos guardados como texto ISO que voltam a ser data.
CAMPOS_DATA = {
    'data_aprovacao_inst', 'inicio_coleta', 'fim_coleta', 'data_ent_sig', 'data_lib_analise',
    'data_parecer_cep', 'data_assinatura_instrumento', 'vencimento', 'data_entrega',
}
CAMPOS_DECIMAL = {'valor', 'orcamento_global', 'captado'}

SECOES = {
    'projetos': DadosProjeto,
    'itens_orcamento': ItemOrcamento,
    'entregas_relatorio': EntregaRelatorio,
    'pesquisadores': DadosPesquisador,
}


def _para_json(valor):
    if isinstance(valor, date):
        return valor.isoformat()
    if isinstance(valor, Decimal):
        return str(valor)
    raise TypeError(f'Tipo não previsto no retrato: {type(valor).__name__}')


def serializar(dados):
    conteudo = {'versao': VERSAO}
    for secao in SECOES:
        conteudo[secao] = [asdict(obj) for obj in getattr(dados, secao)]
    # Ida e volta pelo JSON: datas e decimais viram texto, igual ao que fica no banco.
    return json.loads(json.dumps(conteudo, default=_para_json))


def assinatura(conteudo):
    texto = json.dumps(conteudo, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(texto.encode('utf-8')).hexdigest()


# Campos que mudaram de forma: nome antigo -> (nome novo, conversão).
CAMPOS_RENOMEADOS = {
    'tipo_fomento': ('tipos_fomento', lambda v: [v] if v else []),
}


def _objeto(classe, registro):
    conhecidos = {f.name for f in fields(classe)}
    valores = {}
    registro = dict(registro)
    for antigo, (novo, conversao) in CAMPOS_RENOMEADOS.items():
        if antigo in registro and novo not in registro and novo in conhecidos:
            registro[novo] = conversao(registro.pop(antigo))
    for nome, valor in registro.items():
        if nome not in conhecidos:
            continue  # campo de uma versão antiga que saiu do contrato
        if valor is not None and nome in CAMPOS_DATA:
            valor = date.fromisoformat(valor)
        elif valor is not None and nome in CAMPOS_DECIMAL:
            valor = Decimal(valor)
        valores[nome] = valor
    return classe(**valores)


def desserializar(conteudo):
    return DadosDashboard(**{
        secao: [_objeto(classe, r) for r in conteudo.get(secao, [])]
        for secao, classe in SECOES.items()
    })


def atualizar(origem=Retrato.ORIGEM_MANUAL, descricao='', forcar=False):
    """Lê o banco e grava um retrato se os dados mudaram desde o último.

    Devolve (retrato, dados, criado)."""
    dados = dados_banco.carregar()
    conteudo = serializar(dados)
    marca = assinatura(conteudo)
    ultimo = Retrato.objects.defer('dados').first()
    if ultimo and ultimo.assinatura == marca and not forcar:
        return ultimo, dados, False
    retrato = Retrato.objects.create(
        origem=origem, descricao=descricao[:255], projetos=len(dados.projetos),
        assinatura=marca, dados=conteudo,
    )
    return retrato, dados, True


def carregar(retrato_id=None):
    """Dados para as telas: de um retrato antigo, se pedido e existente; senão,
    os atuais (gravando um retrato automático se algo mudou).

    Devolve (dados, retrato, eh_o_atual)."""
    if retrato_id:
        retrato = Retrato.objects.filter(pk=retrato_id).first()
        ultimo_id = Retrato.objects.values_list('pk', flat=True).first()
        if retrato and retrato.pk != ultimo_id:
            return desserializar(retrato.dados), retrato, False
    retrato, dados, _ = atualizar(Retrato.ORIGEM_AUTOMATICA)
    return dados, retrato, True


def listar():
    return Retrato.objects.defer('dados')[:LIMITE_LISTA]
