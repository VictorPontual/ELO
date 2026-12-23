from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from contas.models import Pesquisador
from contas.views import PesquisadorEditForm, PesquisadorForm, orcid_valido


class OrcidTests(SimpleTestCase):
    def test_digito_verificador(self):
        self.assertTrue(orcid_valido('0000-0002-1825-0097'))
        self.assertTrue(orcid_valido('0000-0002-1694-233X'))
        self.assertFalse(orcid_valido('0000-0002-1825-0098'))


class FormularioPesquisadorTests(TestCase):
    def _dados(self, **extra):
        dados = {'nome': 'Bia Souza', 'email': 'bia@exemplo.org', 'vinculo': 'Residente do HUB',
                 'orcid': '0000-0002-1825-0097'}
        dados.update(extra)
        return dados

    def test_cadastro_grava_vinculo_e_orcid(self):
        form = PesquisadorForm(data=self._dados())
        self.assertTrue(form.is_valid(), form.errors)
        p = form.save()
        self.assertEqual(p.vinculo_id, 'Residente do HUB')
        self.assertTrue(p.vinculo.conta_como_membro_hu)
        self.assertEqual(p.orcid, '0000-0002-1825-0097')

    def test_orcid_opcional_normalizado_e_validado(self):
        self.assertTrue(PesquisadorForm(data=self._dados(orcid='')).is_valid())
        form = PesquisadorForm(data=self._dados(orcid='https://orcid.org/000000021825 0097'.replace(' ', '')))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['orcid'], '0000-0002-1825-0097')
        for ruim in ('0000-0002-1825-0098', '1234', '0000-0002-1825-009Y'):
            form = PesquisadorForm(data=self._dados(orcid=ruim))
            self.assertFalse(form.is_valid(), ruim)
            self.assertIn('orcid', form.errors)

    def test_vinculos_da_proposta_com_marcacao(self):
        from projetos.models import VinculoPesquisador
        PesquisadorForm()
        membros = set(VinculoPesquisador.objects.filter(conta_como_membro_hu=True)
                      .values_list('nome_vinculo', flat=True))
        self.assertEqual(membros, {
            'Servidor HUB', 'Docente da UnB com atuação no HU', 'Residente do HUB',
            'Profissional do HUB com outro vínculo'})
        self.assertEqual(VinculoPesquisador.objects.count(), 9)

    def test_edicao_troca_o_vinculo(self):
        p = PesquisadorForm(data=self._dados()).save()
        dados = self._dados(vinculo='Graduando', formacao='graduacao', orcid='')
        form = PesquisadorEditForm(data=dados, instance=p)
        self.assertTrue(form.is_valid(), form.errors)
        p = form.save()
        p.refresh_from_db()
        self.assertEqual((p.vinculo_id, p.orcid), ('Graduando', ''))


class TelasPesquisadorTests(TestCase):
    def test_paginas_mostram_vinculo_e_orcid(self):
        admin = User.objects.create_superuser('adm3', 'adm3@exemplo.org', 'x')
        self.client.force_login(admin)
        self.assertContains(self.client.get(reverse('cadastro')), 'name="orcid"')
        p = PesquisadorForm(data={'nome': 'Caio', 'email': 'caio@exemplo.org',
                                  'vinculo': 'Servidor HUB', 'orcid': ''}).save()
        self.assertContains(self.client.get(reverse('editar_pesquisador', args=[p.pk])), 'name="vinculo"')
        self.assertContains(self.client.get(reverse('lista_pesquisadores')), 'Servidor HUB')


# =====================================================================================
# Regras de acesso por página, middlewares e validações do formulário de pesquisador.
# =====================================================================================

class RegrasDeAcessoTests(TestCase):
    def test_niveis(self):
        from django.contrib.auth.models import AnonymousUser

        from contas import acesso
        from contas.models import AcessoPagina

        anonimo = AnonymousUser()
        self.assertEqual(acesso.nivel_do_usuario(anonimo, 'projetos'), 'nenhum')
        self.assertEqual(acesso.nivel_do_usuario(None, 'projetos'), 'nenhum')
        raiz = User.objects.create_superuser('raiz', 'raiz@exemplo.org', 'x')
        self.assertEqual(acesso.nivel_do_usuario(raiz, 'qualquer'), 'editar')

        staff = User.objects.create_user('staff', is_staff=True)
        self.assertIsNone(acesso.primeira_area_acessivel(staff))
        AcessoPagina.objects.create(user=staff, area='avisos', nivel='ver')
        AcessoPagina.objects.create(user=staff, area='ajustes', nivel='editar')
        self.assertTrue(acesso.pode_ver(staff, 'avisos'))
        self.assertFalse(acesso.pode_editar(staff, 'avisos'))
        self.assertTrue(acesso.pode_editar(staff, 'ajustes'))
        self.assertFalse(acesso.pode_ver(staff, 'projetos'))
        self.assertEqual(acesso.areas_visiveis(staff), {'avisos', 'ajustes'})
        # A primeira área acessível segue a ordem do menu (AREAS), não a de cadastro.
        self.assertEqual(acesso.primeira_area_acessivel(staff), 'gerenciar_avisos')

    def test_quando_exige_editar(self):
        from contas.acesso import requer_editar
        self.assertFalse(requer_editar('lista_projetos', 'GET'))
        self.assertFalse(requer_editar('lista_projetos', 'HEAD'))
        self.assertTrue(requer_editar('lista_projetos', 'POST'))
        self.assertTrue(requer_editar('lista_projetos', 'DELETE'))
        self.assertTrue(requer_editar('editar_projeto', 'GET'))  # tela de edição: até para abrir


