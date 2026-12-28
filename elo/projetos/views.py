from datetime import date

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from .models import FundacaoInterveniente, OrganizacaoIntermediadora, TipoInstrumento, DesenhoEstudo, IntervencaoTestada, TecnicaColeta, DelineamentoMetodologico, Projeto, Participacao, Unidade, ClassificacaoInstitucional, TipoPesquisa, SubTipoPesquisa, LinhaPesquisa, EspecialidadeProponente, InstituicaoProponente, HospitalHubBrasil, Envolve, ParceriaHospital, VinculoPesquisador, FuncaoPesquisador, ConfiguracaoAviso, AvisoEnviado, ProvedorFomento, ConfiguracaoAlertas, TipoAviso, EntregaRelatorio
from .notificacoes import enviar_aviso_nis, notificar_nis_se_preciso, obter_lider, FUNCAO_LIDER
from .alertas import situacao_relatorios
from contas.models import Pesquisador
from . import historico
from django.db.models import Exists, OuterRef
from .models import PendenciaPesquisador, ProrrogacaoColeta
from .forms import (
    ConfiguracaoAlertasForm, ConfiguracaoAvisoForm, DelineamentoForm, EnvolveForm, FomentoFormSet,
    ParceriaHospitalForm,
    ParticipacaoForm, ProjetoEditForm, ProjetoForm, TipoAvisoForm,
    _garantir_funcoes_participacao_iniciais,
)



