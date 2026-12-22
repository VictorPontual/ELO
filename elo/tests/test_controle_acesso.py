"""Login e controle de acesso em todas as rotas do sistema.

Usa o catálogo de tests/apoio.py: cada rota é testada para o visitante sem login, a conta
sem is_staff, a conta administrativa sem acesso, com acesso "ver" e o superusuário.
"""
import unittest

from django.test import TestCase
from django.urls import reverse

from contas import acesso
from projetos.models import Envolve, ParceriaHospital, Participacao

from .apoio import (
    CATALOGO, REMOCOES_POR_GET, ROTAS_LIVRES, SENHA, criar_comum, criar_staff, criar_superusuario,
    esta_logado, mensagens, sem_log_de_erro, montar_cenario, nomes_de_rotas_do_projeto,
)

LOGIN = '/contas/'


class CatalogoTests(TestCase):
    def test_toda_rota_do_sistema_esta_no_catalogo(self):
        """Rota nova sem entrada no catálogo fica fora dos testes de acesso."""
        self.assertEqual(nomes_de_rotas_do_projeto(), set(CATALOGO))

    def test_toda_rota_tem_area_de_acesso_ou_e_livre_de_proposito(self):
        """contas/acesso.py pede para mapear toda página nova em URL_AREA."""
        sem_area = {n for n in CATALOGO if n not in acesso.URL_AREA}
        self.assertEqual(sem_area, ROTAS_LIVRES)


class AcessoBase(TestCase):
    def setUp(self):
        self.c = montar_cenario()

    def url(self, nome):
        args, _ = CATALOGO[nome]
        return reverse(nome, args=args(self.c))


class VisitanteSemLoginTests(AcessoBase):
    def test_toda_rota_termina_no_login(self):
        """Algumas passam antes por outra página (o cadastro de pesquisador vai para
        /projetos/, que manda para o login); o destino final é sempre o login."""
        for nome in CATALOGO:
            if nome in ('login', 'logout'):
                continue
            for metodo in ('get', 'post'):
                with self.subTest(rota=nome, metodo=metodo):
                    resposta = getattr(self.client, metodo)(self.url(nome), follow=True)
                    self.assertEqual(resposta.request['PATH_INFO'], LOGIN)
                    self.assertEqual(resposta.status_code, 200)

    def test_logout_so_aceita_post(self):
        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)
        self.assertRedirects(self.client.post(reverse('logout')), reverse('login'),
                             fetch_redirect_response=False)

    def test_login_abre(self):
        self.assertEqual(self.client.get(reverse('login')).status_code, 200)

    def test_nada_e_apagado_sem_login(self):
        for nome in REMOCOES_POR_GET:
            self.client.get(self.url(nome))
            self.client.post(self.url(nome))
        self.assertTrue(Participacao.objects.filter(pk=self.c.participacao.pk).exists())
        self.assertTrue(Envolve.objects.filter(pk=self.c.envolve.pk).exists())
        self.assertTrue(ParceriaHospital.objects.filter(pk=self.c.parceria.pk).exists())


class ContaSemStaffTests(AcessoBase):
    """Conta sem is_staff logada (ex.: perdeu o is_staff com a sessão aberta).

    O AdminOnlyAccessMiddleware deveria deslogar e mandar para o login, mas chama
    messages.error() antes de o MessageMiddleware rodar (ele vem depois na lista
    MIDDLEWARE de elo/settings.py) e a página dá erro 500. Teste com expectedFailure:
    passa a valer quando o MessageMiddleware subir para antes dos middlewares de contas.
    """

    @unittest.expectedFailure
    def test_toda_rota_desloga_e_manda_para_o_login(self):
        usuario = criar_comum()
        self.client.raise_request_exception = False
        for nome in CATALOGO:
            if nome in ('login', 'logout'):
                continue
            self.client.force_login(usuario)
            with sem_log_de_erro():
                resposta = self.client.get(self.url(nome))
            self.assertRedirects(resposta, reverse('login'), fetch_redirect_response=False)
            self.assertFalse(esta_logado(self.client))

    def test_hoje_da_erro_500(self):
        """Comportamento atual, para o bug não passar despercebido se mudar de forma."""
        self.client.raise_request_exception = False
        self.client.force_login(criar_comum())
        with self.assertLogs('django.request', 'ERROR'):
            resposta = self.client.get(reverse('lista_projetos'))
        self.assertEqual(resposta.status_code, 500)

    def test_login_recusa_conta_sem_staff(self):
        from django.test import override_settings
        criar_comum('semstaff')
        with override_settings(AUTHENTICATION_BACKENDS=['django.contrib.auth.backends.ModelBackend']):
            resposta = self.client.post(reverse('login'), {'username': 'semstaff', 'password': SENHA})
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, 'Acesso permitido apenas para contas administrativas.')
        self.assertFalse(esta_logado(self.client))


