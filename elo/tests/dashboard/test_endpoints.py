"""Endpoints do dashboard: as cinco telas, os filtros por querystring e os retratos.

Os testes de cálculo dos indicadores estão em test_unitarios.py.
"""
from datetime import date

from django.test import TestCase
from django.urls import reverse

from contas import acesso
from dashboard.models import Retrato
from projetos.models import Projeto

from ..apoio import criar_staff

TELAS = ('dashboard', 'dashboard_mais', 'dashboard_tempo', 'dashboard_financeiro', 'dashboard_relatorios')


class DashboardBase(TestCase):
    def setUp(self):
        Projeto.objects.create(sig_id_projeto='D-1', titulo='Estudo A', tipo_pesq='Observacional',
                               data_aprovacao_inst=date(2025, 3, 10))
        Projeto.objects.create(sig_id_projeto='D-2', titulo='Estudo B', tipo_pesq='Experimental',
                               data_aprovacao_inst=date(2026, 5, 20))
        # O dashboard é área só de leitura: "ver" basta.
        self.client.force_login(criar_staff('leitor', nivel=acesso.NIVEL_VER))


class TelasTests(DashboardBase):
    def test_todas_abrem_para_quem_so_ve(self):
        for nome in TELAS:
            with self.subTest(tela=nome):
                self.assertEqual(self.client.get(reverse(nome)).status_code, 200)

    def test_parametros_invalidos_nao_quebram(self):
        lixo = [{'ano': 'abc'}, {'ano': '1900'}, {'tipo': 'Inexistente'}, {'retrato': 'abc'},
                {'retrato': '999'}, {'ano': '', 'tipo': '', 'retrato': ''}]
        for nome in TELAS:
            for params in lixo:
                with self.subTest(tela=nome, params=params):
                    self.assertEqual(self.client.get(reverse(nome), params).status_code, 200)

    def test_post_nao_e_aceito(self):
        """Conta só de leitura é barrada em qualquer POST no dashboard."""
        for nome in TELAS:
            with self.subTest(tela=nome):
                self.assertEqual(self.client.post(reverse(nome)).status_code, 302)


class FiltrosTests(DashboardBase):
    def test_ano(self):
        resposta = self.client.get(reverse('dashboard'))
        self.assertEqual(resposta.context['anos_disponiveis'][0], 2026)
        self.assertEqual(resposta.context['ano_selecionado'], 2026)
        self.assertEqual(self.client.get(reverse('dashboard'), {'ano': '2025'}).context['ano_selecionado'], 2025)
        # Ano sem aprovação volta para o mais recente.
        self.assertEqual(self.client.get(reverse('dashboard'), {'ano': '1990'}).context['ano_selecionado'], 2026)

    def test_tipo(self):
        for nome in ('dashboard_tempo', 'dashboard_financeiro'):  # só estas têm o filtro
            with self.subTest(tela=nome):
                resposta = self.client.get(reverse(nome), {'tipo': 'Experimental'})
                self.assertEqual(resposta.context['tipo_selecionado'], 'Experimental')
                self.assertEqual(set(resposta.context['tipos']), {'Observacional', 'Experimental'})


class RetratosTests(DashboardBase):
    def test_retrato_so_e_gravado_quando_os_dados_mudam(self):
        self.client.get(reverse('dashboard'))
        self.client.get(reverse('dashboard_mais'))
        self.assertEqual(Retrato.objects.count(), 1)
        Projeto.objects.create(sig_id_projeto='D-3', titulo='Estudo C')
        self.client.get(reverse('dashboard'))
        self.assertEqual(Retrato.objects.count(), 2)

    def test_ver_um_retrato_antigo(self):
        self.client.get(reverse('dashboard'))
        antigo = Retrato.objects.get()
        Projeto.objects.create(sig_id_projeto='D-3', titulo='Estudo C')
        self.client.get(reverse('dashboard'))

        for nome in TELAS:
            with self.subTest(tela=nome):
                resposta = self.client.get(reverse(nome), {'retrato': antigo.pk})
                self.assertFalse(resposta.context['retrato_atual'])
                self.assertEqual(resposta.context['retrato'].pk, antigo.pk)
                self.assertEqual(resposta.context['retrato_qs'], f'retrato={antigo.pk}')

    def test_pedir_o_ultimo_retrato_e_o_mesmo_que_o_atual(self):
        self.client.get(reverse('dashboard'))
        ultimo = Retrato.objects.get()
        resposta = self.client.get(reverse('dashboard'), {'retrato': ultimo.pk})
        self.assertTrue(resposta.context['retrato_atual'])
        self.assertEqual(resposta.context['retrato_qs'], '')