class MiddlewaresTests(TestCase):
    def setUp(self):
        self.raiz = User.objects.create_superuser('raiz', 'raiz@exemplo.org', 'x')

    def test_ip_vem_do_proxy_quando_houver(self):
        from django.test import RequestFactory

        from contas.middleware import _obter_ip
        fabrica = RequestFactory()
        self.assertEqual(_obter_ip(fabrica.get('/', REMOTE_ADDR='10.0.0.1')), '10.0.0.1')
        self.assertEqual(_obter_ip(fabrica.get('/', REMOTE_ADDR='10.0.0.1',
                                               HTTP_X_FORWARDED_FOR='200.1.2.3, 10.0.0.9')), '200.1.2.3')

    def test_falha_na_auditoria_nao_quebra_a_requisicao(self):
        from unittest import mock

        from contas.models import RegistroAcao
        self.client.force_login(self.raiz)
        with mock.patch.object(RegistroAcao.objects, 'create', side_effect=RuntimeError('banco fora')):
            resposta = self.client.post(reverse('gerenciar_avisos'), {})
        self.assertEqual(resposta.status_code, 200)

    def test_sessao_sem_registro_e_adotada(self):
        from contas.models import SessaoAtiva
        self.client.force_login(self.raiz)
        SessaoAtiva.objects.all().delete()  # como um usuário logado antes do recurso existir
        self.client.get(reverse('lista_projetos'))
        self.assertEqual(SessaoAtiva.objects.get(user=self.raiz).session_key, self.client.session.session_key)

    def test_sessao_trocada_desloga_com_mensagem(self):
        """Se a sessão registrada for outra (ex.: sessões em cache em vez de banco), o
<<<<<<< HEAD
        SessaoUnicaMiddleware desloga, manda para o login e avisa."""
=======
        SessaoUnicaMiddleware desloga e avisa. Hoje dá erro 500 pelo mesmo motivo da conta
        sem is_staff: messages.error() antes do MessageMiddleware (ver docs/desenvolvimento/testes.md)."""
>>>>>>> origin/dev
        from contas.models import SessaoAtiva
        from tests.apoio import mensagens
        self.client.force_login(self.raiz)
        SessaoAtiva.objects.filter(user=self.raiz).update(session_key='outra-sessao')
        resposta = self.client.get(reverse('lista_projetos'))
        self.assertRedirects(resposta, reverse('login'), fetch_redirect_response=False)
        self.assertIn('Sua sessão foi encerrada porque esta conta foi acessada em outro dispositivo.',
                      mensagens(resposta))


class ValidacoesPesquisadorTests(TestCase):
    def dados(self, **extra):
        return {'nome': 'Bia Souza', 'email': 'bia@exemplo.org', 'vinculo': 'Servidor HUB', 'orcid': '', **extra}

    def test_usuario_tecnico_com_nome_unico(self):
        User.objects.create_user('bia')
        p1 = PesquisadorForm(data=self.dados()).save()
        p2 = PesquisadorForm(data=self.dados(email='bia@outro.org')).save()
        self.assertEqual((p1.user.username, p2.user.username), ('bia_1', 'bia_2'))

    def test_edicao_valida_ddd_celular_e_email(self):
        PesquisadorForm(data=self.dados(email='outra@exemplo.org')).save()
        p = PesquisadorForm(data=self.dados()).save()
        base = self.dados(formacao='graduacao')
        casos = {
            'ddd com letra': ({'ddd': '6a', 'celular': '91234-5678'}, 'ddd'),
            'ddd sem celular': ({'ddd': '61'}, 'celular'),
            'e-mail de outro pesquisador': ({'email': 'OUTRA@exemplo.org'}, 'email'),
        }
        for caso, (extra, campo) in casos.items():
            with self.subTest(caso=caso):
                self.assertIn(campo, PesquisadorEditForm(data={**base, **extra}, instance=p).errors)

        form = PesquisadorEditForm(data={**base, 'ddd': '61', 'celular': '91234-5678'}, instance=p)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save().celular, '(61) 91234-5678')
        # O próprio e-mail não conta como repetido.
        self.assertTrue(PesquisadorEditForm(data=base, instance=p).is_valid())
