from django.db import migrations

from projetos.acompanhamento import DEMANDAS_INICIAIS, TIPOS_PRODUTO_INICIAIS


def semear(apps, schema_editor):
    Demanda = apps.get_model('projetos', 'DemandaCentro')
    Tipo = apps.get_model('projetos', 'TipoProduto')
    for nome in DEMANDAS_INICIAIS:
        Demanda.objects.get_or_create(nome=nome)
    for nome in TIPOS_PRODUTO_INICIAIS:
        Tipo.objects.get_or_create(nome=nome)


class Migration(migrations.Migration):

    dependencies = [
        ('projetos', '0038_proposta_acompanhamento'),
    ]

    operations = [
        migrations.RunPython(semear, migrations.RunPython.noop),
    ]
