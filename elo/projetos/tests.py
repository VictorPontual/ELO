from datetime import date

from django.test import SimpleTestCase, TestCase, TransactionTestCase

from .alertas import (
    ANUAL, FINAL, PARCIAL, calcular_alertas, nao_envolve_humanos, relatorios_previstos,
)
from .models import ClassificacaoInstitucional, ConfiguracaoAlertas, Projeto

# Formset de fomento vazio (o formulário do projeto sempre o envia).
FOMENTO_VAZIO = {
    'fomentos-TOTAL_FORMS': '0', 'fomentos-INITIAL_FORMS': '0',
    'fomentos-MIN_NUM_FORMS': '0', 'fomentos-MAX_NUM_FORMS': '1000',
}

HOJE = date(2026, 10, 19)
COM_HUMANOS = 'Pesquisa com seres humanos SEM intervenção'
SEM_HUMANOS = 'Pesquisa QUE NÃO ENVOLVE seres humanos'


class CalendarioRelatoriosTests(SimpleTestCase):
    def test_parcial_na_metade_anual_no_fim_e_final_apos_a_coleta(self):
        previstos = relatorios_previstos(date(2026, 1, 15), date(2027, 3, 1), date(2030, 1, 1))
        self.assertEqual(
            [(r['tipo'], r['prazo']) for r in previstos],
            [
                (PARCIAL, date(2026, 7, 15)),
                (ANUAL, date(2027, 1, 15)),
                # 2º ciclo: o parcial (15/07/2027) cairia depois do fim da coleta.
                (FINAL, date(2027, 3, 31)),
            ],
        )

    def test_sem_fim_da_coleta_vai_ate_a_data_pedida(self):
        previstos = relatorios_previstos(date(2025, 1, 31), None, date(2026, 8, 1))
        self.assertEqual(
            [r['prazo'] for r in previstos],
            [date(2025, 7, 31), date(2026, 1, 31), date(2026, 7, 31)],
        )
        self.assertEqual(relatorios_previstos(None, None, date(2026, 8, 1)), [])

    def test_classificacao_sem_humanos(self):
        self.assertTrue(nao_envolve_humanos([SEM_HUMANOS]))
        self.assertFalse(nao_envolve_humanos([SEM_HUMANOS, COM_HUMANOS]))
        self.assertFalse(nao_envolve_humanos([]))  # sem classificação: não dá para dispensar


class AlertasTests(TestCase):
    def setUp(self):
        self.config = ConfiguracaoAlertas.carregar()
        self.com, _ = ClassificacaoInstitucional.objects.get_or_create(nome_classificacao=COM_HUMANOS)
        self.sem, _ = ClassificacaoInstitucional.objects.get_or_create(nome_classificacao=SEM_HUMANOS)

    def _projeto(self, sig, classificacao=None, **campos):
        projeto = Projeto.objects.create(sig_id_projeto=sig, titulo=f'Projeto {sig}', **campos)
        if classificacao:
            projeto.classificacoes.add(classificacao)
        return projeto

    def _alertas(self, tipo):
        projetos = Projeto.objects.prefetch_related('classificacoes')
        return {a['projeto'].sig_id_projeto for a in calcular_alertas(projetos, self.config, HOJE)
                if a['tipo'] == tipo}

    def test_cep_so_cobra_quem_envolve_humanos(self):
        antigo = date(2026, 1, 10)
        self._projeto('COM', self.com, data_aprovacao_inst=antigo)
        self._projeto('SEM', self.sem, data_aprovacao_inst=antigo)
        self._projeto('NA', self.com, data_aprovacao_inst=antigo, parecer_cep='na')
        self._projeto('SEM-CLASSIF', data_aprovacao_inst=antigo)
        self._projeto('RECENTE', self.com, data_aprovacao_inst=date(2026, 9, 1))
        self.assertEqual(self._alertas('cep'), {'COM', 'SEM-CLASSIF'})

    def test_relatorio_so_ate_30_dias_depois_do_vencimento(self):
        # Parcial venceu em 05/10/2026: 14 dias atrás, aparece.
        self._projeto('RECENTE', data_aprovacao_inst=date(2026, 4, 5))
        # Parcial venceu em 05/08/2026: mais de 30 dias, não aparece.
        self._projeto('ANTIGO', data_aprovacao_inst=date(2026, 2, 5))
        # Final: coleta terminou em 10/09/2026, vence em 10/10/2026.
        self._projeto('FINAL', data_aprovacao_inst=date(2025, 1, 2), fim_coleta=date(2026, 9, 10))
        self.assertEqual(self._alertas('relatorio'), {'RECENTE', 'FINAL'})
        alerta_final = next(a for a in calcular_alertas(Projeto.objects.filter(pk='FINAL'), self.config, HOJE)
                            if a['tipo'] == 'relatorio')
        self.assertEqual(alerta_final['titulo'], 'Relatório final pendente')
        self.assertEqual(alerta_final['data_limite'], date(2026, 10, 10))


