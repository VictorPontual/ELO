"""Aba Acompanhamento e ajustes de produtos esperados (fase 4 da Proposta ELO).

Todas as ações gravam um evento no histórico do projeto (projetos/historico.py).
"""
from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import historico
from .alertas import ENTREGUE, situacao_relatorios
from .forms import (
    DemandasForm, EntregaRelatorioForm, LancamentoForm, PendenciaForm, ProdutoForm,
    ProdutosEsperadosForm, RetornoPendenciaForm,
)
from .models import (
    ConfiguracaoAlertas, DemandaCentro, EntregaRelatorio, LancamentoFinanceiro,
    PendenciaPesquisador, ProdutoCientifico, Projeto, SubTipoPesquisa,
    SugestaoProdutoEsperado,
)

ABA = '#aba-acompanhamento'


def eh_admin(user):
    return user.is_staff or user.is_superuser


def _voltar(projeto):
    return redirect(reverse('editar_projeto', args=[projeto.sig_id_projeto]) + ABA)


def _erros(request, form):
    for campo, erros in form.errors.items():
        rotulo = form.fields[campo].label if campo in form.fields else ''
        for erro in erros:
            messages.error(request, f'{rotulo}: {erro}' if rotulo else erro)


def _projeto_editavel(request, projeto_id):
    """O projeto, ou None (com mensagem) quando o usuário não pode editar projetos."""
    if not eh_admin(request.user):
        messages.error(request, 'Você não tem permissão para editar projetos.')
        return None
    return get_object_or_404(Projeto, sig_id_projeto=projeto_id)


def _subtipo_do_projeto(projeto):
    if not projeto.sub_tipo_pesq or not projeto.tipo_pesq:
        return None
    return SubTipoPesquisa.objects.filter(nome_sub_tipo=projeto.sub_tipo_pesq, tipo_id=projeto.tipo_pesq).first()


def contexto_acompanhamento(projeto, user):
    """Tudo o que a aba Acompanhamento e a aba Histórico mostram."""
    config = ConfiguracaoAlertas.carregar()
    hoje = timezone.localdate()
    admin = eh_admin(user)

    produtos = list(projeto.produtos.select_related('tipo'))
    sugestoes = []
    subtipo = _subtipo_do_projeto(projeto)
    if admin and subtipo:
        ja_esperados = {p.tipo_id for p in produtos}
        sugestoes = [s.tipo_produto_id for s in SugestaoProdutoEsperado.objects.filter(subtipo=subtipo)
                     if s.tipo_produto_id not in ja_esperados]

    lancamentos = list(projeto.lancamentos.all())
    totais = []
    resumo = {r['categoria']: r for r in projeto.lancamentos.values('categoria').annotate(
        valor=Sum('valor'), quantidade=Sum('quantidade'), n=Count('id'))}
    for categoria, rotulo in LancamentoFinanceiro.CATEGORIA_CHOICES:
        r = resumo.get(categoria)
        totais.append({
            'categoria': categoria, 'rotulo': rotulo,
            'valor': r['valor'] if r else None, 'quantidade': r['quantidade'] if r else None,
            'n': r['n'] if r else 0,
        })
    captado = sum((t['valor'] or 0) for t in totais
                  if t['categoria'] in (LancamentoFinanceiro.GRU, LancamentoFinanceiro.AQUISICAO))

    return {
        'relatorios': situacao_relatorios(projeto, config.prazo_relatorio_meses, hoje),
        'relatorio_entregue': ENTREGUE,
        'entrega_form': EntregaRelatorioForm(initial={'entregue_em': hoje}),
        'demandas_form': DemandasForm(initial={'demandas': projeto.demandas.all()}),
        'produtos': produtos,
        'produto_form': ProdutoForm(admin=admin, initial={'situacao': ProdutoCientifico.GERADO}),
        'sugestoes_produtos': sugestoes,
        'subtipo_projeto': subtipo,
        'pode_definir_esperados': admin,
        'lancamentos': lancamentos,
        'lancamento_form': LancamentoForm(initial={'data': hoje}),
        'totais_financeiro': totais,
        'captado_total': captado,
        'pendencias': list(projeto.pendencias.all()),
        'pendencia_form': PendenciaForm(initial={'enviado_em': hoje}),
        'retorno_form': RetornoPendenciaForm(initial={'retornou_em': hoje}),
        'prorrogacoes': list(projeto.prorrogacoes.select_related('registrado_por')),
        'eventos': list(projeto.eventos.select_related('usuario')[:500]),
    }


