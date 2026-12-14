from django.shortcuts import redirect, render, get_object_or_404
from django.contrib.auth.views import LoginView
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required, user_passes_test
from django.urls import reverse_lazy
from django.views.generic import CreateView
from django.views.decorators.http import require_POST
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib import messages
from django import forms
from django.core.validators import MaxLengthValidator
from .models import Pesquisador, RegistroAcao, AcessoPagina
from . import acesso

# Create your views here.


class AdminOnlyAuthenticationForm(AuthenticationForm):
    error_messages = {
        **AuthenticationForm.error_messages,
        'invalid_login': 'Usuário ou senha incorretos. A senha diferencia maiúsculas de minúsculas.',
    }

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not (user.is_staff or user.is_superuser):
            raise forms.ValidationError(
                'Acesso permitido apenas para contas administrativas.',
                code='admin_only',
            )

class UserLoginView(LoginView):
    template_name = 'contas/login.html'
    authentication_form = AdminOnlyAuthenticationForm
    success_url = reverse_lazy('home')


def orcid_valido(orcid):
    """Confere o dígito verificador do ORCID (ISO 7064 MOD 11-2)."""
    digitos = orcid.replace('-', '')
    total = 0
    for d in digitos[:-1]:
        total = (total + int(d)) * 2
    resto = (12 - total % 11) % 11
    esperado = 'X' if resto == 10 else str(resto)
    return digitos[-1] == esperado


class _VinculoOrcidMixin:
    """Vínculo e ORCID: comuns ao cadastro e à edição do pesquisador."""

    def _preparar_vinculo_orcid(self):
        from projetos.forms import _garantir_vinculos_iniciais
        from projetos.models import VinculoPesquisador
        _garantir_vinculos_iniciais()
        campo = self.fields['vinculo']
        campo.queryset = VinculoPesquisador.objects.order_by('-conta_como_membro_hu', 'nome_vinculo')
        campo.empty_label = '-- Selecionar vínculo --'
        campo.label = 'Vínculo'
        orcid = self.fields['orcid']
        orcid.label = 'ORCID (opcional)'
        # Aceita colar o link (https://orcid.org/...); o valor gravado tem 19 caracteres.
        orcid.max_length = 60
        orcid.validators = [v for v in orcid.validators if not isinstance(v, MaxLengthValidator)]
        orcid.widget.attrs.update({
            'placeholder': '0000-0000-0000-0000', 'maxlength': '60', 'autocomplete': 'off'})

    def clean_orcid(self):
        orcid = (self.cleaned_data.get('orcid') or '').strip().upper()
        orcid = orcid.removeprefix('HTTPS://ORCID.ORG/').removeprefix('ORCID.ORG/')
        if not orcid:
            return ''
        if len(orcid) == 16 and '-' not in orcid:
            orcid = '-'.join(orcid[i:i + 4] for i in range(0, 16, 4))
        import re
        if not re.fullmatch(r'\d{4}-\d{4}-\d{4}-\d{3}[\dX]', orcid):
            raise forms.ValidationError('Use o formato 0000-0000-0000-0000 (o último dígito pode ser X).')
        if not orcid_valido(orcid):
            raise forms.ValidationError('ORCID inválido: confira os números (o dígito verificador não bate).')
        return orcid


