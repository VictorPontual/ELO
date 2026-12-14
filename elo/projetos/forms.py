"""Formulários e listas de domínio do cadastro de projetos."""
from django import forms
from django.utils import timezone

from . import classificacao as regras_classificacao
from .models import (
    ClassificacaoInstitucional, ConfiguracaoAlertas, ConfiguracaoAviso,
    DelineamentoMetodologico, DesenhoEstudo, Envolve, EspecialidadeProponente, FonteDados,
    FomentoProjeto, FuncaoPesquisador, FundacaoInterveniente, HospitalHubBrasil,
    InstituicaoProponente, IntervencaoTestada, LinhaPesquisa, OrganizacaoIntermediadora,
    ParceriaHospital, Participacao, Projeto, ProvedorFomento, SubTipoPesquisa, TecnicaColeta,
    TipoAviso, TipoInstrumento, TipoPesquisa, Unidade, VinculoPesquisador,
)
from . import hospitais_rede


# Classificação institucional (fixa) e detalhamento: ver projetos/classificacao.py.

DESENHOS_ESTUDO_INICIAIS = [
    'Coorte', 'Caso-controle', 'Transversal', 'Série de casos', 'Relato de caso', 'Ecológico',
    'Acurácia diagnóstica', 'Validação de instrumento ou escala', 'Associação genética',
    'Farmacoepidemiologia', 'Série temporal', 'Outro',
]
INTERVENCOES_INICIAIS = [
    'Medicamento', 'Vacina', 'Dispositivo', 'Procedimento', 'Comportamental',
    'Dieta ou suplemento', 'Outro',
]
TECNICAS_COLETA_INICIAIS = [
    'Entrevista semiestruturada', 'Entrevista em profundidade', 'Grupo focal',
    'Observação participante', 'Análise documental', 'Oficina',
    'Questionário com perguntas abertas', 'Consenso (Delphi)', 'Outros',
]
FONTES_DADOS_FIXAS = [
    'Prontuário eletrônico', 'Questionário', 'Entrevista', 'Amostra biológica', 'Base secundária',
]

TIPOS_INSTRUMENTO_INICIAIS = [
    'Contrato de Pesquisa Clínica', 'Acordo de Parceria para PD&I', 'Convênio de PD&I',
    'Acordo de Cooperação Técnica', 'Outros',
]
FUNDACOES_INICIAIS = ['FINATEC', 'FUNDMED']

LINHAS_PESQUISA_INICIAIS = [
    'Doenças cardiovasculares',
    'Doenças do sistema nervoso',
    'Doenças em nefrologia',
    'Doenças em oncologia e onco-hematologia',
    'Doenças infecciosas e parasitárias',
    'Doenças inflamatórias e imunomediadas',
    'Doenças respiratórias',
    'Ensino em saúde',
    'Estudos em endocrinologia e transtornos do metabolismo',
    'Geriatria, gerontologia, envelhecimento e longevidade',
    'Saúde Bucal',
    'Saúde da mulher',
    'Saúde mental',
    'Transplante de órgãos, células e tecidos',
    'Outras',
]

ESPECIALIDADES_PROPONENTE_INICIAIS = [
    'Anestesiologia',
    'Arquivologia',
    'Biblioteconomia',
    'Cardiologia',
    'Ciências biológicas',
    'Cirurgia do aparelho digestivo',
    'Cirurgia geral',
    'Cirurgia oncológica',
    'Cirurgia pediátrica',
    'Cirurgia vascular',
    'Cirurgia videolaparoscópica',
    'Clínica médica',
    'Coloproctologia',
    'Dermatologia',
    'Doenças infecto parasitárias',
    'Endocrinologia',
    'Endocrinologia pediátrica',
    'Enfermagem',
    'Engenharia de energia ciência de dados',
    'Epidemiologia-saúde coletiva',
    'Farmácia',
    'Fisioterapia',
    'Gastroenterologia',
    'Geriatria',
    'Ginecologia',
    'Hepatologia',
    'Infectologia',
    'Mastologia',
    'Medicina',
    'Medicina intensiva',
    'Medicina Tropical',
    'Microbiologia',
    'Nefrologia',
    'Neurologia',
    'Nutrição',
    'Obstetrícia',
    'Odontologia',
    'Oftalmologia',
    'Onco-hematologia',
    'Oncologia clínica',
    'Otorrinolaringologia',
    'Patologia',
    'Pedagogia',
    'Pediatria',
    'Pneumologia',
    'Processamento de dados',
    'Psicologia',
    'Psiquiatria',
    'Radiologia',
    'Radioterapia',
    'Reumatologia',
    'Saúde coletiva',
    'Serviço social',
    'Terapia ocupacional',
    'Transplante',
    'Urologia',
    'outros',
]

INSTITUICOES_PROPONENTE_INICIAIS = [
    'HUB/EBSERH',
    'UNB/Faculdade de Agronomia e Medicina Veterinária',
    'UNB/Faculdade de Arquitetura e Urbanismo',
    'UNB/Faculdade de Ciência da Informação',
    'UNB/Faculdade de Ciências da Saúde',
    'UNB/Faculdade de Comunicação',
    'UNB/Faculdade de Direito',
    'UNB/Faculdade de Economia, Administração, Contabilidade e Gestão de Políticas Públicas',
    'UNB/Faculdade de Educação',
    'UNB/Faculdade de Educação Física',
    'UNB/Faculdade de Medicina',
    'UNB/Faculdade de Tecnologia',
    'UNB/Faculdade UnB Ceilândia',
    'UNB/Faculdade UnB Gama',
    'UNB/Faculdade UnB Planaltina',
    'UNB/Instituto de Artes',
    'UNB/Instituto de Ciência Política',
    'UNB/Instituto de Ciências Biológicas',
    'UNB/Instituto de Ciências Exatas',
    'UNB/Instituto de Ciências Humanas',
    'UNB/Instituto de Ciências Sociais',
    'UNB/Instituto de Física',
    'UNB/Instituto de Geociências',
    'UNB/Instituto de Letras',
    'UNB/Instituto de Psicologia',
    'UNB/Instituto de Química',
    'UNB/Instituto de Relações Internacionais',
]

CLASSIFICACOES_INSTITUCIONAIS_FIXAS = [
    'Pesquisa com seres humanos SEM intervenção',
    'Pesquisa com seres humanos COM intervenção',
    'Pesquisa QUE NÃO ENVOLVE seres humanos',
]

FUNCOES_PARTICIPACAO_INICIAIS = [
    'Pesquisador principal',
    'Sub-investigador',
    'Coordenador',
    'Equipe de pesquisa',
    'Bolsista',
]

# Vínculo da pessoa (seção 3 da Proposta ELO): (nome, conta como membro do HU).
VINCULOS_INICIAIS = [
    ('Servidor HUB', True),
    ('Docente da UnB com atuação no HU', True),
    ('Residente do HUB', True),
    ('Profissional do HUB com outro vínculo', True),
    ('Docente da UnB sem atuação no HUB', False),
    ('Pós-graduando', False),
    ('Graduando', False),
    ('Pesquisador de outra instituição', False),
    ('Voluntário ou outro', False),
]