# --- Relatórios -------------------------------------------------------------------

@login_required
@require_POST
def registrar_entrega_relatorio(request, projeto_id):
    projeto = _projeto_editavel(request, projeto_id)
    if projeto is None:
        return redirect('lista_projetos')
    config = ConfiguracaoAlertas.carregar()
    previstos = {r['chave']: r for r in situacao_relatorios(projeto, config.prazo_relatorio_meses, timezone.localdate())}
    rel = previstos.get(request.POST.get('chave', ''))
    if rel is None:
        messages.error(request, 'Relatório não encontrado no calendário do projeto.')
        return _voltar(projeto)
    if rel['entrega']:
        messages.error(request, 'Este relatório já tem entrega registrada.')
        return _voltar(projeto)
    form = EntregaRelatorioForm(request.POST)
    if not form.is_valid():
        _erros(request, form)
        return _voltar(projeto)
    entrega = form.save(commit=False)
    entrega.projeto = projeto
    entrega.chave = rel['chave']
    entrega.tipo = rel['tipo'].lower()
    entrega.vencimento = rel['prazo']
    entrega.registrado_por = request.user
    entrega.save()
    historico.registrar(
        projeto, 'relatorio', usuario=request.user,
        descricao=(f'Relatório {rel["tipo"].lower()} (vencimento {rel["prazo"]:%d/%m/%Y}) entregue em '
                   f'{entrega.entregue_em:%d/%m/%Y}.' + (f' {entrega.observacao}' if entrega.observacao else '')))
    messages.success(request, 'Entrega do relatório registrada.')
    return _voltar(projeto)


@login_required
@require_POST
def remover_entrega_relatorio(request, projeto_id, entrega_id):
    projeto = _projeto_editavel(request, projeto_id)
    if projeto is None:
        return redirect('lista_projetos')
    entrega = get_object_or_404(EntregaRelatorio, pk=entrega_id, projeto=projeto)
    historico.registrar(
        projeto, 'relatorio', usuario=request.user,
        descricao=f'Registro de entrega do relatório {entrega.get_tipo_display().lower()} '
                  f'(vencimento {entrega.vencimento:%d/%m/%Y}) desfeito.')
    entrega.delete()
    messages.success(request, 'Registro de entrega desfeito.')
    return _voltar(projeto)


# --- Demandas -----------------------------------------------------------------------

@login_required
@require_POST
def salvar_demandas(request, projeto_id):
    projeto = _projeto_editavel(request, projeto_id)
    if projeto is None:
        return redirect('lista_projetos')
    form = DemandasForm(request.POST)
    if not form.is_valid():
        _erros(request, form)
        return _voltar(projeto)
    antes = historico.foto(projeto)
    demandas = list(form.cleaned_data['demandas'])
    outra = form.cleaned_data['outra'].strip()
    if outra:
        demandas.append(DemandaCentro.objects.get_or_create(nome=outra[:255])[0])
    projeto.demandas.set(demandas)
    historico.registrar_diferencas(projeto, antes, request.user)
    messages.success(request, 'Demandas salvas.')
    return _voltar(projeto)


# --- Produtos -----------------------------------------------------------------------