class FormulariosProjetoTests(TestCase):
    """Fixam o comportamento dos formulários de cadastro e edição de projeto."""

    def _dados(self, **extra):
        from .models import (
            EspecialidadeProponente, InstituicaoProponente, LinhaPesquisa,
            SubTipoPesquisa, TipoInstrumento, TipoPesquisa,
        )
        from .forms import _garantir_tipos_pesquisa_iniciais
        _garantir_tipos_pesquisa_iniciais()
        tipo = TipoPesquisa.objects.get(nome_tipo='Outros')
        sub = SubTipoPesquisa.objects.get_or_create(nome_sub_tipo='Sub X', tipo=tipo)[0]
        linha = LinhaPesquisa.objects.get_or_create(nome_linha='Cardiologia')[0]
        esp = EspecialidadeProponente.objects.get_or_create(nome_especialidade='Cardiologia')[0]
        inst = InstituicaoProponente.objects.get_or_create(nome_instituicao='HUB/EBSERH')[0]
        instrumento = TipoInstrumento.objects.get_or_create(nome='Convênio de PD&I')[0]
        classif = ClassificacaoInstitucional.objects.get_or_create(nome_classificacao=COM_HUMANOS)[0]
        dados = {
            'sig_id_projeto': 'F1', 'titulo': 'Projeto F1',
            'tipo_pesq': tipo.pk, 'sub_tipo_pesq': sub.pk, 'linhas_pesq': linha.pk,
            'especialidade_proponente': esp.pk, 'instituicao_proponente': inst.pk,
            'classificacao': classif.pk,
            'formalizacao_instrumento': 'on', 'tipo_instrumento': instrumento.pk,
            'desenvolvimento_tecnologico': 'nao', 'parecer_cep': '', 'papel_HUB_multi': '',
            'envolve_outro_hu': 'unknown',
        }
        dados.update(extra)
        return dados

    def _conferir(self, projeto):
        self.assertEqual(projeto.tipo_pesq, 'Outros')
        self.assertEqual(projeto.sub_tipo_pesq, 'Sub X')
        self.assertEqual(projeto.linhas_pesq, 'Cardiologia')
        self.assertEqual(projeto.especialidade_proponente, 'Cardiologia')
        self.assertEqual(projeto.instituicao_proponente, 'HUB/EBSERH')
        self.assertTrue(projeto.hub_proponente)
        self.assertTrue(projeto.formalizacao_instrumento)
        self.assertEqual(projeto.tipo_instrumento_id, 'Convênio de PD&I')
        self.assertEqual([c.pk for c in projeto.classificacoes.all()], [COM_HUMANOS])

    def test_cadastro_grava_os_campos_de_lista_como_texto(self):
        from .forms import ProjetoForm
        form = ProjetoForm(data=self._dados())
        self.assertTrue(form.is_valid(), form.errors)
        self._conferir(form.save())

    def test_edicao_preserva_e_grava_os_mesmos_campos(self):
        from .forms import ProjetoEditForm, ProjetoForm
        projeto = ProjetoForm(data=self._dados()).save()
        dados = self._dados(titulo='Novo título')
        dados.pop('sig_id_projeto')
        form = ProjetoEditForm(data=dados, instance=projeto)
        self.assertTrue(form.is_valid(), form.errors)
        projeto = form.save()
        projeto.refresh_from_db()
        self.assertEqual(projeto.titulo, 'Novo título')
        self._conferir(projeto)

    def test_edicao_mostra_a_linha_de_pesquisa_atual(self):
        from .forms import ProjetoEditForm, ProjetoForm
        projeto = ProjetoForm(data=self._dados()).save()
        html = str(ProjetoEditForm(instance=projeto)['linhas_pesq'])
        self.assertIn('Cardiologia', html)

    def test_instrumento_marcado_exige_o_tipo(self):
        from .forms import ProjetoForm
        dados = self._dados()
        dados.pop('tipo_instrumento')
        form = ProjetoForm(data=dados)
        self.assertFalse(form.is_valid())
        self.assertIn('tipo_instrumento', form.errors)


class TelasProjetoTests(TestCase):
    def setUp(self):
        from django.contrib.auth.models import User
        self.admin = User.objects.create_superuser('admin', 'admin@exemplo.org', 'x')
        self.client.force_login(self.admin)

    def test_cadastro_e_edicao_abrem_e_edicao_mantem_a_linha(self):
        from django.urls import reverse
        self.assertEqual(self.client.get(reverse('cadastro_projeto')).status_code, 200)
        projeto = Projeto.objects.create(
            sig_id_projeto='T1', titulo='Tela', linhas_pesq='Cardiologia')
        url = reverse('editar_projeto', args=['T1'])
        resposta = self.client.get(url)
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, 'value="Cardiologia" selected')
        self.client.post(url, {
            'titulo': 'Tela editada', 'linhas_pesq': 'Cardiologia',
            'envolve_outro_hu': 'unknown', **FOMENTO_VAZIO,
        })
        projeto.refresh_from_db()
        self.assertEqual(projeto.titulo, 'Tela editada')
        self.assertEqual(projeto.linhas_pesq, 'Cardiologia')