PROVEDORES_FOMENTO_INICIAIS = [
    'CNPq',
    'CAPES',
    'FAP-DF',
    'FINEP',
    'Ministério da Saúde',
    'Fundação de apoio',
    'Indústria / Patrocinador',
    'Recursos próprios',
    'Outro',
]

UNIDADES_ORGANIZACIONAIS_INICIAIS = [
    'GERÊNCIA DE ATENÇÃO À SAÚDE',
    'Unidade Multiprofissional',
    'Unidade do Sistema Urinário',
    'Unidade do Sistema Cardiovascular',
    'Unidade de Vigilância em Saúde',
    'Unidade de Urgência e Emergência',
    'Unidade de Transplantes',
    'Unidade de Terapia Intensiva Neonatal',
    'Unidade de Terapia Intensiva Adulto',
    'Unidade de Sistemas de Informação e Inteligência de Dados',
    'Unidade de Serviços Gerais',
    'Unidade de Saúde Ocupacional e Segurança do Trabalho',
    'Unidade de Saúde Mental',
    'Unidade de Saúde da Mulher',
    'Unidade de Saúde Bucal',
    'Unidade de Regulação Assistencial',
    'Unidade de Planejamento, Gestão de Riscos e Controles Internos',
    'Unidade de Planejamento e Gestão Orçamentária',
    'Unidade de Planejamento e Dimensionamento de Estoques',
    'Unidade de Patrimônio',
    'Unidade de Oncologia',
    'Unidade de Laboratório de Análises Clínicas',
    'Unidade de Infraestrutura, Suporte e Segurança de Tecnologia da Informação',
    'Unidade de Hematologia e Hemoterapia',
    'Unidade de Gestão e Processamento da Informação Assistencial',
    'Unidade de Gestão de Pós-Graduação',
    'Unidade de Gestão de Graduação, Ensino Técnico e Extensão',
    'Unidade de Gestão da Qualidade e Segurança do Paciente',
    'Unidade de Gestão da Pesquisa',
    'Unidade de Gestão da Inovação Tecnológica em Saúde',
    'Unidade de Fiscalização Administrativa de Contratos',
    'Unidade de Execução Orçamentária e Financeira',
    'Unidade de Especialidades Clínicas',
    'Unidade de e-Saúde',
    'Unidade de Diagnósticos Especializados',
    'Unidade de Diagnóstico por Imagem',
    'Unidade de Desenvolvimento de Pessoal',
    'Unidade de Contratualização',
    'Unidade de Contratos',
    'Unidade de Comunicação Social',
    'Unidade de Compras e Licitações',
    'Unidade de Clínica Cirúrgica',
    'Unidade de Bloco Cirúrgico e Processamento de Materiais Esterilizados',
    'Unidade de Anatomia Patológica',
    'Unidade de Ambulatório',
    'Unidade de Almoxarifado e Controle de Estoques',
    'Unidade de Administração de Pessoal',
    'Unidade da Criança e do Adolescente',
    'SUPERINTENDÊNCIA',
    'Setor de Tecnologia da Informação e Saúde Digital',
    'Setor de Paciente Crítico',
    'Setor de Infraestrutura Física',
    'Setor de Hotelaria Hospitalar',
    'Setor de Governança e Estratégia',
    'Setor de Gestão Orçamentária e Financeira',
    'Setor de Gestão do Ensino',
    'Setor de Gestão da Qualidade',
    'Setor de Gestão da Pesquisa e da Inovação Tecnológica em Saúde',
    'Setor de Farmácia Hospitalar',
    'Setor de Engenharia Clínica',
    'Setor de Contratualização e Regulação',
    'Setor de Contabilidade',
    'Setor de Apoio Diagnóstico e Terapêutico',
    'Setor de Administração',
    'Setor de Abastecimento Farmacêutico e Suprimentos',
    'GERÊNCIA DE ENSINO E PESQUISA',
    'GERÊNCIA ADMINISTRATIVA',
    'Divisão Médica',
    'Divisão de Logística e Infraestrutura',
    'Divisão de Gestão do Cuidado',
    'Divisão de Gestão de Pessoas',
    'Divisão de Enfermagem',
    'Divisão de Apoio Diagnóstico e Terapêutico',
    'Divisão de Administração e Finanças',
    'OUTRO',
]


def _garantir_tipos_pesquisa_iniciais():
    """Classificações institucionais (lista fixa) e o detalhamento padrão de cada uma.
    O detalhamento é aditivo: opções criadas pelos usuários ficam."""
    for nome in regras_classificacao.CLASSIFICACOES:
        tipo, _ = TipoPesquisa.objects.get_or_create(nome_tipo=nome)
        for detalhe in regras_classificacao.DETALHAMENTOS[nome]:
            SubTipoPesquisa.objects.get_or_create(nome_sub_tipo=detalhe, tipo=tipo)
    TipoPesquisa.objects.exclude(nome_tipo__in=regras_classificacao.CLASSIFICACOES).delete()


def _garantir_listas_metodologia():
    # Aditivo: nunca remove opções criadas pelos usuários.
    for modelo, nomes in (
        (DesenhoEstudo, DESENHOS_ESTUDO_INICIAIS),
        (IntervencaoTestada, INTERVENCOES_INICIAIS),
        (TecnicaColeta, TECNICAS_COLETA_INICIAIS),
        (FonteDados, FONTES_DADOS_FIXAS),
    ):
        for nome in nomes:
            modelo.objects.get_or_create(nome=nome)


def _garantir_listas_patrocinio():
    for nome in TIPOS_INSTRUMENTO_INICIAIS:
        TipoInstrumento.objects.get_or_create(nome=nome)
    for nome in FUNDACOES_INICIAIS:
        FundacaoInterveniente.objects.get_or_create(nome=nome)


def _garantir_hospitais_rede():
    for sigla, nome in hospitais_rede.HOSPITAIS:
        HospitalHubBrasil.objects.get_or_create(nome_hospital=hospitais_rede.rotulo(sigla, nome))


def _garantir_linhas_pesquisa_iniciais():
    for nome in LINHAS_PESQUISA_INICIAIS:
        LinhaPesquisa.objects.get_or_create(nome_linha=nome)


def _garantir_classificacoes_fixas():
    for nome in CLASSIFICACOES_INSTITUCIONAIS_FIXAS:
        ClassificacaoInstitucional.objects.get_or_create(nome_classificacao=nome)


def _garantir_especialidades_iniciais():
    for nome in ESPECIALIDADES_PROPONENTE_INICIAIS:
        EspecialidadeProponente.objects.get_or_create(nome_especialidade=nome)
    EspecialidadeProponente.objects.exclude(nome_especialidade__in=ESPECIALIDADES_PROPONENTE_INICIAIS).delete()


def _garantir_instituicoes_iniciais():
    for nome in INSTITUICOES_PROPONENTE_INICIAIS:
        InstituicaoProponente.objects.get_or_create(nome_instituicao=nome)
    InstituicaoProponente.objects.exclude(nome_instituicao__in=INSTITUICOES_PROPONENTE_INICIAIS).delete()


def _garantir_unidades_iniciais():
    for nome in UNIDADES_ORGANIZACIONAIS_INICIAIS:
        Unidade.objects.get_or_create(nome_unidade=nome)
    Unidade.objects.exclude(nome_unidade__in=UNIDADES_ORGANIZACIONAIS_INICIAIS).delete()


