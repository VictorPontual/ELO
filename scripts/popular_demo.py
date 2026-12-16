"""Recria o banco da DEMO (Supabase) com dados fictícios. Só existe na branch demo.

APAGA todas as tabelas do ELO no banco apontado por DATABASE_URL, recria o
esquema com as migrations atuais e grava projetos, pessoas e movimentações
inventados. Nada é lido do banco antigo: depois de rodar, nenhum dado real resta
nas tabelas do ELO.

Uso (PowerShell, na raiz do repositório, com a branch demo):

    $env:DATABASE_URL="<URL do session pooler, porta 5432>"
    .venv\\Scripts\\python.exe scripts\\popular_demo.py

O script mostra o que vai apagar, pede confirmação e pede a senha do usuário da
demo. Pode ser rodado de novo quando quiser: o resultado é sempre recriado do
zero, com datas relativas ao dia da execução.

Proteções: só aceita host do Supabase (ver --permitir-host) e recusa o pooler da
porta 6543, que não serve para migrations.
"""
import argparse
import getpass
import os
import random
import sys
from collections import Counter
from datetime import datetime, time, timedelta
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlparse

RAIZ = Path(__file__).resolve().parents[1]
CONFIRMACAO = 'APAGAR'
HOSTS_DEMO = ('.supabase.com', '.supabase.co')
# Tabelas do ELO e do Django. Outras tabelas do banco não são tocadas.
PREFIXOS = ('auth_', 'contas_', 'dashboard_', 'django_', 'projetos_')
TABELAS = ('pesquisador',)
SEMENTE = 2026

# --- Dados fictícios -------------------------------------------------------------

NOMES = ['Alice', 'Bernardo', 'Cecília', 'Davi', 'Elisa', 'Fábio', 'Gabriela', 'Heitor', 'Iara', 'Joaquim',
         'Karina', 'Leandro', 'Marina', 'Nicolas', 'Olívia', 'Paulo', 'Quitéria', 'Rafael', 'Sofia', 'Tiago']
SOBRENOMES = ['Aurora', 'Brisa', 'Campina', 'Duna', 'Estrela', 'Florada', 'Garoa', 'Horizonte', 'Ipê', 'Jatobá',
              'Lagoa', 'Maré', 'Neblina', 'Orvalho', 'Pedreira', 'Quaresmeira', 'Ribeirinha', 'Serra', 'Trovão', 'Vereda']

# (tema, linha de pesquisa, especialidade, unidade)
TEMAS = [
    ('insuficiência cardíaca', 'Doenças cardiovasculares', 'Cardiologia', 'Unidade do Sistema Cardiovascular'),
    ('hipertensão arterial resistente', 'Doenças cardiovasculares', 'Cardiologia', 'Unidade de Ambulatório'),
    ('acidente vascular cerebral', 'Doenças do sistema nervoso', 'Neurologia', 'Unidade de Urgência e Emergência'),
    ('doença de Parkinson', 'Doenças do sistema nervoso', 'Neurologia', 'Unidade de Especialidades Clínicas'),
    ('doença renal crônica', 'Doenças em nefrologia', 'Nefrologia', 'Unidade do Sistema Urinário'),
    ('linfomas', 'Doenças em oncologia e onco-hematologia', 'Onco-hematologia', 'Unidade de Especialidades Clínicas'),
    ('câncer de mama', 'Doenças em oncologia e onco-hematologia', 'Mastologia', 'Unidade de Clínica Cirúrgica'),
    ('dengue', 'Doenças infecciosas e parasitárias', 'Infectologia', 'Unidade de Vigilância em Saúde'),
    ('leishmaniose', 'Doenças infecciosas e parasitárias', 'Medicina Tropical', 'Unidade de Vigilância em Saúde'),
    ('artrite reumatoide', 'Doenças inflamatórias e imunomediadas', 'Reumatologia', 'Unidade de Ambulatório'),
    ('asma grave', 'Doenças respiratórias', 'Pneumologia', 'Unidade de Ambulatório'),
    ('ventilação mecânica', 'Doenças respiratórias', 'Medicina intensiva', 'Unidade de Terapia Intensiva Adulto'),
    ('simulação clínica', 'Ensino em saúde', 'Enfermagem', 'Unidade de Gestão de Graduação, Ensino Técnico e Extensão'),
    ('diabetes tipo 2', 'Estudos em endocrinologia e transtornos do metabolismo', 'Endocrinologia', 'Unidade de Ambulatório'),
    ('fragilidade em idosos', 'Geriatria, gerontologia, envelhecimento e longevidade', 'Geriatria', 'Unidade Multiprofissional'),
    ('saúde bucal hospitalar', 'Saúde Bucal', 'Odontologia', 'Unidade Multiprofissional'),
    ('pré-eclâmpsia', 'Saúde da mulher', 'Obstetrícia', 'Divisão Médica'),
    ('endometriose', 'Saúde da mulher', 'Ginecologia', 'Unidade de Clínica Cirúrgica'),
    ('depressão pós-parto', 'Saúde mental', 'Psiquiatria', 'Unidade Multiprofissional'),
    ('sofrimento psíquico de cuidadores', 'Saúde mental', 'Psicologia', 'Unidade Multiprofissional'),
    ('transplante renal', 'Transplante de órgãos, células e tecidos', 'Transplante', 'Unidade de Transplantes'),
    ('prematuridade', 'Outras', 'Pediatria', 'Unidade de Terapia Intensiva Neonatal'),
    ('segurança do paciente', 'Outras', 'Enfermagem', 'Unidade de Gestão da Qualidade e Segurança do Paciente'),
    ('uso racional de antimicrobianos', 'Doenças infecciosas e parasitárias', 'Farmácia', 'Setor de Farmácia Hospitalar'),
]

