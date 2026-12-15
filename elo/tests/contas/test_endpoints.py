"""Endpoints de contas: login, logout, sessão única, pesquisadores, registro de ações e acessos."""
from django.contrib.auth.models import User
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from contas import acesso
from contas.models import AcessoPagina, Pesquisador, RegistroAcao

from ..apoio import SENHA, criar_staff, criar_superusuario, esta_logado, mensagens

# O login de verdade passa pelo LDAP quando AUTH_LDAP_SERVER_URI está no ambiente;
# nos testes, usa sempre o banco.
SO_BANCO = override_settings(AUTHENTICATION_BACKENDS=['django.contrib.auth.backends.ModelBackend'])


@SO_BANCO
class LoginTests(TestCase):
    def setUp(self):
        self.usuario = criar_staff('maria', nivel=acesso.NIVEL_EDITAR)

    def entrar(self, client=None, senha=SENHA):
        return (client or self.client).post(reverse('login'), {'username': 'maria', 'password': senha})

    def test_login_valido_vai_para_os_projetos_e_fica_registrado(self):
        resposta = self.entrar()
        self.assertRedirects(resposta, reverse('lista_projetos'), fetch_redirect_response=False)
        self.assertTrue(esta_logado(self.client))
        self.assertTrue(RegistroAcao.objects.filter(username='maria', acao='Efetuou login').exists())

    def test_senha_errada(self):
        resposta = self.entrar(senha='errada')
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, 'Usuário ou senha incorretos.')
        self.assertFalse(esta_logado(self.client))

    def test_conta_inativa_nao_entra(self):
        """Pesquisadores cadastrados ganham conta técnica inativa: não fazem login."""
        self.usuario.is_active = False
        self.usuario.save()
        self.assertEqual(self.entrar().status_code, 200)
        self.assertFalse(esta_logado(self.client))

    def test_sessao_unica_derruba_o_primeiro_aparelho(self):
        primeiro, segundo = Client(), Client()
        self.entrar(primeiro)
        self.assertEqual(primeiro.get(reverse('lista_projetos')).status_code, 200)
        self.entrar(segundo)
        resposta = primeiro.get(reverse('lista_projetos'))
        self.assertTrue(resposta['Location'].startswith(reverse('login')))
        self.assertEqual(segundo.get(reverse('lista_projetos')).status_code, 200)

    def test_logout(self):
        self.entrar()
        resposta = self.client.post(reverse('logout'))
        self.assertRedirects(resposta, reverse('login'), fetch_redirect_response=False)
        self.assertFalse(esta_logado(self.client))


class HomeTests(TestCase):
    def test_sem_login_vai_para_o_login(self):
        self.assertRedirects(self.client.get('/'), reverse('login'), fetch_redirect_response=False)

    def test_com_login_vai_para_os_projetos(self):
        self.client.force_login(criar_superusuario())
        self.assertRedirects(self.client.get('/'), reverse('lista_projetos'), fetch_redirect_response=False)