class PesquisadorForm(_VinculoOrcidMixin, forms.ModelForm):
    nome = forms.CharField(max_length=150, label='Nome')
    ddd = forms.CharField(
        max_length=2,
        label='DDD',
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'Ex.: 61',
            'inputmode': 'numeric',
            'maxlength': '2',
        }),
    )
    celular = forms.CharField(
        max_length=25,
        label='Celular',
        required=False,
        widget=forms.TextInput(attrs={'placeholder': 'Ex.: 91234-5678'}),
    )
    email = forms.EmailField(label='E-mail')
    preferencia_comunicacao_celular = forms.BooleanField(
        label='Preferencia de contato por celular',
        required=False,
    )
    preferencia_comunicacao_email = forms.BooleanField(
        label='Preferencia de contato por e-mail',
        required=False,
    )

    field_order = [
        'nome',
        'vinculo',
        'orcid',
        'ddd',
        'celular',
        'preferencia_comunicacao_celular',
        'email',
        'preferencia_comunicacao_email',
    ]
    
    class Meta:
        model = Pesquisador
        fields = [
            'vinculo',
            'orcid',
            'celular',
            'preferencia_comunicacao_celular',
            'preferencia_comunicacao_email',
        ]
        labels = {
            'celular': 'Celular',
            'preferencia_comunicacao_celular': 'Preferencia de contato por celular',
            'preferencia_comunicacao_email': 'Preferencia de contato por e-mail',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._preparar_vinculo_orcid()

    def clean_ddd(self):
        ddd = (self.cleaned_data.get('ddd') or '').strip()
        if ddd and (not ddd.isdigit() or len(ddd) != 2):
            raise forms.ValidationError('Informe o DDD com 2 dígitos. Ex.: 61.')
        return ddd

    def clean(self):
        cleaned_data = super().clean()
        ddd = (cleaned_data.get('ddd') or '').strip()
        celular = (cleaned_data.get('celular') or '').strip()
        if ddd and not celular:
            self.add_error('celular', 'Informe o número do celular junto com o DDD.')
        return cleaned_data

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('Ja existe um pesquisador cadastrado com este e-mail.')
        return email

    def _build_unique_username(self, email):
        base = email.split('@')[0][:120] or 'pesquisador'
        candidate = base
        suffix = 1

        while User.objects.filter(username=candidate).exists():
            candidate = f'{base}_{suffix}'
            suffix += 1

        return candidate
    
    def save(self, commit=True):
        pesquisador = super().save(commit=False)
        email = self.cleaned_data['email']
        nome = self.cleaned_data['nome']

        ddd = (self.cleaned_data.get('ddd') or '').strip()
        celular = (self.cleaned_data.get('celular') or '').strip()
        if ddd and celular:
            pesquisador.celular = f'({ddd}) {celular}'

        # Cria uma conta tecnica inativa somente para manter integridade do relacionamento.
        user = User.objects.create_user(
            username=self._build_unique_username(email),
            email=email,
            first_name=nome,
            last_name=''
        )
        user.set_unusable_password()
        user.is_active = False
        user.save(update_fields=['password', 'is_active'])

        pesquisador.user = user
        if commit:
            pesquisador.save()
        return pesquisador


class UserCadastroView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    form_class = PesquisadorForm
    template_name = 'contas/cadastro.html'
    success_url = reverse_lazy('cadastro')

    def test_func(self):
        return self.request.user.is_staff or self.request.user.is_superuser

    def handle_no_permission(self):
        messages.error(self.request, 'Apenas administradores podem cadastrar pesquisadores.')
        return redirect('lista_projetos')

    def form_valid(self, form):
        messages.success(self.request, 'Pesquisador cadastrado com sucesso.')
        return super().form_valid(form)


def _separar_ddd_celular(celular):
    """Extrai (ddd, numero) de um celular no formato '(DD) numero'."""
    celular = (celular or '').strip()
    if celular.startswith('(') and ')' in celular:
        ddd = celular[1:celular.index(')')].strip()
        numero = celular[celular.index(')') + 1:].strip()
        return ddd, numero
    return '', celular


class PesquisadorEditForm(_VinculoOrcidMixin, forms.ModelForm):
    """Edição dos dados de um pesquisador já cadastrado."""
    nome = forms.CharField(max_length=150, label='Nome')
    ddd = forms.CharField(
        max_length=2,
        label='DDD',
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'Ex.: 61',
            'inputmode': 'numeric',
            'maxlength': '2',
        }),
    )
    celular = forms.CharField(
        max_length=25,
        label='Celular',
        required=False,
        widget=forms.TextInput(attrs={'placeholder': 'Ex.: 91234-5678'}),
    )
    email = forms.EmailField(label='E-mail')

    field_order = [
        'nome', 'formacao', 'vinculo', 'orcid', 'ddd', 'celular',
        'preferencia_comunicacao_celular', 'email',
        'preferencia_comunicacao_email', 'whatsapp_apikey',
    ]

    class Meta:
        model = Pesquisador
        fields = [
            'formacao',
            'vinculo',
            'orcid',
            'celular',
            'preferencia_comunicacao_celular',
            'preferencia_comunicacao_email',
            'whatsapp_apikey',
        ]
        labels = {
            'formacao': 'Formação',
            'preferencia_comunicacao_celular': 'Preferência de contato por celular',
            'preferencia_comunicacao_email': 'Preferência de contato por e-mail',
            'whatsapp_apikey': 'Chave WhatsApp (CallMeBot)',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        user = self.instance.user
        self.fields['nome'].initial = user.get_full_name() or user.first_name
        self.fields['email'].initial = user.email
        ddd, numero = _separar_ddd_celular(self.instance.celular)
        self.fields['ddd'].initial = ddd
        self.fields['celular'].initial = numero
        self._preparar_vinculo_orcid()

    def clean_ddd(self):
        ddd = (self.cleaned_data.get('ddd') or '').strip()
        if ddd and (not ddd.isdigit() or len(ddd) != 2):
            raise forms.ValidationError('Informe o DDD com 2 dígitos. Ex.: 61.')
        return ddd

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        existe = User.objects.filter(email__iexact=email).exclude(pk=self.instance.user_id)
        if existe.exists():
            raise forms.ValidationError('Já existe outro pesquisador cadastrado com este e-mail.')
        return email

    def clean(self):
        cleaned_data = super().clean()
        ddd = (cleaned_data.get('ddd') or '').strip()
        celular = (cleaned_data.get('celular') or '').strip()
        if ddd and not celular:
            self.add_error('celular', 'Informe o número do celular junto com o DDD.')
        return cleaned_data

    def save(self, commit=True):
        pesquisador = super().save(commit=False)
        ddd = (self.cleaned_data.get('ddd') or '').strip()
        celular = (self.cleaned_data.get('celular') or '').strip()
        if ddd and celular:
            pesquisador.celular = f'({ddd}) {celular}'
        else:
            pesquisador.celular = celular or None

        user = pesquisador.user
        user.first_name = self.cleaned_data['nome']
        user.email = self.cleaned_data['email']
        user.save(update_fields=['first_name', 'email'])

        if commit:
            pesquisador.save()
        return pesquisador


def _admin_required(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)


@login_required
@user_passes_test(_admin_required)
def lista_pesquisadores(request):
    pesquisadores = (
        Pesquisador.objects.select_related('user').order_by('user__first_name', 'user__username')
    )
    return render(request, 'contas/lista_pesquisadores.html', {
        'pesquisadores': pesquisadores,
    })


@login_required
@user_passes_test(_admin_required)
def editar_pesquisador(request, pk):
    pesquisador = get_object_or_404(Pesquisador.objects.select_related('user'), pk=pk)

    if request.method == 'POST':
        form = PesquisadorEditForm(request.POST, instance=pesquisador)
        if form.is_valid():
            form.save()
            messages.success(request, 'Pesquisador atualizado com sucesso.')
            return redirect('lista_pesquisadores')
    else:
        form = PesquisadorEditForm(instance=pesquisador)

    return render(request, 'contas/editar_pesquisador.html', {
        'form': form,
        'pesquisador': pesquisador,
    })


@login_required
@user_passes_test(lambda u: u.is_superuser)
def registro_acoes(request):
    """Auditoria de ações — visível apenas para o super administrador."""
    registros = RegistroAcao.objects.select_related('user').all()

    usuario = request.GET.get('usuario', '').strip()
    if usuario:
        registros = registros.filter(username__icontains=usuario)

    registros = registros[:500]

    usuarios = (
        RegistroAcao.objects.values_list('username', flat=True).distinct().order_by('username')
    )

    return render(request, 'contas/registro_acoes.html', {
        'registros': registros,
        'usuarios': usuarios,
        'usuario_filtro': usuario,
    })


@login_required
@user_passes_test(lambda u: u.is_superuser)
def gerenciar_acessos(request):
    """Página do superadmin para definir o acesso (ver/editar) de cada conta a
    cada página. Contas administrativas comuns (is_staff) aparecem aqui; o
    superusuário sempre tem acesso total e por isso não é listado."""
    usuarios = list(
        User.objects.filter(is_staff=True, is_superuser=False)
        .order_by('first_name', 'username')
    )

    if request.method == 'POST':
        niveis_validos = {n for n, _ in acesso.NIVEIS}
        for user in usuarios:
            for area, _ in acesso.AREAS:
                valor = request.POST.get(f'nivel_{user.id}_{area}', acesso.NIVEL_NENHUM)
                if valor not in niveis_validos:
                    valor = acesso.NIVEL_NENHUM
                # Área de leitura não aceita "editar".
                if area in acesso.AREAS_SOMENTE_LEITURA and valor == acesso.NIVEL_EDITAR:
                    valor = acesso.NIVEL_VER
                if valor == acesso.NIVEL_NENHUM:
                    AcessoPagina.objects.filter(user=user, area=area).delete()
                else:
                    AcessoPagina.objects.update_or_create(
                        user=user, area=area, defaults={'nivel': valor}
                    )
        messages.success(request, 'Acessos atualizados com sucesso.')
        return redirect('gerenciar_acessos')

    # Monta a matriz usuário x área para o template.
    registros = AcessoPagina.objects.filter(user__in=usuarios)
    mapa = {(r.user_id, r.area): r.nivel for r in registros}
    linhas = []
    for user in usuarios:
        celulas = []
        for area, area_label in acesso.AREAS:
            celulas.append({
                'area': area,
                'label': area_label,
                'nivel': mapa.get((user.id, area), acesso.NIVEL_NENHUM),
                'somente_leitura': area in acesso.AREAS_SOMENTE_LEITURA,
            })
        linhas.append({'usuario': user, 'celulas': celulas})

    return render(request, 'contas/gerenciar_acessos.html', {
        'linhas': linhas,
        'areas': acesso.AREAS,
        'niveis': acesso.NIVEIS,
    })