# Modelos de título por metodologia.
TITULOS = {
    'observacional': [
        'Perfil clínico em {}: estudo de coorte', 'Fatores associados a desfechos em {}',
        'Características de {} em um hospital universitário', 'Qualidade de vida e {}: estudo transversal',
    ],
    'ensaio': [
        'Ensaio clínico randomizado de nova abordagem para {}', 'Eficácia e segurança de intervenção em {}',
        'Protocolo de cuidado comparado ao usual em {}',
    ],
    'qualitativo': ['Percepções da equipe e dos usuários sobre {}', 'Experiências de cuidado em {}: estudo qualitativo'],
    'secundarios': ['Revisão sistemática sobre {}', 'Custos hospitalares relacionados a {}'],
    'desenvolvimento': ['Aplicativo de apoio ao cuidado em {}', 'Dispositivo de monitoramento para {}'],
    'ensino': ['Capacitação multiprofissional em {}', 'Avaliação de processo assistencial em {}'],
}

MOTIVOS_PENDENCIA = [
    'Cronograma incompatível com a data de submissão.', 'Falta a carta de ciência da chefia da unidade.',
    'Orçamento sem detalhamento.', 'Incluir o currículo da equipe.', 'Revisar o termo de compromisso.',
]
MOTIVOS_PRORROGACAO = ['Recrutamento mais lento que o previsto.', 'Atraso na entrega de insumos.',
                       'Ampliação da amostra.', '']
ITENS_AQUISICAO = ['Freezer para amostras', 'Computador', 'Monitor multiparamétrico', 'Centrífuga de bancada']


def argumentos():
    p = argparse.ArgumentParser(description='Recria o banco da demo do ELO com dados fictícios.')
    p.add_argument('--projetos', type=int, default=120, help='quantidade de projetos (padrão: 120)')
    p.add_argument('--usuario', default='demo', help='login do superusuário da demo (padrão: demo)')
    p.add_argument('--permitir-host', default='', metavar='HOST',
                   help='aceita também este host exato (para testar num Postgres local)')
    args = p.parse_args()
    if not 1 <= args.projetos <= 150:
        p.error('--projetos deve ficar entre 1 e 150.')
    return args


def conferir_destino(args):
    """Para antes de qualquer conexão se o destino não for o banco da demo."""
    url = urlparse(os.environ.get('DATABASE_URL', '').strip())
    host = (url.hostname or '').lower()
    if not host:
        sys.exit('Defina DATABASE_URL com a URL do session pooler do Supabase (porta 5432).')
    if not host.endswith(HOSTS_DEMO) and host != args.permitir_host.lower():
        sys.exit(f'Recusado: {host} não é um host do Supabase. Este script só serve para o banco da demo.')
    if url.port == 6543:
        sys.exit('Recusado: a porta 6543 é o transaction pooler. Use o session pooler, porta 5432.')
    return f'{url.username}@{host}:{url.port or 5432}{url.path}'


def preparar_django():
    sys.path.insert(0, str(RAIZ / 'elo'))
    os.environ['DJANGO_SETTINGS_MODULE'] = 'elo.settings'
    os.environ.setdefault('DJANGO_SECRET_KEY', 'usada-so-por-este-script')
    import django
    django.setup()


def tabelas_do_elo(cursor):
    cursor.execute("SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename")
    return [t for (t,) in cursor.fetchall() if t.startswith(PREFIXOS) or t in TABELAS]


def resumo_atual(cursor, tabelas):
    partes = []
    for tabela, rotulo in (('projetos_projeto', 'projetos'), ('pesquisador', 'pesquisadores'), ('auth_user', 'usuários')):
        if tabela in tabelas:
            cursor.execute(f'SELECT count(*) FROM public.{tabela}')
            partes.append(f'{cursor.fetchone()[0]} {rotulo}')
    return ', '.join(partes) or 'nenhum dado do ELO'


def pedir_senha(usuario):
    from django.contrib.auth.models import User
    from django.contrib.auth.password_validation import validate_password
    from django.core.exceptions import ValidationError
    while True:
        senha = getpass.getpass(f'Senha para o usuário "{usuario}" da demo: ')
        try:
            validate_password(senha, User(username=usuario))
        except ValidationError as e:
            print('  ' + ' '.join(e.messages))
            continue
        if senha == getpass.getpass('Repita a senha: '):
            return senha
        print('  As senhas não conferem.')


