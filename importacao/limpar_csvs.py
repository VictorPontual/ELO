"""Limpa os CSVs anuais da planilha de projetos e os converte para o formato do banco do ELO.

Uso (da raiz do repositório):
    python -I importacao/limpar_csvs.py importacao/brutos importacao/limpos

Entrada: um CSV por ano (2022.CSV, 2023.CSV, ...), separados por ';', em cp1252,
exportados do Excel (com centenas de milhares de linhas vazias no fim).

Saída em <limpos>/:
    projetos.csv              uma linha por SIG, campos já no formato de projetos_projeto
    pesquisadores.csv         pessoas deduplicadas (chave, nome, email, username)
    participacoes.csv         sig, chave_pessoa, funcao
    unidades.csv              sig, unidade            (projetos_envolve)
    classificacoes.csv        sig, classificacao      (projetos_projeto_classificacoes)
    fomentos.csv              sig, valor, fonte, tipo_fonte, tipo_valor
    dominios_novos.csv        tabela, valor           (valores de domínio que não existem no seed)
    relatorio.csv             arquivo, linha, sig, coluna, valor_original, acao, motivo

Regras de negócio decididas com o usuário:
  * SIG repetido: fica a ocorrência mais recente (ano mais recente, linha mais abaixo).
  * Todos os projetos são importados, inclusive não aprovados; data_aprovacao_inst só
    é preenchida quando Aprovação Institucional = SIM.
  * Pessoas: unificadas por e-mail quando houver, senão por nome normalizado.
  * Funções: FOLHA DE ROSTO -> Pesquisador principal; RESPONSÁVEL NO HUB -> Coordenador;
    SUBMISSÃO -> Equipe de pesquisa (uma função por pessoa/projeto, nessa prioridade).
"""
import csv
import collections
import datetime as dt
import difflib
import os
import re
import sys
import unicodedata
from decimal import Decimal, InvalidOperation

HOJE = dt.date.today()

# --------------------------------------------------------------------------- domínios canônicos
# Espelham o seed do sistema (migrations + _garantir_* em elo/projetos/views.py).
TIPOS_PESQUISA = [
    'Graduação (IC, PIT, TC)',
    'Pós Graduação latu senso (especialização e residência)',
    'Pós Graduação strictu senso (mestrado, doutorado e pós doc)',
    'Iniciativa de colaboradores',
    'Iniciativa de docentes',
    'pesquisa clínica patrocinada',
    'outros',
]
LINHAS = [
    'Doenças cardiovasculares', 'Doenças do sistema nervoso', 'Doenças em nefrologia',
    'Doenças em oncologia e onco-hematologia', 'Doenças infecciosas e parasitárias',
    'Doenças inflamatórias e imunomediadas', 'Doenças respiratórias', 'Ensino em saúde',
    'Estudos em endocrinologia e transtornos do metabolismo',
    'Geriatria, gerontologia, envelhecimento e longevidade', 'Saúde Bucal', 'Saúde da mulher',
    'Saúde mental', 'Transplante de órgãos, células e tecidos', 'Outras',
]
CLASSIFICACOES = [
    'Pesquisa com seres humanos SEM intervenção',
    'Pesquisa com seres humanos COM intervenção',
    'Pesquisa QUE NÃO ENVOLVE seres humanos',
]
PROVEDORES = [
    'CNPq', 'CAPES', 'FAP-DF', 'FINEP', 'Ministério da Saúde', 'Fundação de apoio',
    'Indústria / Patrocinador', 'Recursos próprios', 'Outro',
]
TIPOS_FOMENTO = [
    'EDITAL DE AGÊNCIAS DE FOMENTO', 'PÚBLICO NACIONAL', 'PÚBLICO INTERNACIONAL',
    'PRIVADO INTERNACIONAL', 'PRIVADO NACIONAL', 'PRÓPRIO PESQUISADOR', 'OUTRA',
]
FUNCAO_PRINCIPAL, FUNCAO_COORD, FUNCAO_EQUIPE = 'Pesquisador principal', 'Coordenador', 'Equipe de pesquisa'

# --------------------------------------------------------------------------- mapeamentos manuais
MAP_TIPO_PESQ = {
    'graduacao (pic, pit, tcc)': 'Graduação (IC, PIT, TC)',
    'academica - graduacao': 'Graduação (IC, PIT, TC)',
    'academica - iniciacao cientifica': 'Graduação (IC, PIT, TC)',
    'academica - extensao': 'Graduação (IC, PIT, TC)',
    'academica - residencia': 'Pós Graduação latu senso (especialização e residência)',
    'academica - especializacao': 'Pós Graduação latu senso (especialização e residência)',
    'academica - mestrado': 'Pós Graduação strictu senso (mestrado, doutorado e pós doc)',
    'academica - doutorado': 'Pós Graduação strictu senso (mestrado, doutorado e pós doc)',
    'academica - pos doc': 'Pós Graduação strictu senso (mestrado, doutorado e pós doc)',
    'academica - mestrado,doutorado, pos-doc, inic. cientifica': 'Pós Graduação strictu senso (mestrado, doutorado e pós doc)',
    'academica - nao especificou': 'outros',
    'clinica - patrocinio privado': 'pesquisa clínica patrocinada',
    'clinica - proadi': 'pesquisa clínica patrocinada',
    'clinica - interesse colaborador': 'Iniciativa de colaboradores',
}

