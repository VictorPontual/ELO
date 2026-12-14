"""Proposta ELO, fase 3: o vínculo sai da participação e vai para o pesquisador.

Cada pesquisador recebe o vínculo da participação mais recente (projeto com a
entrada no SIG mais nova; empate pelo SIG), ignorando "Não informado". Depois o
"Não informado" sai da lista: sem vínculo já quer dizer não informado.
"""
from django.db import migrations

NAO_INFORMADO = 'Não informado'


def copiar(apps, schema_editor):
    Participacao = apps.get_model('projetos', 'Participacao')
    Pesquisador = apps.get_model('contas', 'Pesquisador')
    Vinculo = apps.get_model('projetos', 'VinculoPesquisador')

    participacoes = (
        Participacao.objects
        .exclude(vinculo__isnull=True).exclude(vinculo_id=NAO_INFORMADO)
        .select_related('projeto')
    )
    escolhido = {}
    for pa in participacoes:
        chave = (pa.projeto.data_ent_sig is not None, pa.projeto.data_ent_sig, pa.projeto_id)
        atual = escolhido.get(pa.pesquisador_id)
        if atual is None or chave > atual[0]:
            escolhido[pa.pesquisador_id] = (chave, pa.vinculo_id)

    for pesquisador_id, (_, vinculo_id) in escolhido.items():
        Pesquisador.objects.filter(pk=pesquisador_id, vinculo__isnull=True).update(vinculo_id=vinculo_id)

    if not Pesquisador.objects.filter(vinculo_id=NAO_INFORMADO).exists():
        Vinculo.objects.filter(pk=NAO_INFORMADO).delete()
    if escolhido:
        print(f'\n  [0036] {len(escolhido)} pesquisador(es) receberam o vínculo da participação mais recente.')


def desfazer(apps, schema_editor):
    """Devolve o vínculo do pesquisador a todas as participações dele."""
    Participacao = apps.get_model('projetos', 'Participacao')
    Pesquisador = apps.get_model('contas', 'Pesquisador')
    for p in Pesquisador.objects.exclude(vinculo__isnull=True):
        Participacao.objects.filter(pesquisador_id=p.pk).update(vinculo_id=p.vinculo_id)


class Migration(migrations.Migration):

    dependencies = [
        ('projetos', '0035_vinculo_membro_hu'),
        ('contas', '0025_pesquisador_vinculo_orcid'),
    ]

    operations = [
        migrations.RunPython(copiar, desfazer),
    ]
