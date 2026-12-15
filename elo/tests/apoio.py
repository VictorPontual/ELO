"""Apoio comum aos testes de endpoints: usuários por perfil, cenário e catálogo de rotas.

Nada aqui usa dados reais: nomes, e-mails e projetos são fictícios.
"""
import logging
from contextlib import contextmanager
from datetime import date
from types import SimpleNamespace

from django import forms
from django.contrib.auth.models import User
from django.contrib.messages import get_messages
from django.urls import URLPattern, URLResolver, get_resolver

from contas import acesso
from contas.models import AcessoPagina, Pesquisador

SENHA = 'senha-de-teste-123'

# --- Usuários --------------------------------------------------------------------------


def criar_superusuario(username='super'):
    return User.objects.create_superuser(username, f'{username}@exemplo.org', SENHA)


def criar_comum(username='comum'):
    """Conta sem is_staff: o sistema só aceita contas administrativas."""
    return User.objects.create_user(username, f'{username}@exemplo.org', SENHA)


def criar_staff(username='staff', nivel=None):
    """Conta administrativa comum. `nivel` ('ver' ou 'editar') vale para todas as áreas;
    nas áreas só de leitura, 'editar' vira 'ver' (como faz a tela de acessos)."""
    user = User.objects.create_user(username, f'{username}@exemplo.org', SENHA, is_staff=True)
    if nivel:
        for area, _ in acesso.AREAS:
            valor = nivel
            if area in acesso.AREAS_SOMENTE_LEITURA and valor == acesso.NIVEL_EDITAR:
                valor = acesso.NIVEL_VER
            AcessoPagina.objects.create(user=user, area=area, nivel=valor)
    return user


def mensagens(resposta):
    """Textos das mensagens (django.contrib.messages) deixadas pela requisição."""
    return [str(m) for m in get_messages(resposta.wsgi_request)]


def esta_logado(client):
    return '_auth_user_id' in client.session


@contextmanager
def sem_log_de_erro():
    """Silencia o log 'Internal Server Error' nos testes que provocam um 500 de propósito."""
    logger = logging.getLogger('django.request')
    nivel = logger.level
    logger.setLevel(logging.CRITICAL)
    try:
        yield
    finally:
        logger.setLevel(nivel)


def dados_do_formulario(form):
    """POST equivalente a enviar o formulário sem mudar nada (valores iniciais)."""
    dados = {}
    for nome, campo in form.fields.items():
        valor = form.initial.get(nome, campo.initial)
        if isinstance(campo, forms.BooleanField):
            if valor:
                dados[form.add_prefix(nome)] = 'on'
            continue
        if valor is None:
            valor = ''
        if hasattr(valor, 'isoformat'):
            valor = valor.isoformat()
        dados[form.add_prefix(nome)] = valor
    return dados


# --- Cenário ---------------------------------------------------------------------------


def montar_cenario():
    """Um projeto com um item de cada tipo que as rotas recebem na URL."""
    from projetos.forms import _garantir_tipos_pesquisa_iniciais
    from projetos.models import (
        EntregaRelatorio, Envolve, FuncaoPesquisador, HospitalHubBrasil, LancamentoFinanceiro,
        ParceriaHospital, Participacao, PendenciaPesquisador, ProdutoCientifico, Projeto,
        SubTipoPesquisa, TipoAviso, TipoProduto, Unidade,
    )
    from projetos.notificacoes import FUNCAO_LIDER

    c = SimpleNamespace()
    c.projeto = Projeto.objects.create(
        sig_id_projeto='P-1', titulo='Projeto de teste', data_aprovacao_inst=date(2026, 1, 10),
        fim_coleta=date(2027, 12, 31), envolve_outro_hu=None,
    )
    c.outro_projeto = Projeto.objects.create(sig_id_projeto='P-2', titulo='Outro projeto')

    usuario_pesq = User.objects.create_user('pesq', 'pesq@exemplo.org', SENHA, first_name='Pesquisadora')
    c.pesquisador = Pesquisador.objects.create(user=usuario_pesq)
    lider, _ = FuncaoPesquisador.objects.get_or_create(nome_funcao=FUNCAO_LIDER)
    c.participacao = Participacao.objects.create(pesquisador=c.pesquisador, projeto=c.projeto, funcao=lider)

    c.unidade = Unidade.objects.create(nome_unidade='Unidade de teste')
    c.envolve = Envolve.objects.create(projeto=c.projeto, unidade=c.unidade)
    c.hospital = HospitalHubBrasil.objects.create(nome_hospital='Hospital de teste')
    c.parceria = ParceriaHospital.objects.create(projeto=c.projeto, hospital=c.hospital)

    c.aviso = TipoAviso.objects.create(nome='Aviso de teste', assunto='Assunto', mensagem='Mensagem')
    c.tipo_produto = TipoProduto.objects.create(nome='Artigo de teste')
    c.produto = ProdutoCientifico.objects.create(
        projeto=c.projeto, tipo=c.tipo_produto, situacao=ProdutoCientifico.ESPERADO)
    c.lancamento = LancamentoFinanceiro.objects.create(
        projeto=c.projeto, categoria=LancamentoFinanceiro.AQUISICAO, data=date(2026, 2, 1), valor=100)
    c.pendencia = PendenciaPesquisador.objects.create(
        projeto=c.projeto, enviado_em=date(2026, 3, 1), motivo='Falta o parecer')
    c.entrega = EntregaRelatorio.objects.create(
        projeto=c.projeto, tipo='Parcial', periodo='2026', vencimento=date(2026, 7, 10),
        data_entrega=date(2026, 7, 1))

    _garantir_tipos_pesquisa_iniciais()
    c.subtipo = SubTipoPesquisa.objects.select_related('tipo').first()
    return c


