from django.conf import settings
from django.db import models
from django.utils import timezone
from contas.models import Pesquisador

# Nomes no banco x rótulos na tela (Proposta ELO, 14/12/2026). Os nomes antigos
# ficaram para não quebrar a carga da planilha e o painel:
#   Projeto.tipo_pesq / TipoPesquisa         -> "Classificação institucional"
#   Projeto.sub_tipo_pesq / SubTipoPesquisa  -> "Detalhamento da classificação"
#   Projeto.classificacoes / ClassificacaoInstitucional -> "Tipo de pesquisa"
#     (seres humanos: não envolve / sem intervenção / com intervenção)

class Unidade(models.Model):
    nome_unidade = models.CharField(max_length=255, primary_key=True)

    def __str__(self):
        return self.nome_unidade

class ClassificacaoInstitucional(models.Model):
    nome_classificacao = models.CharField(max_length=255, primary_key=True)

    def __str__(self):
        return self.nome_classificacao
    
    class Meta:
        verbose_name = 'Tipo de Pesquisa (seres humanos)'
        verbose_name_plural = 'Tipos de Pesquisa (seres humanos)'


class TipoPesquisa(models.Model):
    nome_tipo = models.CharField(max_length=255, primary_key=True)

    def __str__(self):
        return self.nome_tipo

    class Meta:
        verbose_name = 'Classificação Institucional'
        verbose_name_plural = 'Classificações Institucionais'


class SubTipoPesquisa(models.Model):
    nome_sub_tipo = models.CharField(max_length=255)
    tipo = models.ForeignKey(TipoPesquisa, on_delete=models.CASCADE, related_name='subtipos')

    def __str__(self):
        return self.nome_sub_tipo

    class Meta:
        unique_together = ('nome_sub_tipo', 'tipo')
        verbose_name = 'Detalhamento da Classificação'
        verbose_name_plural = 'Detalhamentos da Classificação'


class LinhaPesquisa(models.Model):
    nome_linha = models.CharField(max_length=255, primary_key=True)

    def __str__(self):
        return self.nome_linha

    class Meta:
        verbose_name = 'Linha de Pesquisa'
        verbose_name_plural = 'Linhas de Pesquisa'


class EspecialidadeProponente(models.Model):
    nome_especialidade = models.CharField(max_length=255, primary_key=True)

    def __str__(self):
        return self.nome_especialidade

    class Meta:
        verbose_name = 'Especialidade do Proponente'
        verbose_name_plural = 'Especialidades do Proponente'


class InstituicaoProponente(models.Model):
    nome_instituicao = models.CharField(max_length=255, primary_key=True)

    def __str__(self):
        return self.nome_instituicao

    class Meta:
        verbose_name = 'Instituição Proponente'
        verbose_name_plural = 'Instituições Proponentes'


class ProvedorFomento(models.Model):
    nome_provedor = models.CharField(max_length=255, primary_key=True)

    def __str__(self):
        return self.nome_provedor

    class Meta:
        verbose_name = 'Fonte de Fomento'
        verbose_name_plural = 'Fontes de Fomento'


class HospitalHubBrasil(models.Model):
    nome_hospital = models.CharField(max_length=255, primary_key=True)

    def __str__(self):
        return self.nome_hospital

    class Meta:
        verbose_name = 'Hospital da Rede HUBrasil'
        verbose_name_plural = 'Hospitais da Rede HUBrasil'


class VinculoPesquisador(models.Model):
    """Vínculo da pessoa (seção 3 da Proposta ELO). Fica no pesquisador, não na participação."""
    nome_vinculo = models.CharField(max_length=255, primary_key=True)
    conta_como_membro_hu = models.BooleanField(
        default=False, verbose_name='Conta como membro do HU',
        help_text='Usado no indicador de integração entre o HU e a universidade.')

    def __str__(self):
        return self.nome_vinculo

    class Meta:
        verbose_name = 'Vínculo do Pesquisador'
        verbose_name_plural = 'Vínculos do Pesquisador'


class FuncaoPesquisador(models.Model):
    nome_funcao = models.CharField(max_length=255, primary_key=True)

    def __str__(self):
        return self.nome_funcao

    class Meta:
        verbose_name = 'Função do Pesquisador'
        verbose_name_plural = 'Funções do Pesquisador'

class _ListaDeDominio(models.Model):
    """Lista de opções com botão de criar (o nome é a chave)."""
    nome = models.CharField(max_length=255, primary_key=True)

    class Meta:
        abstract = True
        ordering = ['nome']

    def __str__(self):
        return self.nome


