import unittest
from datetime import date

from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase, TransactionTestCase
from django.urls import reverse

from projetos.alertas import (
    ANUAL, FINAL, PARCIAL, calcular_alertas, nao_envolve_humanos, relatorios_previstos,
    situacao_relatorios,
)
from projetos.models import ClassificacaoInstitucional, ConfiguracaoAlertas, EntregaRelatorio, Projeto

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

    def test_relatorio_pendente_ate_registrar_a_entrega(self):
        self.config.relatorio_cobrar_desde = date(2026, 9, 1)
        self.config.save()
        # Parcial venceu em 05/10/2026: depois da data de corte, aparece.
        self._projeto('RECENTE', data_aprovacao_inst=date(2026, 4, 5))
        # Parcial venceu em 05/08/2026: antes da data de corte, não é cobrado.
        self._projeto('ANTIGO', data_aprovacao_inst=date(2026, 2, 5))
        # Final: coleta terminou em 10/09/2026, vence em 10/10/2026.
        self._projeto('FINAL', data_aprovacao_inst=date(2025, 1, 2), fim_coleta=date(2026, 9, 10))
        self.assertEqual(self._alertas('relatorio'), {'RECENTE', 'FINAL'})
        alerta_final = next(a for a in calcular_alertas(Projeto.objects.filter(pk='FINAL'), self.config, HOJE)
                            if a['tipo'] == 'relatorio')
        self.assertEqual(alerta_final['titulo'], 'Relatório final pendente')
        self.assertEqual(alerta_final['data_limite'], date(2026, 10, 10))

        EntregaRelatorio.objects.create(
            projeto_id='RECENTE', tipo=PARCIAL, periodo='1º ciclo',
            vencimento=date(2026, 10, 5), data_entrega=date(2026, 10, 12),
        )
        self.assertEqual(self._alertas('relatorio'), {'FINAL'})

    def test_situacao_na_pagina_do_projeto(self):
        self.config.relatorio_cobrar_desde = date(2026, 1, 1)
        projeto = self._projeto('P', data_aprovacao_inst=date(2025, 3, 10))
        EntregaRelatorio.objects.create(
            projeto=projeto, tipo=ANUAL, periodo='1º ciclo',
            vencimento=date(2026, 3, 10), data_entrega=date(2026, 3, 1),
        )
        linhas = situacao_relatorios(projeto, self.config, HOJE)
        self.assertEqual(
            [(l['tipo'], l['prazo'], l['situacao']) for l in linhas],
            [
                (PARCIAL, date(2025, 9, 10), 'nao_cobrado'),
                (ANUAL, date(2026, 3, 10), 'entregue'),
                (PARCIAL, date(2026, 9, 10), 'pendente'),
                (ANUAL, date(2027, 3, 10), 'a_vencer'),
            ],
        )



class FormulariosProjetoTests(TestCase):
    """Fixam o comportamento dos formulários de cadastro e edição de projeto."""

    def _dados(self, **extra):
        from projetos.models import (
            EspecialidadeProponente, InstituicaoProponente, LinhaPesquisa,
            SubTipoPesquisa, TipoInstrumento, TipoPesquisa,
        )
        from projetos.forms import _garantir_tipos_pesquisa_iniciais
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
        from projetos.forms import ProjetoForm
        form = ProjetoForm(data=self._dados())
        self.assertTrue(form.is_valid(), form.errors)
        self._conferir(form.save())

    def test_edicao_preserva_e_grava_os_mesmos_campos(self):
        from projetos.forms import ProjetoEditForm, ProjetoForm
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
        from projetos.forms import ProjetoEditForm, ProjetoForm
        projeto = ProjetoForm(data=self._dados()).save()
        html = str(ProjetoEditForm(instance=projeto)['linhas_pesq'])
        self.assertIn('Cardiologia', html)

    def test_instrumento_marcado_exige_o_tipo(self):
        from projetos.forms import ProjetoForm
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
        from projetos import classificacao as c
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
        from projetos import classificacao as c
        self.assertEqual(c.converter(c.POS_GRADUACAO, c.MESTRADO), (c.POS_GRADUACAO, c.MESTRADO))
        self.assertEqual(c.converter(c.CLINICA, 'Algo criado'), (c.CLINICA, 'Algo criado'))