def _garantir_funcoes_participacao_iniciais():
    for nome in FUNCOES_PARTICIPACAO_INICIAIS:
        FuncaoPesquisador.objects.get_or_create(nome_funcao=nome)
    FuncaoPesquisador.objects.exclude(nome_funcao__in=FUNCOES_PARTICIPACAO_INICIAIS).delete()


def _garantir_vinculos_iniciais():
    """Cria os vínculos da Proposta ELO que faltarem (não muda a marcação dos existentes)."""
    for nome, membro in VINCULOS_INICIAIS:
        VinculoPesquisador.objects.get_or_create(nome_vinculo=nome, defaults={'conta_como_membro_hu': membro})


def _garantir_provedores_fomento_iniciais():
    # Aditivo: nunca remove opções criadas pelos usuários.
    for nome in PROVEDORES_FOMENTO_INICIAIS:
        ProvedorFomento.objects.get_or_create(nome_provedor=nome)


def _rotulo_pesquisador(pesquisador):
    """Rótulo exibido na busca de pesquisadores: nome (e-mail)."""
    user = pesquisador.user
    nome = user.get_full_name() or user.username
    email = (user.email or '').strip()
    return f'{nome} ({email})' if email else nome


VALOR_ANTIGO = '__valor_antigo__'


class SubTipoSelect(forms.Select):
    """Select do detalhamento que marca cada opção com a classificação (data-tipo),
    para filtrar no navegador conforme a classificação escolhida."""

    def __init__(self, *args, mapa_tipos=None, **kwargs):
        self.mapa_tipos = mapa_tipos or {}
        super().__init__(*args, **kwargs)

    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        option = super().create_option(name, value, label, selected, index, subindex, attrs)
        chave = str(getattr(value, 'value', value))
        tipo = self.mapa_tipos.get(chave)
        if tipo:
            option['attrs']['data-tipo'] = tipo
        return option


class DetalhamentoField(forms.ModelChoiceField):
    """Detalhamento da classificação. Aceita também o "valor antigo" do projeto
    (texto que não está na lista), para não perdê-lo ao salvar."""

    class _Iterador(forms.models.ModelChoiceIterator):
        def __iter__(self):
            yield from super().__iter__()
            if self.field.valor_antigo:
                yield (VALOR_ANTIGO, f'{self.field.valor_antigo} (valor antigo)')

        def __len__(self):
            return super().__len__() + (1 if self.field.valor_antigo else 0)

    iterator = _Iterador

    def __init__(self, *args, valor_antigo=None, **kwargs):
        self.valor_antigo = valor_antigo
        super().__init__(*args, **kwargs)

    def to_python(self, value):
        if value == VALOR_ANTIGO and self.valor_antigo:
            return VALOR_ANTIGO
        return super().to_python(value)

    def validate(self, value):
        if value == VALOR_ANTIGO:
            return
        super().validate(value)


def _injetar_campo_sub_tipo(form):
    """Adiciona o detalhamento (dependente da classificação) a um form de projeto."""
    sub_atual = getattr(form.instance, 'sub_tipo_pesq', None)
    tipo_atual = getattr(form.instance, 'tipo_pesq', None)
    obj = None
    if sub_atual and tipo_atual:
        obj = SubTipoPesquisa.objects.filter(nome_sub_tipo=sub_atual, tipo__nome_tipo=tipo_atual).first()
    valor_antigo = sub_atual if sub_atual and not obj else None

    mapa = {str(st.pk): st.tipo_id for st in SubTipoPesquisa.objects.all()}
    if valor_antigo:
        mapa[VALOR_ANTIGO] = tipo_atual or ''
    form.fields['sub_tipo_pesq'] = DetalhamentoField(
        queryset=SubTipoPesquisa.objects.select_related('tipo').order_by('id'),
        required=False,
        valor_antigo=valor_antigo,
        widget=SubTipoSelect(
            mapa_tipos=mapa,
            attrs={'class': 'form-control', 'id': 'id_sub_tipo_pesq_select'},
        ),
        label='Detalhamento da classificação',
        empty_label='-- Selecionar detalhamento --',
    )
    if obj:
        form.initial['sub_tipo_pesq'] = obj
    elif valor_antigo:
        form.initial['sub_tipo_pesq'] = VALOR_ANTIGO


class UnidadeForm(forms.ModelForm):
    """Formulário para criar nova unidade"""
    class Meta:
        model = Unidade
        fields = ['nome_unidade']
        widgets = {
            'nome_unidade': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: Departamento de Pesquisa'
            })
        }
        labels = {
            'nome_unidade': 'Nome da Unidade'
        }


def _escolha_por_nome(queryset, rotulo, id_html, vazio):
    """Select de uma lista de domínio cujo valor é gravado como texto no projeto."""
    return forms.ModelChoiceField(
        queryset=queryset,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control', 'id': id_html}),
        label=rotulo,
        empty_label=vazio,
    )


# Campos do projeto guardados como texto, mas escolhidos de uma lista de domínio:
# campo do projeto -> (modelo da lista, campo de nome no modelo).
CAMPOS_TEXTO_DE_LISTA = {
    'tipo_pesq': (TipoPesquisa, 'nome_tipo'),
    'linhas_pesq': (LinhaPesquisa, 'nome_linha'),
    'especialidade_proponente': (EspecialidadeProponente, 'nome_especialidade'),
    'instituicao_proponente': (InstituicaoProponente, 'nome_instituicao'),
}

# Bloco de patrocínio: aparece só quando o projeto é patrocinado (algum fomento que
# não é do próprio pesquisador). Escondido, os valores ficam guardados.
CAMPOS_INTERMEDIACAO = ['tipo_intermediadora', 'intermediadora']
CAMPOS_INSTRUMENTO = [
    'tipo_instrumento', 'fundacao_interveniente', 'data_assinatura_instrumento',
    'data_fim_vigencia', 'publicacao_dou',
]
CAMPOS_ORCAMENTO = [
    'valor_por_paciente', 'n_participantes_previsto', 'taxas_hub',
    'ressarcimento_estimado_hub', 'doa_hub', 'doa_fundacao',
]
CAMPOS_PATROCINIO = (
    ['intermediacao_cro_aro'] + CAMPOS_INTERMEDIACAO
    + ['formalizacao_instrumento'] + CAMPOS_INSTRUMENTO + CAMPOS_ORCAMENTO
)

CAMPOS_PROJETO = [
    'sig_id_projeto', 'sig_id_pesq', 'titulo', 'apelido', 'data_ent_sig', 'data_lib_analise',
    'tipo_pesq', 'desenvolvimento_tecnologico', 'multicentrico',
    'especialidade_proponente', 'instituicao_proponente', 'enviar_nis',
    'linhas_pesq', 'inicio_coleta', 'fim_coleta',
    'data_aprovacao_inst', 'parecer_cep', 'data_parecer_cep', 'papel_HUB_multi',
    'envolve_outro_hu', 'parceria_HUB_UNB',
] + CAMPOS_PATROCINIO



_DATA = {'class': 'form-control', 'type': 'date'}
_SELECT = {'class': 'form-control'}

