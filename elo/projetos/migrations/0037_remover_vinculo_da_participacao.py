from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('projetos', '0036_vinculo_no_pesquisador'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='participacao',
            name='vinculo',
        ),
    ]