class OrganizacaoIntermediadora(_ListaDeDominio):
    class Meta(_ListaDeDominio.Meta):
        verbose_name = 'Organização Intermediadora (CRO/ARO)'
        verbose_name_plural = 'Organizações Intermediadoras (CRO/ARO)'


class TipoInstrumento(_ListaDeDominio):
    class Meta(_ListaDeDominio.Meta):
        verbose_name = 'Tipo de Instrumento Jurídico'
        verbose_name_plural = 'Tipos de Instrumento Jurídico'


class FundacaoInterveniente(_ListaDeDominio):
    class Meta(_ListaDeDominio.Meta):
        verbose_name = 'Fundação Interveniente'
        verbose_name_plural = 'Fundações Intervenientes'


def proponente_e_hub(instituicao):
    """'HUB/EBSERH', 'HUB-UnB', 'Hub' etc. contam como o próprio HUB."""
    texto = (instituicao or '').strip().upper()
    return texto == 'HUB' or texto.startswith(('HUB/', 'HUB-', 'HUB ', 'HUB–'))


class Projeto(models.Model):
    DESENVOLVIMENTO_TECNOLOGICO_CHOICES = [
        ('sim', 'Sim'),
        ('nao', 'Não'),
        ('duvida', 'Em dúvida'),
    ]

    PARECER_CEP_CHOICES = [
        ('sim', 'Sim'),
        ('na', 'N/A'),
    ]

    TIPO_FOMENTO_CHOICES = [
        ('EDITAL DE AGÊNCIAS DE FOMENTO', 'EDITAL DE AGÊNCIAS DE FOMENTO'),
        ('PÚBLICO NACIONAL', 'PÚBLICO NACIONAL'),
        ('PÚBLICO INTERNACIONAL', 'PÚBLICO INTERNACIONAL'),
        ('PRIVADO INTERNACIONAL', 'PRIVADO INTERNACIONAL'),
        ('PRIVADO NACIONAL', 'PRIVADO NACIONAL'),
        ('PRÓPRIO PESQUISADOR', 'PRÓPRIO PESQUISADOR'),
        ('OUTRA', 'OUTRA'),
    ]

    TIPO_PROPRIO = 'PRÓPRIO PESQUISADOR'

    # A pergunta do NIS aparece com desenvolvimento tecnológico "sim" ou "em dúvida".
    DT_COM_NIS = ('sim', 'duvida')

    ENVIAR_NIS_CHOICES = [
        ('sim', 'Sim'),
        ('na', 'N/A'),
    ]

    TIPO_INTERMEDIADORA_CHOICES = [
        ('CRO', 'CRO'),
        ('ARO', 'ARO'),
    ]

    PAPEL_HUB_CHOICES = [
        ('coordenador', 'Coordenador'),
        ('coparticipante', 'Coparticipante'),
        ('participante', 'Participante'),
    ]

    sig_id_projeto = models.CharField(max_length=100, primary_key=True)
    sig_id_pesq = models.CharField(max_length=100, blank=True, null=True)
    data_ent_sig = models.DateField(blank=True, null=True)
    data_lib_analise = models.DateField(blank=True, null=True)
    titulo = models.CharField(max_length=255)
    apelido = models.CharField(
        max_length=100, blank=True, default='', verbose_name='Apelido do estudo',
    )
    tipo_pesq = models.CharField(
        max_length=255, blank=True, null=True, verbose_name='Classificação institucional')
    sub_tipo_pesq = models.CharField(
        max_length=255, blank=True, null=True, verbose_name='Detalhamento da classificação')
    desenvolvimento_tecnologico = models.CharField(
        max_length=10,
        choices=DESENVOLVIMENTO_TECNOLOGICO_CHOICES,
        blank=True,
        null=True,
    )
    multicentrico = models.BooleanField(default=False)
    especialidade_proponente = models.CharField(max_length=255, blank=True, null=True)
    instituicao_proponente = models.CharField(max_length=255, blank=True, null=True)
    formalizacao_instrumento = models.BooleanField(default=False)
    linhas_pesq = models.TextField(blank=True, null=True)
    inicio_coleta = models.DateField(blank=True, null=True)
    fim_coleta = models.DateField(blank=True, null=True)
    data_aprovacao_inst = models.DateField(blank=True, null=True)
    parecer_cep = models.CharField(max_length=10, choices=PARECER_CEP_CHOICES, blank=True, null=True)
    data_parecer_cep = models.DateField(blank=True, null=True)
    papel_HUB_multi = models.CharField(
        max_length=100,
        choices=PAPEL_HUB_CHOICES,
        blank=True,
        null=True,
    )
    parceria_HUB_UNB = models.BooleanField(default=False)

    # Aviso ao Núcleo de Inovação (UGITS/NIS), quando há desenvolvimento tecnológico.
    enviar_nis = models.CharField(
        max_length=5, choices=ENVIAR_NIS_CHOICES, blank=True, null=True,
        verbose_name='Enviar para avaliação pelo Núcleo de Inovação (UGITS/NIS)?')
    nis_enviado_em = models.DateTimeField(null=True, blank=True, verbose_name='Aviso ao NIS enviado em')

    # Patrocínio (só para projeto patrocinado: algum fomento que não é do próprio pesquisador).
    intermediacao_cro_aro = models.BooleanField(default=False, verbose_name='Intermediação por CRO/ARO')
    tipo_intermediadora = models.CharField(
        max_length=3, choices=TIPO_INTERMEDIADORA_CHOICES, blank=True, default='',
        verbose_name='CRO ou ARO')
    intermediadora = models.ForeignKey(
        OrganizacaoIntermediadora, on_delete=models.SET_NULL, null=True, blank=True,
        verbose_name='Organização intermediadora')
    tipo_instrumento = models.ForeignKey(
        TipoInstrumento, on_delete=models.SET_NULL, null=True, blank=True,
        verbose_name='Tipo de instrumento jurídico')
    fundacao_interveniente = models.ForeignKey(
        FundacaoInterveniente, on_delete=models.SET_NULL, null=True, blank=True,
        verbose_name='Fundação interveniente')
    data_assinatura_instrumento = models.DateField(
        null=True, blank=True, verbose_name='Data da assinatura do instrumento jurídico')
    data_fim_vigencia = models.DateField(null=True, blank=True, verbose_name='Data final da vigência')
    publicacao_dou = models.CharField(
        max_length=255, blank=True, default='', verbose_name='Publicação no DOU (número)')

    # Orçamento estimado (R$). Totais são calculados, nunca digitados.
    valor_por_paciente = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True,
        verbose_name='Valor estimado por paciente incluído')
    n_participantes_previsto = models.PositiveIntegerField(
        null=True, blank=True, verbose_name='Número previsto de participantes')
    taxas_hub = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True, verbose_name='Valor das taxas para o HUB')
    ressarcimento_estimado_hub = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True,
        verbose_name='Ressarcimento estimado para o HUB (ressarcimento + equipamentos ou manutenções)')
    doa_hub = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True, verbose_name='DOA estimado para o HUB')
    doa_fundacao = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True,
        verbose_name='DOA estimado para a fundação interveniente')
    # Coluna "Envolve outro HU da Rede Ebserh" da planilha (existe de 2024 em
    # diante). Vazio = não informado, para não contar os anos antigos como "não".
    envolve_outro_hu = models.BooleanField(
        null=True, blank=True, verbose_name='Envolve outro HU da Rede Ebserh',
    )

    pesquisadores = models.ManyToManyField(Pesquisador, through='Participacao')
    unidades = models.ManyToManyField(Unidade, through='Envolve')
    hospitais_parceiros = models.ManyToManyField(HospitalHubBrasil, through='ParceriaHospital', blank=True)
    classificacoes = models.ManyToManyField(
        ClassificacaoInstitucional, blank=True, verbose_name='Tipo de pesquisa')
    demandas = models.ManyToManyField(
        'DemandaCentro', blank=True, verbose_name='Demandas ao centro de pesquisa')

    def __str__(self):
        return self.titulo

    @property
    def hub_proponente(self):
        """O HUB é o proponente quando a instituição proponente é o HUB/EBSERH."""
        return proponente_e_hub(self.instituicao_proponente)

    @property
    def patrocinado(self):
        """Tem algum fomento que não é do próprio pesquisador."""
        return any(f.tipo != self.TIPO_PROPRIO for f in self.fomentos_projeto.all())

    @property
    def total_inclusoes(self):
        """Valor por paciente x número previsto de participantes."""
        if self.valor_por_paciente is None or self.n_participantes_previsto is None:
            return None
        return self.valor_por_paciente * self.n_participantes_previsto

    @property
    def valor_global_estimado(self):
        """Inclusões + taxas + ressarcimento + DOA do HUB (o DOA da fundação não entra)."""
        partes = [self.total_inclusoes, self.taxas_hub, self.ressarcimento_estimado_hub, self.doa_hub]
        if all(p is None for p in partes):
            return None
        return sum(p for p in partes if p is not None)