def _formatar_trimestre(data):
    if not data:
        return '-'

    trimestre = ((data.month - 1) // 3) + 1
    return f'{trimestre}o trimestre ({data.year})'


def _formatar_bimestre(data):
    if not data:
        return '-'

    bimestre = ((data.month - 1) // 2) + 1
    return f'{bimestre}o bimestre ({data.year})'


def _formatar_duracao_em_dias(data_inicio, data_fim):
    if not data_inicio or not data_fim:
        return '-'

    dias = (data_fim - data_inicio).days
    if dias < 0:
        return f'{abs(dias)} dias (ordem de datas invertida)'
    return f'{dias} dias'

def _somente_admin(request):
    return request.user.is_staff or request.user.is_superuser


@login_required
def gerenciar_avisos(request):
    """Lista os tipos de aviso e permite cadastrar um novo."""
    if not _somente_admin(request):
        messages.error(request, 'Você não tem permissão para gerenciar avisos.')
        return redirect('lista_projetos')

    if request.method == 'POST':
        form = TipoAvisoForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Tipo de aviso cadastrado com sucesso!')
            return redirect('gerenciar_avisos')
        messages.error(request, 'Erro ao cadastrar o tipo de aviso. Verifique os dados.')
    else:
        form = TipoAvisoForm()

    tipos = TipoAviso.objects.all()
    return render(request, 'projetos/gerenciar_avisos.html', {'form': form, 'tipos': tipos})


@login_required
def editar_aviso(request, pk):
    if not _somente_admin(request):
        messages.error(request, 'Você não tem permissão para editar avisos.')
        return redirect('lista_projetos')

    tipo = get_object_or_404(TipoAviso, pk=pk)
    if request.method == 'POST':
        form = TipoAvisoForm(request.POST, instance=tipo)
        if form.is_valid():
            form.save()
            messages.success(request, 'Tipo de aviso atualizado com sucesso!')
            return redirect('gerenciar_avisos')
        messages.error(request, 'Erro ao atualizar o tipo de aviso.')
    else:
        form = TipoAvisoForm(instance=tipo)

    return render(request, 'projetos/editar_aviso.html', {'form': form, 'tipo': tipo})


@login_required
@require_POST
def remover_aviso(request, pk):
    if not _somente_admin(request):
        messages.error(request, 'Você não tem permissão para remover avisos.')
        return redirect('lista_projetos')

    tipo = get_object_or_404(TipoAviso, pk=pk)
    nome = tipo.nome
    tipo.delete()
    messages.success(request, f'Tipo de aviso "{nome}" removido.')
    return redirect('gerenciar_avisos')


@login_required
def ajustes(request):
    """Página de ajustes gerais do sistema (config. dos alertas de CEP/relatório)."""
    if not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, 'Você não tem permissão para acessar os ajustes.')
        return redirect('lista_projetos')

    config = ConfiguracaoAlertas.carregar()
    if request.method == 'POST':
        form = ConfiguracaoAlertasForm(request.POST, instance=config)
        if form.is_valid():
            form.save()
            messages.success(request, 'Ajustes salvos com sucesso!')
            return redirect('ajustes')
        messages.error(request, 'Erro ao salvar os ajustes. Verifique os dados.')
    else:
        form = ConfiguracaoAlertasForm(instance=config)

    return render(request, 'projetos/ajustes.html', {'form': form})


@login_required
def criar_unidade_ajax(request):
    """View AJAX para criar nova unidade"""
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        nome = request.POST.get('nome_unidade', '').strip()
        if nome:
            unidade, created = Unidade.objects.get_or_create(nome_unidade=nome)
            return JsonResponse({
                'success': True,
                'id': unidade.pk,
                'nome': unidade.nome_unidade,
                'created': created
            })
        else:
            return JsonResponse({
                'success': False,
                'error': 'Nome da unidade não pode estar vazio'
            }, status=400)
    return JsonResponse({'error': 'Método não permitido'}, status=405)


@login_required
def criar_hospital_ajax(request):
    """View AJAX para criar novo hospital parceiro"""
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        nome = request.POST.get('nome_hospital', '').strip()
        if nome:
            hospital, created = HospitalHubBrasil.objects.get_or_create(nome_hospital=nome)
            return JsonResponse({
                'success': True,
                'id': hospital.pk,
                'nome': hospital.nome_hospital,
                'created': created
            })
        else:
            return JsonResponse({
                'success': False,
                'error': 'Nome do hospital não pode estar vazio'
            }, status=400)
    return JsonResponse({'error': 'Método não permitido'}, status=405)


# Listas da metodologia que aceitam opção nova: nome na URL -> modelo.
# Listas de domínio simples (campo "nome") com botão de criar no formulário do projeto.
LISTAS_METODOLOGIA = {
    'desenho': DesenhoEstudo,
    'intervencao': IntervencaoTestada,
    'tecnica': TecnicaColeta,
    'intermediadora': OrganizacaoIntermediadora,
    'instrumento': TipoInstrumento,
    'fundacao': FundacaoInterveniente,
}


@login_required
def criar_opcao_metodologia_ajax(request, lista):
    """View AJAX para criar uma opção nova numa lista da metodologia."""
    modelo = LISTAS_METODOLOGIA.get(lista)
    if modelo is None:
        return JsonResponse({'success': False, 'error': 'Lista inválida.'}, status=404)
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        nome = request.POST.get('nome', '').strip()
        if not nome:
            return JsonResponse({'success': False, 'error': 'O nome não pode estar vazio'}, status=400)
        obj, created = modelo.objects.get_or_create(nome=nome[:255])
        return JsonResponse({'success': True, 'id': obj.pk, 'nome': obj.nome, 'created': created})
    return JsonResponse({'error': 'Método não permitido'}, status=405)


@login_required
def criar_sub_tipo_pesquisa_ajax(request):
    """View AJAX para criar novo sub-tipo de pesquisa vinculado a um tipo."""
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        nome = request.POST.get('nome_sub_tipo', '').strip()
        tipo_nome = request.POST.get('tipo', '').strip()
        if not tipo_nome:
            return JsonResponse({
                'success': False,
                'error': 'Selecione primeiro a classificação institucional.'
            }, status=400)
        tipo = TipoPesquisa.objects.filter(nome_tipo=tipo_nome).first()
        if not tipo:
            return JsonResponse({
                'success': False,
                'error': 'Classificação institucional inválida.'
            }, status=400)
        if nome:
            sub_tipo, created = SubTipoPesquisa.objects.get_or_create(
                nome_sub_tipo=nome, tipo=tipo
            )
            return JsonResponse({
                'success': True,
                'id': sub_tipo.pk,
                'nome': sub_tipo.nome_sub_tipo,
                'tipo': tipo.nome_tipo,
                'created': created,
            })
        return JsonResponse({
            'success': False,
            'error': 'Nome do detalhamento não pode estar vazio'
        }, status=400)
    return JsonResponse({'error': 'Método não permitido'}, status=405)


@login_required
def criar_linha_pesquisa_ajax(request):
    """View AJAX para criar nova linha de pesquisa"""
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        nome = request.POST.get('nome_linha', '').strip()
        if nome:
            linha, created = LinhaPesquisa.objects.get_or_create(nome_linha=nome)
            return JsonResponse({
                'success': True,
                'id': linha.pk,
                'nome': linha.nome_linha,
                'created': created
            })
        else:
            return JsonResponse({
                'success': False,
                'error': 'Nome da linha de pesquisa não pode estar vazio'
            }, status=400)
    return JsonResponse({'error': 'Método não permitido'}, status=405)


@login_required
def criar_especialidade_ajax(request):
    """View AJAX para criar nova especialidade do proponente"""
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        nome = request.POST.get('nome_especialidade', '').strip()
        if nome:
            especialidade, created = EspecialidadeProponente.objects.get_or_create(nome_especialidade=nome)
            return JsonResponse({
                'success': True,
                'id': especialidade.pk,
                'nome': especialidade.nome_especialidade,
                'created': created
            })
        else:
            return JsonResponse({
                'success': False,
                'error': 'Nome da especialidade não pode estar vazio'
            }, status=400)
    return JsonResponse({'error': 'Método não permitido'}, status=405)


@login_required
def criar_instituicao_ajax(request):
    """View AJAX para criar nova instituição proponente"""
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        nome = request.POST.get('nome_instituicao', '').strip()
        if nome:
            instituicao, created = InstituicaoProponente.objects.get_or_create(nome_instituicao=nome)
            return JsonResponse({
                'success': True,
                'id': instituicao.pk,
                'nome': instituicao.nome_instituicao,
                'created': created
            })
        else:
            return JsonResponse({
                'success': False,
                'error': 'Nome da instituição não pode estar vazio'
            }, status=400)
    return JsonResponse({'error': 'Método não permitido'}, status=405)


@login_required
def criar_provedor_fomento_ajax(request):
    """View AJAX para criar novo provedor de fomento"""
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        nome = request.POST.get('nome_provedor', '').strip()
        if nome:
            provedor, created = ProvedorFomento.objects.get_or_create(nome_provedor=nome)
            return JsonResponse({
                'success': True,
                'id': provedor.pk,
                'nome': provedor.nome_provedor,
                'created': created
            })
        else:
            return JsonResponse({
                'success': False,
                'error': 'Nome do provedor não pode estar vazio'
            }, status=400)
    return JsonResponse({'error': 'Método não permitido'}, status=405)


@login_required
def criar_funcao_ajax(request):
    """View AJAX para criar nova função do pesquisador"""
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        nome = request.POST.get('nome_funcao', '').strip()
        if nome:
            funcao, created = FuncaoPesquisador.objects.get_or_create(nome_funcao=nome)
            return JsonResponse({
                'success': True,
                'id': funcao.pk,
                'nome': funcao.nome_funcao,
                'created': created
            })
        else:
            return JsonResponse({
                'success': False,
                'error': 'Nome da função não pode estar vazio'
            }, status=400)
    return JsonResponse({'error': 'Método não permitido'}, status=405)


@login_required
def lista_projetos(request):
    # Se o usuário for admin/staff, mostra todos os projetos
    if request.user.is_staff or request.user.is_superuser:
        projetos = Projeto.objects.select_related('metodologia').prefetch_related('participacao_set__pesquisador__user', 'participacao_set__funcao', 'classificacoes', 'fomentos_projeto__fonte', 'entregas_relatorio').annotate(
            tem_prorrogacao=Exists(ProrrogacaoColeta.objects.filter(projeto=OuterRef('pk'))),
            pendencia_aberta=Exists(PendenciaPesquisador.objects.filter(projeto=OuterRef('pk'), retornou_em__isnull=True))).all()
    else:
        # Filtrar apenas projetos em que o usuário logado participa
        try:
            pesquisador = Pesquisador.objects.get(user=request.user)
            projetos = Projeto.objects.filter(
                participacao__pesquisador=pesquisador
            ).select_related('metodologia').prefetch_related('participacao_set__pesquisador__user', 'participacao_set__funcao', 'classificacoes', 'fomentos_projeto__fonte', 'entregas_relatorio').annotate(
            tem_prorrogacao=Exists(ProrrogacaoColeta.objects.filter(projeto=OuterRef('pk'))),
            pendencia_aberta=Exists(PendenciaPesquisador.objects.filter(projeto=OuterRef('pk'), retornou_em__isnull=True))).distinct()
        except Pesquisador.DoesNotExist:
            # Se o usuário não é um pesquisador, não mostra nenhum projeto
            projetos = Projeto.objects.none()

    projetos = list(projetos)
    for projeto in projetos:
        setattr(projeto, 'trimestre_aprovacao_inst', _formatar_trimestre(projeto.data_aprovacao_inst))
        setattr(projeto, 'bimestre_aprovacao_inst', _formatar_bimestre(projeto.data_aprovacao_inst))
        setattr(projeto, 'tempo_aprovacao_entrada_sig', _formatar_duracao_em_dias(
            projeto.data_ent_sig,
            projeto.data_aprovacao_inst,
        ))
        setattr(projeto, 'tempo_aprovacao_liberacao_analise', _formatar_duracao_em_dias(
            projeto.data_lib_analise,
            projeto.data_aprovacao_inst,
        ))
        setattr(projeto, 'lider_principal', _obter_nome_principal(projeto))
        delineamento = getattr(projeto, 'metodologia', None)  # sem metodologia: None
        setattr(projeto, 'metodologia_rotulo', delineamento.get_metodologia_display() if delineamento else '')
        fomentos = list(projeto.fomentos_projeto.all())
        projeto.tipos_fomento_texto = ' | '.join(dict.fromkeys(f.tipo for f in fomentos))
        projeto.fontes_fomento_texto = ' | '.join(dict.fromkeys(f.fonte_id for f in fomentos if f.fonte_id))
        projeto.e_patrocinado = projeto.patrocinado

    from .alertas import calcular_alertas
    from .notificacoes import montar_cobranca_email
    from .models import ConfiguracaoAlertas
    config_alertas = ConfiguracaoAlertas.carregar()
    alertas = calcular_alertas(projetos, config=config_alertas)
    alertas_cep = [a for a in alertas if a['tipo'] == 'cep']
    alertas_relatorio = [a for a in alertas if a['tipo'] == 'relatorio']

    # Anexa a cada projeto os alertas que possui (dict com descricao/prazo/atraso
    # ou None), para a coluna "Alerta" e o popup de cobrança. calcular_alertas
    # referencia os mesmos objetos da lista projetos.
    for projeto in projetos:
        projeto.alerta_cep = None
        projeto.alerta_relatorio = None
    for a in alertas:
        # Monta a prévia editável do e-mail (assunto/mensagem/destinatário).
        pesquisador, assunto, mensagem = montar_cobranca_email(
            a['projeto'], a['tipo'], config=config_alertas
        )
        a['assunto'] = assunto
        a['mensagem'] = mensagem
        a['destinatario'] = (pesquisador.user.email or '').strip() if pesquisador else ''
        if a['tipo'] == 'cep':
            a['projeto'].alerta_cep = a
        elif a['tipo'] == 'relatorio':
            a['projeto'].alerta_relatorio = a

    return render(request, 'projetos/lista_projetos.html', {
        'projetos': projetos,
        'alertas': alertas,
        'alertas_cep': alertas_cep,
        'alertas_relatorio': alertas_relatorio,
        'hoje': timezone.localdate(),
    })


def _obter_nome_principal(projeto):
    """Nome do pesquisador principal do projeto (para exibição e filtro)."""
    principal = None
    for participacao in projeto.participacao_set.all():
        if participacao.funcao and participacao.funcao.nome_funcao == FUNCAO_LIDER:
            principal = participacao
            break
    if principal is None:
        primeira = next(iter(projeto.participacao_set.all()), None)
        principal = primeira
    if principal is None:
        return ''
    user = principal.pesquisador.user
    return user.get_full_name() or user.username

def _registrar_prorrogacao(projeto, fim_anterior, motivo, usuario):
    """Mudar um fim de coleta que já estava preenchido conta como prorrogação."""
    if not fim_anterior or not projeto.fim_coleta or projeto.fim_coleta == fim_anterior:
        return None
    motivo = (motivo or '').strip()
    prorrogacao = ProrrogacaoColeta.objects.create(
        projeto=projeto, fim_anterior=fim_anterior, fim_novo=projeto.fim_coleta, motivo=motivo,
        registrado_por=usuario if usuario.is_authenticated else None)
    historico.registrar(
        projeto, 'prorrogacao', usuario=usuario,
        descricao=f'Fim da coleta de {fim_anterior:%d/%m/%Y} para {projeto.fim_coleta:%d/%m/%Y}.'
                  + (f' Motivo: {motivo}' if motivo else ''))
    return prorrogacao


def _avisar_resultado_nis(request, resultado):
    if resultado is None:
        return
    sucesso, detalhe = resultado
    (messages.success if sucesso else messages.warning)(request, detalhe)


@login_required
def cadastro_projeto(request):
    if request.method == 'POST':
        form = ProjetoForm(request.POST)
        met_form = DelineamentoForm(request.POST, obrigatoria=True)
        fomento_formset = FomentoFormSet(request.POST, instance=Projeto(), prefix='fomentos')
        validos = [form.is_valid(), met_form.is_valid(), fomento_formset.is_valid()]
        if all(validos):
            projeto = form.save()
            met_form.salvar(projeto)
            fomento_formset.instance = projeto
            fomento_formset.save()
            
            # Adicionar o usuário atual como pesquisador principal do projeto
            try:
                pesquisador = Pesquisador.objects.get(user=request.user)
                _garantir_funcoes_participacao_iniciais()
                funcao_lider, _ = FuncaoPesquisador.objects.get_or_create(nome_funcao=FUNCAO_LIDER)
                Participacao.objects.create(
                    pesquisador=pesquisador,
                    projeto=projeto,
                    funcao=funcao_lider
                )
            except Pesquisador.DoesNotExist:
                messages.warning(request, 'Projeto criado, mas você não possui um perfil de pesquisador.')
            
            historico.registrar(projeto, 'criacao', usuario=request.user, descricao='Projeto cadastrado no ELO.')
            messages.success(request, 'Projeto cadastrado com sucesso!')
            _avisar_resultado_nis(request, notificar_nis_se_preciso(projeto, usuario=request.user))
            return redirect('lista_projetos')
    else:
        form = ProjetoForm()
        met_form = DelineamentoForm(obrigatoria=True)
        fomento_formset = FomentoFormSet(instance=Projeto(), prefix='fomentos')

    return render(request, 'projetos/cadastro_projeto.html', {
        'form': form, 'met_form': met_form, 'fomento_formset': fomento_formset,
    })

@login_required
def editar_projeto(request, projeto_id):
    # Verificar se o usuário é admin
    if not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, 'Você não tem permissão para editar projetos.')
        return redirect('lista_projetos')
    
    projeto = get_object_or_404(Projeto, sig_id_projeto=projeto_id)
    
    delineamento = DelineamentoMetodologico.objects.filter(projeto=projeto).first()
    if request.method == 'POST':
        form = ProjetoEditForm(request.POST, instance=projeto)
        met_form = DelineamentoForm(request.POST, instance=delineamento)
        fomento_formset = FomentoFormSet(request.POST, instance=projeto, prefix='fomentos')
        antes = historico.foto(projeto)
        fim_anterior = Projeto.objects.filter(pk=projeto.pk).values_list('fim_coleta', flat=True).first()
        validos = [form.is_valid(), met_form.is_valid(), fomento_formset.is_valid()]
        if all(validos):
            form.save()
            met_form.salvar(projeto)
            fomento_formset.save()
            _registrar_prorrogacao(projeto, fim_anterior, form.cleaned_data.get('motivo_prorrogacao', ''),
                                   request.user)
            historico.registrar_diferencas(projeto, antes, request.user)
            messages.success(request, 'Projeto atualizado com sucesso!')
            _avisar_resultado_nis(request, notificar_nis_se_preciso(projeto, usuario=request.user))
            return redirect('editar_projeto', projeto_id=projeto.sig_id_projeto)
    else:
        form = ProjetoEditForm(instance=projeto)
        met_form = DelineamentoForm(instance=delineamento)
        fomento_formset = FomentoFormSet(instance=projeto, prefix='fomentos')
    
    # Formulários para adicionar vínculos
    participacao_form = ParticipacaoForm(projeto=projeto)
    envolve_form = EnvolveForm(projeto=projeto)
    hospital_form = ParceriaHospitalForm(projeto=projeto)
    
    # Lista de participantes atuais
    participacoes = Participacao.objects.filter(projeto=projeto).select_related('pesquisador__user')
    envolvimentos = Envolve.objects.filter(projeto=projeto).select_related('unidade')
    parcerias_hospitalares = ParceriaHospital.objects.filter(projeto=projeto).select_related('hospital')

    # Avisos periódicos
    config_aviso = ConfiguracaoAviso.carregar()
    aviso_form = ConfiguracaoAvisoForm(instance=config_aviso)
    avisos_enviados = AvisoEnviado.objects.filter(projeto=projeto).select_related('pesquisador__user')
    lider = obter_lider(projeto)

    context = {
        'form': form,
        'met_form': met_form,
        'fomento_formset': fomento_formset,
        'projeto': projeto,
        'participacao_form': participacao_form,
        'envolve_form': envolve_form,
        'hospital_form': hospital_form,
        'participacoes': participacoes,
        'envolvimentos': envolvimentos,
        'parcerias_hospitalares': parcerias_hospitalares,
        'aviso_form': aviso_form,
        'avisos_enviados': avisos_enviados,
        'lider_aviso': lider,
        'pendencia_aberta': next((p for p in projeto.pendencias.all() if p.aberta), None),
        'relatorios': situacao_relatorios(projeto, ConfiguracaoAlertas.carregar(), timezone.localdate()),
        'hoje': timezone.localdate(),
    }
    from .views_acompanhamento import contexto_acompanhamento
    context.update(contexto_acompanhamento(projeto, request.user))

    return render(request, 'projetos/editar_projeto.html', context)