# --- Catálogo de rotas -----------------------------------------------------------------
# Para cada url_name: os argumentos da URL (a partir do cenário) e o status esperado de
# um GET feito pelo superusuário. Toda rota nova precisa entrar aqui (há um teste que
# confere), para que passe pelos testes de login e de controle de acesso.

P = lambda c: [c.projeto.pk]  # noqa: E731

CATALOGO = {
    # elo/urls.py
    'home': (lambda c: [], 302),
    # contas
    'login': (lambda c: [], 200),
    'logout': (lambda c: [], 405),
    'cadastro': (lambda c: [], 200),
    'lista_pesquisadores': (lambda c: [], 200),
    'editar_pesquisador': (lambda c: [c.pesquisador.pk], 200),
    'registro_acoes': (lambda c: [], 200),
    'gerenciar_acessos': (lambda c: [], 200),
    # projetos: telas
    'lista_projetos': (lambda c: [], 200),
    'cadastro_projeto': (lambda c: [], 200),
    'ajustes': (lambda c: [], 200),
    'produtos_esperados': (lambda c: [], 200),
    'gerenciar_avisos': (lambda c: [], 200),
    'editar_aviso': (lambda c: [c.aviso.pk], 200),
    'editar_projeto': (P, 200),
    # projetos: ações que só aceitam POST
    'remover_aviso': (lambda c: [c.aviso.pk], 405),
    'salvar_demandas': (P, 405),
    'adicionar_produto': (P, 405),
    'marcar_produto_gerado': (lambda c: [c.projeto.pk, c.produto.pk], 405),
    'remover_produto': (lambda c: [c.projeto.pk, c.produto.pk], 405),
    'adicionar_lancamento': (P, 405),
    'remover_lancamento': (lambda c: [c.projeto.pk, c.lancamento.pk], 405),
    'abrir_pendencia': (P, 405),
    'fechar_pendencia': (lambda c: [c.projeto.pk, c.pendencia.pk], 405),
    'registrar_entrega_relatorio': (P, 405),
    'remover_entrega_relatorio': (lambda c: [c.projeto.pk, c.entrega.pk], 405),
    'enviar_cobranca_alerta': (lambda c: [c.projeto.pk, 'cep'], 405),
    'reenviar_nis': (P, 405),
    # projetos: ações que aceitam GET sem fazer nada (só voltam para o projeto)
    'adicionar_pesquisador': (P, 302),
    'adicionar_unidade': (P, 302),
    'adicionar_hospital': (P, 302),
    'salvar_config_aviso': (P, 302),
    # projetos: remoções que hoje apagam também no GET (ver tests/test_controle_acesso.py)
    'remover_pesquisador': (lambda c: [c.projeto.pk, c.participacao.pk], None),
    'remover_unidade': (lambda c: [c.projeto.pk, c.envolve.pk], None),
    'remover_hospital': (lambda c: [c.projeto.pk, c.parceria.pk], None),
    # projetos: AJAX (respondem JSON; sem POST + X-Requested-With dão 405)
    'criar_unidade_ajax': (lambda c: [], 405),
    'criar_hospital_ajax': (lambda c: [], 405),
    'criar_opcao_metodologia_ajax': (lambda c: ['desenho'], 405),
    'criar_sub_tipo_pesquisa_ajax': (lambda c: [], 405),
    'criar_linha_pesquisa_ajax': (lambda c: [], 405),
    'criar_especialidade_ajax': (lambda c: [], 405),
    'criar_instituicao_ajax': (lambda c: [], 405),
    'criar_funcao_ajax': (lambda c: [], 405),
    'criar_provedor_fomento_ajax': (lambda c: [], 405),
    # dashboard
    'dashboard': (lambda c: [], 200),
    'dashboard_mais': (lambda c: [], 200),
    'dashboard_tempo': (lambda c: [], 200),
    'dashboard_financeiro': (lambda c: [], 200),
    'dashboard_relatorios': (lambda c: [], 200),
}

# Rotas que não passam pelo controle por página (contas.acesso.URL_AREA) de propósito.
ROTAS_LIVRES = {'home', 'login', 'logout', 'gerenciar_acessos'}

# Remoções que hoje aceitam GET (ver tests/test_controle_acesso.py.RemocaoPorGetTests).
REMOCOES_POR_GET = {'remover_pesquisador', 'remover_unidade', 'remover_hospital'}


def nomes_de_rotas_do_projeto():
    """url_name de todas as rotas do sistema, sem as do admin do Django."""
    nomes = set()

    def percorrer(padroes):
        for p in padroes:
            if isinstance(p, URLResolver):
                if p.app_name == 'admin':
                    continue
                percorrer(p.url_patterns)
            elif isinstance(p, URLPattern) and p.name:
                nomes.add(p.name)

    percorrer(get_resolver().url_patterns)
    return nomes