class PesquisadoresTests(TestCase):
    def setUp(self):
        self.client.force_login(criar_staff('gestor', nivel=acesso.NIVEL_EDITAR))

    def dados(self, **extra):
        return {'nome': 'Bia Souza', 'email': 'bia@exemplo.org', 'vinculo': 'Servidor HUB',
                'orcid': '', 'ddd': '61', 'celular': '91234-5678', **extra}

    def test_cadastro_cria_pesquisador_com_conta_inativa(self):
        resposta = self.client.post(reverse('cadastro'), self.dados())
        self.assertRedirects(resposta, reverse('cadastro'), fetch_redirect_response=False)
        p = Pesquisador.objects.get(user__email='bia@exemplo.org')
        self.assertEqual((p.user.first_name, p.celular, p.vinculo_id), ('Bia Souza', '(61) 91234-5678', 'Servidor HUB'))
        self.assertFalse(p.user.is_active)
        self.assertFalse(p.user.has_usable_password())
        self.assertTrue(RegistroAcao.objects.filter(acao='Cadastrou um pesquisador').exists())

    def test_cadastro_recusa_email_repetido_e_dados_invalidos(self):
        self.client.post(reverse('cadastro'), self.dados())
        casos = {
            'e-mail repetido': self.dados(email='BIA@exemplo.org'),
            'sem nome': self.dados(nome=''),
            'ddd com 3 dígitos': self.dados(ddd='611'),
            'ddd sem celular': self.dados(celular=''),
        }
        for caso, dados in casos.items():
            with self.subTest(caso=caso):
                self.assertEqual(self.client.post(reverse('cadastro'), dados).status_code, 200)
        self.assertEqual(Pesquisador.objects.count(), 1)

    def test_lista_e_edicao(self):
        self.client.post(reverse('cadastro'), self.dados())
        p = Pesquisador.objects.get()
        self.assertContains(self.client.get(reverse('lista_pesquisadores')), 'Bia Souza')

        url = reverse('editar_pesquisador', args=[p.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        resposta = self.client.post(url, self.dados(nome='Bia S.', vinculo='Graduando', formacao='graduacao',
                                                    ddd='', celular=''))
        self.assertRedirects(resposta, reverse('lista_pesquisadores'), fetch_redirect_response=False)
        p.refresh_from_db()
        self.assertEqual((p.user.first_name, p.vinculo_id, p.celular), ('Bia S.', 'Graduando', None))

    def test_edicao_de_pesquisador_inexistente(self):
        self.assertEqual(self.client.get(reverse('editar_pesquisador', args=[999])).status_code, 404)


class RegistroAcoesTests(TestCase):
    def test_lista_e_filtra_por_usuario(self):
        self.client.force_login(criar_superusuario('raiz'))
        RegistroAcao.objects.create(username='ana', acao='Editou um projeto', metodo='POST')
        RegistroAcao.objects.create(username='bruno', acao='Cadastrou um projeto', metodo='POST')
        resposta = self.client.get(reverse('registro_acoes'), {'usuario': 'an'})
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual([r.username for r in resposta.context['registros']], ['ana'])

    def test_post_de_qualquer_tela_fica_registrado_com_metodo_caminho_e_ip(self):
        self.client.force_login(criar_superusuario('raiz'))
        self.client.post(reverse('gerenciar_avisos'), {}, REMOTE_ADDR='10.0.0.7')
        registro = RegistroAcao.objects.get(username='raiz')
        self.assertEqual((registro.acao, registro.metodo, registro.caminho, registro.ip),
                         ('gerenciar_avisos', 'POST', reverse('gerenciar_avisos'), '10.0.0.7'))

    def test_get_nao_e_registrado(self):
        self.client.force_login(criar_superusuario('raiz'))
        self.client.get(reverse('lista_projetos'))
        self.assertFalse(RegistroAcao.objects.exists())


class GerenciarAcessosTests(TestCase):
    def setUp(self):
        self.raiz = criar_superusuario('raiz')
        self.gestor = criar_staff('gestor')
        self.client.force_login(self.raiz)

    def nivel(self, area):
        registro = AcessoPagina.objects.filter(user=self.gestor, area=area).first()
        return registro.nivel if registro else acesso.NIVEL_NENHUM

    def test_lista_so_contas_administrativas_comuns(self):
        User.objects.create_user('semstaff', password=SENHA)
        resposta = self.client.get(reverse('gerenciar_acessos'))
        self.assertEqual([linha['usuario'].username for linha in resposta.context['linhas']], ['gestor'])

    def test_salvar_niveis(self):
        campo = f'nivel_{self.gestor.pk}_'
        resposta = self.client.post(reverse('gerenciar_acessos'), {
            campo + 'projetos': 'editar',
            campo + 'dashboard': 'editar',   # área só de leitura: vira "ver"
            campo + 'avisos': 'tudo',        # valor inválido: vira "nenhum"
            campo + 'ajustes': 'ver',
        })
        self.assertRedirects(resposta, reverse('gerenciar_acessos'), fetch_redirect_response=False)
        self.assertIn('Acessos atualizados com sucesso.', mensagens(resposta))
        self.assertEqual(
            [self.nivel(a) for a in ('projetos', 'dashboard', 'avisos', 'ajustes', 'pesquisadores')],
            ['editar', 'ver', 'nenhum', 'ver', 'nenhum'])

    def test_tirar_o_acesso_apaga_o_registro(self):
        AcessoPagina.objects.create(user=self.gestor, area='projetos', nivel='editar')
        self.client.post(reverse('gerenciar_acessos'), {f'nivel_{self.gestor.pk}_projetos': 'nenhum'})
        self.assertFalse(AcessoPagina.objects.filter(user=self.gestor).exists())

    def test_so_o_superusuario_abre(self):
        self.client.force_login(criar_staff('outro', nivel=acesso.NIVEL_EDITAR))
        resposta = self.client.get(reverse('gerenciar_acessos'))
        self.assertTrue(resposta['Location'].startswith(reverse('login')))
