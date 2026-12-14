from datetime import date

from django.test import SimpleTestCase, TestCase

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
        tipo = TipoPesquisa.objects.get_or_create(nome_tipo='outros')[0]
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
        self.assertEqual(projeto.tipo_pesq, 'outros')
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