def _voltar(request, projeto):
    destino = request.POST.get('next') or ''
    if not url_has_allowed_host_and_scheme(destino, allowed_hosts={request.get_host()},
                                           require_https=request.is_secure()):
        destino = reverse('editar_projeto', args=[projeto.sig_id_projeto])
    return redirect(destino)


@login_required
@require_POST
def registrar_entrega_relatorio(request, projeto_id):
    """Registra (ou corrige) a entrega de um relatório previsto do projeto."""
    if not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, 'Você não tem permissão para registrar entregas.')
        return redirect('lista_projetos')
    projeto = get_object_or_404(Projeto, sig_id_projeto=projeto_id)

    tipo = request.POST.get('tipo', '')
    periodo = (request.POST.get('periodo') or '').strip()
    try:
        vencimento = date.fromisoformat(request.POST.get('vencimento', ''))
        data_entrega = date.fromisoformat(request.POST.get('data_entrega', ''))
    except ValueError:
        messages.error(request, 'Informe a data de entrega do relatório.')
        return _voltar(request, projeto)
    if tipo not in dict(EntregaRelatorio.TIPO_CHOICES) or not periodo:
        messages.error(request, 'Relatório inválido.')
        return _voltar(request, projeto)
    if data_entrega > timezone.localdate():
        messages.error(request, 'A data de entrega não pode estar no futuro.')
        return _voltar(request, projeto)

    entrega, criada = EntregaRelatorio.objects.update_or_create(
        projeto=projeto, tipo=tipo, periodo=periodo,
        defaults={
            'vencimento': vencimento,
            'data_entrega': data_entrega,
            'observacao': (request.POST.get('observacao') or '').strip()[:255],
            'registrado_por': request.user,
        },
    )
    historico.registrar(
        projeto, 'relatorio', usuario=request.user,
        descricao=(f'Entrega do relatório {tipo.lower()} ({periodo}, vencimento {vencimento:%d/%m/%Y}) '
                   f'{"registrada" if criada else "corrigida"}: {data_entrega:%d/%m/%Y}.'
                   + (f' {entrega.observacao}' if entrega.observacao else '')))
    messages.success(
        request,
        f'Entrega do relatório {tipo.lower()} ({periodo}) de {projeto.sig_id_projeto} registrada '
        f'em {data_entrega:%d/%m/%Y}.',
    )
    return _voltar(request, projeto)


