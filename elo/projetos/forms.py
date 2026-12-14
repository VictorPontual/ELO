"""Formulários e listas de domínio do cadastro de projetos."""
from django import forms

from .models import (
    ClassificacaoInstitucional, ConfiguracaoAlertas, ConfiguracaoAviso, Envolve,
    EspecialidadeProponente, FuncaoPesquisador, HospitalHubBrasil, InstituicaoProponente,
    LinhaPesquisa, ParceriaHospital, Participacao, Projeto, ProvedorFomento,
    SubTipoPesquisa, TipoAviso, TipoPesquisa, Unidade, VinculoPesquisador,
)


TIPOS_PESQUISA_INICIAIS = [
    'Graduação (IC, PIT, TC)',
    'Pós Graduação latu senso (especialização e residência)',
    'Pós Graduação strictu senso (mestrado, doutorado e pós doc)',
    'Iniciativa de colaboradores',
    'Iniciativa de docentes',
    'pesquisa clínica patrocinada',
    'outros',
]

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
]

VINCULOS_PARTICIPACAO_INICIAIS = [
    'Não informado',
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
    for nome in TIPOS_PESQUISA_INICIAIS:
        TipoPesquisa.objects.get_or_create(nome_tipo=nome)
    TipoPesquisa.objects.exclude(nome_tipo__in=TIPOS_PESQUISA_INICIAIS).delete()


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


def _garantir_vinculos_participacao_iniciais():
    for nome in VINCULOS_PARTICIPACAO_INICIAIS:
        VinculoPesquisador.objects.get_or_create(nome_vinculo=nome)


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


class SubTipoSelect(forms.Select):
    """Select de sub-tipo que marca cada opção com o tipo pai (data-tipo),
    permitindo filtrar no navegador conforme o tipo de pesquisa escolhido."""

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


def _injetar_campo_sub_tipo(form):
    """Adiciona o campo sub_tipo_pesq (dependente do tipo) a um form de projeto."""
    mapa = {
        str(st.pk): st.tipo.nome_tipo
        for st in SubTipoPesquisa.objects.select_related('tipo')
    }
    form.fields['sub_tipo_pesq'] = forms.ModelChoiceField(
        queryset=SubTipoPesquisa.objects.select_related('tipo').order_by('nome_sub_tipo'),
        required=False,
        widget=SubTipoSelect(
            mapa_tipos=mapa,
            attrs={'class': 'form-control', 'id': 'id_sub_tipo_pesq_select'},
        ),
        label='Sub-tipo de Pesquisa',
        empty_label='-- Selecionar sub-tipo --',
    )
    sub_atual = getattr(form.instance, 'sub_tipo_pesq', None)
    tipo_atual = getattr(form.instance, 'tipo_pesq', None)
    if sub_atual and tipo_atual:
        obj = (
            SubTipoPesquisa.objects
            .filter(nome_sub_tipo=sub_atual, tipo__nome_tipo=tipo_atual)
            .first()
        )
        if obj:
            form.initial['sub_tipo_pesq'] = obj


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
    'provedor_fomento': (ProvedorFomento, 'nome_provedor'),
}

CAMPOS_PROJETO = [
    'sig_id_projeto', 'sig_id_pesq', 'titulo', 'data_ent_sig', 'data_lib_analise',
    'tipo_pesq', 'desenvolvimento_tecnologico', 'multicentrico',
    'especialidade_proponente', 'instituicao_proponente', 'tipo_fomento',
    'formalizacao_instrumento', 'linhas_pesq', 'inicio_coleta', 'fim_coleta',
    'data_aprovacao_inst', 'parecer_cep', 'data_parecer_cep', 'papel_HUB_multi',
    'envolve_outro_hu', 'parceria_HUB_UNB', 'HUB_proponente',
]

_DATA = {'class': 'form-control', 'type': 'date'}
_SELECT = {'class': 'form-control'}
_CHECK = {'class': 'form-check-input'}

WIDGETS_PROJETO = {
    'sig_id_projeto': forms.TextInput(attrs={'class': 'form-control'}),
    'sig_id_pesq': forms.TextInput(attrs={'class': 'form-control'}),
    'titulo': forms.TextInput(attrs={'class': 'form-control'}),
    'data_ent_sig': forms.DateInput(attrs=_DATA),
    'data_lib_analise': forms.DateInput(attrs=_DATA),
    'desenvolvimento_tecnologico': forms.Select(attrs=_SELECT),
    'multicentrico': forms.CheckboxInput(attrs=_CHECK),
    'tipo_fomento': forms.Select(attrs=_SELECT),
    'formalizacao_instrumento': forms.CheckboxInput(attrs=_CHECK),
    'inicio_coleta': forms.DateInput(attrs=_DATA),
    'fim_coleta': forms.DateInput(attrs=_DATA),
    'data_aprovacao_inst': forms.DateInput(attrs=_DATA),
    'parecer_cep': forms.Select(attrs=_SELECT),
    'data_parecer_cep': forms.DateInput(attrs=_DATA),
    'papel_HUB_multi': forms.Select(attrs=_SELECT),
    'envolve_outro_hu': forms.NullBooleanSelect(attrs=_SELECT),
    'parceria_HUB_UNB': forms.CheckboxInput(attrs=_CHECK),
    'HUB_proponente': forms.CheckboxInput(attrs=_CHECK),
}

