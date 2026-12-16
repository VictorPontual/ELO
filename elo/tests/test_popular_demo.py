"""Gerador de dados fictícios da demo (scripts/popular_demo.py). Só existe na branch demo.

Cobre as proteções de destino e os dados gerados. A parte que apaga e recria as
tabelas usa SQL do Postgres e não roda aqui (os testes usam SQLite).
"""
import contextlib
import importlib.util
import io
import os
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from django.contrib.auth.models import User
from django.db.models import Count, F
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from contas.models import Pesquisador
from projetos.alertas import calcular_alertas
from projetos.models import (
    EntregaRelatorio, EventoProjeto, LancamentoFinanceiro, PendenciaPesquisador, ProdutoCientifico,
    Projeto, ProrrogacaoColeta,
)

_CAMINHO = Path(__file__).resolve().parents[2] / 'scripts' / 'popular_demo.py'
_spec = importlib.util.spec_from_file_location('popular_demo', _CAMINHO)
popular_demo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(popular_demo)


class DestinoTests(SimpleTestCase):
    def conferir(self, url, permitir_host=''):
        with mock.patch.dict(os.environ, {'DATABASE_URL': url}):
            return popular_demo.conferir_destino(SimpleNamespace(permitir_host=permitir_host))

    def test_recusa_destinos_que_nao_sao_a_demo(self):
        for url in (
            '',
            'postgresql://u:segredo@10.0.0.5:5432/elo',
            'postgresql://u:segredo@x.supabase.com.outro.example:5432/postgres',
            'postgresql://u:segredo@x.pooler.supabase.com:6543/postgres',
        ):
            with self.subTest(url=url), self.assertRaises(SystemExit):
                self.conferir(url)

    def test_aceita_o_session_pooler_e_nao_mostra_a_senha(self):
        destino = self.conferir('postgresql://postgres.ref:segredo@x.pooler.supabase.com:5432/postgres')
        self.assertIn('x.pooler.supabase.com:5432', destino)
        self.assertNotIn('segredo', destino)


class DadosFicticiosTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        with contextlib.redirect_stdout(io.StringIO()):
            cls.gerador = popular_demo.Gerador(120, 'demo', 'senha-de-teste-123')
            cls.gerador.gerar()
        cls.hoje = cls.gerador.hoje

    def test_volume_e_identificacao(self):
        self.assertEqual(Projeto.objects.count(), 120)
        self.assertEqual(Projeto.objects.filter(sig_id_projeto__startswith='DEMO-').count(), 120)
        self.assertEqual(Projeto.objects.values('titulo').distinct().count(), 120)
        self.assertEqual(Pesquisador.objects.count(), 80)
        self.assertFalse(User.objects.exclude(email__endswith='@elo.example').exists())

    def test_so_o_usuario_da_demo_consegue_entrar(self):
        com_senha = [u.username for u in User.objects.all() if u.has_usable_password()]
        self.assertEqual(com_senha, ['demo'])
        self.assertTrue(self.client.login(username='demo', password='senha-de-teste-123'))

    def test_campos_validos(self):
        for modelo in (Projeto, Pesquisador, EntregaRelatorio, LancamentoFinanceiro, PendenciaPesquisador,
                       ProdutoCientifico, ProrrogacaoColeta):
            for obj in modelo.objects.all():
                with self.subTest(modelo=modelo.__name__, pk=obj.pk):
                    obj.full_clean()

    def test_datas_coerentes(self):
        p = Projeto.objects
        for campo in ('data_ent_sig', 'data_lib_analise', 'data_aprovacao_inst', 'data_parecer_cep',
                      'data_assinatura_instrumento'):
            self.assertFalse(p.filter(**{f'{campo}__gt': self.hoje}).exists(), campo)
        for antes, depois in (
            ('data_ent_sig', 'data_lib_analise'), ('data_lib_analise', 'data_aprovacao_inst'),
            ('data_aprovacao_inst', 'data_parecer_cep'), ('data_parecer_cep', 'inicio_coleta'),
            ('inicio_coleta', 'fim_coleta'),
        ):
            self.assertFalse(p.filter(**{f'{antes}__gt': F(depois)}).exists(), (antes, depois))
        self.assertFalse(PendenciaPesquisador.objects.filter(retornou_em__lt=F('enviado_em')).exists())
        self.assertFalse(EntregaRelatorio.objects.filter(data_entrega__gt=self.hoje).exists())

    def test_recrutamento_nao_passa_do_previsto(self):
        for p in Projeto.objects.prefetch_related('lancamentos'):
            incluidos = sum(l.quantidade or 0 for l in p.lancamentos.all())
            self.assertLessEqual(incluidos, p.n_participantes_previsto or 0, p.pk)

    def test_ha_dados_para_todas_as_partes_da_demo(self):
        for modelo in (EntregaRelatorio, LancamentoFinanceiro, PendenciaPesquisador, ProrrogacaoColeta, EventoProjeto):
            self.assertTrue(modelo.objects.exists(), modelo.__name__)
        self.assertEqual(
            set(ProdutoCientifico.objects.values_list('situacao', flat=True)), {'esperado', 'gerado'})
        self.assertEqual({a['tipo'] for a in calcular_alertas(Projeto.objects.all())}, {'cep', 'relatorio'})
        self.assertGreater(EventoProjeto.objects.dates('em', 'year').count(), 1)

    def test_telas_abrem(self):
        self.client.force_login(User.objects.get(username='demo'))
        for nome in ('lista_projetos', 'cadastro_projeto', 'ajustes', 'produtos_esperados', 'gerenciar_avisos',
                     'lista_pesquisadores', 'registro_acoes', 'gerenciar_acessos', 'dashboard', 'dashboard_mais',
                     'dashboard_tempo', 'dashboard_financeiro', 'dashboard_relatorios'):
            with self.subTest(tela=nome):
                self.assertEqual(self.client.get(reverse(nome)).status_code, 200)
        movimentados = Projeto.objects.annotate(n=Count('eventos')).order_by('-n')[:5]
        for p in [*movimentados, Projeto.objects.order_by('-data_ent_sig').first()]:
            with self.subTest(projeto=p.pk):
                self.assertEqual(self.client.get(reverse('editar_projeto', args=[p.pk])).status_code, 200)