@login_required
@require_POST
def adicionar_produto(request, projeto_id):
    projeto = _projeto_editavel(request, projeto_id)
    if projeto is None:
        return redirect('lista_projetos')
    form = ProdutoForm(request.POST, admin=eh_admin(request.user))
    if not form.is_valid():
        _erros(request, form)
        return _voltar(projeto)
    produto = form.save(commit=False)
    produto.projeto = projeto
    produto.registrado_por = request.user
    produto.save()
    historico.registrar(
        projeto, 'produto', usuario=request.user,
        descricao=f'Produto {produto.get_situacao_display().lower()} incluído: {produto}.')
    messages.success(request, 'Produto incluído.')
    return _voltar(projeto)


@login_required
@require_POST
def marcar_produto_gerado(request, projeto_id, produto_id):
    """Só administradores mudam a situação de um produto."""
    projeto = _projeto_editavel(request, projeto_id)
    if projeto is None:
        return redirect('lista_projetos')
    produto = get_object_or_404(ProdutoCientifico, pk=produto_id, projeto=projeto)
    titulo = request.POST.get('titulo', '').strip()
    if not titulo and not produto.titulo:
        messages.error(request, 'Informe o título do produto gerado.')
        return _voltar(projeto)
    produto.situacao = ProdutoCientifico.GERADO
    if titulo:
        produto.titulo = titulo[:500]
    data_txt = request.POST.get('data', '').strip()
    if data_txt:
        try:
            produto.data = date.fromisoformat(data_txt)
        except ValueError:
            pass
    link = request.POST.get('link', '').strip()
    if link:
        produto.link = link[:500]
    produto.save()
    historico.registrar(projeto, 'produto', usuario=request.user,
                        descricao=f'Produto esperado passou a gerado: {produto}.')
    messages.success(request, 'Produto marcado como gerado.')
    return _voltar(projeto)


@login_required
@require_POST
def remover_produto(request, projeto_id, produto_id):
    projeto = _projeto_editavel(request, projeto_id)
    if projeto is None:
        return redirect('lista_projetos')
    produto = get_object_or_404(ProdutoCientifico, pk=produto_id, projeto=projeto)
    historico.registrar(projeto, 'produto', usuario=request.user,
                        descricao=f'Produto {produto.get_situacao_display().lower()} removido: {produto}.')
    produto.delete()
    messages.success(request, 'Produto removido.')
    return _voltar(projeto)


# --- Financeiro realizado -------------------------------------------------------------

@login_required
@require_POST
def adicionar_lancamento(request, projeto_id):
    projeto = _projeto_editavel(request, projeto_id)
    if projeto is None:
        return redirect('lista_projetos')
    form = LancamentoForm(request.POST)
    if not form.is_valid():
        _erros(request, form)
        return _voltar(projeto)
    lanc = form.save(commit=False)
    lanc.projeto = projeto
    lanc.registrado_por = request.user
    lanc.save()
    quanto = (f'{lanc.quantidade} paciente(s)' if lanc.categoria == LancamentoFinanceiro.RECRUTAMENTO
              else f'R$ {historico._texto(lanc.valor)}')
    historico.registrar(
        projeto, 'lancamento', usuario=request.user,
        descricao=f'{lanc.get_categoria_display()}: {quanto} em {lanc.data:%d/%m/%Y}'
                  + (f' ({lanc.item})' if lanc.item else '') + '.')
    messages.success(request, 'Lançamento incluído.')
    return _voltar(projeto)


@login_required
@require_POST
def remover_lancamento(request, projeto_id, lancamento_id):
    projeto = _projeto_editavel(request, projeto_id)
    if projeto is None:
        return redirect('lista_projetos')
    lanc = get_object_or_404(LancamentoFinanceiro, pk=lancamento_id, projeto=projeto)
    historico.registrar(projeto, 'lancamento', usuario=request.user,
                        descricao=f'Lançamento removido: {lanc.get_categoria_display()} de {lanc.data:%d/%m/%Y}.')
    lanc.delete()
    messages.success(request, 'Lançamento removido.')
    return _voltar(projeto)


# --- Pendências com o pesquisador ------------------------------------------------------