LABELS_PROJETO = {
    'sig_id_projeto': 'SIG ID do Projeto *',
    'sig_id_pesq': 'SIG ID da Pesquisa',
    'titulo': 'Título do Projeto',
    'data_ent_sig': 'Data de Entrada no SIG',
    'data_lib_analise': 'Data de Liberação para Análise',
    'desenvolvimento_tecnologico': 'Desenvolvimento Tecnológico',
    'multicentrico': 'Multicêntrico',
    'tipo_fomento': 'Tipo de Fomento',
    'formalizacao_instrumento': 'Formalização de Fomento',
    'inicio_coleta': 'Início da Coleta',
    'fim_coleta': 'Fim da Coleta',
    'data_aprovacao_inst': 'Data de Aprovação Institucional',
    'parecer_cep': 'Parecer CEP',
    'data_parecer_cep': 'Data do Parecer CEP',
    'papel_HUB_multi': 'Papel do HUB',
    'envolve_outro_hu': 'Envolve outro HU da Rede Ebserh',
    'parceria_HUB_UNB': 'Parceria HUB/UNB',
    'HUB_proponente': 'HUB Proponente',
}


class _ProjetoFormBase(forms.ModelForm):
    """Campos, regras e gravação comuns ao cadastro e à edição de projeto."""

    tipo_pesq = _escolha_por_nome(
        TipoPesquisa.objects.none(), 'Tipo de Pesquisa', 'id_tipo_pesq_select',
        '-- Selecionar tipo --')
    classificacao = forms.ModelChoiceField(
        queryset=ClassificacaoInstitucional.objects.none(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_classificacao_select'}),
        label='Classificação Institucional',
        empty_label='-- Selecionar classificação --',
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
    provedor_fomento = _escolha_por_nome(
        ProvedorFomento.objects.none(), 'Provedor de Fomento', 'id_provedor_fomento_select',
        '-- Selecionar provedor --')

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
        _garantir_provedores_fomento_iniciais()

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

        if self.instance and self.instance.pk:
            classificacao_atual = self.instance.classificacoes.first()
            if classificacao_atual:
                self.initial['classificacao'] = classificacao_atual

        _injetar_campo_sub_tipo(self)

    def clean(self):
        cleaned_data = super().clean()

        tipo_fomento = cleaned_data.get('tipo_fomento')
        formalizacao_instrumento = cleaned_data.get('formalizacao_instrumento')

        if tipo_fomento and not formalizacao_instrumento:
            self.add_error(
                'formalizacao_instrumento',
                'Marque este campo quando houver fonte de fomento informada.',
            )

        if not tipo_fomento:
            cleaned_data['formalizacao_instrumento'] = False

        return cleaned_data

    def save(self, commit=True):
        projeto = super().save(commit=False)

        for campo, (_modelo, nome) in CAMPOS_TEXTO_DE_LISTA.items():
            obj = self.cleaned_data.get(campo)
            setattr(projeto, campo, getattr(obj, nome) if obj else None)

        sub_tipo = self.cleaned_data.get('sub_tipo_pesq')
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

    class Meta(_ProjetoFormBase.Meta):
        fields = [c for c in CAMPOS_PROJETO if c != 'sig_id_projeto']



class ParticipacaoForm(forms.ModelForm):
    vinculo = forms.ModelChoiceField(
        queryset=VinculoPesquisador.objects.none(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_vinculo_select'}),
        label='Vínculo com o projeto',
        empty_label='-- Selecionar vínculo --',
    )
    funcao = forms.ModelChoiceField(
        queryset=FuncaoPesquisador.objects.none(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_funcao_select'}),
        label='Função no projeto',
        empty_label='-- Selecionar função --',
    )

    class Meta:
        model = Participacao
        fields = ['pesquisador', 'vinculo', 'funcao']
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
        _garantir_vinculos_participacao_iniciais()

        self.fields['vinculo'].queryset = VinculoPesquisador.objects.all().order_by('nome_vinculo')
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

        queryset = HospitalHubBrasil.objects.all().order_by('nome_hospital')
        if projeto:
            hospitais_ids = ParceriaHospital.objects.filter(projeto=projeto).values_list('hospital_id', flat=True)
            queryset = queryset.exclude(pk__in=hospitais_ids)

        self.fields['hospital'].queryset = queryset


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
