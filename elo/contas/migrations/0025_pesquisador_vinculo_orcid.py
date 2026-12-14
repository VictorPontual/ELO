import django.core.validators
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('contas', '0024_seed_acessos_existentes'),
        ('projetos', '0034_vinculo_membro_hu'),
    ]

    operations = [
        migrations.AddField(
            model_name='pesquisador',
            name='vinculo',
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                related_name='pesquisadores', to='projetos.vinculopesquisador', verbose_name='Vínculo'),
        ),
        migrations.AddField(
            model_name='pesquisador',
            name='orcid',
            field=models.CharField(
                blank=True, default='', max_length=19, verbose_name='ORCID',
                validators=[django.core.validators.RegexValidator(
                    '^\\d{4}-\\d{4}-\\d{4}-\\d{3}[\\dX]$',
                    'Use o formato 0000-0000-0000-0000 (o último dígito pode ser X).')]),
        ),
    ]
