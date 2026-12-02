from django.contrib import admin

from .models import Retrato


@admin.register(Retrato)
class RetratoAdmin(admin.ModelAdmin):
    """Retratos são gravados pelos comandos e pelo dashboard: aqui só se vê ou apaga."""

    list_display = ('criado_em', 'origem', 'descricao', 'projetos')
    list_filter = ('origem',)
    exclude = ('dados',)
    readonly_fields = ('criado_em', 'origem', 'descricao', 'projetos', 'assinatura')

    def has_add_permission(self, request):
        return False
