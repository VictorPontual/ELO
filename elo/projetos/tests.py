from datetime import date

from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .alertas import (
    ANUAL, FINAL, PARCIAL, calcular_alertas, nao_envolve_humanos, relatorios_previstos,
    situacao_relatorios,
)
from .models import ClassificacaoInstitucional, ConfiguracaoAlertas, EntregaRelatorio, Projeto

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
        from .models import Envolve, Unidade
        from .views import _garantir_especialidades_iniciais, _garantir_unidades_iniciais

        projeto = Projeto.objects.create(sig_id_projeto='U-1', titulo='Com unidade da planilha')
        unidade = Unidade.objects.create(nome_unidade='Unidade só da planilha')
        Envolve.objects.create(projeto=projeto, unidade=unidade)
        _garantir_unidades_iniciais()
        _garantir_especialidades_iniciais()
        self.assertTrue(Envolve.objects.filter(projeto=projeto, unidade=unidade).exists())
        self.assertGreater(Unidade.objects.count(), 1)