# Subtipo de pesquisa a partir do tipo detalhado das planilhas de 2022 e 2023
# (de 2024 em diante a planilha só traz o grupo). Chave = tipo bruto normalizado.
MAP_SUBTIPO = {
    'academica - iniciacao cientifica': 'Iniciação científica',
    'academica - extensao': 'Extensão',
    'academica - residencia': 'Residência',
    'academica - especializacao': 'Especialização',
    'academica - mestrado': 'Mestrado',
    'academica - doutorado': 'Doutorado',
    'academica - pos doc': 'Pós-doutorado',
    'clinica - patrocinio privado': 'Patrocínio privado',
    'clinica - proadi': 'PROADI-SUS',
}

UNB = 'UNB/'
MAP_INSTITUICAO = {
    'hub/ebserh': 'HUB/EBSERH',
    'fs/unb': UNB + 'Faculdade de Ciências da Saúde',
    'fm/unb': UNB + 'Faculdade de Medicina',
    'fce/unb': UNB + 'Faculdade UnB Ceilândia',
    'ip/unb': UNB + 'Instituto de Psicologia',
    'fe/unb': UNB + 'Faculdade de Educação',
    'fci/unb': UNB + 'Faculdade de Ciência da Informação',
    'fau/unb': UNB + 'Faculdade de Arquitetura e Urbanismo',
    'faculdade de tecnologia/unb': UNB + 'Faculdade de Tecnologia',
    'inst. de quimica/unb': UNB + 'Instituto de Química',
    'departamento de antropologia - unb': UNB + 'Instituto de Ciências Sociais',
    'faculdade de ciencias e tecnologias em engenharias (fcte)': UNB + 'Faculdade UnB Gama',
    'nao se aplica': None,
    'fiocruz': 'Fiocruz',
    'fundacao oswaldo cruz': 'Fiocruz',
    'albert einsten': 'Hospital Israelita Albert Einstein',
    'einstein hospital israelita': 'Hospital Israelita Albert Einstein',
    'sociedade benef israelita hospital albert einstein': 'Hospital Israelita Albert Einstein',
    'ucb/universidade catolica de brasilia': 'UCB/Universidade Católica de Brasília',
    # nome oficial conforme a aba de listas (tipos.CSV)
    'hospital das clinicas da faculdade de medicina de ribeirao preto - usp':
        'Hospital das Clínicas da Faculdade de Medicina de Ribeirão Preto da USP - HCFMRP',
    'ufpr -': 'UFPR',
}

MAP_PROVEDOR = {  # chave normalizada -> provedor canônico (None = sem provedor)
    'n/a': None, 'na': None, 'fonte de fomento': None, '-': None,
    'cnpq': 'CNPq', 'conselho nacional de desenvolvimento cientifico e tecnologico': 'CNPq',
    'ebserh via cnpq': 'CNPq',
    'fapdf': 'FAP-DF', 'fap/df': 'FAP-DF', 'fapff': 'FAP-DF', 'ifb/fapdf': 'FAP-DF',
    'proap capes ppg integridade': 'CAPES',
    'ministerio da saude do brasil': 'Ministério da Saúde',
    'departamento de ciencia e tecnologia - ministerio da saude': 'Ministério da Saúde',
    'ppsus': 'Ministério da Saúde',
    'fundacao universidade de brasilia': 'Fundação de apoio',
    'laboratorio de epidemiologia e diagnostico de doencas infecciosas - leddi - unb (finatec)': 'Fundação de apoio',
    'astrazeneca': 'Indústria / Patrocinador', 'novo nordisk a/s': 'Indústria / Patrocinador',
    'abbvie': 'Indústria / Patrocinador', 'biomarin brasil farmaceutica': 'Indústria / Patrocinador',
    'produtos roche quimicos e farmaceuticos s.a': 'Indústria / Patrocinador',
    'urgo medical brasil': 'Indústria / Patrocinador',
    'laboratorio sabin diagnostico e saude': 'Indústria / Patrocinador',
    'l2ip instituto de pesquisas clinicas': 'Indústria / Patrocinador',
}
# Na planilha de 2022/2023 a coluna "Fonte de Fomento" traz o TIPO do fomento.
MAP_TIPO_FOMENTO = {
    'publico': 'PÚBLICO NACIONAL', 'privado': 'PRIVADO NACIONAL', 'misto': 'OUTRA',
    'publico nacional': 'PÚBLICO NACIONAL',
}

