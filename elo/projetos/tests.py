from datetime import date

from django.test import SimpleTestCase, TestCase, TransactionTestCase

from .alertas import (
    ANUAL, FINAL, PARCIAL, calcular_alertas, nao_envolve_humanos, relatorios_previstos,
)
from .models import ClassificacaoInstitucional, ConfiguracaoAlertas, Projeto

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
            ProvedorFomento, SubTipoPesquisa, TipoPesquisa,
        )
        from .forms import _garantir_tipos_pesquisa_iniciais
        _garantir_tipos_pesquisa_iniciais()
        tipo = TipoPesquisa.objects.get(nome_tipo='Outros')
        sub = SubTipoPesquisa.objects.get_or_create(nome_sub_tipo='Sub X', tipo=tipo)[0]
        linha = LinhaPesquisa.objects.get_or_create(nome_linha='Cardiologia')[0]
        esp = EspecialidadeProponente.objects.get_or_create(nome_especialidade='Cardiologia')[0]
        inst = InstituicaoProponente.objects.get_or_create(nome_instituicao='HUB/EBSERH')[0]
        prov = ProvedorFomento.objects.get_or_create(nome_provedor='CNPq')[0]
        classif = ClassificacaoInstitucional.objects.get_or_create(nome_classificacao=COM_HUMANOS)[0]
        dados = {
            'sig_id_projeto': 'F1', 'titulo': 'Projeto F1',
            'tipo_pesq': tipo.pk, 'sub_tipo_pesq': sub.pk, 'linhas_pesq': linha.pk,
            'especialidade_proponente': esp.pk, 'instituicao_proponente': inst.pk,
            'provedor_fomento': prov.pk, 'classificacao': classif.pk,
            'tipo_fomento': 'PRIVADO NACIONAL', 'formalizacao_instrumento': 'on',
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
        self.assertEqual(projeto.provedor_fomento, 'CNPq')
        self.assertTrue(projeto.formalizacao_instrumento)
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

    def test_fomento_sem_formalizacao_e_recusado(self):
        from .forms import ProjetoForm
        dados = self._dados()
        dados.pop('formalizacao_instrumento')
        form = ProjetoForm(data=dados)
        self.assertFalse(form.is_valid())
        self.assertIn('formalizacao_instrumento', form.errors)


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
            'envolve_outro_hu': 'unknown',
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
                 'tipo_pesq': c.CLINICA_PATROCINADA, 'envolve_outro_hu': 'unknown'}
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
        base = {'titulo': 'Antigo', 'envolve_outro_hu': 'unknown'}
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