@login_required
@require_POST
def remover_entrega_relatorio(request, projeto_id, entrega_id):
    if not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, 'Você não tem permissão para remover entregas.')
        return redirect('lista_projetos')
    projeto = get_object_or_404(Projeto, sig_id_projeto=projeto_id)
    entrega = get_object_or_404(EntregaRelatorio, pk=entrega_id, projeto=projeto)
    historico.registrar(
        projeto, 'relatorio', usuario=request.user,
        descricao=f'Registro de entrega do relatório {entrega.tipo.lower()} ({entrega.periodo}) removido.')
    entrega.delete()
    messages.success(request, f'Registro de entrega do relatório {entrega.tipo.lower()} ({entrega.periodo}) removido.')
    return _voltar(request, projeto)


@login_required
@require_POST
def reenviar_nis(request, projeto_id):
    """Reenvia o aviso ao NIS (só administrador)."""
    if not _somente_admin(request):
        messages.error(request, 'Só administradores podem reenviar o aviso ao NIS.')
        return redirect('lista_projetos')
    projeto = get_object_or_404(Projeto, sig_id_projeto=projeto_id)
    if projeto.desenvolvimento_tecnologico not in Projeto.DT_COM_NIS or projeto.enviar_nis != 'sim':
        messages.error(request, 'Este projeto não está marcado para avaliação do NIS.')
    else:
        _avisar_resultado_nis(request, enviar_aviso_nis(projeto, usuario=request.user))
    return redirect('editar_projeto', projeto_id=projeto.sig_id_projeto)