MAP_UNIDADE = {
    'unidade da crianca e do adolecente': 'Unidade da Criança e do Adolescente',
    'unidade de ambulatorio/dermatologia': 'Unidade de Ambulatório',
    'unidade de ambulatorio/genetica clinica': 'Unidade de Ambulatório',
    'unidade psicossocial/ psiquiatria': 'Unidade de Saúde Mental',
    'sgpits /laboratorio de diagnostico molecular': 'Setor de Gestão da Pesquisa e da Inovação Tecnológica em Saúde',
    'unidade de gestao da pos graduacao': 'Unidade de Gestão de Pós-Graduação',
    'unidade cardiovascular': 'Unidade do Sistema Cardiovascular',
    'unidade laboratorio de analises clinicas': 'Unidade de Laboratório de Análises Clínicas',
    'transplante renal': 'Unidade de Transplantes',
    'unidade de transplante': 'Unidade de Transplantes',
    'unidade de especialidadesc clinicas': 'Unidade de Especialidades Clínicas',
    'unidade de especialidades clinicas/infectologia': 'Unidade de Especialidades Clínicas',
    'unidade de gestao de processamento de informacao assistencia': 'Unidade de Gestão e Processamento da Informação Assistencial',
    'unidade neonatal': 'Unidade de Terapia Intensiva Neonatal',
    'unidade deanatomia patologica': 'Unidade de Anatomia Patológica',
    'unidade multiprogissional (nutricao)': 'Unidade Multiprofissional',
}

MAP_ESPECIALIDADE = {
    'cirurgia toracica': 'Cirurgia torácica',
    'educacao fisica': 'Educação física',
}

NULOS = {'', '-', '*', 'na', 'n/a', 'n.a', 'nao se aplica', '#ref!', 'pendente', 'nao informado',
         'nao informou', 'nao informou (identificar)', 'x'}

# Aliases de cabeçalho (normalizados) -> campo interno
CABECALHOS = {
    'sig': 'sig',
    'data entrada no sig': 'data_ent_sig',
    'data liberacao para analise tecnica': 'data_lib_analise',
    'titulo': 'titulo',
    'pesquisador(a) - submissao': 'p_submissao',
    'email - responsavel pela submissao': 'email',
    'pesquisador(a) - folha de rosto': 'p_folha',
    'responsavel no hub': 'p_hub',
    'hub + unb': 'hub_unb',
    'classificacao institucional': 'classificacao',
    'tipo de pesquisa': 'tipo_pesq',
    'orcamento': 'orcamento',
    'fonte de fomento': 'fonte_fomento',
    'tipo de fomento': 'tipo_fomento',
    'desenv. tecnologico': 'desenv',
    'multicentrico': 'multicentrico',
    'envolve outro hu da rede ebserh': 'outro_hu',
    'instituicao proponente': 'instituicao',
    'unidades/servicos envolvidas': 'unidades',
    'unidades organizacionais envolvidas': 'unidades',
    'especialidade proponente': 'especialidade',
    'linhas de pesquisa': 'linha',
    'inicio coleta': 'inicio_coleta', 'inicio da coleta': 'inicio_coleta',
    'termino da coleta': 'fim_coleta', 'final da coleta': 'fim_coleta',
    'aprovacao institucional': 'aprovacao',
    'data anuencia': 'data_anuencia',
    'parecer entregue': 'situacao_cep', 'parecer cep': 'situacao_cep', 'situacao parecer cep': 'situacao_cep',
    'data parecer': 'data_parecer', 'data de aprovacao cep': 'data_parecer',
}

MESES = {'jan': 1, 'fev': 2, 'mar': 3, 'abr': 4, 'mai': 5, 'jun': 6,
         'jul': 7, 'ago': 8, 'set': 9, 'out': 10, 'nov': 11, 'dez': 12}
PARTICULAS = {'de', 'da', 'do', 'das', 'dos', 'e', 'di', 'del', 'van', 'von'}


# --------------------------------------------------------------------------- utilitários
def texto(v):
    """Remove quebras de linha/espaços repetidos."""
    return re.sub(r'\s+', ' ', (v or '').replace('\xa0', ' ')).strip()


def norm(v):
    v = unicodedata.normalize('NFKD', texto(v)).encode('ascii', 'ignore').decode()
    return v.lower()


def nulo(v):
    return norm(v) in NULOS


class Relatorio:
    def __init__(self):
        self.linhas = []

    def add(self, ctx, coluna, valor, acao, motivo):
        self.linhas.append([ctx['arquivo'], ctx['linha'], ctx['sig'], coluna, texto(valor)[:200], acao, motivo])