class SimNaoSelect(forms.NullBooleanSelect):
    """Sim/Não/Não informado em português (o NullBooleanSelect segue o idioma do site, en-us)."""

    def __init__(self, attrs=None):
        super().__init__(attrs)
        self.choices = (('unknown', 'Não informado'), ('true', 'Sim'), ('false', 'Não'))

_CHECK = {'class': 'form-check-input'}
_DINHEIRO = {'class': 'form-control campo-orcamento', 'step': '0.01', 'min': '0', 'placeholder': 'R$'}

WIDGETS_PROJETO = {
    'sig_id_projeto': forms.TextInput(attrs={'class': 'form-control'}),
    'sig_id_pesq': forms.TextInput(attrs={'class': 'form-control'}),
    'titulo': forms.TextInput(attrs={'class': 'form-control'}),
    'apelido': forms.TextInput(attrs={
        'class': 'form-control', 'maxlength': 100,
        'placeholder': 'Nome usado no dia a dia (opcional)',
    }),
    'data_ent_sig': forms.DateInput(attrs=_DATA, format='%Y-%m-%d'),
    'data_lib_analise': forms.DateInput(attrs=_DATA, format='%Y-%m-%d'),
    'desenvolvimento_tecnologico': forms.Select(attrs=_SELECT),
    'multicentrico': forms.CheckboxInput(attrs=_CHECK),
    'enviar_nis': forms.Select(attrs={'class': 'form-control', 'id': 'id_enviar_nis'}),
    'intermediacao_cro_aro': forms.CheckboxInput(attrs=_CHECK),
    'tipo_intermediadora': forms.Select(attrs=_SELECT),
    'intermediadora': forms.Select(attrs={'class': 'form-control', 'id': 'id_intermediadora_select'}),
    'formalizacao_instrumento': forms.CheckboxInput(attrs=_CHECK),
    'tipo_instrumento': forms.Select(attrs={'class': 'form-control', 'id': 'id_tipo_instrumento_select'}),
    'fundacao_interveniente': forms.Select(attrs={'class': 'form-control', 'id': 'id_fundacao_select'}),
    'data_assinatura_instrumento': forms.DateInput(attrs=_DATA, format='%Y-%m-%d'),
    'data_fim_vigencia': forms.DateInput(attrs=_DATA, format='%Y-%m-%d'),
    'publicacao_dou': forms.TextInput(attrs={'class': 'form-control'}),
    'valor_por_paciente': forms.NumberInput(attrs=_DINHEIRO),
    'n_participantes_previsto': forms.NumberInput(attrs={'class': 'form-control campo-orcamento', 'min': '0'}),
    'taxas_hub': forms.NumberInput(attrs=_DINHEIRO),
    'ressarcimento_estimado_hub': forms.NumberInput(attrs=_DINHEIRO),
    'doa_hub': forms.NumberInput(attrs=_DINHEIRO),
    'doa_fundacao': forms.NumberInput(attrs=_DINHEIRO),
    'inicio_coleta': forms.DateInput(attrs=_DATA, format='%Y-%m-%d'),
    'fim_coleta': forms.DateInput(attrs=_DATA, format='%Y-%m-%d'),
    'data_aprovacao_inst': forms.DateInput(attrs=_DATA, format='%Y-%m-%d'),
    'parecer_cep': forms.Select(attrs=_SELECT),
    'data_parecer_cep': forms.DateInput(attrs=_DATA, format='%Y-%m-%d'),
    'papel_HUB_multi': forms.Select(attrs=_SELECT),
    'envolve_outro_hu': SimNaoSelect(attrs=_SELECT),
    'parceria_HUB_UNB': forms.CheckboxInput(attrs=_CHECK),
}

LABELS_PROJETO = {
    'sig_id_projeto': 'SIG ID do Projeto *',
    'sig_id_pesq': 'SIG ID da Pesquisa',
    'titulo': 'Título do Projeto',
    'apelido': 'Apelido do estudo',
    'data_ent_sig': 'Data de Entrada no SIG',
    'data_lib_analise': 'Data de Liberação para Análise',
    'desenvolvimento_tecnologico': 'Desenvolvimento Tecnológico',
    'multicentrico': 'Multicêntrico',
    'enviar_nis': 'Enviar para avaliação pelo Núcleo de Inovação (UGITS/NIS)?',
    'intermediacao_cro_aro': 'Há intermediação por CRO/ARO?',
    'tipo_intermediadora': 'CRO ou ARO',
    'intermediadora': 'Organização intermediadora',
    'formalizacao_instrumento': 'Há formalização por instrumento jurídico?',
    'tipo_instrumento': 'Tipo de instrumento jurídico',
    'fundacao_interveniente': 'Fundação interveniente',
    'data_assinatura_instrumento': 'Data da assinatura',
    'data_fim_vigencia': 'Data final da vigência',
    'publicacao_dou': 'Publicação no DOU (número)',
    'valor_por_paciente': 'Valor estimado por paciente incluído (R$)',
    'n_participantes_previsto': 'Número previsto de participantes',
    'taxas_hub': 'Valor das taxas para o HUB (R$)',
    'ressarcimento_estimado_hub': 'Ressarcimento estimado para o HUB (R$)',
    'doa_hub': 'DOA estimado para o HUB (R$)',
    'doa_fundacao': 'DOA estimado para a fundação interveniente (R$)',
    'inicio_coleta': 'Início da Coleta',
    'fim_coleta': 'Fim da Coleta',
    'data_aprovacao_inst': 'Data de Aprovação Institucional',
    'parecer_cep': 'Parecer CEP',
    'data_parecer_cep': 'Data do Parecer CEP',
    'papel_HUB_multi': 'Papel do HUB',
    'envolve_outro_hu': 'Envolve outro HU da Rede Ebserh',
    'parceria_HUB_UNB': 'Parceria HUB/UNB',
}