class ConversaoClassificacaoTests(SimpleTestCase):
    def test_tipos_antigos_viram_classificacao_e_detalhamento(self):
        from . import classificacao as c
        casos = {
            ('Graduação (IC, PIT, TC)', None): (c.GRADUACAO, None),
            ('Graduação (IC, PIT, TC)', 'Iniciação científica'): (c.GRADUACAO, c.PIC),
            ('Graduação (IC, PIT, TC)', 'Extensão'): (c.GRADUACAO, 'Extensão'),
            ('Pós Graduação latu senso (especialização e residência)', 'Residência'): (c.POS_GRADUACAO, c.RESIDENCIA),
            ('Pós Graduação latu senso (especialização e residência)', 'Especialização'): (c.POS_GRADUACAO, c.ESPECIALIZACAO),
            ('Pós Graduação strictu senso (mestrado, doutorado e pós doc)', 'Pós-doutorado'): (c.POS_GRADUACAO, c.POS_DOUTORADO),
            ('Iniciativa de colaboradores', None): (c.CLINICA, c.INICIATIVA_COLABORADORES),
            ('Iniciativa de docentes', ''): (c.CLINICA, c.INICIATIVA_DOCENTES),
            ('pesquisa clínica patrocinada', 'PROADI-SUS'): (c.CLINICA_PATROCINADA, 'PROADI-SUS'),
            ('outros', None): (c.OUTROS, c.DETALHE_OUTROS),
            (None, None): (None, None),
        }
        for (tipo, sub), esperado in casos.items():
            with self.subTest(tipo=tipo, sub=sub):
                self.assertEqual(c.converter(tipo, sub), esperado)

    def test_valor_ja_convertido_nao_muda(self):
        from . import classificacao as c
        self.assertEqual(c.converter(c.POS_GRADUACAO, c.MESTRADO), (c.POS_GRADUACAO, c.MESTRADO))
        self.assertEqual(c.converter(c.CLINICA, 'Algo criado'), (c.CLINICA, 'Algo criado'))


class MigracaoClassificacaoTests(TransactionTestCase):
    antes = [('projetos', '0029_proposta_metodologia_apelido')]
    depois = [('projetos', '0030_converter_classificacao_institucional')]

    def test_converte_projetos_antigos(self):
        from django.db import connection
        from django.db.migrations.executor import MigrationExecutor
        from . import classificacao as c

        executor = MigrationExecutor(connection)
        executor.migrate(self.antes)
        apps = executor.loader.project_state(self.antes).apps
        Tipo = apps.get_model('projetos', 'TipoPesquisa')
        Sub = apps.get_model('projetos', 'SubTipoPesquisa')
        Projeto_ = apps.get_model('projetos', 'Projeto')
        grad = Tipo.objects.create(nome_tipo='Graduação (IC, PIT, TC)')
        Sub.objects.create(nome_sub_tipo='Extensão', tipo=grad)
        Tipo.objects.create(nome_tipo='Iniciativa de docentes')
        Projeto_.objects.create(sig_id_projeto='A', titulo='A', tipo_pesq='Graduação (IC, PIT, TC)',
                                sub_tipo_pesq='Iniciação científica')
        Projeto_.objects.create(sig_id_projeto='B', titulo='B', tipo_pesq='Graduação (IC, PIT, TC)',
                                sub_tipo_pesq='Extensão')
        Projeto_.objects.create(sig_id_projeto='C', titulo='C', tipo_pesq='Iniciativa de docentes')
        Projeto_.objects.create(sig_id_projeto='D', titulo='D')

        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(self.depois)
        apps = executor.loader.project_state(self.depois).apps
        Projeto_ = apps.get_model('projetos', 'Projeto')
        Tipo = apps.get_model('projetos', 'TipoPesquisa')
        Sub = apps.get_model('projetos', 'SubTipoPesquisa')

        valores = dict((p.pk, (p.tipo_pesq, p.sub_tipo_pesq)) for p in Projeto_.objects.all())
        self.assertEqual(valores, {
            'A': (c.GRADUACAO, c.PIC),
            'B': (c.GRADUACAO, 'Extensão'),
            'C': (c.CLINICA, c.INICIATIVA_DOCENTES),
            'D': (None, None),
        })
        self.assertEqual(set(Tipo.objects.values_list('nome_tipo', flat=True)), set(c.CLASSIFICACOES))
        self.assertFalse(Sub.objects.filter(nome_sub_tipo='Extensão').exists())
        self.assertEqual(
            set(Sub.objects.filter(tipo__nome_tipo=c.POS_GRADUACAO).values_list('nome_sub_tipo', flat=True)),
            set(c.DETALHAMENTOS[c.POS_GRADUACAO]))