REL = Relatorio()


def data(v, ctx, coluna):
    v0 = texto(v)
    if nulo(v0):
        return None
    s = v0.lower().replace('//', '/')
    s = re.sub(r'^0ut/', 'out/', s)  # letra O digitada como zero
    d = None
    try:
        if m := re.search(r'(\d{1,2}) de ([a-zç]+) de (\d{4})', s):  # "terça-feira, 21 de março de 2023"
            d = dt.date(int(m[3]), MESES[norm(m[2])[:3]], int(m[1]))
            REL.add(ctx, coluna, v0, 'convertido', f'data por extenso -> {d.isoformat()}')
        elif m := re.fullmatch(r'(\d{1,2})/(\d{1,2})/(\d{4}|\d{2})', s):
            dd, mm, aa = int(m[1]), int(m[2]), int(m[3])
            d = dt.date(aa + 2000 if aa < 100 else aa, mm, dd)
        elif m := re.fullmatch(r'([a-z]{3})/(\d{2}|\d{4})', s):
            aa = int(m[2])
            d = dt.date(aa + 2000 if aa < 100 else aa, MESES[m[1]], 1)
            REL.add(ctx, coluna, v0, 'convertido', f'só mês/ano: usado o dia 1 ({d.isoformat()})')
        elif re.fullmatch(r'\d{5}', s):  # número de série do Excel
            d = dt.date(1899, 12, 30) + dt.timedelta(days=int(s))
            REL.add(ctx, coluna, v0, 'convertido', f'número de série do Excel -> {d.isoformat()}')
        elif m := re.fullmatch(r'(\d{2})/(\d{2})(\d{4})', s):
            d = dt.date(int(m[3]), int(m[2]), int(m[1]))
            REL.add(ctx, coluna, v0, 'convertido', f'barra faltando -> {d.isoformat()}')
        elif m := re.fullmatch(r'(\d{2})(\d{2})(\d{4})', s):
            d = dt.date(int(m[3]), int(m[2]), int(m[1]))
            REL.add(ctx, coluna, v0, 'convertido', f'sem barras -> {d.isoformat()}')
    except (ValueError, KeyError):
        d = None
    if d is None:
        REL.add(ctx, coluna, v0, 'descartado', 'data em formato não reconhecido')
        return None
    if not (2000 <= d.year <= 2040):  # estudos longos terminam até ~2036
        REL.add(ctx, coluna, v0, 'descartado', f'ano fora do intervalo esperado ({d.year})')
        return None
    return d.isoformat()


def sim_nao(v, ctx, coluna, padrao=False):
    n = norm(v)
    if n in ('sim', 's'):
        return True
    if n in ('nao', 'n'):
        return False
    if n:
        REL.add(ctx, coluna, v, 'padrão', f'valor não é sim/não; usado {padrao}')
    return padrao


def frase(v):
    """'URGÊNCIA/EMERGÊNCIA' -> 'Urgência/emergência' (mesmo padrão do seed)."""
    return v[:1].upper() + v[1:].lower() if v.isupper() else v[:1].upper() + v[1:]


def dominio(v, canonicos, mapa, ctx, coluna, novos=None, tabela=None):
    """Casa um valor com a lista canônica. Retorna o valor canônico ou cria um novo."""
    v0 = texto(v)
    if tabela in ('projetos_especialidadeproponente', 'projetos_unidade'):
        v0 = frase(v0)
    if nulo(v0):
        return None
    n = norm(v0)
    if n in mapa:
        destino = mapa[n]
        if destino != v0:
            REL.add(ctx, coluna, v0, 'mapeado', f'-> {destino}')
        if destino and novos is not None and destino not in canonicos:
            novos[tabela].add(destino)
        return destino
    por_norm = {norm(c): c for c in canonicos}
    if n in por_norm:
        return por_norm[n]
    if novos is None:
        REL.add(ctx, coluna, v0, 'descartado', 'valor fora da lista permitida')
        return None
    ja_novo = {norm(c): c for c in novos[tabela]}
    if n in ja_novo:  # mesma grafia sem acento/caixa de um valor novo já cadastrado
        if ja_novo[n] != v0:
            REL.add(ctx, coluna, v0, 'mapeado', f'-> {ja_novo[n]}')
        return ja_novo[n]
    perto = difflib.get_close_matches(n, list(por_norm), n=1, cutoff=0.93)
    if perto:
        REL.add(ctx, coluna, v0, 'mapeado', f'grafia aproximada -> {por_norm[perto[0]]}')
        return por_norm[perto[0]]
    novos[tabela].add(v0)
    REL.add(ctx, coluna, v0, 'novo domínio', f'cadastrado em {tabela}')
    return v0