class StaffSemAcessoTests(AcessoBase):
    """Conta administrativa sem nenhuma área liberada é deslogada nas rotas controladas."""

    def test_rotas_controladas_deslogam(self):
        usuario = criar_staff()
        for nome in acesso.URL_AREA:
            with self.subTest(rota=nome):
                self.client.force_login(usuario)
                resposta = self.client.get(self.url(nome))
                self.assertRedirects(resposta, reverse('login'), fetch_redirect_response=False)
                self.assertFalse(esta_logado(self.client))
                self.assertIn('Sua conta não tem acesso a nenhuma página. Contate o administrador.',
                              mensagens(resposta))

    def test_sem_a_area_vai_para_a_primeira_area_liberada(self):
        from contas.models import AcessoPagina
        usuario = criar_staff()
        AcessoPagina.objects.create(user=usuario, area=acesso.AREA_DASHBOARD, nivel=acesso.NIVEL_VER)
        self.client.force_login(usuario)
        resposta = self.client.get(reverse('lista_projetos'))
        self.assertRedirects(resposta, reverse('dashboard'), fetch_redirect_response=False)
        self.assertIn('Você não tem acesso a esta página.', mensagens(resposta))


class StaffSoVerTests(AcessoBase):
    """Com nível "ver" em todas as áreas: lê as telas, mas não abre edição nem grava."""

    TELAS_SO_DO_SUPERUSUARIO = {'registro_acoes', 'gerenciar_acessos'}

    def setUp(self):
        super().setUp()
        self.usuario = criar_staff(nivel=acesso.NIVEL_VER)
        self.client.force_login(self.usuario)

    def test_telas_de_leitura_abrem(self):
        for nome, (_, esperado) in CATALOGO.items():
            if (esperado != 200 or nome in acesso.URLS_SEMPRE_EDITAR
                    or nome in self.TELAS_SO_DO_SUPERUSUARIO or nome == 'login'):
                continue
            with self.subTest(rota=nome):
                self.assertEqual(self.client.get(self.url(nome)).status_code, 200)

    def test_telas_de_edicao_nao_abrem(self):
        for nome in acesso.URLS_SEMPRE_EDITAR:
            with self.subTest(rota=nome):
                resposta = self.client.get(self.url(nome))
                self.assertEqual(resposta.status_code, 302)
                self.assertIn('Você tem acesso apenas de visualização nesta página.', mensagens(resposta))

    def test_nenhum_post_passa(self):
        for nome in acesso.URL_AREA:
            with self.subTest(rota=nome):
                resposta = self.client.post(self.url(nome))
                self.assertEqual(resposta.status_code, 302)
                self.assertIn('Você tem acesso apenas de visualização nesta página.', mensagens(resposta))
        self.assertTrue(Participacao.objects.filter(pk=self.c.participacao.pk).exists())

    def test_registro_de_acoes_liberado_para_ver_ainda_exige_superusuario(self):
        """A tela de acessos permite dar "ver" no Registro de Ações a uma conta comum, mas
        a view só aceita superusuário e manda para o login. Comportamento atual, registrado
        para decidir se é o desejado (ver docs/desenvolvimento/testes.md)."""
        resposta = self.client.get(reverse('registro_acoes'))
        self.assertEqual(resposta.status_code, 302)
        self.assertTrue(resposta['Location'].startswith(LOGIN))


class SuperusuarioTests(AcessoBase):
    def test_get_em_toda_rota(self):
        self.client.force_login(criar_superusuario())
        for nome, (_, esperado) in CATALOGO.items():
            if esperado is None:
                continue
            with self.subTest(rota=nome):
                self.assertEqual(self.client.get(self.url(nome)).status_code, esperado)


class RemocaoPorGetTests(AcessoBase):
    """remover_pesquisador, remover_unidade e remover_hospital não têm @require_POST.

    As telas usam formulário POST, mas um simples GET (abrir o link) também apaga, e o
    controle de acesso só bloqueia escrita em POST: quem tem só "ver" consegue apagar.
    Estes testes descrevem o comportamento correto e falham hoje (expectedFailure).
    Quando as views receberem @require_POST, eles passam e o decorador deve ser tirado.
    """

    def _get_nao_apaga(self, usuario):
        self.client.force_login(usuario)
        for nome in REMOCOES_POR_GET:
            self.client.get(self.url(nome))
        self.assertTrue(Participacao.objects.filter(pk=self.c.participacao.pk).exists())
        self.assertTrue(Envolve.objects.filter(pk=self.c.envolve.pk).exists())
        self.assertTrue(ParceriaHospital.objects.filter(pk=self.c.parceria.pk).exists())

    @unittest.expectedFailure
    def test_get_nao_apaga(self):
        self._get_nao_apaga(criar_superusuario())

    @unittest.expectedFailure
    def test_conta_so_ver_nao_apaga_por_get(self):
        self._get_nao_apaga(criar_staff(nivel=acesso.NIVEL_VER))

    def test_post_apaga(self):
        self.client.force_login(criar_staff(nivel=acesso.NIVEL_EDITAR))
        for nome in REMOCOES_POR_GET:
            with self.subTest(rota=nome):
                self.assertRedirects(self.client.post(self.url(nome)),
                                     reverse('editar_projeto', args=['P-1']), fetch_redirect_response=False)
        self.assertFalse(Participacao.objects.filter(pk=self.c.participacao.pk).exists())
        self.assertFalse(Envolve.objects.filter(pk=self.c.envolve.pk).exists())
        self.assertFalse(ParceriaHospital.objects.filter(pk=self.c.parceria.pk).exists())