@login_required
@require_POST
def enviar_cobranca_alerta(request, projeto_id, tipo):
    """Envia por e-mail a cobrança referente a um alerta (CEP ou relatório)."""
    if not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, 'Você não tem permissão para enviar cobranças.')
        return redirect('lista_projetos')

    projeto = get_object_or_404(Projeto, sig_id_projeto=projeto_id)
    if tipo not in ('cep', 'relatorio'):
        messages.error(request, 'Tipo de cobrança inválido.')
        return redirect('lista_projetos')

    from .notificacoes import enviar_cobranca_email
    # Assunto/mensagem podem vir editados pelo usuário no popup; se vazios,
    # a função usa o texto padrão da configuração.
    assunto = (request.POST.get('assunto') or '').strip()
    mensagem = (request.POST.get('mensagem') or '').strip()
    sucesso, detalhe = enviar_cobranca_email(
        projeto, tipo, assunto=assunto or None, mensagem=mensagem or None
    )
    if sucesso:
        messages.success(request, f'Cobrança enviada por e-mail. {detalhe}')
    else:
        messages.error(request, f'Não foi possível enviar a cobrança: {detalhe}')

    destino = request.POST.get('next') or ''
    if not url_has_allowed_host_and_scheme(destino, allowed_hosts={request.get_host()},
                                           require_https=request.is_secure()):
        destino = reverse('lista_projetos')
    return redirect(destino)