class MigracaoClassificacaoTests(TransactionTestCase):
    antes = [('projetos', '0030_proposta_metodologia_apelido')]
    depois = [('projetos', '0031_converter_classificacao_institucional')]

    def test_converte_projetos_antigos(self):
        from django.db import connection
        from django.db.migrations.executor import MigrationExecutor
        from projetos import classificacao as c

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
        from projetos.forms import ProjetoEditForm, ProjetoForm
        base = {'sig_id_projeto': 'N1', 'titulo': 'Novo', 'envolve_outro_hu': 'unknown'}
        base.update(dados)
        if instance is not None:
            base.pop('sig_id_projeto')
            return ProjetoEditForm(data=base, instance=instance)
        return ProjetoForm(data=base)

    def _sub(self, classif, nome):
        from projetos.models import SubTipoPesquisa
        self._form()  # semeia as listas
        return SubTipoPesquisa.objects.get(tipo_id=classif, nome_sub_tipo=nome).pk

    def test_rotulos_destrocados(self):
        form = self._form()
        self.assertEqual(form.fields['tipo_pesq'].label, 'Classificação institucional')
        self.assertEqual(form.fields['sub_tipo_pesq'].label, 'Detalhamento da classificação')
        self.assertEqual(form.fields['classificacao'].label, 'Tipo de pesquisa')

    def test_classificacoes_sao_as_seis_da_proposta_na_ordem(self):
        from projetos import classificacao as c
        opcoes = [v for v, _ in self._form().fields['tipo_pesq'].widget.choices if v]
        self.assertEqual(opcoes, c.CLASSIFICACOES)

    def test_detalhamento_obrigatorio_quando_ha_opcoes(self):
        from projetos import classificacao as c
        form = self._form(tipo_pesq=c.GRADUACAO)
        self.assertIn('sub_tipo_pesq', form.errors)
        form = self._form(tipo_pesq=c.CLINICA_PATROCINADA)
        self.assertTrue(form.is_valid(), form.errors)

    def test_detalhamento_de_outra_classificacao_e_recusado(self):
        from projetos import classificacao as c
        form = self._form(tipo_pesq=c.GRADUACAO, sub_tipo_pesq=self._sub(c.POS_GRADUACAO, c.MESTRADO))
        self.assertIn('sub_tipo_pesq', form.errors)
        form = self._form(tipo_pesq=c.GRADUACAO, sub_tipo_pesq=self._sub(c.GRADUACAO, c.TCC))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save().sub_tipo_pesq, c.TCC)

    def test_projeto_antigo_sem_detalhamento_salva_sem_exigir(self):
        from projetos import classificacao as c
        projeto = Projeto.objects.create(sig_id_projeto='V', titulo='Velho', tipo_pesq=c.GRADUACAO)
        form = self._form(instance=projeto, tipo_pesq=c.GRADUACAO)
        self.assertTrue(form.is_valid(), form.errors)

    def test_valor_antigo_aparece_e_e_mantido(self):
        from projetos import classificacao as c
        from projetos.forms import VALOR_ANTIGO, ProjetoEditForm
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
        from projetos.forms import DelineamentoForm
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
        from projetos.forms import DelineamentoForm
        from projetos.models import DelineamentoMetodologico, FonteDados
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
        from projetos import classificacao as c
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
        from projetos.models import DelineamentoMetodologico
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
        from projetos.models import DelineamentoMetodologico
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
        from projetos.models import IntervencaoTestada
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
        from projetos import hospitais_rede as h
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
    antes = [('projetos', '0032_proposta_patrocinio_nis')]
    depois = [('projetos', '0033_converter_fomento_hospitais')]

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
        from projetos.models import FomentoProjeto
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
        from projetos.forms import ProjetoForm
        form = ProjetoForm(data=self._dados(desenvolvimento_tecnologico='duvida'))
        self.assertFalse(form.is_valid())
        self.assertIn('enviar_nis', form.errors)
        form = ProjetoForm(data=self._dados(desenvolvimento_tecnologico='nao', enviar_nis='sim'))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertIsNone(form.save().enviar_nis)

    def test_projeto_antigo_com_dt_salva_sem_responder_nis(self):
        from projetos.forms import ProjetoEditForm
        p = Projeto.objects.create(sig_id_projeto='V', titulo='V', desenvolvimento_tecnologico='sim')
        dados = self._dados(desenvolvimento_tecnologico='sim')
        dados.pop('sig_id_projeto')
        self.assertTrue(ProjetoEditForm(data=dados, instance=p).is_valid())

    def test_intermediacao_exige_campos_e_desmarcar_limpa(self):
        from projetos.forms import ProjetoForm
        from projetos.models import OrganizacaoIntermediadora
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
        from projetos.forms import ProjetoForm
        form = ProjetoForm(data=self._dados(
            formalizacao_instrumento='on', tipo_instrumento='Outros',
            data_assinatura_instrumento='2027-02-01', data_fim_vigencia='2027-01-01', taxas_hub='-1'))
        self.assertFalse(form.is_valid())
        self.assertIn('data_fim_vigencia', form.errors)
        self.assertIn('taxas_hub', form.errors)

    def test_formset_exige_fonte_e_recusa_repetido(self):
        from projetos.forms import FomentoFormSet
        from projetos.models import ProvedorFomento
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
        from projetos.forms import ParceriaHospitalForm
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
        from projetos.models import ProvedorFomento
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

    def test_datas_do_formulario_em_iso_no_portugues(self):
        # O <input type="date"> só aceita AAAA-MM-DD; em pt-br o padrão do Django seria DD/MM/AAAA.
        from datetime import date
        from django.utils import translation
        from projetos.forms import ProjetoEditForm
        projeto = Projeto(sig_id_projeto='D1', titulo='D', fim_coleta=date(2027, 3, 5))
        with translation.override('pt-br'):
            html = str(ProjetoEditForm(instance=projeto)['fim_coleta'])
        self.assertIn('value="2027-03-05"', html)

    def test_proprio_pesquisador_nao_guarda_fonte(self):
        self._cadastrar(desenvolvimento_tecnologico='nao', enviar_nis='', **{'fomentos-1-fonte': 'Pfizer'})
        proprio = Projeto.objects.get(pk='Z1').fomentos_projeto.get(tipo=Projeto.TIPO_PROPRIO)
        self.assertIsNone(proprio.fonte)

    def test_fomento_tem_botao_de_remover(self):
        from django.urls import reverse
        pagina = self.client.get(reverse('cadastro_projeto'))
        self.assertContains(pagina, 'class="btn-remover" title="Remover este fomento"')
        self.assertContains(pagina, 'grupo-fonte')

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
        from projetos.models import FundacaoInterveniente
        url = reverse('criar_opcao_metodologia_ajax', args=['fundacao'])
        resposta = self.client.post(url, {'nome': 'FUNDEP'}, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertTrue(resposta.json()['success'])
        self.assertTrue(FundacaoInterveniente.objects.filter(nome='FUNDEP').exists())

    def test_ajustes_grava_email_do_nis(self):
        from django.urls import reverse
        dados = {'prazo_cep_meses': 6, 'prazo_relatorio_meses': 6, 'assunto_cep': 'a', 'mensagem_cep': 'b',
                 'assunto_relatorio': 'c', 'mensagem_relatorio': 'd', 'email_nis': 'nis@exemplo.org',
                 'relatorio_cobrar_desde': '2027-03-01'}
        self.client.post(reverse('ajustes'), dados)
        self.assertEqual(ConfiguracaoAlertas.carregar().relatorio_cobrar_desde, date(2027, 3, 1))
        self.assertEqual(ConfiguracaoAlertas.carregar().email_nis, 'nis@exemplo.org')


# --- Fase 3: vínculo no pesquisador, ORCID e Bolsista ---

class MigracaoVinculoTests(TransactionTestCase):
    antes = [('projetos', '0034_remover_fomento_unico_hub_proponente'), ('contas', '0024_seed_acessos_existentes')]
    depois = [('projetos', '0037_remover_vinculo_da_participacao')]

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
        from projetos.forms import ParticipacaoForm
        form = ParticipacaoForm()
        self.assertNotIn('vinculo', form.fields)
        self.assertIn('Bolsista', [f.pk for f in form.fields['funcao'].queryset])

    def test_tela_do_projeto_mostra_o_vinculo_da_pessoa(self):
        from django.contrib.auth.models import User
        from django.urls import reverse
        from contas.models import Pesquisador
        from projetos.models import Participacao, VinculoPesquisador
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


# --- Fase 4: acompanhamento, pendências, prorrogação e histórico ---

class Fase4Base(TestCase):
    def setUp(self):
        from django.contrib.auth.models import User
        self.admin = User.objects.create_superuser('adm5', 'adm5@exemplo.org', 'x', first_name='Lia')
        self.client.force_login(self.admin)
        self.projeto = Projeto.objects.create(
            sig_id_projeto='A4', titulo='Acompanhado', data_aprovacao_inst=date(2026, 9, 1),
            fim_coleta=date(2027, 12, 31), envolve_outro_hu=None)

    def _url(self, nome, *args):
        from django.urls import reverse
        return reverse(nome, args=['A4', *args])

    def _editar(self, **campos):
        dados = {'titulo': self.projeto.titulo, 'envolve_outro_hu': 'unknown',
                 'data_aprovacao_inst': '2026-09-01', 'fim_coleta': '2027-12-31', **FOMENTO_VAZIO}
        dados.update(campos)
        return self.client.post(self._url('editar_projeto'), dados)


class HistoricoTests(Fase4Base):
    def test_edicao_grava_cada_campo_alterado(self):
        from projetos.models import EventoProjeto
        resposta = self._editar(titulo='Novo título', parecer_cep='sim', data_parecer_cep='2026-11-03',
                                **{'met-metodologia': 'outra', 'met-outra_descricao': 'Misto'})
        self.assertEqual(resposta.status_code, 302)
        eventos = {(e.campo, e.valor_antigo, e.valor_novo, e.tipo) for e in EventoProjeto.objects.all()}
        self.assertIn(('Título do Projeto', 'Acompanhado', 'Novo título', 'alteracao'), eventos)
        self.assertIn(('Data do Parecer CEP', '', '03/11/2026', 'parecer'), eventos)
        self.assertIn(('Metodologia', '', 'Outra', 'alteracao'), eventos)
        self.assertTrue(all(e.usuario_id == self.admin.pk for e in EventoProjeto.objects.all()))
        # Salvar sem mudar nada não grava nada.
        n = EventoProjeto.objects.count()
        self._editar(titulo='Novo título', parecer_cep='sim', data_parecer_cep='2026-11-03',
                     **{'met-metodologia': 'outra', 'met-outra_descricao': 'Misto'})
        self.assertEqual(EventoProjeto.objects.count(), n)

    def test_aba_historico_e_eventos_de_equipe(self):
        from django.contrib.auth.models import User
        from contas.models import Pesquisador
        pessoa = Pesquisador.objects.create(user=User.objects.create(username='zeca', first_name='Zeca'))
        self.client.post(self._url('adicionar_pesquisador'), {'pesquisador': pessoa.pk})
        pagina = self.client.get(self._url('editar_projeto'))
        self.assertContains(pagina, 'id="aba-historico"')
        self.assertContains(pagina, 'Zeca entrou na equipe')

    def test_cadastro_exige_login(self):
        from django.urls import reverse
        self.client.logout()
        resposta = self.client.get(reverse('cadastro_projeto'))
        self.assertEqual(resposta.status_code, 302)
        self.assertTrue(resposta['Location'].startswith(reverse('login') + '?next='))


class ProrrogacaoTests(Fase4Base):
    def test_mudar_fim_preenchido_registra_prorrogacao(self):
        from django.urls import reverse
        from projetos.models import EventoProjeto, ProrrogacaoColeta
        self._editar(fim_coleta='2028-06-30', motivo_prorrogacao='Recrutamento lento')
        p = ProrrogacaoColeta.objects.get()
        self.assertEqual((p.fim_anterior, p.fim_novo, p.motivo),
                         (date(2027, 12, 31), date(2028, 6, 30), 'Recrutamento lento'))
        self.assertTrue(EventoProjeto.objects.filter(tipo='prorrogacao').exists())
        self.assertContains(self.client.get(reverse('lista_projetos')), '>Prorrogado</span>')

    def test_preencher_fim_vazio_nao_e_prorrogacao(self):
        from projetos.models import ProrrogacaoColeta
        Projeto.objects.filter(pk='A4').update(fim_coleta=None)
        self._editar(fim_coleta='2028-01-31')
        self.assertFalse(ProrrogacaoColeta.objects.exists())


class PendenciaTests(Fase4Base):
    def test_devolver_e_registrar_retorno(self):
        from django.urls import reverse
        from projetos.models import PendenciaPesquisador
        self.client.post(self._url('abrir_pendencia'), {'enviado_em': '2026-10-01', 'motivo': 'Falta TCLE'})
        self.assertContains(self.client.get(reverse('lista_projetos')), 'Aguardando pesquisador')
        # Não abre uma segunda enquanto a primeira está aberta.
        self.client.post(self._url('abrir_pendencia'), {'enviado_em': '2026-10-02', 'motivo': 'Outra'})
        self.assertEqual(PendenciaPesquisador.objects.count(), 1)
        pend = PendenciaPesquisador.objects.get()
        self.client.post(self._url('fechar_pendencia', pend.pk), {'retornou_em': '2026-09-01'})
        pend.refresh_from_db()
        self.assertIsNone(pend.retornou_em)  # antes da devolução: recusado
        self.client.post(self._url('fechar_pendencia', pend.pk), {'retornou_em': '2026-10-11'})
        pend.refresh_from_db()
        self.assertEqual(pend.dias, 10)
        self.assertNotContains(self.client.get(reverse('lista_projetos')), 'Aguardando pesquisador')


class RelatorioEntregaTests(Fase4Base):
    def test_entrega_pela_aba_acompanhamento_vai_para_o_historico(self):
        from projetos.models import EventoProjeto
        pagina = self.client.get(self._url('editar_projeto'))
        self.assertContains(pagina, 'id="relatorios"')
        rel = pagina.context['relatorios'][0]
        dados = {'tipo': rel['tipo'], 'periodo': rel['periodo'], 'vencimento': rel['prazo'].isoformat(),
                 'data_entrega': '2026-10-01', 'observacao': 'SEI 1'}
        self.client.post(reverse('registrar_entrega_relatorio', args=[self.projeto.pk]), dados)
        entrega = EntregaRelatorio.objects.get()
        self.assertTrue(entrega.no_prazo)
        self.client.post(reverse('remover_entrega_relatorio', args=[self.projeto.pk, entrega.pk]))
        self.assertFalse(EntregaRelatorio.objects.exists())
        self.assertEqual(EventoProjeto.objects.filter(tipo='relatorio').count(), 2)


class ProdutosTests(Fase4Base):
    def test_equipe_so_registra_gerado(self):
        from projetos.forms import ProdutoForm
        form = ProdutoForm(data={'tipo': 'Artigo científico', 'titulo': 'Um artigo', 'situacao': 'esperado'},
                           admin=False)
        self.assertTrue(form.is_valid(), form.errors)
        produto = form.save(commit=False)
        produto.projeto = self.projeto
        produto.save()
        self.assertEqual(produto.situacao, 'gerado')
        self.assertFalse(ProdutoForm(data={'tipo': 'Artigo científico', 'titulo': ''}, admin=False).is_valid())

    def test_admin_cria_esperado_sem_titulo_e_marca_gerado(self):
        from projetos.models import ProdutoCientifico, TipoProduto
        self.client.post(self._url('adicionar_produto'), {'tipo': 'Tese', 'situacao': 'esperado'})
        produto = ProdutoCientifico.objects.get()
        self.assertEqual(produto.situacao, 'esperado')
        self.client.post(self._url('marcar_produto_gerado', produto.pk), {'titulo': 'Tese defendida'})
        produto.refresh_from_db()
        self.assertEqual((produto.situacao, produto.titulo), ('gerado', 'Tese defendida'))
        self.client.post(self._url('adicionar_produto'), {'novo_tipo': 'Podcast', 'titulo': 'Ep. 1',
                                                          'situacao': 'gerado'})
        self.assertTrue(TipoProduto.objects.filter(nome='Podcast').exists())
        self.assertEqual(TipoProduto.objects.count(), 23)

    def test_sugestao_por_detalhamento(self):
        from django.urls import reverse
        from projetos import classificacao as c
        from projetos.forms import _garantir_tipos_pesquisa_iniciais
        from projetos.models import SubTipoPesquisa, SugestaoProdutoEsperado
        _garantir_tipos_pesquisa_iniciais()
        sub = SubTipoPesquisa.objects.get(nome_sub_tipo=c.PIC, tipo_id=c.GRADUACAO)
        self.client.post(reverse('produtos_esperados'), {'detalhamento': sub.pk,
                                                          'tipos': ['TCC ou monografia', 'Resumo ou apresentação em congresso']})
        self.assertEqual(SugestaoProdutoEsperado.objects.filter(subtipo=sub).count(), 2)
        Projeto.objects.filter(pk='A4').update(tipo_pesq=c.GRADUACAO, sub_tipo_pesq=c.PIC)
        pagina = self.client.get(self._url('editar_projeto'))
        self.assertEqual(sorted(pagina.context['sugestoes_produtos']),
                         ['Resumo ou apresentação em congresso', 'TCC ou monografia'])
        self.assertContains(self.client.get(reverse('produtos_esperados') + f'?detalhamento={sub.pk}'),
                            'TCC ou monografia')


class LancamentosDemandasTests(Fase4Base):
    def test_lancamentos_validam_e_somam(self):
        from decimal import Decimal
        from projetos.models import FomentoProjeto, LancamentoFinanceiro
        FomentoProjeto.objects.create(projeto=self.projeto, tipo='PRIVADO NACIONAL')
        url = self._url('adicionar_lancamento')
        self.client.post(url, {'categoria': 'recrutamento', 'data': '2026-10-01', 'valor': '10'})
        self.assertFalse(LancamentoFinanceiro.objects.exists())  # falta a quantidade
        self.client.post(url, {'categoria': 'aquisicao', 'data': '2026-10-01', 'valor': '500'})
        self.assertFalse(LancamentoFinanceiro.objects.exists())  # falta o item
        self.client.post(url, {'categoria': 'recrutamento', 'data': '2026-10-01', 'quantidade': '4'})
        self.client.post(url, {'categoria': 'aquisicao', 'data': '2026-10-02', 'valor': '500', 'item': 'Freezer'})
        self.client.post(url, {'categoria': 'gru', 'data': '2026-10-03', 'valor': '1000.50'})
        self.client.post(url, {'categoria': 'gru', 'data': '2026-10-04', 'valor': '99.50'})
        pagina = self.client.get(self._url('editar_projeto'))
        totais = {t['categoria']: t for t in pagina.context['totais_financeiro']}
        self.assertEqual(totais['recrutamento']['quantidade'], 4)
        self.assertEqual(totais['gru']['valor'], Decimal('1100.00'))
        self.assertEqual(pagina.context['captado_total'], Decimal('1600.00'))
        self.assertContains(pagina, 'Financeiro realizado')

    def test_demandas_com_outra(self):
        from projetos.models import EventoProjeto
        self.client.post(self._url('salvar_demandas'), {'demandas': ['Farmácia de pesquisa'], 'outra': 'Biobanco'})
        self.assertEqual(sorted(self.projeto.demandas.values_list('nome', flat=True)),
                         ['Biobanco', 'Farmácia de pesquisa'])
        self.assertTrue(EventoProjeto.objects.filter(campo='Demandas ao centro de pesquisa').exists())

    def test_listas_semeadas(self):
        from projetos.models import DemandaCentro, TipoProduto
        self.assertEqual(DemandaCentro.objects.count(), 8)
        self.assertEqual(TipoProduto.objects.count(), 22)


class EntregaViewsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_superuser('ugpesq', 'ugpesq@exemplo.org', 'senha-teste-123')
        self.client.force_login(self.user)
        self.projeto = Projeto.objects.create(
            sig_id_projeto='E-1', titulo='Projeto E', data_aprovacao_inst=date(2025, 1, 15),
        )

    def test_registrar_e_remover_entrega(self):
        url = reverse('registrar_entrega_relatorio', args=['E-1'])
        dados = {'tipo': PARCIAL, 'periodo': '1º ciclo', 'vencimento': '2025-07-15',
                 'data_entrega': '2025-07-20', 'observacao': 'SEI 123', 'next': '/projetos/'}
        resposta = self.client.post(url, dados)
        self.assertRedirects(resposta, '/projetos/', fetch_redirect_response=False)
        entrega = EntregaRelatorio.objects.get(projeto=self.projeto)
        self.assertEqual((entrega.data_entrega, entrega.observacao, entrega.registrado_por),
                         (date(2025, 7, 20), 'SEI 123', self.user))

        # Registrar de novo corrige a mesma entrega em vez de duplicar.
        self.client.post(url, {**dados, 'data_entrega': '2025-07-18'})
        self.assertEqual(EntregaRelatorio.objects.get().data_entrega, date(2025, 7, 18))

        # Detalhe (lista) e edição mostram a entrega.
        self.assertContains(self.client.get(reverse('lista_projetos')), 'entregue em 18/07/2025')
        self.assertContains(self.client.get(reverse('editar_projeto', args=['E-1'])), 'Entregue')

        self.client.post(reverse('remover_entrega_relatorio', args=['E-1', entrega.pk]))
        self.assertFalse(EntregaRelatorio.objects.exists())

    def test_rejeita_data_futura_e_destino_externo(self):
        url = reverse('registrar_entrega_relatorio', args=['E-1'])
        resposta = self.client.post(url, {
            'tipo': PARCIAL, 'periodo': '1º ciclo', 'vencimento': '2025-07-15',
            'data_entrega': '2999-01-01', 'next': 'https://exemplo.com/',
        })
        self.assertFalse(EntregaRelatorio.objects.exists())
        self.assertEqual(resposta['Location'], reverse('editar_projeto', args=['E-1']))


class DominiosPadraoTests(TestCase):
    def test_garantir_valores_nao_apaga_o_que_veio_da_carga(self):
        from projetos.models import Envolve, Unidade
        from projetos.forms import _garantir_especialidades_iniciais, _garantir_unidades_iniciais

        projeto = Projeto.objects.create(sig_id_projeto='U-1', titulo='Com unidade da planilha')
        unidade = Unidade.objects.create(nome_unidade='Unidade só da planilha')
        Envolve.objects.create(projeto=projeto, unidade=unidade)
        _garantir_unidades_iniciais()
        _garantir_especialidades_iniciais()
        self.assertTrue(Envolve.objects.filter(projeto=projeto, unidade=unidade).exists())
        self.assertGreater(Unidade.objects.count(), 1)


# =====================================================================================
# Notificações, comando enviar_avisos e formulários da aba Acompanhamento.
# Nada sai da máquina: e-mails vão para a caixa de saída de teste do Django e o
# WhatsApp (CallMeBot) é sempre substituído por um mock.
# =====================================================================================

class NotificacoesBase(TestCase):
    def setUp(self):
        from django.contrib.auth.models import User

        from contas.models import Pesquisador
        from projetos.models import FuncaoPesquisador, Participacao
        from projetos.notificacoes import FUNCAO_LIDER

        self.projeto = Projeto.objects.create(sig_id_projeto='N-1', titulo='Estudo N',
                                              data_aprovacao_inst=date(2026, 1, 10))
        self.usuario = User.objects.create_user('lider', 'lider@exemplo.org', first_name='Lia', last_name='Reis')
        self.lider = Pesquisador.objects.create(user=self.usuario, celular='(61) 91234-5678',
                                                whatsapp_apikey='chave123')
        funcao = FuncaoPesquisador.objects.get_or_create(nome_funcao=FUNCAO_LIDER)[0]
        Participacao.objects.create(pesquisador=self.lider, projeto=self.projeto, funcao=funcao)

    def preferir(self, email=False, celular=False):
        self.lider.preferencia_comunicacao_email = email
        self.lider.preferencia_comunicacao_celular = celular
        self.lider.save()


def _resposta_falsa(corpo=b'Message queued'):
    from unittest import mock
    resposta = mock.MagicMock()
    resposta.__enter__.return_value.read.return_value = corpo
    return resposta


class RenderizarMensagemTests(NotificacoesBase):
    def test_variaveis_conhecidas_desconhecidas_e_chaves_quebradas(self):
        from projetos.notificacoes import renderizar_mensagem
        self.assertEqual(renderizar_mensagem('Olá {nome}, {titulo} ({sig_id}) {outra}', self.lider, self.projeto),
                         'Olá Lia Reis, Estudo N (N-1) {outra}')
        self.assertEqual(renderizar_mensagem('Chave {quebrada', self.lider, self.projeto), 'Chave {quebrada')

    def test_sem_nome_usa_o_usuario(self):
        from projetos.notificacoes import renderizar_mensagem
        self.usuario.first_name = self.usuario.last_name = ''
        self.usuario.save()
        self.assertEqual(renderizar_mensagem('{nome}', self.lider, self.projeto), 'lider')

    def test_mensagem_de_alerta(self):
        from projetos.notificacoes import renderizar_mensagem_alerta
        config = ConfiguracaoAlertas.carregar()
        texto = renderizar_mensagem_alerta('{data_aprovacao}|{data_parecer_cep}|{prazo_cep}|{x}',
                                           self.lider, self.projeto, config)
        self.assertEqual(texto, f'10/01/2026|-|{config.prazo_cep_meses}|{{x}}')


class ObterLiderTests(NotificacoesBase):
    def test_so_o_pesquisador_principal(self):
        from django.contrib.auth.models import User

        from contas.models import Pesquisador
        from projetos.models import Participacao
        from projetos.notificacoes import obter_lider

        self.assertEqual(obter_lider(self.projeto), self.lider)
        # Lido com prefetch (como na lista de projetos), o resultado é o mesmo.
        com_prefetch = Projeto.objects.prefetch_related('participacao_set').get(pk='N-1')
        self.assertEqual(obter_lider(com_prefetch), self.lider)

        outro = Projeto.objects.create(sig_id_projeto='N-2', titulo='Sem líder')
        self.assertIsNone(obter_lider(outro))
        # Outro membro da equipe não substitui o pesquisador principal.
        membro = Pesquisador.objects.create(user=User.objects.create_user('membro'))
        Participacao.objects.create(pesquisador=membro, projeto=outro)
        self.assertIsNone(obter_lider(outro))
        self.assertIsNone(obter_lider(Projeto.objects.prefetch_related('participacao_set').get(pk='N-2')))

    def test_nome_na_lista_de_projetos(self):
        from django.contrib.auth.models import User

        from contas.models import Pesquisador
        from projetos.models import Participacao
        from projetos.views import _obter_nome_principal

        usuario = self.lider.user
        self.assertEqual(_obter_nome_principal(self.projeto), usuario.get_full_name() or usuario.username)
        outro = Projeto.objects.create(sig_id_projeto='N-3', titulo='Sem líder')
        membro = Pesquisador.objects.create(user=User.objects.create_user('outro-membro'))
        Participacao.objects.create(pesquisador=membro, projeto=outro)
        self.assertEqual(_obter_nome_principal(outro), '')


class EnvioEmailTests(NotificacoesBase):
    def test_envia_sem_email_e_falha_do_servidor(self):
        from unittest import mock

        from django.core import mail

        from projetos.notificacoes import enviar_email

        self.assertEqual(enviar_email(self.lider, 'Assunto', 'Texto'), (True, 'E-mail enviado para lider@exemplo.org.'))
        self.assertEqual(mail.outbox[0].to, ['lider@exemplo.org'])

        with mock.patch('projetos.notificacoes.send_mail', side_effect=OSError('servidor fora')), \
                self.assertLogs('projetos.notificacoes', 'ERROR'):
            self.assertEqual(enviar_email(self.lider, 'A', 'T'), (False, 'Erro ao enviar e-mail: servidor fora'))

        self.usuario.email = ''
        self.usuario.save()
        self.assertEqual(enviar_email(self.lider, 'A', 'T'), (False, 'Pesquisador sem e-mail cadastrado.'))


class EnvioWhatsappTests(NotificacoesBase):
    def test_monta_a_url_do_callmebot(self):
        from unittest import mock

        from projetos.notificacoes import enviar_whatsapp

        with mock.patch('projetos.notificacoes.urlopen', return_value=_resposta_falsa()) as urlopen:
            sucesso, detalhe = enviar_whatsapp(self.lider, 'Olá, tudo bem?')
        url = urlopen.call_args.args[0]
        self.assertTrue(url.startswith('https://api.callmebot.com/whatsapp.php?phone=61912345678&'))
        self.assertIn('text=Ol%C3%A1%2C%20tudo%20bem%3F', url)
        self.assertIn('apikey=chave123', url)
        self.assertEqual((sucesso, detalhe), (True, 'WhatsApp enviado para 61912345678. Resposta: Message queued'))

    def test_sem_celular_ou_sem_chave_nao_chama_a_api(self):
        from unittest import mock

        from projetos.notificacoes import enviar_whatsapp

        with mock.patch('projetos.notificacoes.urlopen') as urlopen:
            self.lider.whatsapp_apikey = ''
            self.assertEqual(enviar_whatsapp(self.lider, 'x'),
                             (False, 'Pesquisador sem apikey do WhatsApp (CallMeBot) configurada.'))
            self.lider.celular = ''
            self.assertEqual(enviar_whatsapp(self.lider, 'x'), (False, 'Pesquisador sem celular cadastrado.'))
        urlopen.assert_not_called()

    def test_falha_de_rede(self):
        from unittest import mock
        from urllib.error import URLError

        from projetos.notificacoes import enviar_whatsapp

        with mock.patch('projetos.notificacoes.urlopen', side_effect=URLError('sem rede')), \
                self.assertLogs('projetos.notificacoes', 'ERROR'):
            sucesso, detalhe = enviar_whatsapp(self.lider, 'x')
        self.assertFalse(sucesso)
        self.assertIn('sem rede', detalhe)

    @unittest.expectedFailure
    def test_tempo_esgotado_na_leitura_vira_falha(self):
        """Só URLError é tratado. Se a API demora a responder depois de conectar, a leitura
        levanta TimeoutError, que escapa e interrompe o comando enviar_avisos no meio."""
        from unittest import mock

        from projetos.notificacoes import enviar_whatsapp

        resposta = _resposta_falsa()
        resposta.__enter__.return_value.read.side_effect = TimeoutError('timed out')
        with mock.patch('projetos.notificacoes.urlopen', return_value=resposta):
            self.assertFalse(enviar_whatsapp(self.lider, 'x')[0])


class AvisoParaLiderTests(NotificacoesBase):
    def test_um_registro_por_canal_preferido(self):
        from unittest import mock

        from projetos.models import AvisoEnviado
        from projetos.notificacoes import enviar_aviso_para_lider

        self.assertEqual(enviar_aviso_para_lider(self.projeto), [])  # sem preferência

        self.preferir(email=True, celular=True)
        with mock.patch('projetos.notificacoes.urlopen', return_value=_resposta_falsa()):
            registros = enviar_aviso_para_lider(self.projeto)
        self.assertEqual([(r.canal, r.destino, r.sucesso) for r in registros],
                         [('email', 'lider@exemplo.org', True), ('whatsapp', '(61) 91234-5678', True)])
        self.assertEqual(AvisoEnviado.objects.count(), 2)
        self.assertIn('Lia Reis', registros[0].mensagem)

    def test_projeto_sem_lider(self):
        from projetos.notificacoes import enviar_aviso_para_lider
        self.assertEqual(enviar_aviso_para_lider(Projeto.objects.create(sig_id_projeto='N-9', titulo='X')), [])


class CobrancaEmailTests(NotificacoesBase):
    def test_texto_padrao_editado_e_tipo_invalido(self):
        from django.core import mail

        from projetos.models import AvisoEnviado
        from projetos.notificacoes import enviar_cobranca_email, montar_cobranca_email

        config = ConfiguracaoAlertas.carregar()
        pesquisador, assunto, _ = montar_cobranca_email(self.projeto, 'relatorio')
        self.assertEqual((pesquisador, assunto), (self.lider, config.assunto_relatorio))
        self.assertEqual(montar_cobranca_email(self.projeto, 'outro'), (self.lider, '', ''))

        self.assertEqual(enviar_cobranca_email(self.projeto, 'outro'), (False, 'Tipo de alerta inválido.'))
        self.assertEqual(len(mail.outbox), 0)

        self.assertTrue(enviar_cobranca_email(self.projeto, 'cep')[0])
        self.assertEqual(mail.outbox[0].subject, config.assunto_cep)
        enviar_cobranca_email(self.projeto, 'cep', assunto='Editado', mensagem='Texto editado')
        self.assertEqual((mail.outbox[1].subject, mail.outbox[1].body), ('Editado', 'Texto editado'))
        self.assertEqual(AvisoEnviado.objects.filter(projeto=self.projeto, canal='email').count(), 2)


class AvisoNisTests(NotificacoesBase):
    def setUp(self):
        super().setUp()
        Projeto.objects.filter(pk='N-1').update(desenvolvimento_tecnologico='sim', enviar_nis='sim', apelido='ENE')
        self.projeto.refresh_from_db()
        config = ConfiguracaoAlertas.carregar()
        config.email_nis = 'nis@exemplo.org'
        config.save()

    def test_texto(self):
        from projetos.notificacoes import _texto_aviso_nis
        assunto, corpo = _texto_aviso_nis(self.projeto)
        self.assertEqual(assunto, 'ELO: projeto N-1 para avaliação do NIS')
        for linha in ('SIG: N-1', 'Apelido: ENE', 'Pesquisador principal: Lia Reis',
                      'E-mail do pesquisador principal: lider@exemplo.org', 'Data de entrada no SIG: -'):
            self.assertIn(linha, corpo)

    def test_envio_reenvio_e_falha(self):
        from unittest import mock

        from projetos.models import EventoProjeto
        from projetos.notificacoes import enviar_aviso_nis, notificar_nis_se_preciso

        self.assertTrue(notificar_nis_se_preciso(self.projeto)[0])
        self.assertIsNotNone(self.projeto.nis_enviado_em)
        self.assertIsNone(notificar_nis_se_preciso(self.projeto))  # só uma vez

        enviar_aviso_nis(self.projeto)
        self.assertEqual(list(EventoProjeto.objects.filter(tipo='nis').values_list('descricao', flat=True)
                              .order_by('pk')),
                         ['Aviso enviado ao NIS (nis@exemplo.org).', 'Aviso reenviado ao NIS (nis@exemplo.org).'])

        enviado_em = self.projeto.nis_enviado_em
        with mock.patch('projetos.notificacoes.send_mail', side_effect=OSError('fora')), \
                self.assertLogs('projetos.notificacoes', 'ERROR'):
            self.assertEqual(enviar_aviso_nis(self.projeto), (False, 'Erro ao enviar o aviso ao NIS: fora'))
        self.projeto.refresh_from_db()
        self.assertEqual(self.projeto.nis_enviado_em, enviado_em)

    def test_so_quando_marcado_e_com_desenvolvimento_tecnologico(self):
        from projetos.notificacoes import notificar_nis_se_preciso
        self.projeto.enviar_nis = 'nao'
        self.assertIsNone(notificar_nis_se_preciso(self.projeto))
        self.projeto.enviar_nis, self.projeto.desenvolvimento_tecnologico = 'sim', 'nao'
        self.assertIsNone(notificar_nis_se_preciso(self.projeto))


class EnviarAvisosComandoTests(NotificacoesBase):
    def rodar(self, *args):
        from io import StringIO

        from django.core.management import call_command

        saida = StringIO()
        call_command('enviar_avisos', *args, stdout=saida)
        return saida.getvalue()

    def avisos(self):
        from projetos.models import AvisoEnviado
        return AvisoEnviado.objects.count()

    def test_respeita_o_intervalo_e_o_force(self):
        self.preferir(email=True)
        Projeto.objects.create(sig_id_projeto='N-2', titulo='Sem líder')
        self.assertIn('Projetos com aviso: 1 | Envios com sucesso: 1 | Falhas: 0.', self.rodar())
        self.assertIn('Projetos com aviso: 0', self.rodar())  # dentro do intervalo
        self.assertEqual(self.avisos(), 1)
        self.assertIn('Projetos com aviso: 1', self.rodar('--force'))
        self.assertEqual(self.avisos(), 2)

    def test_desativado(self):
        from projetos.models import ConfiguracaoAviso
        self.preferir(email=True)
        config = ConfiguracaoAviso.carregar()
        config.ativo = False
        config.save()
        self.assertIn('Envio de avisos desativado na configuração.', self.rodar())
        self.assertEqual(self.avisos(), 0)
        self.rodar('--force')
        self.assertEqual(self.avisos(), 1)

    def test_filtra_projeto_e_avisa_lider_sem_preferencia(self):
        self.assertIn('N-1: líder sem preferência de comunicação definida.', self.rodar())
        self.preferir(email=True)
        self.assertIn('Projetos com aviso: 0', self.rodar('--projeto', 'OUTRO'))
        self.assertIn('[OK] N-1', self.rodar('--projeto', 'N-1'))

    def test_falha_de_um_canal_e_contada(self):
        from unittest import mock
        from urllib.error import URLError
        self.preferir(email=True, celular=True)
        with mock.patch('projetos.notificacoes.urlopen', side_effect=URLError('sem rede')), \
                self.assertLogs('projetos.notificacoes', 'ERROR'):
            saida = self.rodar()
        self.assertIn('[FALHA] N-1', saida)
        self.assertIn('Envios com sucesso: 1 | Falhas: 1.', saida)


class FormulariosAcompanhamentoTests(TestCase):
    def test_produto_com_tipo_novo_e_situacao_so_para_admin(self):
        from projetos.forms import ProdutoForm
        from projetos.models import TipoProduto

        form = ProdutoForm(data={'novo_tipo': 'Patente de teste', 'titulo': 'Invenção'})
        self.assertNotIn('situacao', form.fields)
        self.assertTrue(form.is_valid(), form.errors)
        produto = form.save(commit=False)
        self.assertEqual((produto.tipo_id, produto.situacao), ('Patente de teste', 'gerado'))
        self.assertTrue(TipoProduto.objects.filter(nome='Patente de teste').exists())

        form = ProdutoForm(data={'titulo': 'Sem tipo'}, admin=True)
        self.assertIn('tipo', form.errors)
        # Esperado pode ficar sem título; gerado não.
        self.assertTrue(ProdutoForm(data={'tipo': 'Patente de teste', 'situacao': 'esperado'}, admin=True).is_valid())
        self.assertIn('titulo', ProdutoForm(data={'tipo': 'Patente de teste', 'situacao': 'gerado'}, admin=True).errors)

    def test_lancamento_por_categoria(self):
        from projetos.forms import LancamentoForm
        base = {'data': '2026-04-01'}
        casos = {
            'recrutamento sem quantidade': ({'categoria': 'recrutamento'}, 'quantidade'),
            'valor ausente': ({'categoria': 'gru'}, 'valor'),
            'valor negativo': ({'categoria': 'gru', 'valor': '-1'}, 'valor'),
            'aquisição sem item': ({'categoria': 'aquisicao', 'valor': '10'}, 'item'),
        }
        for caso, (dados, campo) in casos.items():
            with self.subTest(caso=caso):
                self.assertIn(campo, LancamentoForm(data={**base, **dados}).errors)
        form = LancamentoForm(data={**base, 'categoria': 'gru', 'valor': '10', 'item': 'Descartado'})
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['item'], '')  # item só vale para aquisição

    def test_rotulo_do_pesquisador_na_busca(self):
        from django.contrib.auth.models import User

        from contas.models import Pesquisador
        from projetos.forms import _rotulo_pesquisador

        p = Pesquisador.objects.create(user=User.objects.create_user('ana', 'ana@exemplo.org', first_name='Ana'))
        self.assertEqual(_rotulo_pesquisador(p), 'Ana (ana@exemplo.org)')
        p.user.email, p.user.first_name = '', ''
        self.assertEqual(_rotulo_pesquisador(p), 'ana')


