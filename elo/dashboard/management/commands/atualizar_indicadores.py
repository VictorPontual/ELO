"""Lê o banco e grava um retrato dos dados do dashboard, se algo mudou.

Uso:

    python manage.py atualizar_indicadores
    python manage.py atualizar_indicadores --descricao "Conferência mensal"

Pode ser agendado (cron) para guardar o histórico mesmo sem ninguém abrir o
dashboard. Depois de uma carga, use `aplicar_carga`, que já chama este passo.

Opções:
    --descricao TEXTO  anotação guardada no retrato.
    --forcar           grava um retrato novo mesmo sem mudança nos dados.
"""

from django.core.management.base import BaseCommand

from dashboard import retratos
from dashboard.models import Retrato


class Command(BaseCommand):
    help = 'Grava um retrato dos dados do dashboard, se eles mudaram desde o último.'

    def add_arguments(self, parser):
        parser.add_argument('--descricao', default='', help='Anotação guardada no retrato.')
        parser.add_argument('--forcar', action='store_true', help='Grava mesmo sem mudança nos dados.')

    def handle(self, *args, **opts):
        retrato, _, criado = retratos.atualizar(Retrato.ORIGEM_MANUAL, opts['descricao'], opts['forcar'])
        if criado:
            self.stdout.write(self.style.SUCCESS(
                f'Retrato {retrato.pk} gravado: {retrato.projetos} projetos.'
            ))
        else:
            self.stdout.write(
                f'Os dados não mudaram desde o retrato {retrato.pk} '
                f'({retrato.criado_em_brasilia:%d/%m/%Y %H:%M}). Nada gravado.'
            )
