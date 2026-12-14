"""Converte a classificação institucional dos projetos para a Proposta ELO.

O antigo "tipo de pesquisa" (7 opções) vira a classificação institucional
(6 opções) e o subtipo vira o detalhamento, pela tabela de
projetos/classificacao.py. Os tipos e subtipos antigos saem da lista; um subtipo
antigo sem correspondência fica gravado no projeto como texto ("valor antigo").

Não há volta automática: a reversão não desfaz a conversão.
"""
from django.db import migrations

from projetos import classificacao as c


def converter(apps, schema_editor):
    TipoPesquisa = apps.get_model('projetos', 'TipoPesquisa')
    SubTipoPesquisa = apps.get_model('projetos', 'SubTipoPesquisa')
    Projeto = apps.get_model('projetos', 'Projeto')

    for nome in c.CLASSIFICACOES:
        tipo, _ = TipoPesquisa.objects.get_or_create(nome_tipo=nome)
        for detalhe in c.DETALHAMENTOS[nome]:
            SubTipoPesquisa.objects.get_or_create(nome_sub_tipo=detalhe, tipo=tipo)

    for projeto in Projeto.objects.exclude(tipo_pesq__isnull=True).exclude(tipo_pesq=''):
        tipo, sub = c.converter(projeto.tipo_pesq, projeto.sub_tipo_pesq)
        if (tipo, sub) != (projeto.tipo_pesq, projeto.sub_tipo_pesq):
            Projeto.objects.filter(pk=projeto.pk).update(tipo_pesq=tipo, sub_tipo_pesq=sub)

    # Tipos antigos (e, em cascata, os subtipos deles) saem da lista.
    TipoPesquisa.objects.exclude(nome_tipo__in=c.CLASSIFICACOES).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('projetos', '0029_proposta_metodologia_apelido'),
    ]

    operations = [
        migrations.RunPython(converter, migrations.RunPython.noop),
    ]