@login_required
@require_POST
def abrir_pendencia(request, projeto_id):
    projeto = _projeto_editavel(request, projeto_id)
    if projeto is None:
        return redirect('lista_projetos')
    if projeto.pendencias.filter(retornou_em__isnull=True).exists():
        messages.error(request, 'Já há uma pendência aberta: registre o retorno antes de abrir outra.')
        return _voltar(projeto)
    form = PendenciaForm(request.POST)
    if not form.is_valid():
        _erros(request, form)
        return _voltar(projeto)
    pendencia = form.save(commit=False)
    pendencia.projeto = projeto
    pendencia.registrado_por = request.user
    pendencia.save()
    historico.registrar(projeto, 'pendencia', usuario=request.user,
                        descricao=f'Devolvido ao pesquisador em {pendencia.enviado_em:%d/%m/%Y}: {pendencia.motivo}')
    messages.success(request, 'Projeto devolvido ao pesquisador.')
    return _voltar(projeto)


@login_required
@require_POST
def fechar_pendencia(request, projeto_id, pendencia_id):
    projeto = _projeto_editavel(request, projeto_id)
    if projeto is None:
        return redirect('lista_projetos')
    pendencia = get_object_or_404(PendenciaPesquisador, pk=pendencia_id, projeto=projeto, retornou_em__isnull=True)
    form = RetornoPendenciaForm(request.POST, pendencia=pendencia)
    if not form.is_valid():
        _erros(request, form)
        return _voltar(projeto)
    pendencia.retornou_em = form.cleaned_data['retornou_em']
    pendencia.save(update_fields=['retornou_em'])
    dias = (pendencia.retornou_em - pendencia.enviado_em).days
    historico.registrar(projeto, 'pendencia', usuario=request.user,
                        descricao=f'Pesquisador retornou em {pendencia.retornou_em:%d/%m/%Y} ({dias} dia(s) parado).')
    messages.success(request, 'Retorno do pesquisador registrado.')
    return _voltar(projeto)


# --- Ajustes › Produtos esperados ----------------------------------------------------------

@login_required
def produtos_esperados(request):
    """Produtos que se esperam de cada detalhamento (sugestão para os administradores)."""
    if not eh_admin(request.user):
        messages.error(request, 'Você não tem permissão para acessar os ajustes.')
        return redirect('lista_projetos')

    from . import classificacao as regras
    ordem = {nome: i for i, nome in enumerate(regras.CLASSIFICACOES)}
    subtipos = sorted(SubTipoPesquisa.objects.select_related('tipo'),
                      key=lambda s: (ordem.get(s.tipo_id, 99), s.id))
    escolhido = None
    if request.GET.get('detalhamento') or request.POST.get('detalhamento'):
        escolhido = get_object_or_404(
            SubTipoPesquisa, pk=request.GET.get('detalhamento') or request.POST.get('detalhamento'))

    form = None
    if escolhido:
        atuais = [s.tipo_produto for s in SugestaoProdutoEsperado.objects.filter(subtipo=escolhido)]
        if request.method == 'POST':
            form = ProdutosEsperadosForm(request.POST)
            if form.is_valid():
                SugestaoProdutoEsperado.objects.filter(subtipo=escolhido).delete()
                SugestaoProdutoEsperado.objects.bulk_create([
                    SugestaoProdutoEsperado(subtipo=escolhido, tipo_produto=t) for t in form.cleaned_data['tipos']
                ])
                messages.success(request, f'Produtos esperados de "{escolhido.nome_sub_tipo}" salvos.')
                return redirect(reverse('produtos_esperados') + f'?detalhamento={escolhido.pk}')
        else:
            form = ProdutosEsperadosForm(initial={'tipos': atuais})

    contagem = dict(SugestaoProdutoEsperado.objects.values_list('subtipo').annotate(n=Count('id')))
    return render(request, 'projetos/produtos_esperados.html', {
        'subtipos': [(s, contagem.get(s.pk, 0)) for s in subtipos],
        'escolhido': escolhido,
        'form': form,
    })
