"""Endpoints de projetos: lista, cadastro, edição, vínculos, avisos, ajustes, e-mails,
aba Acompanhamento e criação de opções por AJAX.

Os testes de regra que também passam por estas rotas (metodologia, fomento, NIS no cadastro,
histórico, entregas de relatório) estão em test_unitarios.py.
"""
import unittest
from datetime import date

from django.core import mail
from django.test import TestCase
from django.urls import reverse

from contas import acesso
from contas.models import Pesquisador
from projetos import classificacao
from projetos.forms import ConfiguracaoAlertasForm
from projetos.models import (
    ConfiguracaoAlertas, ConfiguracaoAviso, DemandaCentro, EntregaRelatorio, Envolve, EventoProjeto,
    FuncaoPesquisador, HospitalHubBrasil, LancamentoFinanceiro, ParceriaHospital, Participacao,
    PendenciaPesquisador, ProdutoCientifico, Projeto, SugestaoProdutoEsperado, TipoAviso, Unidade,
)

from ..apoio import criar_staff, dados_do_formulario, mensagens, montar_cenario

FOMENTO_VAZIO = {
    'fomentos-TOTAL_FORMS': '0', 'fomentos-INITIAL_FORMS': '0',
    'fomentos-MIN_NUM_FORMS': '0', 'fomentos-MAX_NUM_FORMS': '1000',
}
AJAX = {'HTTP_X_REQUESTED_WITH': 'XMLHttpRequest'}


class ProjetosBase(TestCase):
    """Conta administrativa com "ver e editar" em todas as áreas (o caso comum no HU)."""

    def setUp(self):
        self.c = montar_cenario()
        self.usuario = criar_staff('gestor', nivel=acesso.NIVEL_EDITAR)
        self.client.force_login(self.usuario)

    def url(self, nome, *args):
        return reverse(nome, args=args)

    def url_projeto(self, nome, *args):
        return reverse(nome, args=[self.c.projeto.pk, *args])

    def editar(self):
        return reverse('editar_projeto', args=[self.c.projeto.pk])

    def eventos(self, tipo):
        return EventoProjeto.objects.filter(projeto=self.c.projeto, tipo=tipo).count()


# --- Lista, cadastro e edição ------------------------------------------------------------

class ListaTests(ProjetosBase):
    def test_administrador_ve_todos_os_projetos(self):
        resposta = self.client.get(reverse('lista_projetos'))
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual({p.pk for p in resposta.context['projetos']}, {'P-1', 'P-2'})


class CadastroProjetoTests(ProjetosBase):
    def dados(self, **extra):
        return {'sig_id_projeto': 'NOVO-1', 'titulo': 'Projeto novo', 'envolve_outro_hu': 'unknown',
                'tipo_pesq': classificacao.CLINICA_PATROCINADA,
                'met-metodologia': 'qualitativo', 'met-tecnica_coleta': 'Grupo focal',
                **FOMENTO_VAZIO, **extra}

    def test_abre(self):
        self.assertEqual(self.client.get(reverse('cadastro_projeto')).status_code, 200)

    def test_cadastra_e_registra_no_historico(self):
        resposta = self.client.post(reverse('cadastro_projeto'), self.dados())
        self.assertRedirects(resposta, reverse('lista_projetos'), fetch_redirect_response=False)
        projeto = Projeto.objects.get(pk='NOVO-1')
        self.assertTrue(EventoProjeto.objects.filter(projeto=projeto, tipo='criacao').exists())
        # O gestor não tem perfil de pesquisador: o projeto fica sem líder e há um aviso.
        self.assertIn('Projeto criado, mas você não possui um perfil de pesquisador.', mensagens(resposta))
        self.assertFalse(Participacao.objects.filter(projeto=projeto).exists())

    def test_quem_cadastra_e_pesquisador_vira_lider(self):
        Pesquisador.objects.create(user=self.usuario)
        self.client.post(reverse('cadastro_projeto'), self.dados())
        participacao = Participacao.objects.get(projeto_id='NOVO-1')
        self.assertEqual((participacao.pesquisador_id, participacao.funcao_id),
                         (self.usuario.pk, 'Pesquisador principal'))

    def test_dados_invalidos_voltam_para_o_formulario(self):
        casos = {
            'sem título': self.dados(titulo=''),
            'código SIG repetido': self.dados(sig_id_projeto='P-1'),
            'sem metodologia': self.dados(**{'met-metodologia': ''}),
        }
        for caso, dados in casos.items():
            with self.subTest(caso=caso):
                self.assertEqual(self.client.post(reverse('cadastro_projeto'), dados).status_code, 200)
        self.assertFalse(Projeto.objects.filter(pk='NOVO-1').exists())
        self.assertEqual(Projeto.objects.get(pk='P-1').titulo, 'Projeto de teste')