class DesenhoEstudo(_ListaDeDominio):
    class Meta(_ListaDeDominio.Meta):
        verbose_name = 'Desenho do Estudo'
        verbose_name_plural = 'Desenhos do Estudo'


class IntervencaoTestada(_ListaDeDominio):
    class Meta(_ListaDeDominio.Meta):
        verbose_name = 'Intervenção Testada'
        verbose_name_plural = 'Intervenções Testadas'


class TecnicaColeta(_ListaDeDominio):
    class Meta(_ListaDeDominio.Meta):
        verbose_name = 'Técnica de Coleta'
        verbose_name_plural = 'Técnicas de Coleta'


class FonteDados(_ListaDeDominio):
    class Meta(_ListaDeDominio.Meta):
        verbose_name = 'Fonte dos Dados'
        verbose_name_plural = 'Fontes dos Dados'


class DelineamentoMetodologico(models.Model):
    """Metodologia (delineamento principal) do projeto: uma por projeto.
    Só os campos da metodologia escolhida ficam preenchidos."""

    OBSERVACIONAL = 'observacional'
    ENSAIO = 'ensaio'
    QUALITATIVO = 'qualitativo'
    SECUNDARIOS = 'secundarios'
    DESENVOLVIMENTO = 'desenvolvimento'
    ENSINO = 'ensino'
    OUTRA = 'outra'
    METODOLOGIA_CHOICES = [
        (OBSERVACIONAL, 'Observacional'),
        (ENSAIO, 'Ensaio clínico / intervenção'),
        (QUALITATIVO, 'Qualitativo'),
        (SECUNDARIOS, 'Dados secundários / revisão'),
        (DESENVOLVIMENTO, 'Desenvolvimento tecnológico'),
        (ENSINO, 'Ensino, serviço e gestão'),
        (OUTRA, 'Outra'),
    ]
    DIRECAO_CHOICES = [
        ('prospectivo', 'Prospectivo'),
        ('retrospectivo', 'Retrospectivo'),
        ('ambispectivo', 'Ambispectivo'),
    ]
    FASE_CHOICES = [
        ('I', 'Fase I'), ('II', 'Fase II'), ('III', 'Fase III'), ('IV', 'Fase IV'),
        ('procedimento', 'Procedimento'), ('dispositivo', 'Dispositivo'),
        ('nao_se_aplica', 'Não se aplica'),
    ]
    BASE_REGISTRO_CHOICES = [
        ('rebec', 'ReBEC'),
        ('clinicaltrials', 'ClinicalTrials.gov'),
        ('outra', 'Outra'),
    ]
    NATUREZA_SECUNDARIOS_CHOICES = [
        ('base_secundaria', 'Base secundária'),
        ('revisao_sistematica', 'Revisão sistemática'),
        ('revisao_escopo', 'Revisão de escopo'),
        ('revisao_integrativa', 'Revisão integrativa'),
        ('revisao_rapida', 'Revisão rápida'),
        ('meta_analise', 'Meta-análise'),
        ('custos', 'Estudo de custos ou avaliação econômica'),
        ('modelagem', 'Modelagem ou simulação'),
        ('serie_temporal', 'Série temporal'),
    ]
    NATUREZA_DESENVOLVIMENTO_CHOICES = [
        ('produto', 'Produto'),
        ('processo', 'Processo'),
        ('servico', 'Serviço'),
        ('software', 'Software'),
        ('aplicativo', 'Aplicativo móvel'),
        ('samd', 'Software como dispositivo médico'),
        ('dispositivo', 'Dispositivo médico'),
        ('ivd', 'Diagnóstico in vitro'),
        ('biomaterial', 'Biomaterial'),
        ('metodo', 'Método'),
    ]
    FINALIDADE_CHOICES = [
        ('melhoria_processo', 'Melhoria de processo'),
        ('avaliacao_servico', 'Avaliação de serviço'),
        ('educacao', 'Educação em saúde'),
        ('gestao', 'Gestão'),
    ]
    PUBLICO_CHOICES = [
        ('profissionais', 'Profissionais'),
        ('estudantes', 'Estudantes'),
        ('gestores', 'Gestores'),
    ]

    projeto = models.OneToOneField(
        'Projeto', on_delete=models.CASCADE, primary_key=True, related_name='metodologia',
    )
    metodologia = models.CharField(max_length=20, choices=METODOLOGIA_CHOICES)

    desenho = models.ForeignKey(
        DesenhoEstudo, on_delete=models.SET_NULL, null=True, blank=True,
        verbose_name='Desenho do estudo')
    direcao_temporal = models.CharField(
        max_length=20, choices=DIRECAO_CHOICES, blank=True, verbose_name='Direção temporal')
    fontes_dados = models.ManyToManyField(FonteDados, blank=True, verbose_name='Fontes dos dados')

    fase = models.CharField(max_length=20, choices=FASE_CHOICES, blank=True, verbose_name='Fase')
    intervencao = models.ForeignKey(
        IntervencaoTestada, on_delete=models.SET_NULL, null=True, blank=True,
        verbose_name='Intervenção testada')
    intervencao_descricao = models.TextField(blank=True, verbose_name='Descrição da intervenção')
    possui_registro = models.BooleanField(null=True, blank=True, verbose_name='Possui registro?')
    base_registro = models.CharField(
        max_length=20, choices=BASE_REGISTRO_CHOICES, blank=True, verbose_name='Base do registro')
    numero_registro = models.CharField(max_length=100, blank=True, verbose_name='Número do registro')

    tecnica_coleta = models.ForeignKey(
        TecnicaColeta, on_delete=models.SET_NULL, null=True, blank=True,
        verbose_name='Técnica de coleta')

    natureza_secundarios = models.CharField(
        max_length=30, choices=NATUREZA_SECUNDARIOS_CHOICES, blank=True, verbose_name='Natureza')
    natureza_desenvolvimento = models.CharField(
        max_length=30, choices=NATUREZA_DESENVOLVIMENTO_CHOICES, blank=True,
        verbose_name='Natureza (o que será desenvolvido)')

    finalidade = models.CharField(
        max_length=30, choices=FINALIDADE_CHOICES, blank=True, verbose_name='Finalidade')
    publico = models.CharField(
        max_length=20, choices=PUBLICO_CHOICES, blank=True, verbose_name='Público')

    outra_descricao = models.TextField(blank=True, verbose_name='Descrição da metodologia')

    class Meta:
        verbose_name = 'Delineamento Metodológico'
        verbose_name_plural = 'Delineamentos Metodológicos'

    def __str__(self):
        return self.get_metodologia_display()