@login_required
def salvar_config_aviso(request, projeto_id):
    # Verificar se o usuário é admin
    if not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, 'Você não tem permissão para editar avisos.')
        return redirect('lista_projetos')

    projeto = get_object_or_404(Projeto, sig_id_projeto=projeto_id)
    config = ConfiguracaoAviso.carregar()

    if request.method == 'POST':
        form = ConfiguracaoAvisoForm(request.POST, instance=config)
        if form.is_valid():
            form.save()
            messages.success(request, 'Mensagem de aviso atualizada com sucesso!')
        else:
            messages.error(request, 'Erro ao salvar a configuração de avisos. Verifique os dados.')

    url = reverse('editar_projeto', args=[projeto.sig_id_projeto])
    return redirect(f'{url}#aba-avisos')

@login_required
def adicionar_pesquisador(request, projeto_id):
    # Verificar se o usuário é admin
    if not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, 'Você não tem permissão para adicionar pesquisadores.')
        return redirect('lista_projetos')
    
    projeto = get_object_or_404(Projeto, sig_id_projeto=projeto_id)
    
    if request.method == 'POST':
        form = ParticipacaoForm(request.POST, projeto=projeto)
        if form.is_valid():
            participacao = form.save(commit=False)
            participacao.projeto = projeto
            try:
                participacao.save()
                historico.registrar(projeto, 'equipe', usuario=request.user, descricao=(
                    f'{participacao.pesquisador} entrou na equipe'
                    + (f' como {participacao.funcao_id}' if participacao.funcao_id else '') + '.'))
                messages.success(request, f'Pesquisador adicionado com sucesso!')
            except Exception as e:
                messages.error(request, f'Erro ao adicionar pesquisador: {str(e)}')
        else:
            messages.error(request, 'Erro ao adicionar pesquisador. Verifique os dados.')
    
    return redirect('editar_projeto', projeto_id=projeto.sig_id_projeto)