class ClassificacaoNoFormularioTests(TestCase):
    def _form(self, instance=None, **dados):
        from .forms import ProjetoEditForm, ProjetoForm
        base = {'sig_id_projeto': 'N1', 'titulo': 'Novo', 'envolve_outro_hu': 'unknown'}
        base.update(dados)
        if instance is not None:
            base.pop('sig_id_projeto')
            return ProjetoEditForm(data=base, instance=instance)
        return ProjetoForm(data=base)

    def _sub(self, classif, nome):
        from .models import SubTipoPesquisa
        self._form()  # semeia as listas
        return SubTipoPesquisa.objects.get(tipo_id=classif, nome_sub_tipo=nome).pk

    def test_rotulos_destrocados(self):
        form = self._form()
        self.assertEqual(form.fields['tipo_pesq'].label, 'Classificação institucional')
        self.assertEqual(form.fields['sub_tipo_pesq'].label, 'Detalhamento da classificação')
        self.assertEqual(form.fields['classificacao'].label, 'Tipo de pesquisa')

    def test_classificacoes_sao_as_seis_da_proposta_na_ordem(self):
        from . import classificacao as c
        opcoes = [v for v, _ in self._form().fields['tipo_pesq'].widget.choices if v]
        self.assertEqual(opcoes, c.CLASSIFICACOES)

    def test_detalhamento_obrigatorio_quando_ha_opcoes(self):
        from . import classificacao as c
        form = self._form(tipo_pesq=c.GRADUACAO)
        self.assertIn('sub_tipo_pesq', form.errors)
        form = self._form(tipo_pesq=c.CLINICA_PATROCINADA)
        self.assertTrue(form.is_valid(), form.errors)

    def test_detalhamento_de_outra_classificacao_e_recusado(self):
        from . import classificacao as c
        form = self._form(tipo_pesq=c.GRADUACAO, sub_tipo_pesq=self._sub(c.POS_GRADUACAO, c.MESTRADO))
        self.assertIn('sub_tipo_pesq', form.errors)
        form = self._form(tipo_pesq=c.GRADUACAO, sub_tipo_pesq=self._sub(c.GRADUACAO, c.TCC))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save().sub_tipo_pesq, c.TCC)

    def test_projeto_antigo_sem_detalhamento_salva_sem_exigir(self):
        from . import classificacao as c
        projeto = Projeto.objects.create(sig_id_projeto='V', titulo='Velho', tipo_pesq=c.GRADUACAO)
        form = self._form(instance=projeto, tipo_pesq=c.GRADUACAO)
        self.assertTrue(form.is_valid(), form.errors)

    def test_valor_antigo_aparece_e_e_mantido(self):
        from . import classificacao as c
        from .forms import VALOR_ANTIGO, ProjetoEditForm
        projeto = Projeto.objects.create(
            sig_id_projeto='V', titulo='Velho', tipo_pesq=c.GRADUACAO, sub_tipo_pesq='Extensão')
        html = str(ProjetoEditForm(instance=projeto)['sub_tipo_pesq'])
        self.assertIn('Extensão (valor antigo)', html)
        form = self._form(instance=projeto, tipo_pesq=c.GRADUACAO, sub_tipo_pesq=VALOR_ANTIGO)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save().sub_tipo_pesq, 'Extensão')
        # Mudou a classificação: o valor antigo não serve mais.
        form = self._form(instance=projeto, tipo_pesq=c.POS_GRADUACAO, sub_tipo_pesq=VALOR_ANTIGO)
        self.assertIn('sub_tipo_pesq', form.errors)

    def test_apelido_e_gravado(self):
        form = self._form(apelido='ESTUDO-X')
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save().apelido, 'ESTUDO-X')


class MetodologiaFormTests(TestCase):
    def _form(self, obrigatoria=False, instance=None, **dados):
        from .forms import DelineamentoForm
        return DelineamentoForm(
            data={f'met-{k}': v for k, v in dados.items()}, obrigatoria=obrigatoria, instance=instance)

    def test_obrigatoria_no_cadastro_e_opcional_na_edicao(self):
        self.assertIn('metodologia', self._form(obrigatoria=True).errors)
        self.assertTrue(self._form().is_valid())

    def test_exige_os_campos_da_metodologia_escolhida(self):
        form = self._form(metodologia='observacional')
        self.assertEqual(set(form.errors), {'desenho', 'direcao_temporal', 'fontes_dados'})
        form = self._form(metodologia='ensaio')
        self.assertEqual(set(form.errors), {'fase', 'intervencao'})
        self.assertTrue(self._form(metodologia='qualitativo').is_valid())

    def test_grava_e_limpa_campos_de_outra_metodologia(self):
        from .forms import DelineamentoForm
        from .models import DelineamentoMetodologico, FonteDados
        projeto = Projeto.objects.create(sig_id_projeto='M', titulo='M')
        DelineamentoForm()  # semeia as listas
        fonte = FonteDados.objects.get(nome='Prontuário eletrônico')
        form = self._form(metodologia='observacional', desenho='Coorte',
                          direcao_temporal='retrospectivo', fontes_dados=[fonte.pk],
                          fase='III', outra_descricao='não é desta metodologia')
        form.data = form.data.copy()
        self.assertTrue(form.is_valid(), form.errors)
        met = form.salvar(projeto)
        self.assertEqual(met.desenho_id, 'Coorte')
        self.assertEqual(met.fase, '')
        self.assertEqual(met.outra_descricao, '')
        self.assertEqual(list(met.fontes_dados.values_list('nome', flat=True)), ['Prontuário eletrônico'])

        form = self._form(instance=met, metodologia='ensaio', fase='II', intervencao='Vacina',
                          possui_registro='True', base_registro='rebec', numero_registro='RBR-1')
        self.assertTrue(form.is_valid(), form.errors)
        met = form.salvar(projeto)
        self.assertIsNone(met.desenho)
        self.assertFalse(met.fontes_dados.exists())
        self.assertTrue(met.possui_registro)

        form = self._form(instance=met)
        self.assertTrue(form.is_valid(), form.errors)
        form.salvar(projeto)
        self.assertFalse(DelineamentoMetodologico.objects.filter(projeto=projeto).exists())

    def test_registro_sim_exige_numero(self):
        form = self._form(metodologia='ensaio', fase='I', intervencao='Vacina', possui_registro='True')
        self.assertIn('numero_registro', form.errors)