class FomentoProjeto(models.Model):
    """Um tipo de fomento do projeto e a fonte dele (o projeto pode ter vários)."""
    projeto = models.ForeignKey('Projeto', on_delete=models.CASCADE, related_name='fomentos_projeto')
    tipo = models.CharField(max_length=50, choices=Projeto.TIPO_FOMENTO_CHOICES, verbose_name='Tipo de fomento')
    fonte = models.ForeignKey(
        ProvedorFomento, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Fonte de fomento')

    class Meta:
        ordering = ['id']
        verbose_name = 'Fomento do Projeto'
        verbose_name_plural = 'Fomentos do Projeto'

    def __str__(self):
        return f'{self.get_tipo_display()} — {self.fonte or "sem fonte"}'


class Fomento(models.Model):
    projeto = models.ForeignKey(Projeto, on_delete=models.CASCADE, related_name='fomentos')
    valor = models.DecimalField(max_digits=10, decimal_places=2)
    fonte = models.CharField(max_length=100)
    tipo_fonte = models.CharField(max_length=100, blank=True, null=True)
    tipo_valor = models.CharField(max_length=100, blank=True, null=True)

    def __str__(self):
        return f"Fomento de {self.fonte} para {self.projeto.titulo}"

class Participacao(models.Model):
    pesquisador = models.ForeignKey(Pesquisador, on_delete=models.CASCADE)
    projeto = models.ForeignKey(Projeto, on_delete=models.CASCADE)
    funcao = models.ForeignKey(FuncaoPesquisador, on_delete=models.SET_NULL, blank=True, null=True)

    class Meta:
        unique_together = ('pesquisador', 'projeto')

    def __str__(self):
        return f"{self.pesquisador.user.username} participa em {self.projeto.titulo}"

class Envolve(models.Model):
    unidade = models.ForeignKey(Unidade, on_delete=models.CASCADE)
    projeto = models.ForeignKey(Projeto, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('unidade', 'projeto')

    def __str__(self):
        return f"{self.unidade.nome_unidade} envolvida em {self.projeto.titulo}"


class ParceriaHospital(models.Model):
    hospital = models.ForeignKey(HospitalHubBrasil, on_delete=models.CASCADE)
    projeto = models.ForeignKey(Projeto, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('hospital', 'projeto')

    def __str__(self):
        return f"{self.hospital.nome_hospital} parceiro em {self.projeto.titulo}"


class ConfiguracaoAviso(models.Model):
    """Configuração global (única) do aviso periódico enviado aos líderes dos projetos."""

    MENSAGEM_PADRAO = (
        'Olá {nome},\n\n'
        'Este é um aviso periódico referente ao seu projeto de pesquisa '
        '"{titulo}" (SIG {sig_id}).\n\n'
        'Por favor, mantenha as informações do projeto atualizadas no sistema ELO.\n\n'
        'Atenciosamente,\n'
        'Equipe de Gestão da Pesquisa'
    )

    assunto = models.CharField(
        max_length=255,
        default='Aviso sobre seu projeto de pesquisa',
    )
    mensagem = models.TextField(default=MENSAGEM_PADRAO)
    intervalo_dias = models.PositiveIntegerField(default=30)
    ativo = models.BooleanField(default=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Configuração de Aviso'
        verbose_name_plural = 'Configuração de Avisos'

    def __str__(self):
        return 'Configuração de Avisos'

    def save(self, *args, **kwargs):
        # Singleton: sempre o mesmo registro
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def carregar(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class ConfiguracaoAlertas(models.Model):
    """Configuração global (única) dos alertas de CEP e relatório na Main page."""

    ASSUNTO_CEP_PADRAO = 'Pendência: parecer do CEP do seu projeto de pesquisa'
    MENSAGEM_CEP_PADRAO = (
        'Olá {nome},\n\n'
        'O projeto "{titulo}" (SIG {sig_id}) foi aprovado institucionalmente em '
        '{data_aprovacao} e ainda não possui parecer do CEP registrado.\n\n'
        'O parecer do CEP é esperado em até {prazo_cep} meses após a aprovação '
        'institucional. Por favor, providencie a submissão/registro do parecer.\n\n'
        'Atenciosamente,\nEquipe de Gestão da Pesquisa'
    )
    ASSUNTO_RELATORIO_PADRAO = 'Pendência: relatório do seu projeto de pesquisa'
    MENSAGEM_RELATORIO_PADRAO = (
        'Olá {nome},\n\n'
        'O relatório {tipo_relatorio} do projeto "{titulo}" (SIG {sig_id}) venceu '
        'em {vencimento_relatorio}.\n\n'
        'Os relatórios contam a partir da aprovação institucional ({data_aprovacao}): '
        'um parcial na metade de cada ciclo de {prazo_relatorio} meses, um anual no '
        'fim do ciclo e o final até 30 dias depois do fim da coleta. Por favor, '
        'providencie o envio.\n\nAtenciosamente,\nEquipe de Gestão da Pesquisa'
    )

    cep_ativo = models.BooleanField(default=True, verbose_name='Alerta de CEP ativo')
    prazo_cep_meses = models.PositiveIntegerField(
        default=6,
        verbose_name='Prazo para parecer do CEP (meses após aprovação institucional)',
    )
    assunto_cep = models.CharField(max_length=255, default=ASSUNTO_CEP_PADRAO)
    mensagem_cep = models.TextField(default=MENSAGEM_CEP_PADRAO)

    relatorio_ativo = models.BooleanField(default=True, verbose_name='Alerta de relatório ativo')
    prazo_relatorio_meses = models.PositiveIntegerField(
        default=12,
        verbose_name='Ciclo dos relatórios (meses após a aprovação institucional)',
    )
    relatorio_cobrar_desde = models.DateField(
        default=timezone.localdate,
        verbose_name='Cobrar relatórios que vencem a partir de',
        help_text='Relatórios que venceram antes desta data não geram alerta (entregas antigas não foram registradas no ELO).',
    )
    assunto_relatorio = models.CharField(max_length=255, default=ASSUNTO_RELATORIO_PADRAO)
    mensagem_relatorio = models.TextField(default=MENSAGEM_RELATORIO_PADRAO)

    email_nis = models.EmailField(
        blank=True, default='',
        verbose_name='E-mail do Núcleo de Inovação (UGITS/NIS)',
        help_text='Recebe o aviso dos projetos com desenvolvimento tecnológico marcados para avaliação.',
    )

    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Configuração de Alertas'
        verbose_name_plural = 'Configuração de Alertas'

    def __str__(self):
        return 'Configuração de Alertas'

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def carregar(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class TipoAviso(models.Model):
    """Tipo de aviso geral cadastrável, gerenciado na página de avisos."""

    nome = models.CharField(max_length=120, unique=True)
    assunto = models.CharField(max_length=255)
    mensagem = models.TextField(
        help_text='Variáveis disponíveis: {nome}, {titulo}, {sig_id}.'
    )
    ativo = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['nome']
        verbose_name = 'Tipo de Aviso'
        verbose_name_plural = 'Tipos de Aviso'

    def __str__(self):
        return self.nome


class AvisoEnviado(models.Model):
    """Registro de cada aviso enviado (ou tentado) a um pesquisador de um projeto."""

    CANAL_CHOICES = [
        ('email', 'E-mail'),
        ('whatsapp', 'WhatsApp'),
    ]

    projeto = models.ForeignKey(Projeto, on_delete=models.CASCADE, related_name='avisos')
    pesquisador = models.ForeignKey(Pesquisador, on_delete=models.CASCADE)
    canal = models.CharField(max_length=20, choices=CANAL_CHOICES)
    destino = models.CharField(max_length=255, blank=True)
    assunto = models.CharField(max_length=255, blank=True)
    mensagem = models.TextField()
    data_envio = models.DateTimeField(auto_now_add=True)
    sucesso = models.BooleanField(default=False)
    detalhe = models.TextField(blank=True)

    class Meta:
        ordering = ['-data_envio']
        verbose_name = 'Aviso Enviado'
        verbose_name_plural = 'Avisos Enviados'

    def __str__(self):
        return f'Aviso para {self.pesquisador} em {self.data_envio:%d/%m/%Y %H:%M}'


# --- Acompanhamento (fase 4 da Proposta ELO) ------------------------------------

_USUARIO = dict(on_delete=models.SET_NULL, null=True, blank=True, related_name='+')


class DemandaCentro(_ListaDeDominio):
    class Meta(_ListaDeDominio.Meta):
        verbose_name = 'Demanda ao Centro de Pesquisa'
        verbose_name_plural = 'Demandas ao Centro de Pesquisa'


class TipoProduto(_ListaDeDominio):
    class Meta(_ListaDeDominio.Meta):
        verbose_name = 'Tipo de Produto Científico'
        verbose_name_plural = 'Tipos de Produto Científico'


class ProdutoCientifico(models.Model):
    ESPERADO = 'esperado'
    GERADO = 'gerado'
    SITUACAO_CHOICES = [(ESPERADO, 'Esperado'), (GERADO, 'Gerado')]

    projeto = models.ForeignKey(Projeto, on_delete=models.CASCADE, related_name='produtos')
    tipo = models.ForeignKey(TipoProduto, on_delete=models.PROTECT, verbose_name='Tipo de produto')
    titulo = models.CharField(max_length=500, blank=True, default='', verbose_name='Título')
    data = models.DateField(null=True, blank=True, verbose_name='Data')
    link = models.CharField(max_length=500, blank=True, default='', verbose_name='Link ou DOI')
    situacao = models.CharField(max_length=10, choices=SITUACAO_CHOICES, default=GERADO,
                                verbose_name='Situação')
    registrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, **_USUARIO)
    registrado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['situacao', 'tipo_id', 'id']
        verbose_name = 'Produto Científico'
        verbose_name_plural = 'Produtos Científicos'

    def __str__(self):
        return f'{self.tipo_id}: {self.titulo or "(sem título)"}'


class SugestaoProdutoEsperado(models.Model):
    """Produtos que se esperam de cada detalhamento (só sugestão; nada é criado sozinho)."""
    subtipo = models.ForeignKey(SubTipoPesquisa, on_delete=models.CASCADE, related_name='produtos_sugeridos')
    tipo_produto = models.ForeignKey(TipoProduto, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('subtipo', 'tipo_produto')
        verbose_name = 'Produto Esperado por Detalhamento'
        verbose_name_plural = 'Produtos Esperados por Detalhamento'


class EntregaRelatorio(models.Model):
    """Entrega de um relatório previsto (parcial, anual ou final), registrada pela UGPesq.

    O relatório é identificado pelo tipo e pelo período ("1º ciclo", "Fim da coleta"),
    que não mudam se a data de aprovação for corrigida; o vencimento fica guardado
    como era no momento do registro."""

    TIPO_CHOICES = [('Parcial', 'Parcial'), ('Anual', 'Anual'), ('Final', 'Final')]

    projeto = models.ForeignKey(Projeto, on_delete=models.CASCADE, related_name='entregas_relatorio')
    tipo = models.CharField(max_length=10, choices=TIPO_CHOICES)
    periodo = models.CharField(max_length=30)
    vencimento = models.DateField(verbose_name='Vencimento previsto')
    data_entrega = models.DateField(verbose_name='Data de entrega')
    observacao = models.CharField(max_length=255, blank=True, verbose_name='Observação')
    registrado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='+',
    )
    registrado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['vencimento']
        verbose_name = 'Entrega de Relatório'
        verbose_name_plural = 'Entregas de Relatórios'
        constraints = [
            models.UniqueConstraint(fields=['projeto', 'tipo', 'periodo'], name='entrega_relatorio_unica'),
        ]

    def __str__(self):
        return f'Relatório {self.tipo.lower()} ({self.periodo}) de {self.projeto_id}'

    @property
    def no_prazo(self):
        return self.data_entrega <= self.vencimento


class LancamentoFinanceiro(models.Model):
    """Financeiro realizado de um estudo patrocinado; os totais saem da soma."""
    RECRUTAMENTO = 'recrutamento'
    AQUISICAO = 'aquisicao'
    RESSARCIMENTO = 'ressarcimento'
    RESIDUO = 'residuo'
    GRU = 'gru'
    CATEGORIA_CHOICES = [
        (RECRUTAMENTO, 'Recrutamento realizado (pacientes incluídos)'),
        (AQUISICAO, 'Aquisições e equipamentos'),
        (RESSARCIMENTO, 'Ressarcimentos realizados'),
        (RESIDUO, 'Resíduos e rendimentos devolvidos ao HUB'),
        (GRU, 'Valor captado pelo HUB (GRU)'),
    ]

    projeto = models.ForeignKey(Projeto, on_delete=models.CASCADE, related_name='lancamentos')
    categoria = models.CharField(max_length=20, choices=CATEGORIA_CHOICES, verbose_name='Categoria')
    data = models.DateField(verbose_name='Data')
    valor = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True, verbose_name='Valor (R$)')
    quantidade = models.PositiveIntegerField(null=True, blank=True, verbose_name='Pacientes incluídos')
    item = models.CharField(max_length=255, blank=True, default='', verbose_name='Item')
    observacao = models.TextField(blank=True, default='', verbose_name='Observação')
    registrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, **_USUARIO)
    registrado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['categoria', 'data', 'id']
        verbose_name = 'Lançamento Financeiro'
        verbose_name_plural = 'Lançamentos Financeiros'


class PendenciaPesquisador(models.Model):
    """Projeto devolvido ao pesquisador para correção."""
    projeto = models.ForeignKey(Projeto, on_delete=models.CASCADE, related_name='pendencias')
    enviado_em = models.DateField(verbose_name='Devolvido em')
    motivo = models.TextField(verbose_name='Motivo')
    retornou_em = models.DateField(null=True, blank=True, verbose_name='Retornou em')
    registrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, **_USUARIO)

    class Meta:
        ordering = ['-enviado_em', '-id']
        verbose_name = 'Pendência com o Pesquisador'
        verbose_name_plural = 'Pendências com o Pesquisador'

    @property
    def aberta(self):
        return self.retornou_em is None

    @property
    def dias(self):
        """Dias parado esperando o pesquisador (até hoje, se ainda aberta)."""
        return ((self.retornou_em or timezone.localdate()) - self.enviado_em).days


class ProrrogacaoColeta(models.Model):
    projeto = models.ForeignKey(Projeto, on_delete=models.CASCADE, related_name='prorrogacoes')
    fim_anterior = models.DateField(verbose_name='Fim anterior')
    fim_novo = models.DateField(verbose_name='Fim novo')
    motivo = models.TextField(blank=True, default='', verbose_name='Motivo')
    registrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, **_USUARIO)
    registrado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-registrado_em', '-id']
        verbose_name = 'Prorrogação da Coleta'
        verbose_name_plural = 'Prorrogações da Coleta'


class EventoProjeto(models.Model):
    """Histórico do projeto: cada campo alterado e cada evento (projetos/historico.py)."""
    ALTERACAO = 'alteracao'
    TIPO_CHOICES = [
        ('criacao', 'Cadastro'),
        (ALTERACAO, 'Alteração'),
        ('nis', 'Aviso ao NIS'),
        ('prorrogacao', 'Prorrogação'),
        ('pendencia', 'Pendência'),
        ('relatorio', 'Relatório'),
        ('parecer', 'Parecer do CEP'),
        ('equipe', 'Equipe'),
        ('vinculo', 'Unidade ou hospital'),
        ('produto', 'Produto'),
        ('lancamento', 'Financeiro'),
        ('demanda', 'Demandas'),
    ]

    projeto = models.ForeignKey(Projeto, on_delete=models.CASCADE, related_name='eventos')
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, **_USUARIO)
    em = models.DateTimeField(auto_now_add=True)
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES, default=ALTERACAO)
    campo = models.CharField(max_length=255, blank=True, default='')
    valor_antigo = models.TextField(blank=True, default='')
    valor_novo = models.TextField(blank=True, default='')
    descricao = models.TextField(blank=True, default='')

    class Meta:
        ordering = ['-em', '-id']
        verbose_name = 'Evento do Projeto'
        verbose_name_plural = 'Eventos do Projeto'