@login_required
@require_POST
def remover_pesquisador(request, projeto_id, participacao_id):
    # Verificar se o usuário é admin
    if not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, 'Você não tem permissão para remover pesquisadores.')
        return redirect('lista_projetos')
    
    projeto = get_object_or_404(Projeto, sig_id_projeto=projeto_id)
    participacao = get_object_or_404(Participacao, id=participacao_id, projeto=projeto)
    
    pesquisador_nome = participacao.pesquisador.user.get_full_name() or participacao.pesquisador.user.username
    participacao.delete()
    historico.registrar(projeto, 'equipe', usuario=request.user, descricao=f'{pesquisador_nome} saiu da equipe.')
    messages.success(request, f'Pesquisador {pesquisador_nome} removido do projeto.')
    
    return redirect('editar_projeto', projeto_id=projeto.sig_id_projeto)


@login_required
def adicionar_unidade(request, projeto_id):
    # Verificar se o usuário é admin
    if not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, 'Você não tem permissão para adicionar unidades.')
        return redirect('lista_projetos')

    projeto = get_object_or_404(Projeto, sig_id_projeto=projeto_id)

    if request.method == 'POST':
        form = EnvolveForm(request.POST, projeto=projeto)
        if form.is_valid():
            unidade = form.cleaned_data['unidade']
            try:
                Envolve.objects.create(projeto=projeto, unidade=unidade)
                historico.registrar(projeto, 'vinculo', usuario=request.user,
                                    descricao=f'Unidade {unidade} incluída.')
                messages.success(request, 'Unidade adicionada com sucesso!')
            except Exception as e:
                messages.error(request, f'Erro ao adicionar unidade: {str(e)}')
        else:
            messages.error(request, 'Erro ao adicionar unidade. Verifique os dados.')

    return redirect('editar_projeto', projeto_id=projeto.sig_id_projeto)