class TelasFase1Tests(TestCase):
    def setUp(self):
        from django.contrib.auth.models import User
        self.client.force_login(User.objects.create_superuser('adm', 'adm@exemplo.org', 'x'))

    def _cadastrar(self, **extra):
        from django.urls import reverse
        from . import classificacao as c
        dados = {'sig_id_projeto': 'C1', 'titulo': 'Cadastro', 'apelido': 'APX',
                 'tipo_pesq': c.CLINICA_PATROCINADA, 'envolve_outro_hu': 'unknown', **FOMENTO_VAZIO}
        dados.update(extra)
        return self.client.post(reverse('cadastro_projeto'), dados)

    def test_cadastro_exige_metodologia(self):
        resposta = self._cadastrar()
        self.assertEqual(resposta.status_code, 200)
        self.assertFalse(Projeto.objects.filter(pk='C1').exists())
        self.assertContains(resposta, 'id="blocoMetodologia"')

    def test_cadastro_com_metodologia_e_lista_mostra_apelido(self):
        from django.urls import reverse
        from .models import DelineamentoMetodologico
        resposta = self._cadastrar(**{'met-metodologia': 'qualitativo', 'met-tecnica_coleta': 'Grupo focal'})
        self.assertEqual(resposta.status_code, 302)
        self.assertEqual(DelineamentoMetodologico.objects.get(projeto_id='C1').tecnica_coleta_id, 'Grupo focal')
        Projeto.objects.create(sig_id_projeto='SEM', titulo='Sem metodologia')
        lista = self.client.get(reverse('lista_projetos'))
        self.assertContains(lista, '(APX)')
        self.assertContains(lista, 'data-apelido="APX"')
        self.assertContains(lista, 'metodologia não informada', count=1)

    def test_edicao_de_projeto_antigo_salva_sem_metodologia_e_depois_com(self):
        from django.urls import reverse
        from .models import DelineamentoMetodologico
        Projeto.objects.create(sig_id_projeto='E1', titulo='Antigo')
        url = reverse('editar_projeto', args=['E1'])
        self.assertContains(self.client.get(url), 'id="blocoMetodologia"')
        base = {'titulo': 'Antigo', 'envolve_outro_hu': 'unknown', **FOMENTO_VAZIO}
        self.assertEqual(self.client.post(url, base).status_code, 302)
        self.assertFalse(DelineamentoMetodologico.objects.exists())
        self.client.post(url, dict(base, **{'met-metodologia': 'outra', 'met-outra_descricao': 'Estudo misto'}))
        self.assertEqual(DelineamentoMetodologico.objects.get(projeto_id='E1').outra_descricao, 'Estudo misto')

    def test_criar_opcao_de_lista_da_metodologia(self):
        from django.urls import reverse
        from .models import IntervencaoTestada
        url = reverse('criar_opcao_metodologia_ajax', args=['intervencao'])
        resposta = self.client.post(url, {'nome': 'Terapia celular'}, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertTrue(resposta.json()['success'])
        self.assertTrue(IntervencaoTestada.objects.filter(nome='Terapia celular').exists())
        resposta = self.client.post(reverse('criar_opcao_metodologia_ajax', args=['xyz']), {'nome': 'a'},
                                    HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(resposta.status_code, 404)


# --- Fase 2: perguntas-chave, NIS, hospitais, fomento, patrocínio e orçamento ---

class HospitaisRedeTests(SimpleTestCase):
    def test_lista_e_correspondencia(self):
        from . import hospitais_rede as h
        self.assertEqual(len(h.HOSPITAIS), 42)
        self.assertEqual(len({s for s, _ in h.HOSPITAIS}), 42)
        self.assertEqual(h.correspondente('hc-ufg'), 'HC-UFG – Hospital das Clínicas da UFG')
        self.assertEqual(h.correspondente('Hospital Universitario Julio Muller'),
                         'HUJM-UFMT – Hospital Universitário Júlio Müller')
        self.assertEqual(h.correspondente('HC-UFG - Hospital das Clínicas'),
                         'HC-UFG – Hospital das Clínicas da UFG')
        self.assertIsNone(h.correspondente('Hospital Sírio-Libanês'))
        self.assertIsNone(h.correspondente(''))
        self.assertTrue(h.eh_hub('HUB-UnB – Hospital Universitário de Brasília'))


class MigracaoFomentoHospitaisTests(TransactionTestCase):
    antes = [('projetos', '0031_proposta_patrocinio_nis')]
    depois = [('projetos', '0032_converter_fomento_hospitais')]

    def test_converte_fomento_e_hospitais(self):
        from django.db import connection
        from django.db.migrations.executor import MigrationExecutor

        executor = MigrationExecutor(connection)
        executor.migrate(self.antes)
        apps = executor.loader.project_state(self.antes).apps
        Projeto_ = apps.get_model('projetos', 'Projeto')
        Hospital = apps.get_model('projetos', 'HospitalHubBrasil')
        Parceria = apps.get_model('projetos', 'ParceriaHospital')
        a = Projeto_.objects.create(sig_id_projeto='A', titulo='A', tipo_fomento='PRIVADO NACIONAL',
                                    provedor_fomento='Pfizer')
        Projeto_.objects.create(sig_id_projeto='B', titulo='B', tipo_fomento='PRÓPRIO PESQUISADOR')
        Projeto_.objects.create(sig_id_projeto='C', titulo='C')
        antigo = Hospital.objects.create(nome_hospital='HC-UFG')
        Hospital.objects.create(nome_hospital='Hospital Estranho')
        Parceria.objects.create(hospital=antigo, projeto=a)

        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(self.depois)
        apps = executor.loader.project_state(self.depois).apps
        Fomento_ = apps.get_model('projetos', 'FomentoProjeto')
        Hospital = apps.get_model('projetos', 'HospitalHubBrasil')
        Parceria = apps.get_model('projetos', 'ParceriaHospital')

        fomentos = sorted((f.projeto_id, f.tipo, f.fonte_id) for f in Fomento_.objects.all())
        self.assertEqual(fomentos, [('A', 'PRIVADO NACIONAL', 'Pfizer'), ('B', 'PRÓPRIO PESQUISADOR', None)])
        nomes = set(Hospital.objects.values_list('nome_hospital', flat=True))
        self.assertIn('HC-UFG – Hospital das Clínicas da UFG', nomes)
        self.assertIn('Hospital Estranho', nomes)
        self.assertNotIn('HC-UFG', nomes)
        self.assertEqual(Hospital.objects.count(), 43)
        self.assertEqual(list(Parceria.objects.values_list('hospital_id', flat=True)),
                         ['HC-UFG – Hospital das Clínicas da UFG'])
        self.assertEqual(apps.get_model('projetos', 'TipoInstrumento').objects.count(), 5)
        self.assertEqual(apps.get_model('projetos', 'FundacaoInterveniente').objects.count(), 2)
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(executor.loader.graph.leaf_nodes())


class PropriedadesPatrocinioTests(TestCase):
    def test_patrocinado_hub_proponente_e_orcamento(self):
        from decimal import Decimal
        from .models import FomentoProjeto
        p = Projeto.objects.create(sig_id_projeto='P', titulo='P', instituicao_proponente='HUB/EBSERH')
        self.assertTrue(p.hub_proponente)
        self.assertFalse(p.patrocinado)
        FomentoProjeto.objects.create(projeto=p, tipo=Projeto.TIPO_PROPRIO)
        self.assertFalse(p.patrocinado)
        FomentoProjeto.objects.create(projeto=p, tipo='PRIVADO INTERNACIONAL')
        self.assertTrue(p.patrocinado)
        self.assertIsNone(p.total_inclusoes)
        self.assertIsNone(p.valor_global_estimado)
        p.valor_por_paciente, p.n_participantes_previsto = Decimal('1500.50'), 10
        p.taxas_hub, p.doa_hub, p.doa_fundacao = Decimal('1000'), Decimal('200'), Decimal('999')
        self.assertEqual(p.total_inclusoes, Decimal('15005.00'))
        self.assertEqual(p.valor_global_estimado, Decimal('16205.00'))
        p.instituicao_proponente = 'UnB'
        self.assertFalse(p.hub_proponente)


class FormularioFase2Tests(TestCase):
    def _dados(self, **extra):
        dados = {'sig_id_projeto': 'N1', 'titulo': 'N1', 'envolve_outro_hu': 'unknown',
                 'desenvolvimento_tecnologico': 'nao'}
        dados.update(extra)
        return dados

    def test_nis_obrigatorio_com_dt_e_limpo_sem_dt(self):
        from .forms import ProjetoForm
        form = ProjetoForm(data=self._dados(desenvolvimento_tecnologico='duvida'))
        self.assertFalse(form.is_valid())
        self.assertIn('enviar_nis', form.errors)
        form = ProjetoForm(data=self._dados(desenvolvimento_tecnologico='nao', enviar_nis='sim'))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertIsNone(form.save().enviar_nis)

    def test_projeto_antigo_com_dt_salva_sem_responder_nis(self):
        from .forms import ProjetoEditForm
        p = Projeto.objects.create(sig_id_projeto='V', titulo='V', desenvolvimento_tecnologico='sim')
        dados = self._dados(desenvolvimento_tecnologico='sim')
        dados.pop('sig_id_projeto')
        self.assertTrue(ProjetoEditForm(data=dados, instance=p).is_valid())

    def test_intermediacao_exige_campos_e_desmarcar_limpa(self):
        from .forms import ProjetoForm
        from .models import OrganizacaoIntermediadora
        form = ProjetoForm(data=self._dados(intermediacao_cro_aro='on'))
        self.assertFalse(form.is_valid())
        self.assertIn('tipo_intermediadora', form.errors)
        self.assertIn('intermediadora', form.errors)
        OrganizacaoIntermediadora.objects.create(nome='IQVIA')
        form = ProjetoForm(data=self._dados(tipo_intermediadora='CRO', intermediadora='IQVIA'))
        self.assertTrue(form.is_valid(), form.errors)
        p = form.save()
        self.assertEqual((p.tipo_intermediadora, p.intermediadora_id), ('', None))

    def test_vigencia_e_valores(self):
        from .forms import ProjetoForm
        form = ProjetoForm(data=self._dados(
            formalizacao_instrumento='on', tipo_instrumento='Outros',
            data_assinatura_instrumento='2027-02-01', data_fim_vigencia='2027-01-01', taxas_hub='-1'))
        self.assertFalse(form.is_valid())
        self.assertIn('data_fim_vigencia', form.errors)
        self.assertIn('taxas_hub', form.errors)

    def test_formset_exige_fonte_e_recusa_repetido(self):
        from .forms import FomentoFormSet
        from .models import ProvedorFomento
        ProvedorFomento.objects.get_or_create(nome_provedor='CNPq')
        base = dict(FOMENTO_VAZIO)

        def fs(*linhas):
            dados = dict(base, **{'fomentos-TOTAL_FORMS': str(len(linhas))})
            for i, (tipo, fonte) in enumerate(linhas):
                dados[f'fomentos-{i}-tipo'] = tipo
                dados[f'fomentos-{i}-fonte'] = fonte
            return FomentoFormSet(dados, instance=Projeto(), prefix='fomentos')

        self.assertFalse(fs(('PRIVADO NACIONAL', '')).is_valid())
        self.assertTrue(fs((Projeto.TIPO_PROPRIO, '')).is_valid())
        repetido = fs(('PÚBLICO NACIONAL', 'CNPq'), ('PÚBLICO NACIONAL', 'CNPq'))
        self.assertFalse(repetido.is_valid())
        self.assertTrue(fs(('PÚBLICO NACIONAL', 'CNPq'), (Projeto.TIPO_PROPRIO, '')).is_valid())

    def test_hospitais_parceiros_sem_o_hub(self):
        from .forms import ParceriaHospitalForm
        nomes = [h.nome_hospital for h in ParceriaHospitalForm().fields['hospital'].queryset]
        self.assertEqual(len([n for n in nomes if n.startswith('HC-UFG')]), 1)
        self.assertFalse([n for n in nomes if n.startswith('HUB-UnB')])


class TelasFase2Tests(TestCase):
    def setUp(self):
        from django.contrib.auth.models import User
        from contas.models import Pesquisador
        self.admin = User.objects.create_superuser('adm2', 'adm2@exemplo.org', 'x', first_name='Ana')
        Pesquisador.objects.get_or_create(user=self.admin)
        self.client.force_login(self.admin)

    def _cadastrar(self, **extra):
        from django.urls import reverse
        from .models import ProvedorFomento
        ProvedorFomento.objects.get_or_create(nome_provedor='Pfizer')
        dados = {
            'sig_id_projeto': 'Z1', 'titulo': 'Estudo Z', 'apelido': 'ZETA', 'envolve_outro_hu': 'unknown',
            'desenvolvimento_tecnologico': 'sim', 'enviar_nis': 'sim',
            'met-metodologia': 'outra', 'met-outra_descricao': 'x',
            'fomentos-TOTAL_FORMS': '2', 'fomentos-INITIAL_FORMS': '0',
            'fomentos-MIN_NUM_FORMS': '0', 'fomentos-MAX_NUM_FORMS': '1000',
            'fomentos-0-tipo': 'PRIVADO INTERNACIONAL', 'fomentos-0-fonte': 'Pfizer',
            'fomentos-1-tipo': Projeto.TIPO_PROPRIO, 'fomentos-1-fonte': '',
            'valor_por_paciente': '100', 'n_participantes_previsto': '3',
        }
        dados.update(extra)
        return self.client.post(reverse('cadastro_projeto'), dados)

    def test_cadastro_com_fomentos_envia_nis_uma_vez(self):
        from django.core import mail
        from django.urls import reverse
        config = ConfiguracaoAlertas.carregar()
        config.email_nis = 'nis@exemplo.org'
        config.save()

        resposta = self._cadastrar()
        self.assertEqual(resposta.status_code, 302)
        projeto = Projeto.objects.get(pk='Z1')
        self.assertEqual(projeto.fomentos_projeto.count(), 2)
        self.assertTrue(projeto.patrocinado)
        self.assertIsNotNone(projeto.nis_enviado_em)
        self.assertEqual(len(mail.outbox), 1)
        corpo = mail.outbox[0].body
        for trecho in ('Z1', 'Estudo Z', 'ZETA', 'Ana', 'adm2@exemplo.org'):
            self.assertIn(trecho, corpo)
        self.assertEqual(mail.outbox[0].to, ['nis@exemplo.org'])

        # Editar de novo não reenvia; o botão do administrador reenvia.
        url = reverse('editar_projeto', args=['Z1'])
        pagina = self.client.get(url)
        self.assertContains(pagina, 'Reenviar ao NIS')
        self.assertContains(pagina, 'id="blocoPatrocinio"')
        fs = pagina.context['fomento_formset']
        dados = {'titulo': 'Estudo Z', 'envolve_outro_hu': 'unknown', 'desenvolvimento_tecnologico': 'sim',
                 'enviar_nis': 'sim', 'fomentos-TOTAL_FORMS': '2', 'fomentos-INITIAL_FORMS': '2',
                 'fomentos-MIN_NUM_FORMS': '0', 'fomentos-MAX_NUM_FORMS': '1000'}
        for i, f in enumerate(fs.forms[:2]):
            dados[f'fomentos-{i}-id'] = f.instance.pk
            dados[f'fomentos-{i}-tipo'] = f.instance.tipo
            dados[f'fomentos-{i}-fonte'] = f.instance.fonte_id or ''
        dados['fomentos-1-DELETE'] = 'on'
        self.assertEqual(self.client.post(url, dados).status_code, 302)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(projeto.fomentos_projeto.count(), 1)

        self.client.post(reverse('reenviar_nis', args=['Z1']))
        self.assertEqual(len(mail.outbox), 2)

    def test_sem_email_do_nis_avisa_e_nao_marca(self):
        from django.core import mail
        resposta = self._cadastrar()
        self.assertEqual(resposta.status_code, 302)
        self.assertIsNone(Projeto.objects.get(pk='Z1').nis_enviado_em)
        self.assertEqual(len(mail.outbox), 0)
        mensagens = [str(m) for m in resposta.wsgi_request._messages]
        self.assertTrue(any('não configurado' in m for m in mensagens))

    def test_lista_mostra_fomentos(self):
        from django.urls import reverse
        self._cadastrar(desenvolvimento_tecnologico='nao', enviar_nis='')
        lista = self.client.get(reverse('lista_projetos'))
        self.assertContains(lista, f'data-fomento="PRIVADO INTERNACIONAL | {Projeto.TIPO_PROPRIO}"')
        self.assertContains(lista, 'data-provedor="Pfizer"')
        self.assertContains(lista, 'data-patrocinado="Sim"')

    def test_criar_fundacao_pela_lista_generica(self):
        from django.urls import reverse
        from .models import FundacaoInterveniente
        url = reverse('criar_opcao_metodologia_ajax', args=['fundacao'])
        resposta = self.client.post(url, {'nome': 'FUNDEP'}, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertTrue(resposta.json()['success'])
        self.assertTrue(FundacaoInterveniente.objects.filter(nome='FUNDEP').exists())

    def test_ajustes_grava_email_do_nis(self):
        from django.urls import reverse
        dados = {'prazo_cep_meses': 6, 'prazo_relatorio_meses': 6, 'assunto_cep': 'a', 'mensagem_cep': 'b',
                 'assunto_relatorio': 'c', 'mensagem_relatorio': 'd', 'email_nis': 'nis@exemplo.org'}
        self.client.post(reverse('ajustes'), dados)
        self.assertEqual(ConfiguracaoAlertas.carregar().email_nis, 'nis@exemplo.org')


# --- Fase 3: vínculo no pesquisador, ORCID e Bolsista ---

class MigracaoVinculoTests(TransactionTestCase):
    antes = [('projetos', '0033_remover_fomento_unico_hub_proponente'), ('contas', '0024_seed_acessos_existentes')]
    depois = [('projetos', '0036_remover_vinculo_da_participacao')]

    def test_pesquisador_recebe_o_vinculo_mais_recente(self):
        from django.db import connection
        from django.db.migrations.executor import MigrationExecutor

        executor = MigrationExecutor(connection)
        executor.migrate(self.antes)
        apps = executor.loader.project_state(self.antes).apps
        User_ = apps.get_model('auth', 'User')
        Pesq = apps.get_model('contas', 'Pesquisador')
        Projeto_ = apps.get_model('projetos', 'Projeto')
        Vinculo = apps.get_model('projetos', 'VinculoPesquisador')
        Part = apps.get_model('projetos', 'Participacao')
        ana = Pesq.objects.create(user=User_.objects.create(username='ana'))
        beto = Pesq.objects.create(user=User_.objects.create(username='beto'))
        caio = Pesq.objects.create(user=User_.objects.create(username='caio'))
        for nome in ('Não informado', 'Graduando', 'Servidor HUB', 'Colaborador antigo'):
            Vinculo.objects.create(nome_vinculo=nome)
        velho = Projeto_.objects.create(sig_id_projeto='V', titulo='V', data_ent_sig=date(2020, 1, 1))
        novo = Projeto_.objects.create(sig_id_projeto='N', titulo='N', data_ent_sig=date(2025, 1, 1))
        sem_data = Projeto_.objects.create(sig_id_projeto='S', titulo='S')
        Part.objects.create(pesquisador=ana, projeto=velho, vinculo_id='Graduando')
        Part.objects.create(pesquisador=ana, projeto=novo, vinculo_id='Servidor HUB')
        Part.objects.create(pesquisador=ana, projeto=sem_data, vinculo_id='Colaborador antigo')
        Part.objects.create(pesquisador=beto, projeto=novo, vinculo_id='Não informado')
        Part.objects.create(pesquisador=beto, projeto=velho, vinculo_id='Colaborador antigo')
        Part.objects.create(pesquisador=caio, projeto=novo, vinculo_id='Não informado')

        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(self.depois)
        apps = executor.loader.project_state(self.depois).apps
        Pesq = apps.get_model('contas', 'Pesquisador')
        Vinculo = apps.get_model('projetos', 'VinculoPesquisador')

        vinculos = dict(Pesq.objects.values_list('user__username', 'vinculo_id'))
        self.assertEqual(vinculos, {'ana': 'Servidor HUB', 'beto': 'Colaborador antigo', 'caio': None})
        self.assertFalse(Vinculo.objects.filter(pk='Não informado').exists())
        self.assertTrue(Vinculo.objects.get(pk='Servidor HUB').conta_como_membro_hu)
        self.assertFalse(Vinculo.objects.get(pk='Colaborador antigo').conta_como_membro_hu)
        self.assertEqual(apps.get_model('projetos', 'Participacao').objects.count(), 6)
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(executor.loader.graph.leaf_nodes())


class EquipeFase3Tests(TestCase):
    def test_participacao_sem_vinculo_e_bolsista(self):
        from .forms import ParticipacaoForm
        form = ParticipacaoForm()
        self.assertNotIn('vinculo', form.fields)
        self.assertIn('Bolsista', [f.pk for f in form.fields['funcao'].queryset])

    def test_tela_do_projeto_mostra_o_vinculo_da_pessoa(self):
        from django.contrib.auth.models import User
        from django.urls import reverse
        from contas.models import Pesquisador
        from .models import Participacao, VinculoPesquisador
        admin = User.objects.create_superuser('adm4', 'adm4@exemplo.org', 'x')
        self.client.force_login(admin)
        vinc = VinculoPesquisador.objects.get_or_create(nome_vinculo='Graduando')[0]
        pessoa = Pesquisador.objects.create(
            user=User.objects.create(username='gi', first_name='Gi'), vinculo=vinc)
        projeto = Projeto.objects.create(sig_id_projeto='EQ', titulo='Equipe')
        Participacao.objects.create(pesquisador=pessoa, projeto=projeto)
        resposta = self.client.get(reverse('editar_projeto', args=['EQ']))
        self.assertContains(resposta, '<td>Graduando</td>', html=False)
        self.assertNotContains(resposta, 'modalCriarVinculo')
