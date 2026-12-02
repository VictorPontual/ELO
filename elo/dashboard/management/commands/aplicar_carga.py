"""Aplica uma carga SQL (ex.: carga_planilha.sql) e grava um retrato dos dados.

Uso com Docker (o arquivo fica no computador, não no contêiner):

    docker compose exec -T web python manage.py aplicar_carga - --nome carga_planilha.sql < carga_planilha.sql

Fora do Docker:

    python manage.py aplicar_carga caminho/carga_planilha.sql

O SQL roda como está, em uma só chamada ao banco: a carga já abre e fecha a
própria transação e desfaz tudo se a conferência do fim falhar. Os avisos do
banco (ex.: "Projetos novos: 12 de 636") são mostrados no fim.

Teste antes num banco descartável (ver o vault: Claude/como-verificar.md).
"""

import sys
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import connection

from dashboard import retratos
from dashboard.models import Retrato


class Command(BaseCommand):
    help = 'Aplica uma carga SQL e grava um retrato dos dados do dashboard.'

    def add_arguments(self, parser):
        parser.add_argument('arquivo', help='Caminho do .sql, ou - para ler da entrada padrão.')
        parser.add_argument('--nome', default='', help='Nome guardado no retrato (padrão: o do arquivo).')

    def handle(self, *args, **opts):
        if opts['arquivo'] == '-':
            sql = sys.stdin.read()
            nome = opts['nome'] or 'entrada padrão'
        else:
            caminho = Path(opts['arquivo'])
            if not caminho.is_file():
                raise CommandError(f'Arquivo não encontrado: {caminho}')
            sql = caminho.read_text(encoding='utf-8')
            nome = opts['nome'] or caminho.name
        if not sql.strip():
            raise CommandError('A carga está vazia.')

        antes = Retrato.objects.defer('dados').first()
        try:
            with connection.cursor() as cursor:
                cursor.execute(sql)
        except Exception as erro:
            raise CommandError(f'A carga falhou e foi desfeita pelo banco: {erro}') from erro
        for aviso in getattr(connection.connection, 'notices', []):
            self.stdout.write(aviso.strip())

        retrato, _, criado = retratos.atualizar(Retrato.ORIGEM_CARGA, f'Carga: {nome}')
        if criado:
            antes_txt = f' (antes: {antes.projetos})' if antes else ''
            self.stdout.write(self.style.SUCCESS(
                f'Carga aplicada. Retrato {retrato.pk} gravado: {retrato.projetos} projetos{antes_txt}.'
            ))
        else:
            self.stdout.write('Carga aplicada, mas os dados não mudaram. Nenhum retrato novo.')
