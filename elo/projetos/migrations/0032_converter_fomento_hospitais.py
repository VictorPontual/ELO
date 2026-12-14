"""Proposta ELO, fase 2 (dados).

- tipo_fomento + provedor_fomento de cada projeto viram uma linha de FomentoProjeto;
- semeia tipos de instrumento e fundações intervenientes;
- semeia os hospitais da Rede HU Brasil no formato "SIGLA – Nome" e converte os
  hospitais já cadastrados quando a correspondência é clara;
- informa quantos projetos tinham a caixinha "HUB proponente" diferente do que
  a instituição proponente diz (a caixinha sai na migração seguinte).
"""
from django.db import migrations

from projetos import hospitais_rede

TIPOS_INSTRUMENTO = [
    'Contrato de Pesquisa Clínica',
    'Acordo de Parceria para PD&I',
    'Convênio de PD&I',
    'Acordo de Cooperação Técnica',
    'Outros',
]
FUNDACOES = ['FINATEC', 'FUNDMED']


def _hub(instituicao):
    texto = (instituicao or '').strip().upper()
    return texto == 'HUB' or texto.startswith(('HUB/', 'HUB-', 'HUB ', 'HUB–'))


def converter_fomentos(apps, schema_editor):
    Projeto = apps.get_model('projetos', 'Projeto')
    FomentoProjeto = apps.get_model('projetos', 'FomentoProjeto')
    ProvedorFomento = apps.get_model('projetos', 'ProvedorFomento')
    for projeto in Projeto.objects.exclude(tipo_fomento__isnull=True).exclude(tipo_fomento=''):
        if FomentoProjeto.objects.filter(projeto=projeto).exists():
            continue
        fonte = None
        nome = (projeto.provedor_fomento or '').strip()
        if nome:
            fonte, _ = ProvedorFomento.objects.get_or_create(nome_provedor=nome)
        FomentoProjeto.objects.create(projeto=projeto, tipo=projeto.tipo_fomento, fonte=fonte)
    # Fonte informada sem tipo: não dá para criar a linha (o tipo é obrigatório).
    sem_tipo = (Projeto.objects.filter(tipo_fomento__isnull=True) | Projeto.objects.filter(tipo_fomento=''))
    sem_tipo = sem_tipo.exclude(provedor_fomento__isnull=True).exclude(provedor_fomento='').count()
    if sem_tipo:
        print(f'\n  [0032] {sem_tipo} projeto(s) tinham fonte de fomento sem tipo; a fonte não foi levada.')


def semear_listas(apps, schema_editor):
    TipoInstrumento = apps.get_model('projetos', 'TipoInstrumento')
    FundacaoInterveniente = apps.get_model('projetos', 'FundacaoInterveniente')
    for nome in TIPOS_INSTRUMENTO:
        TipoInstrumento.objects.get_or_create(nome=nome)
    for nome in FUNDACOES:
        FundacaoInterveniente.objects.get_or_create(nome=nome)


def converter_hospitais(apps, schema_editor):
    Hospital = apps.get_model('projetos', 'HospitalHubBrasil')
    Parceria = apps.get_model('projetos', 'ParceriaHospital')
    oficiais = {hospitais_rede.rotulo(s, n) for s, n in hospitais_rede.HOSPITAIS}
    for rotulo in oficiais:
        Hospital.objects.get_or_create(nome_hospital=rotulo)
    nao_casados = []
    for antigo in list(Hospital.objects.exclude(nome_hospital__in=oficiais)):
        novo = hospitais_rede.correspondente(antigo.nome_hospital)
        if not novo:
            nao_casados.append(antigo.nome_hospital)
            continue
        destino = Hospital.objects.get(nome_hospital=novo)
        for parceria in Parceria.objects.filter(hospital=antigo):
            if not Parceria.objects.filter(hospital=destino, projeto_id=parceria.projeto_id).exists():
                Parceria.objects.create(hospital=destino, projeto_id=parceria.projeto_id)
        antigo.delete()
    if nao_casados:
        print(f'\n  [0032] Hospitais mantidos como estavam (sem correspondência clara): {sorted(nao_casados)}')


def contar_divergencias_hub(apps, schema_editor):
    Projeto = apps.get_model('projetos', 'Projeto')
    divergentes = sum(
        1 for p in Projeto.objects.only('HUB_proponente', 'instituicao_proponente')
        if bool(p.HUB_proponente) != _hub(p.instituicao_proponente)
    )
    if divergentes:
        print(f'\n  [0032] {divergentes} projeto(s) com "HUB proponente" diferente da instituição proponente; '
              'passa a valer a instituição.')


def converter(apps, schema_editor):
    converter_fomentos(apps, schema_editor)
    semear_listas(apps, schema_editor)
    converter_hospitais(apps, schema_editor)
    contar_divergencias_hub(apps, schema_editor)


def desfazer(apps, schema_editor):
    """Devolve o primeiro fomento de cada projeto às colunas antigas. Hospitais e
    listas semeadas ficam (renomear de volta não é possível sem o nome antigo)."""
    Projeto = apps.get_model('projetos', 'Projeto')
    FomentoProjeto = apps.get_model('projetos', 'FomentoProjeto')
    for projeto in Projeto.objects.all():
        primeiro = FomentoProjeto.objects.filter(projeto=projeto).order_by('id').first()
        if primeiro:
            projeto.tipo_fomento = primeiro.tipo
            projeto.provedor_fomento = primeiro.fonte_id
            projeto.save(update_fields=['tipo_fomento', 'provedor_fomento'])
    FomentoProjeto.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ('projetos', '0031_proposta_patrocinio_nis'),
    ]

    operations = [
        migrations.RunPython(converter, desfazer),
    ]