class EdicaoProjetoTests(ProjetosBase):
    def dados(self, **extra):
        return {'titulo': 'Título novo', 'envolve_outro_hu': 'unknown', 'data_aprovacao_inst': '2026-01-10',
                'fim_coleta': '2027-12-31', **FOMENTO_VAZIO, **extra}

    def test_abre_com_as_abas(self):
        resposta = self.client.get(self.editar())
        self.assertEqual(resposta.status_code, 200)
        for aba in ('aba-acompanhamento', 'aba-avisos'):
            self.assertContains(resposta, aba)

    def test_projeto_inexistente(self):
        self.assertEqual(self.client.get(self.url('editar_projeto', 'NAO-EXISTE')).status_code, 404)

    def test_salva_e_volta_para_o_projeto(self):
        resposta = self.client.post(self.editar(), self.dados())
        self.assertRedirects(resposta, self.editar(), fetch_redirect_response=False)
        self.c.projeto.refresh_from_db()
        self.assertEqual(self.c.projeto.titulo, 'Título novo')

    def test_dados_invalidos_nao_salvam(self):
        resposta = self.client.post(self.editar(), self.dados(titulo='', data_aprovacao_inst='31/02/2026'))
        self.assertEqual(resposta.status_code, 200)
        self.c.projeto.refresh_from_db()
        self.assertEqual(self.c.projeto.titulo, 'Projeto de teste')


# --- Equipe, unidades e hospitais -----------------------------------------------------------

class VinculosTests(ProjetosBase):
    def test_adicionar_pesquisador(self):
        from django.contrib.auth.models import User
        novo = Pesquisador.objects.create(user=User.objects.create_user('novo', 'novo@exemplo.org'))
        funcao = FuncaoPesquisador.objects.get_or_create(nome_funcao='Colaborador')[0]
        resposta = self.client.post(self.url_projeto('adicionar_pesquisador'),
                                    {'pesquisador': novo.pk, 'funcao': funcao.pk})
        self.assertRedirects(resposta, self.editar(), fetch_redirect_response=False)
        self.assertTrue(Participacao.objects.filter(projeto=self.c.projeto, pesquisador=novo).exists())
        self.assertEqual(self.eventos('equipe'), 1)

    def test_pesquisador_repetido_ou_vazio_e_recusado(self):
        for dados in ({'pesquisador': self.c.pesquisador.pk}, {}):
            with self.subTest(dados=dados):
                resposta = self.client.post(self.url_projeto('adicionar_pesquisador'), dados)
                self.assertIn('Erro ao adicionar pesquisador. Verifique os dados.', mensagens(resposta))
        self.assertEqual(Participacao.objects.filter(projeto=self.c.projeto).count(), 1)

    def test_adicionar_unidade_e_hospital(self):
        Unidade.objects.create(nome_unidade='Unidade nova')
        HospitalHubBrasil.objects.create(nome_hospital='Hospital novo')
        self.client.post(self.url_projeto('adicionar_unidade'), {'unidade': 'Unidade nova'})
        self.client.post(self.url_projeto('adicionar_hospital'), {'hospital': 'Hospital novo'})
        self.assertTrue(Envolve.objects.filter(projeto=self.c.projeto, unidade_id='Unidade nova').exists())
        self.assertTrue(ParceriaHospital.objects.filter(projeto=self.c.projeto, hospital_id='Hospital novo').exists())
        self.assertEqual(self.eventos('vinculo'), 2)

    def test_unidade_e_hospital_ja_vinculados_sao_recusados(self):
        r1 = self.client.post(self.url_projeto('adicionar_unidade'), {'unidade': self.c.unidade.pk})
        r2 = self.client.post(self.url_projeto('adicionar_hospital'), {'hospital': self.c.hospital.pk})
        self.assertIn('Erro ao adicionar unidade. Verifique os dados.', mensagens(r1))
        self.assertIn('Erro ao adicionar hospital. Verifique os dados.', mensagens(r2))
        self.assertEqual(Envolve.objects.filter(projeto=self.c.projeto).count(), 1)

    def test_get_em_adicionar_nao_faz_nada(self):
        for nome in ('adicionar_pesquisador', 'adicionar_unidade', 'adicionar_hospital'):
            with self.subTest(rota=nome):
                self.assertRedirects(self.client.get(self.url_projeto(nome)), self.editar(),
                                     fetch_redirect_response=False)
        self.assertEqual(EventoProjeto.objects.count(), 0)

    def test_remover_registra_no_historico(self):
        self.client.post(self.url_projeto('remover_pesquisador', self.c.participacao.pk))
        self.client.post(self.url_projeto('remover_unidade', self.c.envolve.pk))
        self.client.post(self.url_projeto('remover_hospital', self.c.parceria.pk))
        self.assertEqual((self.eventos('equipe'), self.eventos('vinculo')), (1, 2))

    def test_remover_item_de_outro_projeto_da_404(self):
        outro = self.c.outro_projeto.pk
        for nome, item in (('remover_pesquisador', self.c.participacao.pk),
                           ('remover_unidade', self.c.envolve.pk),
                           ('remover_hospital', self.c.parceria.pk)):
            with self.subTest(rota=nome):
                self.assertEqual(self.client.post(reverse(nome, args=[outro, item])).status_code, 404)
        self.assertTrue(Participacao.objects.filter(pk=self.c.participacao.pk).exists())