class _ProjetoFormBase(forms.ModelForm):
    """Campos, regras e gravação comuns ao cadastro e à edição de projeto."""

    # Classificação institucional (gravada em tipo_pesq; ver projetos/models.py).
    tipo_pesq = _escolha_por_nome(
        TipoPesquisa.objects.none(), 'Classificação institucional', 'id_tipo_pesq_select',
        '-- Selecionar classificação --')
    # Tipo de pesquisa: seres humanos (gravado em classificacoes).
    classificacao = forms.ModelChoiceField(
        queryset=ClassificacaoInstitucional.objects.none(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_classificacao_select'}),
        label='Tipo de pesquisa',
        empty_label='-- Selecionar tipo de pesquisa --',
    )
    especialidade_proponente = _escolha_por_nome(
        EspecialidadeProponente.objects.none(), 'Especialidade do Proponente',
        'id_especialidade_select', '-- Selecionar especialidade --')
    instituicao_proponente = _escolha_por_nome(
        InstituicaoProponente.objects.none(), 'Instituição Proponente',
        'id_instituicao_select', '-- Selecionar instituição --')
    linhas_pesq = _escolha_por_nome(
        LinhaPesquisa.objects.none(), 'Linhas de Pesquisa', 'id_linha_pesquisa_select',
        '-- Selecionar linha --')

    class Meta:
        model = Projeto
        fields = CAMPOS_PROJETO
        widgets = WIDGETS_PROJETO
        labels = LABELS_PROJETO

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _garantir_tipos_pesquisa_iniciais()
        _garantir_linhas_pesquisa_iniciais()
        _garantir_classificacoes_fixas()
        _garantir_especialidades_iniciais()
        _garantir_instituicoes_iniciais()
        _garantir_listas_patrocinio()

        for campo, vazio in (('intermediadora', '-- Selecionar organização --'),
                             ('tipo_instrumento', '-- Selecionar instrumento --'),
                             ('fundacao_interveniente', '-- Selecionar fundação --')):
            self.fields[campo].empty_label = vazio
        self.fields['tipo_intermediadora'].choices = (
            [('', '-- Selecionar --')] + Projeto.TIPO_INTERMEDIADORA_CHOICES)
        self.fields['enviar_nis'].choices = [('', '-- Selecionar --')] + Projeto.ENVIAR_NIS_CHOICES

        self.fields['classificacao'].queryset = (
            ClassificacaoInstitucional.objects.all().order_by('nome_classificacao'))
        for campo, (modelo, nome) in CAMPOS_TEXTO_DE_LISTA.items():
            self.fields[campo].queryset = modelo.objects.all().order_by(nome)
            atual = getattr(self.instance, campo, None)
            if not atual:
                continue
            if campo == 'linhas_pesq':
                # Linha antiga fora da lista entra na lista para não se perder.
                obj = modelo.objects.get_or_create(**{nome: atual})[0]
            else:
                obj = modelo.objects.filter(**{nome: atual}).first()
            if obj:
                self.initial[campo] = obj

        # Classificações na ordem da Proposta ELO, não alfabética.
        ordem = {nome: i for i, nome in enumerate(regras_classificacao.CLASSIFICACOES)}
        tipos = sorted(TipoPesquisa.objects.all(), key=lambda t: ordem.get(t.nome_tipo, 99))
        self.fields['tipo_pesq'].queryset = TipoPesquisa.objects.filter(
            pk__in=[t.pk for t in tipos])
        self.fields['tipo_pesq'].widget.choices = [('', '-- Selecionar classificação --')] + [
            (t.pk, t.nome_tipo) for t in tipos]

        if self.instance and self.instance.pk:
            classificacao_atual = self.instance.classificacoes.first()
            if classificacao_atual:
                self.initial['classificacao'] = classificacao_atual

        _injetar_campo_sub_tipo(self)

    def _detalhamento_obrigatorio(self, tipo):
        """O detalhamento é exigido quando a classificação tem opções, menos nos
        projetos antigos que já tinham essa classificação sem detalhamento."""
        if tipo is None or not tipo.subtipos.exists():
            return False
        antigo_sem_detalhe = (
            self.instance.pk and self.instance.tipo_pesq == tipo.nome_tipo
            and not self.instance.sub_tipo_pesq
        )
        return not antigo_sem_detalhe

    def clean(self):
        cleaned_data = super().clean()

        tipo = cleaned_data.get('tipo_pesq')
        sub = cleaned_data.get('sub_tipo_pesq')
        if sub == VALOR_ANTIGO:
            if tipo is None or tipo.nome_tipo != self.instance.tipo_pesq:
                self.add_error('sub_tipo_pesq', 'Escolha um detalhamento da classificação selecionada.')
        elif sub is not None and (tipo is None or sub.tipo_id != tipo.pk):
            self.add_error('sub_tipo_pesq', 'Este detalhamento não pertence à classificação escolhida.')
        elif sub is None and self._detalhamento_obrigatorio(tipo):
            self.add_error('sub_tipo_pesq', 'Escolha o detalhamento da classificação.')

        self._limpar_nis(cleaned_data)
        self._limpar_patrocinio(cleaned_data)
        return cleaned_data

    def _limpar_nis(self, cleaned_data):
        """A pergunta do NIS só vale com desenvolvimento tecnológico sim ou em dúvida."""
        dt = cleaned_data.get('desenvolvimento_tecnologico')
        if dt not in Projeto.DT_COM_NIS:
            cleaned_data['enviar_nis'] = None
            return
        mudou_dt = 'desenvolvimento_tecnologico' in self.changed_data
        if not cleaned_data.get('enviar_nis') and (not self.instance.pk or mudou_dt):
            self.add_error('enviar_nis', 'Informe se o projeto vai para avaliação do NIS.')

    def _limpar_patrocinio(self, cleaned_data):
        if cleaned_data.get('intermediacao_cro_aro'):
            for campo in CAMPOS_INTERMEDIACAO:
                if not cleaned_data.get(campo):
                    self.add_error(campo, 'Obrigatório quando há intermediação por CRO/ARO.')
        else:
            cleaned_data['tipo_intermediadora'] = ''
            cleaned_data['intermediadora'] = None

        if cleaned_data.get('formalizacao_instrumento'):
            if not cleaned_data.get('tipo_instrumento'):
                self.add_error('tipo_instrumento', 'Obrigatório quando há instrumento jurídico.')
        else:
            for campo in CAMPOS_INSTRUMENTO:
                cleaned_data[campo] = '' if campo == 'publicacao_dou' else None

        inicio, fim = cleaned_data.get('data_assinatura_instrumento'), cleaned_data.get('data_fim_vigencia')
        if inicio and fim and fim < inicio:
            self.add_error('data_fim_vigencia', 'A vigência não pode terminar antes da assinatura.')

        for campo in CAMPOS_ORCAMENTO:
            valor = cleaned_data.get(campo)
            if valor is not None and valor < 0:
                self.add_error(campo, 'O valor não pode ser negativo.')

    def save(self, commit=True):
        projeto = super().save(commit=False)

        for campo, (_modelo, nome) in CAMPOS_TEXTO_DE_LISTA.items():
            obj = self.cleaned_data.get(campo)
            setattr(projeto, campo, getattr(obj, nome) if obj else None)

        sub_tipo = self.cleaned_data.get('sub_tipo_pesq')
        if sub_tipo == VALOR_ANTIGO:
            pass  # mantém o texto antigo do projeto
        else:
            projeto.sub_tipo_pesq = sub_tipo.nome_sub_tipo if sub_tipo else None
        projeto.formalizacao_instrumento = bool(self.cleaned_data.get('formalizacao_instrumento'))

        if commit:
            projeto.save()

        classificacao = self.cleaned_data.get('classificacao')
        projeto.classificacoes.clear()
        if classificacao:
            projeto.classificacoes.add(classificacao)

        return projeto


class ProjetoForm(_ProjetoFormBase):
    """Cadastro de projeto."""


class ProjetoEditForm(_ProjetoFormBase):
    """Edição de projeto: não permite alterar sig_id_projeto (chave primária)."""

    # Pedido quando o fim da coleta, já preenchido, muda (vira uma prorrogação).
    motivo_prorrogacao = forms.CharField(
        required=False, max_length=1000, label='Motivo da prorrogação (opcional)',
        widget=forms.TextInput(attrs={'class': 'form-control', 'id': 'id_motivo_prorrogacao'}))

    class Meta(_ProjetoFormBase.Meta):
        fields = [c for c in CAMPOS_PROJETO if c != 'sig_id_projeto']



M = DelineamentoMetodologico

# Campos de cada metodologia e quais deles são obrigatórios (seção 2 da Proposta ELO).
CAMPOS_POR_METODOLOGIA = {
    M.OBSERVACIONAL: ['desenho', 'direcao_temporal', 'fontes_dados'],
    M.ENSAIO: ['fase', 'intervencao', 'intervencao_descricao', 'possui_registro',
               'base_registro', 'numero_registro'],
    M.QUALITATIVO: ['tecnica_coleta'],
    M.SECUNDARIOS: ['natureza_secundarios'],
    M.DESENVOLVIMENTO: ['natureza_desenvolvimento'],
    M.ENSINO: ['finalidade', 'publico'],
    M.OUTRA: ['outra_descricao'],
}
OBRIGATORIOS_POR_METODOLOGIA = {
    M.OBSERVACIONAL: ['desenho', 'direcao_temporal', 'fontes_dados'],
    M.ENSAIO: ['fase', 'intervencao'],
    M.SECUNDARIOS: ['natureza_secundarios'],
    M.DESENVOLVIMENTO: ['natureza_desenvolvimento'],
    M.OUTRA: ['outra_descricao'],
}
_VAZIO_POR_CAMPO = {
    'desenho': None, 'intervencao': None, 'tecnica_coleta': None, 'possui_registro': None,
}


class DelineamentoForm(forms.ModelForm):
    """Metodologia do projeto. Usa o prefixo "met" na mesma página do projeto.

    Com obrigatoria=True (cadastro novo) a metodologia tem de ser escolhida; na
    edição de projetos antigos ela pode ficar vazia. Os campos que não são da
    metodologia escolhida são limpos ao salvar."""

    metodologia = forms.ChoiceField(
        choices=[('', '-- Selecionar metodologia --')] + M.METODOLOGIA_CHOICES,
        required=False,
        label='Metodologia',
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_met_metodologia'}),
    )
    possui_registro = forms.TypedChoiceField(
        choices=[('', '-- Selecionar --'), ('True', 'Sim'), ('False', 'Não')],
        coerce=lambda v: v == 'True',
        empty_value=None,
        required=False,
        label='Possui registro?',
        widget=forms.Select(attrs={'class': 'form-control'}),
    )

    class Meta:
        model = DelineamentoMetodologico
        fields = [
            'metodologia', 'desenho', 'direcao_temporal', 'fontes_dados',
            'fase', 'intervencao', 'intervencao_descricao', 'possui_registro',
            'base_registro', 'numero_registro', 'tecnica_coleta',
            'natureza_secundarios', 'natureza_desenvolvimento',
            'finalidade', 'publico', 'outra_descricao',
        ]
        widgets = {
            'desenho': forms.Select(attrs={'class': 'form-control', 'id': 'id_met_desenho_select'}),
            'direcao_temporal': forms.Select(attrs={'class': 'form-control'}),
            'fontes_dados': forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'}),
            'fase': forms.Select(attrs={'class': 'form-control'}),
            'intervencao': forms.Select(attrs={'class': 'form-control', 'id': 'id_met_intervencao_select'}),
            'intervencao_descricao': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'base_registro': forms.Select(attrs={'class': 'form-control'}),
            'numero_registro': forms.TextInput(attrs={'class': 'form-control'}),
            'tecnica_coleta': forms.Select(attrs={'class': 'form-control', 'id': 'id_met_tecnica_select'}),
            'natureza_secundarios': forms.Select(attrs={'class': 'form-control'}),
            'natureza_desenvolvimento': forms.Select(attrs={'class': 'form-control'}),
            'finalidade': forms.Select(attrs={'class': 'form-control'}),
            'publico': forms.Select(attrs={'class': 'form-control'}),
            'outra_descricao': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

    def __init__(self, *args, obrigatoria=False, **kwargs):
        kwargs.setdefault('prefix', 'met')
        super().__init__(*args, **kwargs)
        _garantir_listas_metodologia()
        self.obrigatoria = obrigatoria
        self.fields['metodologia'].required = obrigatoria
        self.fields['desenho'].queryset = DesenhoEstudo.objects.order_by('nome')
        self.fields['intervencao'].queryset = IntervencaoTestada.objects.order_by('nome')
        self.fields['tecnica_coleta'].queryset = TecnicaColeta.objects.order_by('nome')
        self.fields['fontes_dados'].queryset = FonteDados.objects.order_by('nome')
        for nome in ('desenho', 'intervencao', 'tecnica_coleta'):
            self.fields[nome].empty_label = '-- Selecionar --'
        if self.instance.pk and self.instance.possui_registro is not None:
            self.initial['possui_registro'] = str(self.instance.possui_registro)

    def clean(self):
        dados = super().clean()
        metodologia = dados.get('metodologia')
        if not metodologia:
            return dados
        for campo in OBRIGATORIOS_POR_METODOLOGIA.get(metodologia, []):
            valor = dados.get(campo)
            if valor in (None, '') or (campo == 'fontes_dados' and not valor):
                self.add_error(campo, 'Campo obrigatório para esta metodologia.')
        if metodologia == M.ENSAIO and dados.get('possui_registro') and not dados.get('numero_registro'):
            self.add_error('numero_registro', 'Informe o número do registro.')
        # Limpa o que não é da metodologia escolhida.
        proprios = set(CAMPOS_POR_METODOLOGIA.get(metodologia, []))
        if metodologia == M.ENSAIO and not dados.get('possui_registro'):
            proprios -= {'base_registro', 'numero_registro'}
        for campo in self.Meta.fields:
            if campo == 'metodologia' or campo in proprios:
                continue
            if campo == 'fontes_dados':
                dados[campo] = FonteDados.objects.none()
            else:
                dados[campo] = _VAZIO_POR_CAMPO.get(campo, '')
        return dados

    def _post_clean(self):
        # Sem metodologia não há o que validar no modelo (o registro será removido).
        if self.cleaned_data.get('metodologia'):
            super()._post_clean()

    def salvar(self, projeto):
        """Grava a metodologia do projeto (ou a remove, se ficou vazia)."""
        if not self.cleaned_data.get('metodologia'):
            DelineamentoMetodologico.objects.filter(projeto=projeto).delete()
            return None
        delineamento = self.save(commit=False)
        delineamento.projeto = projeto
        delineamento.save()
        self.save_m2m()
        return delineamento


class ParticipacaoForm(forms.ModelForm):
    funcao = forms.ModelChoiceField(
        queryset=FuncaoPesquisador.objects.none(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_funcao_select'}),
        label='Função no projeto',
        empty_label='-- Selecionar função --',
    )

    class Meta:
        model = Participacao
        fields = ['pesquisador', 'funcao']
        widgets = {
            'pesquisador': forms.Select(attrs={
                'class': 'form-control',
                'data-searchable': '1',
                'data-placeholder': 'Digite o nome do pesquisador...',
            }),
        }
        labels = {
            'pesquisador': 'Pesquisador',
        }

    def __init__(self, *args, projeto=None, **kwargs):
        super().__init__(*args, **kwargs)
        _garantir_funcoes_participacao_iniciais()
        self.fields['funcao'].queryset = FuncaoPesquisador.objects.all().order_by('nome_funcao')

        pesquisador_field = self.fields.get('pesquisador')
        if isinstance(pesquisador_field, forms.ModelChoiceField):
            pesquisador_field.queryset = (
                pesquisador_field.queryset.select_related('user').order_by('user__first_name', 'user__username')
            )
            pesquisador_field.label_from_instance = _rotulo_pesquisador
            if projeto:
                # Excluir pesquisadores que já participam do projeto
                participantes_ids = Participacao.objects.filter(projeto=projeto).values_list('pesquisador_id', flat=True)
                pesquisador_field.queryset = pesquisador_field.queryset.exclude(pk__in=participantes_ids)


class EnvolveForm(forms.Form):
    unidade = forms.ModelChoiceField(
        queryset=Unidade.objects.none(),
        required=True,
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_unidade_select'}),
        label='Unidade Organizacional',
        empty_label='-- Selecionar unidade --',
    )

    def __init__(self, *args, projeto=None, **kwargs):
        super().__init__(*args, **kwargs)
        _garantir_unidades_iniciais()

        queryset = Unidade.objects.all().order_by('nome_unidade')
        if projeto:
            unidades_ids = Envolve.objects.filter(projeto=projeto).values_list('unidade_id', flat=True)
            queryset = queryset.exclude(pk__in=unidades_ids)

        self.fields['unidade'].queryset = queryset


class ParceriaHospitalForm(forms.Form):
    hospital = forms.ModelChoiceField(
        queryset=HospitalHubBrasil.objects.none(),
        required=True,
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_hospital_select'}),
        label='Hospital da Rede HUBrasil',
        empty_label='-- Selecionar hospital --',
    )

    def __init__(self, *args, projeto=None, **kwargs):
        super().__init__(*args, **kwargs)

        _garantir_hospitais_rede()
        # O próprio HUB não é parceiro de si mesmo.
        queryset = HospitalHubBrasil.objects.exclude(
            nome_hospital__istartswith=hospitais_rede.HUB).order_by('nome_hospital')
        if projeto:
            hospitais_ids = ParceriaHospital.objects.filter(projeto=projeto).values_list('hospital_id', flat=True)
            queryset = queryset.exclude(pk__in=hospitais_ids)

        self.fields['hospital'].queryset = queryset


class FomentoProjetoForm(forms.ModelForm):
    """Uma linha de fomento: tipo + fonte."""

    class Meta:
        model = FomentoProjeto
        fields = ['tipo', 'fonte']
        widgets = {
            'tipo': forms.Select(attrs={'class': 'form-control fomento-tipo'}),
            'fonte': forms.Select(attrs={'class': 'form-control fomento-fonte'}),
        }
        labels = {'tipo': 'Tipo de fomento', 'fonte': 'Fonte de fomento'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['tipo'].choices = [('', '-- Selecionar tipo --')] + Projeto.TIPO_FOMENTO_CHOICES
        self.fields['fonte'].queryset = ProvedorFomento.objects.order_by('nome_provedor')
        self.fields['fonte'].empty_label = '-- Selecionar fonte --'

    def clean(self):
        cleaned_data = super().clean()
        tipo = cleaned_data.get('tipo')
        # Linhas antigas sem fonte continuam válidas enquanto ninguém mexe nelas.
        if (tipo and tipo != Projeto.TIPO_PROPRIO and not cleaned_data.get('fonte')
                and self.has_changed()):
            self.add_error('fonte', 'Informe a fonte deste fomento.')
        # Recurso do próprio pesquisador não tem fonte (o campo fica escondido na tela).
        if tipo == Projeto.TIPO_PROPRIO:
            cleaned_data['fonte'] = None
        return cleaned_data


class _FomentoFormSetBase(forms.BaseInlineFormSet):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _garantir_provedores_fomento_iniciais()

    def clean(self):
        super().clean()
        vistos = set()
        for form in self.forms:
            if not hasattr(form, 'cleaned_data') or not form.cleaned_data:
                continue
            if form.cleaned_data.get('DELETE') or not form.cleaned_data.get('tipo'):
                continue
            chave = (form.cleaned_data['tipo'], getattr(form.cleaned_data.get('fonte'), 'pk', None))
            if chave in vistos:
                raise forms.ValidationError('Há um fomento repetido (mesmo tipo e mesma fonte).')
            vistos.add(chave)

    def tipos_validos(self):
        """Tipos que ficam no projeto depois de salvar (para saber se é patrocinado)."""
        return [
            f.cleaned_data['tipo'] for f in self.forms
            if getattr(f, 'cleaned_data', None) and f.cleaned_data.get('tipo')
            and not f.cleaned_data.get('DELETE')
        ]


FomentoFormSet = forms.inlineformset_factory(
    Projeto, FomentoProjeto, form=FomentoProjetoForm, formset=_FomentoFormSetBase,
    extra=1, can_delete=True,
)


class ConfiguracaoAvisoForm(forms.ModelForm):
    """Formulário da mensagem/configuração global dos avisos periódicos."""
    class Meta:
        model = ConfiguracaoAviso
        fields = ['assunto', 'mensagem', 'intervalo_dias', 'ativo']
        widgets = {
            'assunto': forms.TextInput(attrs={'class': 'form-control'}),
            'mensagem': forms.Textarea(attrs={'class': 'form-control', 'rows': 10}),
            'intervalo_dias': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'ativo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'assunto': 'Assunto (usado no e-mail)',
            'mensagem': 'Mensagem do aviso',
            'intervalo_dias': 'Intervalo entre avisos (dias)',
            'ativo': 'Envio de avisos ativo',
        }


class ConfiguracaoAlertasForm(forms.ModelForm):
    """Ajustes globais dos alertas de CEP e relatório."""
    class Meta:
        model = ConfiguracaoAlertas
        fields = [
            'cep_ativo', 'prazo_cep_meses', 'assunto_cep', 'mensagem_cep',
            'relatorio_ativo', 'prazo_relatorio_meses', 'assunto_relatorio', 'mensagem_relatorio',
            'email_nis',
        ]
        widgets = {
            'cep_ativo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'prazo_cep_meses': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'assunto_cep': forms.TextInput(attrs={'class': 'form-control'}),
            'mensagem_cep': forms.Textarea(attrs={'class': 'form-control', 'rows': 8}),
            'relatorio_ativo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'prazo_relatorio_meses': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'assunto_relatorio': forms.TextInput(attrs={'class': 'form-control'}),
            'mensagem_relatorio': forms.Textarea(attrs={'class': 'form-control', 'rows': 8}),
            'email_nis': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'nis@exemplo.gov.br'}),
        }
        labels = {
            'cep_ativo': 'Ativar alerta de parecer do CEP',
            'prazo_cep_meses': 'Prazo do parecer do CEP (meses após aprovação institucional)',
            'assunto_cep': 'Assunto do e-mail (CEP)',
            'mensagem_cep': 'Mensagem do alerta de CEP',
            'relatorio_ativo': 'Ativar alerta de relatório',
            'prazo_relatorio_meses': 'Ciclo dos relatórios (meses após a aprovação institucional)',
            'assunto_relatorio': 'Assunto do e-mail (relatório)',
            'mensagem_relatorio': 'Mensagem do alerta de relatório',
            'email_nis': 'E-mail do Núcleo de Inovação (UGITS/NIS)',
        }


class TipoAvisoForm(forms.ModelForm):
    class Meta:
        model = TipoAviso
        fields = ['nome', 'assunto', 'mensagem', 'ativo']
        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: Aviso de renovação'}),
            'assunto': forms.TextInput(attrs={'class': 'form-control'}),
            'mensagem': forms.Textarea(attrs={'class': 'form-control', 'rows': 8}),
            'ativo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'nome': 'Nome do tipo de aviso',
            'assunto': 'Assunto (usado no e-mail)',
            'mensagem': 'Mensagem',
            'ativo': 'Ativo',
        }


# --- Acompanhamento (fase 4) ------------------------------------------------------

from datetime import date as _date  # noqa: E402

from . import acompanhamento as listas_acompanhamento  # noqa: E402
from .models import (  # noqa: E402
    DemandaCentro, EntregaRelatorio, LancamentoFinanceiro, PendenciaPesquisador,
    ProdutoCientifico, TipoProduto,
)

_DATA_HOJE = {'class': 'form-control', 'type': 'date'}


def _garantir_listas_acompanhamento():
    for nome in listas_acompanhamento.DEMANDAS_INICIAIS:
        DemandaCentro.objects.get_or_create(nome=nome)
    for nome in listas_acompanhamento.TIPOS_PRODUTO_INICIAIS:
        TipoProduto.objects.get_or_create(nome=nome)


class EntregaRelatorioForm(forms.ModelForm):
    class Meta:
        model = EntregaRelatorio
        fields = ['entregue_em', 'observacao']
        widgets = {
            'entregue_em': forms.DateInput(attrs=_DATA_HOJE, format='%Y-%m-%d'),
            'observacao': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Observação (opcional)'}),
        }

    def clean_entregue_em(self):
        data = self.cleaned_data['entregue_em']
        if data > timezone.localdate():
            raise forms.ValidationError('A entrega não pode estar no futuro.')
        return data


class DemandasForm(forms.Form):
    demandas = forms.ModelMultipleChoiceField(
        queryset=DemandaCentro.objects.none(), required=False,
        widget=forms.CheckboxSelectMultiple, label='Demandas ao centro de pesquisa')
    outra = forms.CharField(
        max_length=255, required=False, label='Outra demanda',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Outra demanda (cria na lista)'}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _garantir_listas_acompanhamento()
        self.fields['demandas'].queryset = DemandaCentro.objects.order_by('nome')


class ProdutoForm(forms.ModelForm):
    """Produto científico. Só administradores escolhem a situação (esperado/gerado)."""
    novo_tipo = forms.CharField(
        max_length=255, required=False, label='Outro tipo',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Novo tipo (cria na lista)'}))

    class Meta:
        model = ProdutoCientifico
        fields = ['tipo', 'titulo', 'data', 'link', 'situacao']
        widgets = {
            'tipo': forms.Select(attrs={'class': 'form-control'}),
            'titulo': forms.TextInput(attrs={'class': 'form-control'}),
            'data': forms.DateInput(attrs=_DATA_HOJE, format='%Y-%m-%d'),
            'link': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'https://... ou 10.xxxx/...'}),
            'situacao': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, admin=False, **kwargs):
        super().__init__(*args, **kwargs)
        _garantir_listas_acompanhamento()
        self.admin = admin
        self.fields['tipo'].queryset = TipoProduto.objects.order_by('nome')
        self.fields['tipo'].required = False
        self.fields['tipo'].empty_label = '-- Selecionar tipo --'
        if not admin:
            del self.fields['situacao']

    def clean(self):
        cleaned_data = super().clean()
        novo = (cleaned_data.get('novo_tipo') or '').strip()
        if novo:
            cleaned_data['tipo'] = TipoProduto.objects.get_or_create(nome=novo[:255])[0]
        if not cleaned_data.get('tipo'):
            self.add_error('tipo', 'Escolha o tipo do produto ou digite um novo.')
        situacao = cleaned_data.get('situacao', ProdutoCientifico.GERADO)
        if situacao == ProdutoCientifico.GERADO and not (cleaned_data.get('titulo') or '').strip():
            self.add_error('titulo', 'Informe o título do produto gerado.')
        return cleaned_data

    def save(self, commit=True):
        produto = super().save(commit=False)
        produto.tipo = self.cleaned_data['tipo']
        if not self.admin:
            produto.situacao = ProdutoCientifico.GERADO
        if commit:
            produto.save()
        return produto


class LancamentoForm(forms.ModelForm):
    class Meta:
        model = LancamentoFinanceiro
        fields = ['categoria', 'data', 'valor', 'quantidade', 'item', 'observacao']
        widgets = {
            'categoria': forms.Select(attrs={'class': 'form-control', 'id': 'id_lanc_categoria'}),
            'data': forms.DateInput(attrs=_DATA_HOJE, format='%Y-%m-%d'),
            'valor': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'quantidade': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'item': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Item adquirido'}),
            'observacao': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Observação (opcional)'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        categoria = cleaned_data.get('categoria')
        valor = cleaned_data.get('valor')
        if categoria == LancamentoFinanceiro.RECRUTAMENTO:
            if not cleaned_data.get('quantidade'):
                self.add_error('quantidade', 'Informe quantos pacientes foram incluídos.')
        elif categoria:
            if valor is None:
                self.add_error('valor', 'Informe o valor.')
            elif valor < 0:
                self.add_error('valor', 'O valor não pode ser negativo.')
        if categoria == LancamentoFinanceiro.AQUISICAO and not (cleaned_data.get('item') or '').strip():
            self.add_error('item', 'Informe o item adquirido.')
        if categoria != LancamentoFinanceiro.AQUISICAO:
            cleaned_data['item'] = ''
        return cleaned_data


class PendenciaForm(forms.ModelForm):
    class Meta:
        model = PendenciaPesquisador
        fields = ['enviado_em', 'motivo']
        widgets = {
            'enviado_em': forms.DateInput(attrs=_DATA_HOJE, format='%Y-%m-%d'),
            'motivo': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }
        labels = {'enviado_em': 'Devolvido em', 'motivo': 'O que o pesquisador precisa corrigir'}


class RetornoPendenciaForm(forms.Form):
    retornou_em = forms.DateField(widget=forms.DateInput(attrs=_DATA_HOJE, format='%Y-%m-%d'), label='Retornou em')

    def __init__(self, *args, pendencia=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.pendencia = pendencia

    def clean_retornou_em(self):
        data = self.cleaned_data['retornou_em']
        if self.pendencia and data < self.pendencia.enviado_em:
            raise forms.ValidationError('O retorno não pode ser antes da devolução.')
        return data


class ProdutosEsperadosForm(forms.Form):
    """Ajustes › Produtos esperados de um detalhamento (só sugestão)."""
    tipos = forms.ModelMultipleChoiceField(
        queryset=TipoProduto.objects.none(), required=False,
        widget=forms.CheckboxSelectMultiple, label='Produtos esperados')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _garantir_listas_acompanhamento()
        self.fields['tipos'].queryset = TipoProduto.objects.order_by('nome')