def recriar_esquema(connection, tabelas):
    from django.core.management import call_command
    from django.db import transaction
    if tabelas:
        with transaction.atomic(), connection.cursor() as cursor:
            nomes = ', '.join('public.' + connection.ops.quote_name(t) for t in tabelas)
            cursor.execute(f'DROP TABLE {nomes} CASCADE')
    call_command('migrate', interactive=False, verbosity=0)
    # O Supabase expõe o schema public por uma API própria. Com RLS ligado e sem
    # políticas, só o dono das tabelas (a conexão do Django) lê e grava.
    with transaction.atomic(), connection.cursor() as cursor:
        for tabela in tabelas_do_elo(cursor):
            cursor.execute(f'ALTER TABLE public.{connection.ops.quote_name(tabela)} ENABLE ROW LEVEL SECURITY')


class Gerador:
    """Monta tudo em memória e grava em lotes (a conexão com o Supabase é lenta)."""

    def __init__(self, total, usuario, senha):
        from django.utils import timezone
        self.rnd = random.Random(SEMENTE)
        self.hoje = timezone.localdate()
        self.total, self.usuario, self.senha = total, usuario, senha
        self.eventos = []

    # --- utilidades ---
    def dias(self, a, b):
        return timedelta(days=self.rnd.randint(a, b))

    def chance(self, p):
        return self.rnd.random() < p

    def reais(self, a, b, passo=50):
        return Decimal(self.rnd.randrange(a, b, passo))

    def momento(self, dia):
        """Horário comercial no dia, sem passar de agora."""
        from django.utils import timezone
        em = timezone.make_aware(datetime.combine(dia, time(self.rnd.randint(8, 17), self.rnd.randint(0, 59))))
        return min(em, timezone.now())

    def evento(self, projeto, dia, tipo, descricao='', **campos):
        from projetos.models import EventoProjeto
        e = EventoProjeto(projeto=projeto, usuario=self.rnd.choice(self.equipe), tipo=tipo,
                          descricao=descricao, **campos)
        self.eventos.append((self.momento(min(dia, self.hoje)), e))

    def gravar_com_data(self, modelo, campo, pares):
        """Grava objetos com auto_now_add e depois acerta a data de registro."""
        pares = sorted(pares, key=lambda par: par[0])
        objetos = modelo.objects.bulk_create([o for _, o in pares], batch_size=500)
        for (em, _), obj in zip(pares, objetos):
            setattr(obj, campo, em)
        modelo.objects.bulk_update(objetos, [campo], batch_size=200)

    # --- etapas ---
    def listas(self):
        from projetos import forms
        from projetos.models import OrganizacaoIntermediadora
        for garantir in (
            forms._garantir_tipos_pesquisa_iniciais, forms._garantir_listas_metodologia,
            forms._garantir_listas_patrocinio, forms._garantir_hospitais_rede,
            forms._garantir_linhas_pesquisa_iniciais, forms._garantir_classificacoes_fixas,
            forms._garantir_especialidades_iniciais, forms._garantir_instituicoes_iniciais,
            forms._garantir_unidades_iniciais, forms._garantir_funcoes_participacao_iniciais,
            forms._garantir_vinculos_iniciais, forms._garantir_provedores_fomento_iniciais,
            forms._garantir_listas_acompanhamento,
        ):
            garantir()
        OrganizacaoIntermediadora.objects.bulk_create(
            [OrganizacaoIntermediadora(nome=n) for n in ('CRO Fictícia Alfa', 'CRO Fictícia Beta', 'ARO Fictícia Gama')])

    def contas(self):
        """O superusuário da demo e contas sem senha, que só aparecem nas telas."""
        from django.contrib.auth.hashers import make_password
        from django.contrib.auth.models import User
        from contas import acesso
        from contas.models import AcessoPagina
        self.admin = User.objects.create_superuser(self.usuario, f'{self.usuario}@elo.example', self.senha,
                                                   first_name='Administração', last_name='Demo')
        perfis = [
            ('gestao.demo', 'Gestão', {a: acesso.NIVEL_EDITAR for a, _ in acesso.AREAS}),
            ('apoio.demo', 'Apoio', {acesso.AREA_PROJETOS: acesso.NIVEL_EDITAR, acesso.AREA_PESQUISADORES: acesso.NIVEL_EDITAR}),
            ('consulta.demo', 'Consulta', {acesso.AREA_PROJETOS: acesso.NIVEL_VER, acesso.AREA_DASHBOARD: acesso.NIVEL_VER}),
        ]
        self.equipe = [self.admin]
        for login, nome, niveis in perfis:
            user = User.objects.create(username=login, first_name=nome, last_name='Demo', is_staff=True,
                                       email=f'{login}@elo.example', password=make_password(None))
            AcessoPagina.objects.bulk_create([
                AcessoPagina(user=user, area=area, nivel=acesso.NIVEL_VER if area in acesso.AREAS_SOMENTE_LEITURA else nivel)
                for area, nivel in niveis.items() if area != acesso.AREA_REGISTRO_ACOES])
            if login != 'consulta.demo':
                self.equipe.append(user)

    def pessoas(self, quantidade=80):
        from django.contrib.auth.hashers import make_password
        from django.contrib.auth.models import User
        from contas.models import Pesquisador
        nomes = self.rnd.sample([(n, s) for n in NOMES for s in SOBRENOMES], quantidade)
        users = User.objects.bulk_create([
            User(username=f'pesquisador.demo{i:03d}', first_name=f'{n} {s}', email=f'pesquisador{i:03d}@elo.example',
                 is_active=False, password=make_password(None))
            for i, (n, s) in enumerate(nomes, 1)])
        vinculos = ['Servidor HUB', 'Docente da UnB com atuação no HU', 'Residente do HUB',
                    'Profissional do HUB com outro vínculo', 'Docente da UnB sem atuação no HUB', 'Pós-graduando',
                    'Graduando', 'Pesquisador de outra instituição', 'Voluntário ou outro']
        self.pesquisadores = []
        for i, user in enumerate(users, 1):
            vinculo = self.rnd.choices(vinculos, [20, 18, 14, 8, 6, 14, 10, 6, 4])[0]
            if vinculo.startswith('Docente'):
                formacao = 'doutorado'
            elif vinculo in ('Graduando', 'Residente do HUB'):
                formacao = 'graduacao'
            else:
                formacao = self.rnd.choice(['graduacao', 'mestrado', 'mestrado', 'doutorado'])
            self.pesquisadores.append(Pesquisador(
                user=user, formacao=formacao, vinculo_id=None if self.chance(0.08) else vinculo,
                celular=f'(00) 90000-{i:04d}', preferencia_comunicacao_email=True))
        Pesquisador.objects.bulk_create(self.pesquisadores)
        # Mestres e doutores coordenam; os demais entram nas equipes.
        self.lideres = [p for p in self.pesquisadores if p.formacao != 'graduacao']

    def configuracoes(self):
        from projetos.alertas import adicionar_meses
        from projetos.models import ConfiguracaoAlertas, ConfiguracaoAviso, SugestaoProdutoEsperado, SubTipoPesquisa, TipoAviso
        from projetos import classificacao as c
        config = ConfiguracaoAlertas.carregar()
        config.relatorio_cobrar_desde = adicionar_meses(self.hoje, -12)
        config.save()
        self.config = config
        aviso = ConfiguracaoAviso.carregar()
        aviso.ativo = False  # a demo não envia avisos periódicos
        aviso.save()
        TipoAviso.objects.create(nome='Atualização cadastral', assunto='Atualize os dados do projeto',
                                 mensagem='Olá {nome},\n\nConfira os dados do projeto "{titulo}" (SIG {sig_id}).')
        TipoAviso.objects.create(nome='Reunião de acompanhamento', assunto='Reunião de acompanhamento',
                                 mensagem='Olá {nome},\n\nVamos agendar a reunião sobre o projeto "{titulo}".')
        sugestoes = {c.TCC: ['TCC ou monografia'], c.MESTRADO: ['Dissertação', 'Artigo científico'],
                     c.DOUTORADO: ['Tese', 'Artigo científico'], c.RESIDENCIA: ['TCC ou monografia']}
        subtipos = {s.nome_sub_tipo: s for s in SubTipoPesquisa.objects.filter(nome_sub_tipo__in=sugestoes)}
        SugestaoProdutoEsperado.objects.bulk_create([
            SugestaoProdutoEsperado(subtipo=subtipos[nome], tipo_produto_id=tipo)
            for nome, tipos in sugestoes.items() for tipo in tipos])

    def sortear_titulo(self, metodologia):
        """Título ainda não usado para a metodologia (o tema define linha e unidade)."""
        livres = [(modelo, tema) for modelo in TITULOS[metodologia] for tema in TEMAS
                  if modelo.format(tema[0]) not in self.titulos]
        modelo, tema = self.rnd.choice(livres)
        titulo = modelo.format(tema[0])
        self.titulos.add(titulo)
        return titulo, tema

    def novo_projeto(self, i, entrada):
        """Um projeto coerente: cada data só existe se a etapa já passou."""
        from projetos import classificacao as c
        from projetos.models import Projeto
        r = self.rnd
        classificacao = r.choices(c.CLASSIFICACOES, [24, 36, 10, 18, 8, 4])[0]
        detalhes = c.DETALHAMENTOS[classificacao]
        if classificacao == c.CLINICA_PATROCINADA:
            metodologia = 'ensaio'
        elif classificacao == c.DESENVOLVIMENTO:
            metodologia = 'desenvolvimento'
        else:
            metodologia = r.choices(list(TITULOS), [50, 12, 13, 13, 3, 9])[0]
        titulo, (_, linha, especialidade, unidade) = self.sortear_titulo(metodologia)
        p = Projeto(
            sig_id_projeto=f'DEMO-{entrada.year}-{i:03d}', titulo=titulo, data_ent_sig=entrada,
            tipo_pesq=classificacao, sub_tipo_pesq=r.choice(detalhes) if detalhes else None,
            linhas_pesq=linha, especialidade_proponente=especialidade,
            instituicao_proponente=r.choices(
                ['HUB/EBSERH', 'UNB/Faculdade de Medicina', 'UNB/Faculdade de Ciências da Saúde', 'UNB/Faculdade UnB Ceilândia'],
                [45, 25, 20, 10])[0],
            parceria_HUB_UNB=self.chance(0.55), envolve_outro_hu=False,
        )
        if self.chance(0.3):
            p.apelido = f'Estudo {r.choice(SOBRENOMES).upper()} {i}'
        if metodologia == 'desenvolvimento':
            p.desenvolvimento_tecnologico = 'sim'
        else:
            p.desenvolvimento_tecnologico = r.choices(['nao', 'duvida', 'sim'], [88, 7, 5])[0]
        if p.desenvolvimento_tecnologico in Projeto.DT_COM_NIS:
            p.enviar_nis = 'na'
        if self.chance(0.25):
            p.multicentrico = True
            p.papel_HUB_multi = r.choice(['coordenador', 'coparticipante', 'participante'])
            p.envolve_outro_hu = self.chance(0.6)

        # Tipo de pesquisa (seres humanos), coerente com a metodologia.
        sem, com, nao = ('Pesquisa com seres humanos SEM intervenção', 'Pesquisa com seres humanos COM intervenção',
                         'Pesquisa QUE NÃO ENVOLVE seres humanos')
        humanos = {'ensaio': com, 'secundarios': nao, 'desenvolvimento': r.choice([nao, sem])}.get(metodologia, sem)

        # Datas: entrada -> liberação -> aprovação -> CEP e coleta.
        liberacao = entrada + self.dias(3, 25)
        aprovacao = liberacao + self.dias(10, 70)
        if liberacao <= self.hoje:
            p.data_lib_analise = liberacao
        if aprovacao <= self.hoje:
            p.data_aprovacao_inst = aprovacao
            if humanos == nao:
                p.parecer_cep = 'na'
            elif not self.chance(0.12):  # o resto fica sem parecer e gera alerta
                parecer = aprovacao + self.dias(20, 120)
                if parecer <= self.hoje:
                    p.parecer_cep, p.data_parecer_cep = 'sim', parecer
        p.inicio_coleta = (p.data_parecer_cep or aprovacao) + self.dias(10, 90)
        p.fim_coleta = p.inicio_coleta + self.dias(150, 900)
        return p, metodologia, humanos, unidade

    def patrocinio(self, p, fomentos):
        """Instrumento jurídico e orçamento, só para projeto patrocinado."""
        r = self.rnd
        p.valor_por_paciente = self.reais(500, 6000)
        p.n_participantes_previsto = r.randrange(20, 160, 5)
        p.taxas_hub = self.reais(2000, 20000, 500)
        p.ressarcimento_estimado_hub = self.reais(5000, 60000, 500)
        p.doa_hub = self.reais(1000, 15000, 500)
        if self.chance(0.4):
            p.intermediacao_cro_aro = True
            p.tipo_intermediadora = r.choice(['CRO', 'ARO'])
            p.intermediadora_id = 'ARO Fictícia Gama' if p.tipo_intermediadora == 'ARO' else r.choice(
                ['CRO Fictícia Alfa', 'CRO Fictícia Beta'])
        base = p.data_parecer_cep or (p.data_aprovacao_inst if p.parecer_cep == 'na' else None)
        if base and self.chance(0.8):
            p.formalizacao_instrumento = True
            p.tipo_instrumento_id = ('Contrato de Pesquisa Clínica' if any(t.startswith('PRIVADO') for t, _ in fomentos)
                                     else r.choice(['Acordo de Parceria para PD&I', 'Convênio de PD&I', 'Acordo de Cooperação Técnica']))
            if self.chance(0.5):
                p.fundacao_interveniente_id = r.choice(['FINATEC', 'FUNDMED'])
                p.doa_fundacao = self.reais(1000, 8000, 500)
            assinatura = base + self.dias(10, 80)
            if assinatura <= self.hoje:
                p.data_assinatura_instrumento = assinatura
                p.data_fim_vigencia = p.fim_coleta + timedelta(days=180)
                p.publicacao_dou = f'DEMO nº {r.randint(1, 300)}/{assinatura.year}'

    def fomentos_de(self, classificacao):
        from projetos import classificacao as c
        r = self.rnd
        if classificacao == c.CLINICA_PATROCINADA:
            return [(r.choice(['PRIVADO NACIONAL', 'PRIVADO INTERNACIONAL']), 'Indústria / Patrocinador')]
        sorteio = r.random()
        if sorteio < 0.70:
            return [('PRÓPRIO PESQUISADOR', None)]
        if sorteio < 0.90:
            return [('EDITAL DE AGÊNCIAS DE FOMENTO', r.choice(['CNPq', 'CAPES', 'FAP-DF', 'FINEP']))]
        return [('PÚBLICO NACIONAL', 'Ministério da Saúde'), ('EDITAL DE AGÊNCIAS DE FOMENTO', r.choice(['CNPq', 'FAP-DF']))]

    def delineamento(self, p, metodologia):
        from projetos.models import DelineamentoMetodologico as M
        r = self.rnd
        m = M(projeto=p, metodologia=metodologia)
        if metodologia == M.OBSERVACIONAL:
            m.desenho_id = ('Coorte' if 'coorte' in p.titulo else 'Transversal' if 'transversal' in p.titulo
                            else r.choice(['Caso-controle', 'Série de casos', 'Coorte']))
            m.direcao_temporal = r.choice([v for v, _ in M.DIRECAO_CHOICES])
        elif metodologia == M.ENSAIO:
            m.fase = r.choice([v for v, _ in M.FASE_CHOICES])
            m.intervencao_id = r.choice(['Medicamento', 'Dispositivo', 'Procedimento', 'Comportamental'])
            m.intervencao_descricao = 'Intervenção fictícia, criada para a demonstração.'
            m.possui_registro = self.chance(0.7)
            if m.possui_registro:
                m.base_registro, m.numero_registro = 'rebec', f'DEMO-{r.randint(1000, 9999)}'
        elif metodologia == M.QUALITATIVO:
            m.tecnica_coleta_id = r.choice(['Entrevista semiestruturada', 'Grupo focal', 'Análise documental'])
        elif metodologia == M.SECUNDARIOS:
            m.natureza_secundarios = 'custos' if p.titulo.startswith('Custos') else 'revisao_sistematica'
        elif metodologia == M.DESENVOLVIMENTO:
            m.natureza_desenvolvimento = 'aplicativo' if p.titulo.startswith('Aplicativo') else 'dispositivo'
        elif metodologia == M.ENSINO:
            m.finalidade = 'educacao' if p.titulo.startswith('Capacitação') else 'avaliacao_servico'
            m.publico = 'profissionais'
        return m

    def projetos(self):
        from projetos import models as m
        r, hoje = self.rnd, self.hoje
        self.titulos = set()
        entradas = sorted(hoje - timedelta(days=r.randint(2, 5 * 365)) for _ in range(self.total))
        lotes = {nome: [] for nome in (
            'projetos', 'fomentos', 'orcamentos', 'metodologias', 'fontes', 'tipos', 'demandas', 'participacoes',
            'unidades', 'hospitais', 'pendencias', 'prorrogacoes')}
        produtos, lancamentos, entregas = [], [], []
        hospitais = list(m.HospitalHubBrasil.objects.exclude(nome_hospital__startswith='HUB-UnB')
                         .order_by('nome_hospital').values_list('pk', flat=True))
        demandas = list(m.DemandaCentro.objects.order_by('nome').values_list('pk', flat=True))

        for i, entrada in enumerate(entradas, 1):
            p, metodologia, humanos, unidade = self.novo_projeto(i, entrada)
            fomentos = self.fomentos_de(p.tipo_pesq)
            patrocinado = any(t != m.Projeto.TIPO_PROPRIO for t, _ in fomentos)
            if patrocinado:
                self.patrocinio(p, fomentos)
            lotes['projetos'].append(p)
            lotes['fomentos'] += [m.FomentoProjeto(projeto=p, tipo=t, fonte_id=f) for t, f in fomentos]
            if patrocinado or self.chance(0.5):
                for tipo, fonte in fomentos:
                    valor = self.reais(20000, 400000, 1000) if patrocinado else self.reais(300, 9000)
                    lotes['orcamentos'].append(m.Fomento(projeto=p, valor=valor, fonte=fonte or 'Recursos próprios',
                                                         tipo_fonte=tipo, tipo_valor='Estimado'))
            met = self.delineamento(p, metodologia)
            lotes['metodologias'].append(met)
            if metodologia == 'observacional':
                fontes = r.sample(['Prontuário eletrônico', 'Questionário', 'Entrevista', 'Amostra biológica'], r.randint(1, 2))
                lotes['fontes'] += [(met, f) for f in fontes]
            lotes['tipos'].append((p, humanos))
            lotes['unidades'].append(m.Envolve(projeto=p, unidade_id=unidade))
            if self.chance(0.25):
                lotes['unidades'].append(m.Envolve(projeto=p, unidade_id='Unidade de Gestão da Pesquisa'))
            if p.multicentrico and p.envolve_outro_hu:
                lotes['hospitais'] += [m.ParceriaHospital(projeto=p, hospital_id=h) for h in r.sample(hospitais, r.randint(1, 3))]
            if self.chance(0.3):
                lotes['demandas'] += [(p, d) for d in r.sample(demandas, r.randint(1, 3))]

            lider = r.choice(self.lideres)
            equipe = r.sample([x for x in self.pesquisadores if x is not lider], r.randint(1, 4))
            lotes['participacoes'].append(m.Participacao(projeto=p, pesquisador=lider, funcao_id='Pesquisador principal'))
            lotes['participacoes'] += [
                m.Participacao(projeto=p, pesquisador=x, funcao_id=r.choice(['Sub-investigador', 'Equipe de pesquisa', 'Bolsista']))
                for x in equipe]

            self.evento(p, entrada, 'criacao', 'Projeto cadastrado no ELO.')
            if p.data_parecer_cep:
                self.evento(p, p.data_parecer_cep, 'parecer', campo='Parecer do CEP', valor_novo='Sim')

            self.pendencias(p, lotes['pendencias'])
            self.prorrogar(p, lotes['prorrogacoes'])
            self.relatorios(p, entregas)
            self.produtos_de(p, produtos)
            if patrocinado:
                self.lancamentos_de(p, lancamentos)

        def gravar(modelo, objetos):
            modelo.objects.bulk_create(objetos, batch_size=500)

        gravar(m.Projeto, lotes['projetos'])
        gravar(m.FomentoProjeto, lotes['fomentos'])
        gravar(m.Fomento, lotes['orcamentos'])
        gravar(m.DelineamentoMetodologico, lotes['metodologias'])
        gravar(m.Participacao, lotes['participacoes'])
        gravar(m.Envolve, lotes['unidades'])
        gravar(m.ParceriaHospital, lotes['hospitais'])
        gravar(m.PendenciaPesquisador, lotes['pendencias'])
        Fontes = m.DelineamentoMetodologico.fontes_dados.through
        gravar(Fontes, [Fontes(delineamentometodologico_id=met.pk, fontedados_id=f) for met, f in lotes['fontes']])
        Tipos = m.Projeto.classificacoes.through
        gravar(Tipos, [Tipos(projeto_id=p.pk, classificacaoinstitucional_id=t) for p, t in lotes['tipos']])
        Demandas = m.Projeto.demandas.through
        gravar(Demandas, [Demandas(projeto_id=p.pk, demandacentro_id=d) for p, d in lotes['demandas']])
        self.gravar_com_data(m.ProrrogacaoColeta, 'registrado_em', lotes['prorrogacoes'])
        self.gravar_com_data(m.EntregaRelatorio, 'registrado_em', entregas)
        self.gravar_com_data(m.ProdutoCientifico, 'registrado_em', produtos)
        self.gravar_com_data(m.LancamentoFinanceiro, 'registrado_em', lancamentos)
        self.gravar_com_data(m.EventoProjeto, 'em', self.eventos)

    def pendencias(self, p, lote):
        from projetos.models import PendenciaPesquisador
        if not p.data_lib_analise or not self.chance(0.3):
            return
        limite = p.data_aprovacao_inst or self.hoje
        envio = p.data_lib_analise + self.dias(1, 6)
        if envio >= limite:
            return
        motivo = self.rnd.choice(MOTIVOS_PENDENCIA)
        retorno = envio + self.dias(2, 15)
        if retorno >= limite:  # já aprovado: voltou antes; em análise: ainda aberta
            retorno = limite - timedelta(days=1) if p.data_aprovacao_inst else None
        lote.append(PendenciaPesquisador(projeto=p, enviado_em=envio, motivo=motivo, retornou_em=retorno,
                                         registrado_por=self.rnd.choice(self.equipe)))
        self.evento(p, envio, 'pendencia', f'Devolvido ao pesquisador em {envio:%d/%m/%Y}: {motivo}')
        if retorno:
            self.evento(p, retorno, 'pendencia',
                        f'Pesquisador retornou em {retorno:%d/%m/%Y} ({(retorno - envio).days} dia(s) parado).')

    def prorrogar(self, p, lote):
        from projetos.models import ProrrogacaoColeta
        registro = p.fim_coleta - self.dias(10, 60)
        if not p.data_aprovacao_inst or registro > self.hoje or not self.chance(0.25):
            return
        anterior, p.fim_coleta = p.fim_coleta, p.fim_coleta + self.dias(90, 270)
        if p.data_fim_vigencia:
            p.data_fim_vigencia = p.fim_coleta + timedelta(days=180)
        motivo = self.rnd.choice(MOTIVOS_PRORROGACAO)
        lote.append((self.momento(registro), ProrrogacaoColeta(
            projeto=p, fim_anterior=anterior, fim_novo=p.fim_coleta, motivo=motivo,
            registrado_por=self.rnd.choice(self.equipe))))
        self.evento(p, registro, 'prorrogacao',
                    f'Fim da coleta de {anterior:%d/%m/%Y} para {p.fim_coleta:%d/%m/%Y}.'
                    + (f' Motivo: {motivo}' if motivo else ''))

    def relatorios(self, p, lote):
        """A maioria dos relatórios vencidos foi entregue; o resto vira alerta."""
        from projetos.alertas import relatorios_previstos
        from projetos.models import EntregaRelatorio
        for rel in relatorios_previstos(p.data_aprovacao_inst, p.fim_coleta, self.hoje, self.config.prazo_relatorio_meses):
            entrega = rel['prazo'] + self.dias(-20, 25)
            if entrega > self.hoje or self.chance(0.15):
                continue
            lote.append((self.momento(entrega), EntregaRelatorio(
                projeto=p, tipo=rel['tipo'], periodo=rel['periodo'], vencimento=rel['prazo'], data_entrega=entrega,
                registrado_por=self.rnd.choice(self.equipe))))
            self.evento(p, entrega, 'relatorio',
                        f'Entrega do relatório {rel["tipo"].lower()} ({rel["periodo"]}, vencimento '
                        f'{rel["prazo"]:%d/%m/%Y}) registrada: {entrega:%d/%m/%Y}.')

    def produtos_de(self, p, lote):
        from projetos import classificacao as c
        from projetos.models import ProdutoCientifico as P
        principal = {c.TCC: 'TCC ou monografia', c.RESIDENCIA: 'TCC ou monografia', c.MESTRADO: 'Dissertação',
                     c.DOUTORADO: 'Tese'}.get(p.sub_tipo_pesq, 'Artigo científico')
        if p.tipo_pesq == c.DESENVOLVIMENTO:
            principal = 'Software ou aplicativo' if p.titulo.startswith('Aplicativo') else 'Dispositivo ou protótipo'
        tipos = [principal] + (['Resumo ou apresentação em congresso'] if self.chance(0.4) else [])
        for tipo in tipos:
            dia = p.fim_coleta + self.dias(30, 240)
            if p.data_aprovacao_inst and dia <= self.hoje and self.chance(0.75):
                produto = P(projeto=p, tipo_id=tipo, titulo=p.titulo, data=dia, situacao=P.GERADO,
                            registrado_por=self.rnd.choice(self.equipe))
                self.evento(p, dia, 'produto', f'Produto gerado incluído: {tipo}: {p.titulo}.')
            elif p.data_aprovacao_inst and self.chance(0.5):
                dia = p.data_aprovacao_inst
                produto = P(projeto=p, tipo_id=tipo, situacao=P.ESPERADO, registrado_por=self.admin)
            else:
                continue
            lote.append((self.momento(dia), produto))

    def lancamentos_de(self, p, lote):
        from projetos.models import LancamentoFinanceiro as L
        if not p.data_assinatura_instrumento:
            return
        inicio = max(p.inicio_coleta, p.data_assinatura_instrumento)
        fim = min(p.fim_coleta, self.hoje)
        if (fim - inicio).days < 30:
            return
        restantes = p.n_participantes_previsto
        for categoria in (L.RECRUTAMENTO, L.RECRUTAMENTO, L.GRU, L.GRU, L.AQUISICAO, L.RESSARCIMENTO, L.RESIDUO):
            if not self.chance(0.7):
                continue
            dia = inicio + timedelta(days=self.rnd.randint(0, (fim - inicio).days))
            lanc = L(projeto=p, categoria=categoria, data=dia, registrado_por=self.rnd.choice(self.equipe))
            if categoria == L.RECRUTAMENTO:
                lanc.quantidade = self.rnd.randint(1, max(1, restantes // 2))
                restantes -= lanc.quantidade
                quanto = f'{lanc.quantidade} paciente(s)'
            else:
                teto = int(p.valor_global_estimado)
                minimo, maximo = {
                    L.GRU: (teto // 20, teto // 4), L.AQUISICAO: (1500, 18000),
                    L.RESSARCIMENTO: (1000, 15000), L.RESIDUO: (100, 3000),
                }[categoria]
                lanc.valor = self.reais(minimo, maximo)
                quanto = f'R$ {lanc.valor:.2f}'.replace('.', ',')
                if categoria == L.AQUISICAO:
                    lanc.item = self.rnd.choice(ITENS_AQUISICAO)
            lote.append((self.momento(dia), lanc))
            self.evento(p, dia, 'lancamento', f'{lanc.get_categoria_display()}: {quanto} em {dia:%d/%m/%Y}'
                        + (f' ({lanc.item})' if lanc.item else '') + '.')

    def auditoria(self):
        """Algumas linhas para a tela de Registro de Ações (IPs reservados a documentação)."""
        from contas.models import RegistroAcao
        acoes = [('Efetuou login', '/contas/'), ('Cadastrou um projeto', '/projetos/cadastro/'),
                 ('Editou um projeto', '/projetos/editar/'), ('Cadastrou um pesquisador', '/contas/cadastro/')]
        registros = []
        for _ in range(60):
            user, (acao, caminho) = self.rnd.choice(self.equipe), self.rnd.choice(acoes)
            registros.append((self.momento(self.hoje - self.dias(0, 30)), RegistroAcao(
                user=user, username=user.username, acao=acao, metodo='POST', caminho=caminho,
                ip=f'192.0.2.{self.rnd.randint(1, 254)}')))
        self.gravar_com_data(RegistroAcao, 'criado_em', registros)

    def retrato(self):
        from dashboard import retratos
        retratos.atualizar(descricao='Dados fictícios da demonstração')

    def gerar(self):
        for rotulo, etapa in (
            ('listas de opções', self.listas), ('contas', self.contas), ('pesquisadores', self.pessoas),
            ('configurações', self.configuracoes), ('projetos', self.projetos), ('registro de ações', self.auditoria),
            ('retrato do painel', self.retrato),
        ):
            print(f'  {rotulo}...', flush=True)
            etapa()


def main():
    for saida in (sys.stdout, sys.stderr):  # acentos no terminal do Windows
        if hasattr(saida, 'reconfigure'):
            saida.reconfigure(encoding='utf-8')
    args = argumentos()
    destino = conferir_destino(args)
    preparar_django()
    from django.db import connection, transaction

    with connection.cursor() as cursor:
        tabelas = tabelas_do_elo(cursor)
        print(f'Banco: {destino}')
        print(f'Vão ser APAGADAS {len(tabelas)} tabelas do ELO ({resumo_atual(cursor, tabelas)}).')
        print('Não há como desfazer sem um backup.')
    if input(f'Digite {CONFIRMACAO} para continuar: ').strip() != CONFIRMACAO:
        sys.exit('Cancelado. Nada foi alterado.')
    senha = pedir_senha(args.usuario)

    print('Recriando as tabelas...', flush=True)
    recriar_esquema(connection, tabelas)
    print('Gravando os dados fictícios:')
    with transaction.atomic():
        Gerador(args.projetos, args.usuario, senha).gerar()

    from contas.models import Pesquisador
    from projetos.alertas import calcular_alertas
    from projetos.models import Projeto
    projetos = list(Projeto.objects.prefetch_related('classificacoes', 'entregas_relatorio'))
    alertas = Counter(a['tipo'] for a in calcular_alertas(projetos))
    print(f'Pronto: {len(projetos)} projetos, {Pesquisador.objects.count()} pesquisadores, '
          f'{alertas["cep"]} alertas de CEP e {alertas["relatorio"]} de relatório.')
    print(f'Entre na demo com o usuário "{args.usuario}".')


if __name__ == '__main__':
    main()