# --- Avisos -----------------------------------------------------------------------------------

class AvisosTests(ProjetosBase):
    def test_cadastrar_tipo_de_aviso(self):
        resposta = self.client.post(reverse('gerenciar_avisos'),
                                    {'nome': 'Lembrete', 'assunto': 'Assunto', 'mensagem': 'Texto', 'ativo': 'on'})
        self.assertRedirects(resposta, reverse('gerenciar_avisos'), fetch_redirect_response=False)
        self.assertTrue(TipoAviso.objects.filter(nome='Lembrete', ativo=True).exists())

    def test_nome_repetido_ou_vazio_e_recusado(self):
        for nome in ('Aviso de teste', ''):
            with self.subTest(nome=nome):
                resposta = self.client.post(reverse('gerenciar_avisos'),
                                            {'nome': nome, 'assunto': 'A', 'mensagem': 'M'})
                self.assertEqual(resposta.status_code, 200)
        self.assertEqual(TipoAviso.objects.count(), 1)

    def test_editar_e_remover(self):
        url = reverse('editar_aviso', args=[self.c.aviso.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        self.client.post(url, {'nome': 'Aviso editado', 'assunto': 'A', 'mensagem': 'M'})
        self.c.aviso.refresh_from_db()
        self.assertEqual((self.c.aviso.nome, self.c.aviso.ativo), ('Aviso editado', False))
        self.client.post(reverse('remover_aviso', args=[self.c.aviso.pk]))
        self.assertFalse(TipoAviso.objects.exists())

    def test_aviso_inexistente(self):
        self.assertEqual(self.client.get(reverse('editar_aviso', args=[999])).status_code, 404)
        self.assertEqual(self.client.post(reverse('remover_aviso', args=[999])).status_code, 404)

    def test_configuracao_do_aviso_periodico(self):
        url = self.url_projeto('salvar_config_aviso')
        resposta = self.client.post(url, {'assunto': 'Novo assunto', 'mensagem': 'Olá {nome}',
                                          'intervalo_dias': '15'})
        self.assertRedirects(resposta, self.editar() + '#aba-avisos', fetch_redirect_response=False)
        config = ConfiguracaoAviso.carregar()
        self.assertEqual((config.assunto, config.intervalo_dias, config.ativo), ('Novo assunto', 15, False))

        resposta = self.client.post(url, {'assunto': 'X', 'mensagem': 'Y', 'intervalo_dias': 'quinze'})
        self.assertIn('Erro ao salvar a configuração de avisos. Verifique os dados.', mensagens(resposta))
        self.assertEqual(ConfiguracaoAviso.carregar().assunto, 'Novo assunto')


# --- Ajustes ------------------------------------------------------------------------------------

class AjustesTests(ProjetosBase):
    def dados(self, **extra):
        return {**dados_do_formulario(ConfiguracaoAlertasForm(instance=ConfiguracaoAlertas.carregar())), **extra}

    def test_salvar(self):
        resposta = self.client.post(reverse('ajustes'), self.dados(prazo_cep_meses='7', email_nis='nis@exemplo.org'))
        self.assertRedirects(resposta, reverse('ajustes'), fetch_redirect_response=False)
        config = ConfiguracaoAlertas.carregar()
        self.assertEqual((config.prazo_cep_meses, config.email_nis), (7, 'nis@exemplo.org'))

    def test_dado_invalido_nao_salva(self):
        resposta = self.client.post(reverse('ajustes'), self.dados(email_nis='nao-e-email'))
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(ConfiguracaoAlertas.carregar().email_nis, '')

    def test_produtos_esperados_por_detalhamento(self):
        url = reverse('produtos_esperados')
        self.assertEqual(self.client.get(url, {'detalhamento': self.c.subtipo.pk}).status_code, 200)
        resposta = self.client.post(url, {'detalhamento': self.c.subtipo.pk, 'tipos': [self.c.tipo_produto.pk]})
        self.assertRedirects(resposta, f'{url}?detalhamento={self.c.subtipo.pk}', fetch_redirect_response=False)
        self.assertEqual(list(SugestaoProdutoEsperado.objects.values_list('subtipo_id', 'tipo_produto_id')),
                         [(self.c.subtipo.pk, self.c.tipo_produto.pk)])

    def test_produtos_esperados_de_detalhamento_inexistente(self):
        self.assertEqual(self.client.get(reverse('produtos_esperados'), {'detalhamento': 999}).status_code, 404)

    @unittest.expectedFailure
    def test_produtos_esperados_com_detalhamento_nao_numerico(self):
        """?detalhamento=abc derruba a página (ValueError, erro 500) em vez de dar 404."""
        self.client.raise_request_exception = False
        from ..apoio import sem_log_de_erro
        with sem_log_de_erro():
            resposta = self.client.get(reverse('produtos_esperados'), {'detalhamento': 'abc'})
        self.assertEqual(resposta.status_code, 404)


# --- E-mails: cobrança de alerta e NIS -------------------------------------------------------

class CobrancaTests(ProjetosBase):
    def test_envia_ao_lider_e_volta_para_o_destino(self):
        resposta = self.client.post(self.url_projeto('enviar_cobranca_alerta', 'cep'),
                                    {'assunto': 'Parecer do CEP', 'mensagem': 'Envie o parecer.',
                                     'next': '/projetos/?aba=alertas'})
        self.assertRedirects(resposta, '/projetos/?aba=alertas', fetch_redirect_response=False)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual((mail.outbox[0].to, mail.outbox[0].subject), (['pesq@exemplo.org'], 'Parecer do CEP'))

    def test_tipo_invalido(self):
        resposta = self.client.post(self.url_projeto('enviar_cobranca_alerta', 'outro'))
        self.assertIn('Tipo de cobrança inválido.', mensagens(resposta))
        self.assertEqual(len(mail.outbox), 0)

    def test_projeto_sem_lider(self):
        resposta = self.client.post(reverse('enviar_cobranca_alerta', args=[self.c.outro_projeto.pk, 'relatorio']))
        self.assertIn('Não foi possível enviar a cobrança: Projeto sem pesquisador principal associado.',
                      mensagens(resposta))
        self.assertEqual(len(mail.outbox), 0)

    def test_next_externo_nao_e_seguido(self):
        """Um `next` de outro domínio é ignorado, como nas entregas de relatório
        (projetos.views._voltar): o usuário volta para a lista de projetos."""
        for destino in ('https://site-externo.exemplo/', '//site-externo.exemplo/'):
            with self.subTest(next=destino):
                resposta = self.client.post(self.url_projeto('enviar_cobranca_alerta', 'cep'),
                                            {'next': destino})
                self.assertRedirects(resposta, reverse('lista_projetos'), fetch_redirect_response=False)


class ReenviarNisTests(ProjetosBase):
    def marcar_para_o_nis(self):
        Projeto.objects.filter(pk='P-1').update(desenvolvimento_tecnologico='sim', enviar_nis='sim')

    def test_projeto_nao_marcado(self):
        resposta = self.client.post(self.url_projeto('reenviar_nis'))
        self.assertIn('Este projeto não está marcado para avaliação do NIS.', mensagens(resposta))
        self.assertEqual(len(mail.outbox), 0)

    def test_sem_email_do_nis_configurado(self):
        self.marcar_para_o_nis()
        resposta = self.client.post(self.url_projeto('reenviar_nis'))
        self.assertIn('E-mail do NIS não configurado em Ajustes; o aviso não foi enviado.', mensagens(resposta))

    def test_reenvia(self):
        self.marcar_para_o_nis()
        config = ConfiguracaoAlertas.carregar()
        config.email_nis = 'nis@exemplo.org'
        config.save()
        resposta = self.client.post(self.url_projeto('reenviar_nis'))
        self.assertRedirects(resposta, self.editar(), fetch_redirect_response=False)
        self.assertEqual(mail.outbox[0].to, ['nis@exemplo.org'])


# --- Aba Acompanhamento ---------------------------------------------------------------------

class AcompanhamentoTests(ProjetosBase):
    def aba(self):
        return self.editar() + '#aba-acompanhamento'

    def test_demandas_com_outra(self):
        resposta = self.client.post(self.url_projeto('salvar_demandas'), {'outra': 'Demanda nova'})
        self.assertRedirects(resposta, self.aba(), fetch_redirect_response=False)
        self.assertEqual(list(self.c.projeto.demandas.values_list('nome', flat=True)), ['Demanda nova'])
        self.assertTrue(DemandaCentro.objects.filter(nome='Demanda nova').exists())

    def test_produto(self):
        url = self.url_projeto('adicionar_produto')
        self.client.post(url, {'tipo': self.c.tipo_produto.pk, 'titulo': 'Artigo X', 'situacao': 'gerado'})
        self.assertTrue(ProdutoCientifico.objects.filter(titulo='Artigo X').exists())
        resposta = self.client.post(url, {'tipo': self.c.tipo_produto.pk, 'situacao': 'gerado'})
        self.assertIn('Título: Informe o título do produto gerado.', mensagens(resposta))

        url = self.url_projeto('marcar_produto_gerado', self.c.produto.pk)
        self.assertIn('Informe o título do produto gerado.', mensagens(self.client.post(url)))
        self.client.post(url, {'titulo': 'Dissertação', 'data': '2026-05-01', 'link': 'doi:10/x'})
        self.c.produto.refresh_from_db()
        self.assertEqual((self.c.produto.situacao, self.c.produto.data), ('gerado', date(2026, 5, 1)))

        self.client.post(self.url_projeto('remover_produto', self.c.produto.pk))
        self.assertFalse(ProdutoCientifico.objects.filter(pk=self.c.produto.pk).exists())
        self.assertEqual(self.eventos('produto'), 3)

    def test_lancamento(self):
        url = self.url_projeto('adicionar_lancamento')
        resposta = self.client.post(url, {'categoria': 'aquisicao', 'data': '2026-04-01', 'valor': '50'})
        self.assertIn('Item: Informe o item adquirido.', mensagens(resposta))
        self.client.post(url, {'categoria': 'recrutamento', 'data': '2026-04-01', 'quantidade': '4'})
        self.assertTrue(LancamentoFinanceiro.objects.filter(categoria='recrutamento', quantidade=4).exists())
        self.client.post(self.url_projeto('remover_lancamento', self.c.lancamento.pk))
        self.assertFalse(LancamentoFinanceiro.objects.filter(pk=self.c.lancamento.pk).exists())

    def test_pendencia_uma_aberta_por_vez(self):
        resposta = self.client.post(self.url_projeto('abrir_pendencia'),
                                    {'enviado_em': '2026-04-01', 'motivo': 'Outra coisa'})
        self.assertIn('Já há uma pendência aberta: registre o retorno antes de abrir outra.', mensagens(resposta))

        url = self.url_projeto('fechar_pendencia', self.c.pendencia.pk)
        self.client.post(url, {'retornou_em': '2026-03-11'})
        self.c.pendencia.refresh_from_db()
        self.assertEqual(self.c.pendencia.retornou_em, date(2026, 3, 11))
        self.assertEqual(self.client.post(url, {'retornou_em': '2026-03-12'}).status_code, 404)

        self.client.post(self.url_projeto('abrir_pendencia'), {'enviado_em': '2026-04-01', 'motivo': 'Nova'})
        self.assertEqual(PendenciaPesquisador.objects.filter(projeto=self.c.projeto).count(), 2)

    def test_item_de_outro_projeto_da_404(self):
        outro = self.c.outro_projeto.pk
        for nome, item in (('marcar_produto_gerado', self.c.produto.pk), ('remover_produto', self.c.produto.pk),
                           ('remover_lancamento', self.c.lancamento.pk), ('fechar_pendencia', self.c.pendencia.pk),
                           ('remover_entrega_relatorio', self.c.entrega.pk)):
            with self.subTest(rota=nome):
                self.assertEqual(self.client.post(reverse(nome, args=[outro, item])).status_code, 404)
        self.assertTrue(EntregaRelatorio.objects.filter(pk=self.c.entrega.pk).exists())


# --- AJAX ----------------------------------------------------------------------------------

class AjaxTests(ProjetosBase):
    # rota, campo do nome, função que diz se a opção existe
    SIMPLES = (
        ('criar_unidade_ajax', 'nome_unidade', 'Unidade', 'nome_unidade'),
        ('criar_hospital_ajax', 'nome_hospital', 'HospitalHubBrasil', 'nome_hospital'),
        ('criar_linha_pesquisa_ajax', 'nome_linha', 'LinhaPesquisa', 'nome_linha'),
        ('criar_especialidade_ajax', 'nome_especialidade', 'EspecialidadeProponente', 'nome_especialidade'),
        ('criar_instituicao_ajax', 'nome_instituicao', 'InstituicaoProponente', 'nome_instituicao'),
        ('criar_funcao_ajax', 'nome_funcao', 'FuncaoPesquisador', 'nome_funcao'),
        ('criar_provedor_fomento_ajax', 'nome_provedor', 'ProvedorFomento', 'nome_provedor'),
    )

    def test_cria_opcao_e_nao_duplica(self):
        from django.apps import apps
        for rota, campo, modelo, chave in self.SIMPLES:
            with self.subTest(rota=rota):
                url = reverse(rota)
                primeira = self.client.post(url, {campo: '  Opção AJAX  '}, **AJAX)
                self.assertEqual(primeira.status_code, 200)
                self.assertEqual(primeira.json()['nome'], 'Opção AJAX')
                self.assertTrue(primeira.json()['created'])
                self.assertFalse(self.client.post(url, {campo: 'Opção AJAX'}, **AJAX).json()['created'])
                self.assertEqual(apps.get_model('projetos', modelo).objects.filter(**{chave: 'Opção AJAX'}).count(), 1)

    def test_nome_vazio_da_400(self):
        for rota, campo, *_ in self.SIMPLES:
            with self.subTest(rota=rota):
                resposta = self.client.post(reverse(rota), {campo: '   '}, **AJAX)
                self.assertEqual(resposta.status_code, 400)
                self.assertFalse(resposta.json()['success'])

    def test_sem_cabecalho_ajax_da_405(self):
        for rota, campo, *_ in self.SIMPLES:
            with self.subTest(rota=rota):
                self.assertEqual(self.client.post(reverse(rota), {campo: 'X'}).status_code, 405)

    def test_opcao_da_metodologia(self):
        url = reverse('criar_opcao_metodologia_ajax', args=['desenho'])
        resposta = self.client.post(url, {'nome': 'Coorte nova'}, **AJAX)
        self.assertEqual(resposta.json()['nome'], 'Coorte nova')
        self.assertEqual(self.client.post(url, {'nome': ''}, **AJAX).status_code, 400)
        invalida = self.client.post(reverse('criar_opcao_metodologia_ajax', args=['nao-existe']), {'nome': 'X'}, **AJAX)
        self.assertEqual(invalida.status_code, 404)

    def test_detalhamento_exige_classificacao_valida(self):
        url = reverse('criar_sub_tipo_pesquisa_ajax')
        tipo = self.c.subtipo.tipo_id
        self.assertEqual(self.client.post(url, {'nome_sub_tipo': 'Novo'}, **AJAX).status_code, 400)
        self.assertEqual(self.client.post(url, {'nome_sub_tipo': 'Novo', 'tipo': 'Inexistente'}, **AJAX).status_code, 400)
        self.assertEqual(self.client.post(url, {'nome_sub_tipo': '', 'tipo': tipo}, **AJAX).status_code, 400)
        resposta = self.client.post(url, {'nome_sub_tipo': 'Novo', 'tipo': tipo}, **AJAX)
        self.assertEqual((resposta.json()['nome'], resposta.json()['tipo']), ('Novo', tipo))