def moeda(v, ctx):
    v0 = texto(v)
    if nulo(v0):
        return None
    s = re.sub(r'^R\s*[$S]\s*', '', v0, flags=re.I).strip()
    if not re.fullmatch(r'[\d.]+(,\d{1,2})?', s):
        REL.add(ctx, 'Orçamento', v0, 'descartado', 'valor monetário em formato não reconhecido')
        return None
    try:
        valor = Decimal(s.replace('.', '').replace(',', '.'))
    except InvalidOperation:
        REL.add(ctx, 'Orçamento', v0, 'descartado', 'valor monetário inválido')
        return None
    if valor <= Decimal('0.08'):
        REL.add(ctx, 'Orçamento', v0, 'descartado', 'valor simbólico (≤ R$ 0,08): tratado como sem orçamento')
        return None
    if valor >= Decimal('100000000'):
        REL.add(ctx, 'Orçamento', v0, 'descartado', 'acima do limite do campo (R$ 99.999.999,99)')
        return None
    return f'{valor:.2f}'


def nome_bonito(variantes):
    """Escolhe a melhor grafia (com acentos, sem caixa alta) e normaliza a caixa."""
    def pontua(v):
        acentos = sum(1 for c in v if ord(c) > 127)
        return (not v.isupper(), acentos, variantes[v])
    melhor = max(variantes, key=pontua)
    if melhor.isupper() or melhor.islower():
        palavras = melhor.lower().split()
        melhor = ' '.join(p if (p in PARTICULAS and i) else p.capitalize() for i, p in enumerate(palavras))
    return melhor


def separar_pessoas(v, ctx, coluna):
    v0 = texto(v)
    if nulo(v0):
        return []
    s = v0
    if '(' in s:
        REL.add(ctx, coluna, v0, 'ajustado', 'texto entre parênteses removido do nome')
        s = re.sub(r'\(.*?\)', ' ', s)
    partes = [texto(p) for p in re.split(r'\s*[/,+;]\s*', s)]
    partes = [re.sub(r'^(dra?|profa?|prof)\.?\s+', '', p, flags=re.I) for p in partes]
    partes = [p for p in partes if p and not nulo(p)]
    if len(partes) > 1:
        REL.add(ctx, coluna, v0, 'separado', f'{len(partes)} pessoas: ' + ' | '.join(partes))
    validos = []
    for p in partes:
        if len(p.split()) < 2:
            REL.add(ctx, coluna, p, 'descartado', 'nome com uma palavra só')
        else:
            validos.append(p)
    return validos


def email_valido(v):
    e = re.sub(r'^mailto:', '', texto(v).lower())
    return e if re.fullmatch(r'[^@\s;,]+@[^@\s;,]+\.[a-z]{2,}', e) else None


# --------------------------------------------------------------------------- leitura
def ler_ano(caminho):
    with open(caminho, encoding='cp1252', newline='') as fh:
        linhas = list(csv.reader(fh, delimiter=';'))
    cab = [CABECALHOS.get(norm(h)) for h in linhas[0]]
    faltando = set(CABECALHOS.values()) - set(cab)
    for i, bruta in enumerate(linhas[1:], start=2):
        if not bruta or not texto(bruta[0]):
            continue
        reg = {}
        for campo, valor in zip(cab, bruta):
            if campo and campo not in reg:
                reg[campo] = valor
        yield i, reg
    print(f'  {os.path.basename(caminho)}: colunas ausentes neste ano: {sorted(faltando)}')