@login_required
@require_POST
def remover_unidade(request, projeto_id, envolve_id):
    # Verificar se o usuário é admin
    if not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, 'Você não tem permissão para remover unidades.')
        return redirect('lista_projetos')

    projeto = get_object_or_404(Projeto, sig_id_projeto=projeto_id)
    envolve = get_object_or_404(Envolve, id=envolve_id, projeto=projeto)

    unidade_nome = envolve.unidade.nome_unidade
    envolve.delete()
    historico.registrar(projeto, 'vinculo', usuario=request.user, descricao=f'Unidade {unidade_nome} removida.')
    messages.success(request, f'Unidade {unidade_nome} removida do projeto.')

    return redirect('editar_projeto', projeto_id=projeto.sig_id_projeto)


@login_required
def adicionar_hospital(request, projeto_id):
    # Verificar se o usuário é admin
    if not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, 'Você não tem permissão para adicionar hospitais.')
        return redirect('lista_projetos')

    projeto = get_object_or_404(Projeto, sig_id_projeto=projeto_id)

    if request.method == 'POST':
        form = ParceriaHospitalForm(request.POST, projeto=projeto)
        if form.is_valid():
            hospital = form.cleaned_data['hospital']
            try:
                ParceriaHospital.objects.create(projeto=projeto, hospital=hospital)
                historico.registrar(projeto, 'vinculo', usuario=request.user,
                                    descricao=f'Hospital parceiro {hospital} incluído.')
                messages.success(request, 'Hospital adicionado com sucesso!')
            except Exception as e:
                messages.error(request, f'Erro ao adicionar hospital: {str(e)}')
        else:
            messages.error(request, 'Erro ao adicionar hospital. Verifique os dados.')

    return redirect('editar_projeto', projeto_id=projeto.sig_id_projeto)


@login_required
@require_POST
def remover_hospital(request, projeto_id, parceria_id):
    # Verificar se o usuário é admin
    if not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, 'Você não tem permissão para remover hospitais.')
        return redirect('lista_projetos')

    projeto = get_object_or_404(Projeto, sig_id_projeto=projeto_id)
    parceria = get_object_or_404(ParceriaHospital, id=parceria_id, projeto=projeto)

    hospital_nome = parceria.hospital.nome_hospital
    parceria.delete()
    historico.registrar(projeto, 'vinculo', usuario=request.user,
                        descricao=f'Hospital parceiro {hospital_nome} removido.')
    messages.success(request, f'Hospital {hospital_nome} removido do projeto.')

    return redirect('editar_projeto', projeto_id=projeto.sig_id_projeto)
