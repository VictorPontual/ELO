"""Proposta ELO, fase 3: lista de vínculos da seção 3 com "conta como membro do HU"."""
from django.db import migrations, models

# (vínculo, conta como membro do HU)
VINCULOS = [
    ('Servidor HUB', True),
    ('Docente da UnB com atuação no HU', True),
    ('Residente do HUB', True),
    ('Profissional do HUB com outro vínculo', True),
    ('Docente da UnB sem atuação no HUB', False),
    ('Pós-graduando', False),
    ('Graduando', False),
    ('Pesquisador de outra instituição', False),
    ('Voluntário ou outro', False),
]


def semear(apps, schema_editor):
    Vinculo = apps.get_model('projetos', 'VinculoPesquisador')
    for nome, membro in VINCULOS:
        obj, _ = Vinculo.objects.get_or_create(nome_vinculo=nome)
        obj.conta_como_membro_hu = membro
        obj.save(update_fields=['conta_como_membro_hu'])


class Migration(migrations.Migration):

    dependencies = [
        ('projetos', '0033_remover_fomento_unico_hub_proponente'),
    ]

    operations = [
        migrations.AddField(
            model_name='vinculopesquisador',
            name='conta_como_membro_hu',
            field=models.BooleanField(
                default=False, help_text='Usado no indicador de integração entre o HU e a universidade.',
                verbose_name='Conta como membro do HU'),
        ),
        migrations.RunPython(semear, migrations.RunPython.noop),
    ]