class ClassificacaoRegrasTests(SimpleTestCase):
    def test_detalhamento_novo_em_tipo_antigo_e_validacao(self):
        from projetos import classificacao as c
        self.assertEqual(c.converter('Graduação (IC, PIT, TC)', c.TCC), (c.GRADUACAO, c.TCC))
        self.assertTrue(c.detalhamento_valido(c.POS_GRADUACAO, c.MESTRADO))
        self.assertFalse(c.detalhamento_valido(c.GRADUACAO, c.MESTRADO))
        self.assertFalse(c.detalhamento_valido(c.CLINICA_PATROCINADA, 'Qualquer'))
        self.assertFalse(c.detalhamento_valido('Inexistente', c.TCC))


class HistoricoTextoTests(SimpleTestCase):
    def test_formata_cada_tipo_de_valor(self):
        from datetime import datetime
        from decimal import Decimal

        from projetos.historico import _texto
        casos = [(None, ''), ('', ''), (True, 'Sim'), (False, 'Não'), (date(2026, 3, 5), '05/03/2026'),
                 (datetime(2026, 3, 5, 14, 7), '05/03/2026 14:07'), (Decimal('1234567.5'), '1.234.567,50'),
                 (0, '0'), ('texto', 'texto')]
        for valor, esperado in casos:
            with self.subTest(valor=valor):
                self.assertEqual(_texto(valor), esperado)