# --------------------------------------------------------------------------- principal
def main(brutos, limpos):
    os.makedirs(limpos, exist_ok=True)
    # só os arquivos anuais (2022.CSV ...); tipos.CSV é a aba de listas de validação
    arquivos = sorted(f for f in os.listdir(brutos) if re.fullmatch(r'\d{4}\.csv', f.lower()))
    novos = collections.defaultdict(set)

    # 0) aba de listas de validação (tipos.CSV): cadastra as instituições oficiais, inclusive as
    #    ainda não usadas. Vem antes dos projetos para que a grafia oficial prevaleça.
    tipos = next((os.path.join(brutos, f) for f in os.listdir(brutos) if f.lower() == 'tipos.csv'), None)
    if tipos:
        with open(tipos, encoding='cp1252', newline='') as fh:
            linhas_tipos = list(csv.reader(fh, delimiter=';'))
        ini = next(i for i, l in enumerate(linhas_tipos) if l and norm(l[0]).startswith('instituicao proponente'))
        candidatas = [l[0] for l in linhas_tipos[ini + 1:] if l and texto(l[0])]
        # UFPR está na coluna de unidades por engano
        candidatas += [l[2] for l in linhas_tipos[ini + 1:] if len(l) > 2 and norm(l[2]).startswith('ufpr')]
        for v in candidatas:
            dominio(v, CANON_INSTITUICOES, MAP_INSTITUICAO,
                    {'arquivo': 'tipos.CSV', 'linha': '-', 'sig': '-'}, 'Instituição (lista oficial)',
                    novos, 'projetos_instituicaoproponente')

    # 1) lê tudo e resolve SIG repetido (fica o último: ano mais recente, linha mais abaixo)
    por_sig = {}
    for arq in arquivos:
        for linha, reg in ler_ano(os.path.join(brutos, arq)):
            sig = texto(reg['sig'])
            ctx = {'arquivo': arq, 'linha': linha, 'sig': sig}
            if sig in por_sig:
                ant = por_sig[sig][0]
                REL.add(ant, 'SIG', sig, 'descartado',
                        f'SIG repetido; mantida a ocorrência de {arq} linha {linha}')
            por_sig[sig] = (ctx, reg)

    projetos, unidades, classificacoes, fomentos, papeis = [], [], [], [], []
    emails_por_nome = collections.defaultdict(collections.Counter)
    variantes_nome = collections.defaultdict(collections.Counter)

    for sig, (ctx, r) in por_sig.items():
        if not re.fullmatch(r'\d+', sig):
            REL.add(ctx, 'SIG', sig, 'mantido', 'SIG não numérico; conferir')
        titulo = texto(r.get('titulo'))
        if len(titulo) > 255:
            REL.add(ctx, 'TÍTULO', titulo, 'truncado', f'{len(titulo)} caracteres > 255')
            titulo = titulo[:255]

        # fomento: na planilha antiga, "Fonte de Fomento" contém o tipo
        tipo_fom = None
        provedor = None
        fonte_original = texto(r.get('fonte_fomento'))
        if r.get('tipo_fomento') is not None and not nulo(r.get('tipo_fomento')):
            tipo_fom = dominio(r['tipo_fomento'], TIPOS_FOMENTO, {}, ctx, 'Tipo de Fomento')
        nf = norm(fonte_original)
        if nf in {norm(t) for t in TIPOS_FOMENTO} or nf in MAP_TIPO_FOMENTO:
            t = dominio(fonte_original, TIPOS_FOMENTO, MAP_TIPO_FOMENTO, ctx, 'Fonte de Fomento (tipo)')
            tipo_fom = tipo_fom or t
        elif not nulo(fonte_original):
            if re.search(r'\bpi[ct]\b', nf):
                provedor = dominio(fonte_original, PROVEDORES, {nf: 'PIC/PIT'}, ctx, 'Fonte de Fomento',
                                   novos, 'projetos_provedorfomento')
            elif nf in MAP_PROVEDOR or nf in {norm(p) for p in PROVEDORES}:
                provedor = dominio(fonte_original, PROVEDORES, MAP_PROVEDOR, ctx, 'Fonte de Fomento')
            else:
                provedor = 'Outro'
                REL.add(ctx, 'Fonte de Fomento', fonte_original, 'mapeado',
                        '-> Outro (nome original guardado em Fomento.fonte)')

        aprovado = norm(r.get('aprovacao')) == 'sim'
        if r.get('aprovacao') and not aprovado:
            REL.add(ctx, 'Aprovação Institucional', r['aprovacao'], 'importado',
                    'não aprovado: data de aprovação institucional deixada vazia')
        data_aprov = data(r.get('data_anuencia'), ctx, 'Data Anuência') if aprovado else None

        situacao = norm(r.get('situacao_cep'))
        data_parecer = data(r.get('data_parecer'), ctx, 'Data Parecer')
        if data_parecer and data_parecer > HOJE.isoformat():
            REL.add(ctx, 'Data Parecer', r.get('data_parecer'), 'descartado', 'data de parecer no futuro')
            data_parecer = None
        if situacao == 'nao se aplica' or norm(r.get('data_parecer')) in ('na', 'n/a', 'nao se aplica'):
            parecer = 'na'
        elif data_parecer or situacao in ('entregue', 'entrgue'):
            parecer = 'sim'
        else:
            parecer = None

        desenv_n = norm(r.get('desenv'))
        desenv = {'sim': 'sim', 'nao': 'nao', 'em duvida': 'duvida'}.get(desenv_n)
        if desenv_n and not desenv:
            REL.add(ctx, 'Desenv. Tecnológico', r['desenv'], 'descartado', 'valor fora de sim/não/em dúvida')

        instituicao = dominio(r.get('instituicao'), CANON_INSTITUICOES, MAP_INSTITUICAO, ctx,
                              'Instituição proponente', novos, 'projetos_instituicaoproponente')

        projetos.append({
            'sig_id_projeto': sig,
            'data_ent_sig': data(r.get('data_ent_sig'), ctx, 'Data Entrada no SIG'),
            'data_lib_analise': data(r.get('data_lib_analise'), ctx, 'Data liberação'),
            'titulo': titulo,
            'tipo_pesq': dominio(r.get('tipo_pesq'), TIPOS_PESQUISA, MAP_TIPO_PESQ, ctx, 'Tipo de Pesquisa'),
            'sub_tipo_pesq': MAP_SUBTIPO.get(norm(r.get('tipo_pesq'))),
            # Vazio fica vazio (não informado): a coluna só existe a partir de 2024.
            'envolve_outro_hu': sim_nao(r.get('outro_hu'), ctx, 'Envolve outro HU', padrao=None)
                                if texto(r.get('outro_hu')) else None,
            'desenvolvimento_tecnologico': desenv,
            'multicentrico': sim_nao(r.get('multicentrico'), ctx, 'Multicêntrico'),
            'especialidade_proponente': dominio(r.get('especialidade'), CANON_ESPECIALIDADES, MAP_ESPECIALIDADE,
                                                ctx, 'Especialidade', novos, 'projetos_especialidadeproponente'),
            'instituicao_proponente': instituicao,
            'tipo_fomento': tipo_fom,
            'provedor_fomento': provedor,
            'linhas_pesq': dominio(r.get('linha'), LINHAS, {}, ctx, 'Linhas de pesquisa'),
            'inicio_coleta': data(r.get('inicio_coleta'), ctx, 'Início coleta'),
            'fim_coleta': data(r.get('fim_coleta'), ctx, 'Final coleta'),
            'data_aprovacao_inst': data_aprov,
            'parecer_cep': parecer,
            'data_parecer_cep': data_parecer,
            'parceria_HUB_UNB': sim_nao(r.get('hub_unb'), ctx, 'HUB + UNB'),
            'HUB_proponente': instituicao == 'HUB/EBSERH',
            'arquivo_origem': f"{ctx['arquivo']}:{ctx['linha']}",
        })

        c = dominio(r.get('classificacao'), CLASSIFICACOES, {}, ctx, 'Classificação institucional')
        if c:
            classificacoes.append({'sig': sig, 'classificacao': c})

        bruto_unid = texto(r.get('unidades'))
        vistos = set()
        for parte in re.split(r'\s*[+;]\s*|\s+e\s+(?=unidade|setor)', bruto_unid, flags=re.I):
            u = dominio(parte, CANON_UNIDADES, MAP_UNIDADE, ctx, 'Unidades', novos, 'projetos_unidade')
            if u and u not in vistos:
                vistos.add(u)
                unidades.append({'sig': sig, 'unidade': u})

        valor = moeda(r.get('orcamento'), ctx)
        if valor:
            fomentos.append({'sig': sig, 'valor': valor,
                             'fonte': (fonte_original if not nulo(fonte_original) else (tipo_fom or 'Não informado'))[:100],
                             'tipo_fonte': tipo_fom, 'tipo_valor': 'Orçamento'})

        # pessoas desta linha
        email = email_valido(r.get('email'))
        if r.get('email') and not email and not nulo(r.get('email')):
            REL.add(ctx, 'e-mail', r['email'], 'descartado', 'e-mail inválido')
        for coluna, campo, funcao in (('FOLHA DE ROSTO', 'p_folha', FUNCAO_PRINCIPAL),
                                      ('RESPONSÁVEL NO HUB', 'p_hub', FUNCAO_COORD),
                                      ('SUBMISSÃO', 'p_submissao', FUNCAO_EQUIPE)):
            pessoas = separar_pessoas(r.get(campo), ctx, coluna)
            for p in pessoas:
                variantes_nome[norm(p)][p] += 1
                papeis.append((sig, norm(p), funcao, ctx))
            if campo == 'p_submissao' and email and len(pessoas) == 1:
                emails_por_nome[norm(pessoas[0])][email] += 1

    # 2) identidade das pessoas: e-mail quando houver, senão nome normalizado
    nomes_por_email = collections.defaultdict(collections.Counter)
    for nome, emails in emails_por_nome.items():
        for e, n in emails.items():
            nomes_por_email[e][nome] += n
    chave_por_nome = {}
    for e, nomes in nomes_por_email.items():
        principal = nomes.most_common(1)[0][0]
        for nome in nomes:
            parecido = difflib.SequenceMatcher(None, nome, principal).ratio() >= 0.85
            if nome == principal or parecido:
                if nome != principal:
                    REL.add({'arquivo': '-', 'linha': '-', 'sig': '-'}, 'pessoa', nome, 'unificado',
                            f'mesmo e-mail {e}, grafia parecida com "{principal}"')
                if nome in chave_por_nome and chave_por_nome[nome] != e:
                    REL.add({'arquivo': '-', 'linha': '-', 'sig': '-'}, 'pessoa', nome, 'mantido',
                            f'pessoa com mais de um e-mail; usado {chave_por_nome[nome]}, ignorado {e}')
                    continue
                chave_por_nome.setdefault(nome, e)
            else:
                REL.add({'arquivo': '-', 'linha': '-', 'sig': '-'}, 'pessoa', nome, 'sem e-mail',
                        f'e-mail {e} já pertence a "{principal}" (nome diferente)')

    pessoas = {}
    for nome, variantes in variantes_nome.items():
        chave = chave_por_nome.get(nome, 'nome:' + nome)
        p = pessoas.setdefault(chave, {'chave': chave, 'variantes': collections.Counter(),
                                       'email': chave if '@' in chave else ''})
        p['variantes'].update(variantes)

    usados = set()
    saida_pessoas = []
    for p in sorted(pessoas.values(), key=lambda x: x['chave']):
        nome = nome_bonito(p['variantes'])[:150]
        base = (p['email'].split('@')[0] if p['email'] else re.sub(r'[^a-z0-9]+', '.', norm(nome)).strip('.'))[:120]
        user = base
        n = 1
        while user in usados:
            user = f'{base}_{n}'
            n += 1
        usados.add(user)
        saida_pessoas.append({'chave': p['chave'], 'nome': nome, 'email': p['email'],
                              'username': user, 'nome_normalizado': norm(nome)})

    # 3) participações (uma por pessoa/projeto, prioridade pela ordem das funções)
    prioridade = {FUNCAO_PRINCIPAL: 0, FUNCAO_COORD: 1, FUNCAO_EQUIPE: 2}
    melhor = {}
    for sig, nome, funcao, ctx in papeis:
        chave = chave_por_nome.get(nome, 'nome:' + nome)
        k = (sig, chave)
        if k not in melhor or prioridade[funcao] < prioridade[melhor[k]]:
            melhor[k] = funcao
    participacoes = [{'sig': s, 'chave_pessoa': c, 'funcao': f} for (s, c), f in sorted(melhor.items())]

    # 4) grava
    def grava(nome, linhas, campos):
        with open(os.path.join(limpos, nome), 'w', encoding='utf-8', newline='') as fh:
            w = csv.DictWriter(fh, fieldnames=campos, extrasaction='ignore')
            w.writeheader()
            w.writerows(linhas)

    grava('projetos.csv', projetos, list(projetos[0].keys()))
    grava('pesquisadores.csv', saida_pessoas, ['chave', 'nome', 'email', 'username', 'nome_normalizado'])
    grava('participacoes.csv', participacoes, ['sig', 'chave_pessoa', 'funcao'])
    grava('unidades.csv', unidades, ['sig', 'unidade'])
    grava('classificacoes.csv', classificacoes, ['sig', 'classificacao'])
    grava('fomentos.csv', fomentos, ['sig', 'valor', 'fonte', 'tipo_fonte', 'tipo_valor'])
    grava('dominios_novos.csv', [{'tabela': t, 'valor': v} for t, vs in sorted(novos.items()) for v in sorted(vs)],
          ['tabela', 'valor'])
    rel = os.path.join(os.path.dirname(limpos.rstrip('/\\')), 'relatorio.csv')
    with open(rel, 'w', encoding='utf-8-sig', newline='') as fh:  # BOM: abre certo no Excel
        w = csv.writer(fh, delimiter=';')
        w.writerow(['arquivo', 'linha', 'sig', 'coluna', 'valor_original', 'acao', 'motivo'])
        w.writerows(REL.linhas)

    print(f'projetos={len(projetos)} pessoas={len(saida_pessoas)} participacoes={len(participacoes)} '
          f'unidades={len(unidades)} classificacoes={len(classificacoes)} fomentos={len(fomentos)}')
    print('domínios novos:', {t: len(v) for t, v in novos.items()})
    print('relatório:', rel, f'({len(REL.linhas)} linhas)')
    print('ações:', dict(collections.Counter(l[5] for l in REL.linhas)))


def _carregar_canonicos(caminho):
    """Lê unidades/especialidades do seed exportado (tabela|valor) se fornecido."""
    canon = collections.defaultdict(list)
    if caminho and os.path.exists(caminho):
        for linha in open(caminho, encoding='utf-8'):
            if '|' in linha:
                k, v = linha.rstrip('\n').split('|', 1)
                canon[k].append(v)
    return canon


if __name__ == '__main__':
    if len(sys.argv) < 4:
        sys.exit('uso: limpar_csvs.py <brutos> <limpos> <seed_dominios.txt>')
    _c = _carregar_canonicos(sys.argv[3])
    CANON_UNIDADES = _c['unid']
    CANON_ESPECIALIDADES = _c['esp']
    CANON_INSTITUICOES = _c['inst']
    if not CANON_UNIDADES or not CANON_ESPECIALIDADES or not CANON_INSTITUICOES:
        sys.exit('seed de domínios sem unidades/especialidades')
    main(sys.argv[1], sys.argv[2])
