from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from projetos.models import ClassificacaoInstitucional, Projeto

from dashboard import dados_banco, indicadores as ind, retratos
from dashboard.contrato import DadosPesquisador, DadosProjeto, EntregaRelatorio, ItemOrcamento
from dashboard.models import Retrato
from dashboard.templatetags.dashboard_extras import brl, dias

HOJE = date(2026, 10, 19)  # segunda-feira
COM_HUMANOS = 'Pesquisa com seres humanos SEM intervenção'
SEM_HUMANOS = 'Pesquisa QUE NÃO ENVOLVE seres humanos'


def _projeto(sig, **campos):
    padrao = dict(titulo=f'Projeto {sig}', tipo_pesq='Observacional', especialidade_proponente='Oncologia')
    padrao.update(campos)
    return DadosProjeto(sig_id_projeto=sig, **padrao)


class UtilitariosTests(SimpleTestCase):
    def test_dias_uteis_ignora_fim_de_semana(self):
        # sexta -> segunda: só a segunda conta
        self.assertEqual(ind.dias_uteis(date(2026, 10, 16), date(2026, 10, 19)), 1)
        # segunda -> segunda seguinte: 5 dias úteis
        self.assertEqual(ind.dias_uteis(date(2026, 10, 12), date(2026, 10, 19)), 5)
        self.assertEqual(ind.dias_uteis(date(2026, 10, 19), date(2026, 10, 19)), 0)
        self.assertEqual(ind.dias_uteis(None, date(2026, 10, 19)), 0)

    def test_mediana_e_percentil(self):
        self.assertEqual(ind.mediana([1, 2, 3, 10]), 2.5)
        self.assertIsNone(ind.mediana([]))
        self.assertEqual(ind.percentil(list(range(1, 11)), 90), 9)
        self.assertIsNone(ind.percentil([], 90))

    def test_filtros_de_formatacao(self):
        self.assertEqual(brl(Decimal('1234567.4')), 'R$ 1.234.567')
        self.assertEqual(brl(Decimal('-28000')), '−R$ 28.000')
        self.assertEqual(brl(None), '—')
        self.assertEqual(dias(2.5), '2,5 d')
        self.assertEqual(dias(4), '4 d')

    def test_par_sim_nao_separa_nao_informado(self):
        projetos = [_projeto('A', envolve_outro_hu=True), _projeto('B', envolve_outro_hu=False),
                    _projeto('C', envolve_outro_hu=None)]
        par = ind.par_sim_nao(projetos, lambda p: p.envolve_outro_hu, 'Sim', 'Não')
        self.assertEqual((par['sim'], par['nao'], par['sem_info'], par['pct_sim']), (1, 1, 1, 50))


class PainelTests(SimpleTestCase):
    def setUp(self):
        self.projetos = [
            _projeto('A', data_aprovacao_inst=date(2026, 2, 10), multicentrico=True,
                     tipo_pesq='Ensaio clínico', metodologia='Ensaio clínico', desenvolvimento_tecnologico='sim',
                     inicio_coleta=date(2026, 3, 1), classificacoes=['Pesquisa com seres humanos COM intervenção'],
                     hospitais_parceiros=['HC-UFMG'], papel_hub='Coparticipante', envolve_outro_hu=True),
            _projeto('B', data_aprovacao_inst=date(2026, 8, 5), linhas_pesq='Oncologia; Cardiologia',
                     metodologia='Observacional',
                     classificacoes=[COM_HUMANOS], envolve_outro_hu=False),
            _projeto('C', data_aprovacao_inst=date(2025, 5, 1), inicio_coleta=date(2025, 6, 1),
                     fim_coleta=date(2026, 1, 1)),
            _projeto('D'),
            _projeto('E', inicio_coleta=date(2026, 12, 1)),
        ]

    def test_kpis(self):
        kpis = ind.painel(self.projetos, 2026, HOJE)
        self.assertEqual(kpis['aprovados_acumulado'], 3)
        self.assertEqual(kpis['aprovados_ano'], 2)
        # Aprovadas e com a coleta não encerrada: A e B (aguardando início). C terminou; E não foi aprovada.
        self.assertEqual(kpis['em_andamento'], 2)
        self.assertEqual(kpis['multicentricos'], 1)

    def test_ao_longo_do_tempo(self):
        g = ind.ao_longo_do_tempo(self.projetos, 2026, HOJE)
        self.assertEqual([c['nome'] for c in g['controles']], ['indicador', 'periodo'])
        # Indicadores: vários no mesmo gráfico (bolhas); período: um por vez.
        self.assertTrue(g['controles'][0]['multiplo'])
        self.assertFalse(g['controles'][1]['multiplo'])
        self.assertEqual(g['controles'][0]['padrao'], ['entradas', 'aprovacoes'])
        self.assertEqual(g['visoes']['entradas|ano']['serie'], 'Entradas no SIG')
        self.assertEqual(g['visoes']['entradas|acumulado']['tipo'], 'linha')
        self.assertEqual(g['visoes']['entradas|ano']['tipo'], 'barra')
        tri = g['visoes']['aprovacoes|trimestre']
        self.assertEqual(tri['values'], [1, 0, 1, 0])
        self.assertEqual(tri['destaque'], 3)  # outubro: 4º trimestre em curso
        self.assertEqual(tri['labels'][3], '4º tri (em curso)')
        por_ano = g['visoes']['aprovacoes|ano']
        self.assertEqual(dict(zip(por_ano['labels'], por_ano['values'])), {'2025': 1, '2026': 2})
        # E começa no futuro: fica fora das coletas iniciadas; C encerrou em 2026.
        self.assertEqual(sum(g['visoes']['iniciadas|ano']['values']), 2)
        self.assertEqual(g['visoes']['encerradas|ano']['values'][-1], 1)
        self.assertEqual(sum(g['visoes']['andamento|ano']['values']), 1)
        acumulado = g['visoes']['aprovacoes|acumulado']
        self.assertEqual(dict(zip(acumulado['labels'], acumulado['values'])), {'2025': 1, '2026': 3})
        # Em ano passado não há período em curso.
        self.assertIsNone(ind.ao_longo_do_tempo(self.projetos, 2025, HOJE)['visoes']['aprovacoes|bimestre']['destaque'])

    def test_perfil_por_recorte(self):
        tem = {'parceiros': True, 'papel_hub': True, 'niveis': False}
        g = ind.perfil_projetos(self.projetos, 2026, HOJE, tem)
        dimensoes = [o['valor'] for o in g['controles'][0]['opcoes']]
        self.assertIn('parceiros', dimensoes)
        self.assertNotIn('niveis', dimensoes)
        situacao = g['visoes']['situacao|todos']
        self.assertEqual(dict(zip(situacao['labels'], situacao['values'])),
                         {'Concluídos': 1, 'Em andamento': 1, 'Aguardando início': 1, 'Em tramitação': 2})
        self.assertEqual(sum(g['visoes']['situacao|ano']['values']), 2)  # só as aprovadas em 2026
        # Recortes como bolhas: o total de cada um permite comparar em percentual.
        self.assertTrue(g['controles'][1]['multiplo'])
        self.assertEqual(g['controles'][1]['padrao'], ['ano'])
        self.assertEqual((situacao['total'], situacao['serie']), (5, 'todos os projetos'))
        self.assertEqual(g['visoes']['parceiros|ano']['labels'], ['HC-UFMG'])
        self.assertEqual(g['visoes']['papel_hub|todos']['labels'], ['Coparticipante'])
        # Par sim/não: sim, não e (quando houver) sem informação.
        metodologia = g['visoes']['metodologia|ano']
        self.assertEqual(dict(zip(metodologia['labels'], metodologia['values'])),
                         {'Ensaio clínico': 1, 'Observacional': 1})
        sem = g['visoes']['metodologia|todos']
        self.assertEqual(dict(zip(sem['labels'], sem['values']))[ind.SEM_METODOLOGIA], 3)
        outro_hu = g['visoes']['outro_hu|todos']
        self.assertEqual(dict(zip(outro_hu['labels'], outro_hu['values'])),
                         {'Com outro HU': 1, 'Somente o HU': 1, ind.SEM_INFORMACAO: 3})

    def test_toda_combinacao_de_controles_tem_visao(self):
        tem = {'parceiros': True, 'papel_hub': True, 'niveis': True}
        for g in (ind.ao_longo_do_tempo(self.projetos, 2026, HOJE),
                  ind.perfil_projetos(self.projetos, 2026, HOJE, tem)):
            a, b = g['controles']
            for x in a['opcoes']:
                for y in b['opcoes']:
                    self.assertIn(f"{x['valor']}|{y['valor']}", g['visoes'])


class MaisIndicadoresTests(SimpleTestCase):
    def test_sem_parecer_segue_a_regra_do_alerta(self):
        antigo = date(2026, 1, 10)
        projetos = [
            _projeto('A', data_aprovacao_inst=antigo, classificacoes=[COM_HUMANOS]),  # conta
            _projeto('B', data_aprovacao_inst=antigo, classificacoes=[SEM_HUMANOS]),  # não exige CEP
            _projeto('C', data_aprovacao_inst=antigo, parecer_cep='na'),  # não se aplica
            _projeto('D', data_aprovacao_inst=antigo, data_parecer_cep=date(2026, 5, 1)),  # tem parecer
            _projeto('E', data_aprovacao_inst=antigo),  # sem classificação: conta
            _projeto('F', data_aprovacao_inst=date(2026, 9, 1), classificacoes=[COM_HUMANOS]),  # recente
        ]
        etica = ind.mais_indicadores(projetos, HOJE)['etica']
        self.assertEqual(etica['sem_parecer_cep'], 2)
        self.assertEqual(etica['sem_parecer_sem_classificacao'], 1)
        self.assertEqual(etica['sem_humanos'], 1)
        self.assertEqual(etica['parecer_na'], 1)

    def test_execucao_e_equipe(self):
        projetos = [
            _projeto('A', inicio_coleta=date(2025, 1, 1), fim_coleta=date(2025, 4, 1), participantes=[1, 2]),
            _projeto('B', data_aprovacao_inst=date(2025, 11, 1), inicio_coleta=date(2026, 1, 1),
                     fim_coleta=date(2027, 6, 1), participantes=[1], produtos_gerados=['Artigo', 'Artigo']),
        ]
        mais = ind.mais_indicadores(projetos, HOJE)
        self.assertEqual(mais['execucao'], {'coleta_encerrada': 1, 'em_andamento': 1})
        self.assertEqual(mais['pessoas'], 2)
        self.assertEqual(mais['maximo_projetos_pessoa'], 2)
        visoes = mais['grafico']['visoes']
        self.assertEqual(set(visoes), {'especialidades', 'tecnologico', 'duracao', 'pessoas', 'produtos'})  # sem vínculos
        self.assertEqual(dict(zip(visoes['duracao']['labels'], visoes['duracao']['values']))['Até 6 meses'], 1)
        self.assertEqual((mais['pesquisadores_ativos'], mais['produtos_gerados']), (1, 2))

    def test_pesquisadores_ativos_e_produtos(self):
        projetos = [
            _projeto('A', data_aprovacao_inst=date(2025, 1, 1), fim_coleta=date(2025, 4, 1), participantes=[1, 2]),
            _projeto('B', data_aprovacao_inst=date(2026, 1, 1), participantes=[1, 3],
                     produtos_gerados=['Artigo', 'Artigo', 'Patente']),
        ]
        pesquisadores = [DadosPesquisador(1, 'Mestrado', 'Servidor HUB', True),
                         DadosPesquisador(2, 'Doutorado', 'Docente UnB'),
                         DadosPesquisador(3, 'Graduação', '')]
        mais = ind.mais_indicadores(projetos, HOJE, pesquisadores=pesquisadores)
        # Só quem está em pesquisa em andamento (B): 1 e 3.
        self.assertEqual((mais['pesquisadores_ativos'], mais['membros_hu_ativos']), (1 + 1, 1))
        visoes = mais['grafico']['visoes']
        carac = dict(zip(visoes['caracteristicas']['labels'], visoes['caracteristicas']['values']))
        self.assertEqual(carac, {'Mestrado · Servidor HUB': 1, 'Graduação · vínculo não informado': 1})
        self.assertEqual(mais['produtos_gerados'], 3)
        self.assertEqual(dict(zip(visoes['produtos']['labels'], visoes['produtos']['values'])),
                         {'Artigo': 2, 'Patente': 1})


class TempoTests(SimpleTestCase):
    def test_marcos_e_fora_de_ordem(self):
        projetos = [
            _projeto('A', data_ent_sig=date(2026, 10, 12), data_aprovacao_inst=date(2026, 10, 19)),
            _projeto('B', data_aprovacao_inst=date(2026, 10, 5), inicio_coleta=date(2026, 9, 1)),
        ]
        marcos = ind.tempo_entre_marcos(projetos, HOJE)
        self.assertEqual(marcos['kpis']['mediana_aprovacao'], 5)
        inicio = marcos['marcos'][4]
        self.assertEqual((inicio['n'], inicio['fora_de_ordem']), (0, 1))
        visoes = marcos['grafico']['visoes']
        self.assertEqual(visoes['mediana|2']['labels'], ['2026'])
        self.assertEqual(visoes['mediana|2']['values'], [5])
        self.assertEqual(visoes['p90|2']['formato'], 'dias')
        self.assertEqual(visoes['mediana|4']['labels'], [])  # fora de ordem não entra
        etapa = marcos['grafico']['controles'][1]
        self.assertTrue(etapa['multiplo'])
        self.assertEqual(etapa['padrao'], ['2'])
        self.assertEqual(visoes['mediana|2']['tipo'], 'linha')

    def test_tempo_liquido_desconta_pendencias(self):
        # Liberação seg 05/10 → aprovação seg 19/10: 10 dias úteis.
        # Pendência de qua 07/10 a sex 09/10: 2 dias úteis parados com o pesquisador.
        # Outra pendência fora do intervalo não conta.
        p = _projeto('A', data_lib_analise=date(2026, 10, 5), data_aprovacao_inst=date(2026, 10, 19),
                     pendencias=[['2026-10-07', '2026-10-09'], ['2026-09-01', '2026-09-10']])
        marcos = ind.tempo_entre_marcos([p], HOJE)
        self.assertEqual(marcos['kpis']['mediana_liquido'], 8)
        self.assertEqual(marcos['kpis']['medidos_liquido'], 1)
        self.assertEqual(marcos['marcos'][1]['mediana'], 10)  # o tempo bruto não muda

    def test_pendencia_aberta_conta_ate_o_fim_do_intervalo(self):
        p = _projeto('A', data_lib_analise=date(2026, 10, 5), data_aprovacao_inst=date(2026, 10, 19),
                     pendencias=[['2026-10-12', '']])
        self.assertEqual(ind.dias_de_pendencia(p, p.data_lib_analise, p.data_aprovacao_inst, HOJE), 5)


class FinanceiroTests(SimpleTestCase):
    def test_totais_e_faixas(self):
        projetos = [_projeto('A', tipo_pesq='Observacional'), _projeto('B', tipo_pesq='Ensaio clínico'),
                    _projeto('C')]
        itens = [
            ItemOrcamento('A', 'PRÓPRIO PESQUISADOR', Decimal('500')),
            ItemOrcamento('B', 'PRIVADO NACIONAL', Decimal('2000000')),
            ItemOrcamento('B', 'PÚBLICO NACIONAL', Decimal('1000')),
        ]
        fin = ind.financeiro(projetos, itens)
        self.assertEqual(fin['kpis']['total'], Decimal('2001500'))
        self.assertEqual(fin['kpis']['externos'], Decimal('2001000'))
        self.assertEqual(fin['kpis']['com_orcamento'], 2)
        self.assertEqual(fin['maiores'][0]['codigo'], 'B')
        visoes = fin['grafico']['visoes']
        fonte = dict(zip(visoes['valor|fonte']['labels'], visoes['valor|fonte']['values']))
        self.assertEqual(fonte['PRIVADO NACIONAL'], 2000000.0)
        estudos_tipo = dict(zip(visoes['estudos|tipo']['labels'], visoes['estudos|tipo']['values']))
        self.assertEqual(estudos_tipo, {'Ensaio clínico': 1, 'Observacional': 1})  # B conta uma vez
        self.assertEqual(visoes['valor|provedor']['labels'], [ind.NAO_INFORMADO])
        faixas = {f['faixa']: f['estudos'] for f in fin['faixas']}
        self.assertEqual(faixas['Até R$ 1 mil'], 1)
        self.assertEqual(faixas['Acima de R$ 1 mi'], 1)

    def test_patrocinio_estimado_e_captado(self):
        projetos = [
            _projeto('A', patrocinado=True, orcamento_global=Decimal('1000'), captado=Decimal('400')),
            _projeto('B', patrocinado=True, captado=Decimal('100')),  # sem orçamento: só soma no captado
            _projeto('C', captado=Decimal('50')),  # não patrocinado: fora
        ]
        pat = ind.patrocinio(projetos)
        self.assertEqual((pat['patrocinados'], pat['com_orcamento']), (2, 1))
        self.assertEqual((pat['estimado'], pat['captado'], pat['diferenca']),
                         (Decimal('1000'), Decimal('500'), Decimal('500')))
        self.assertEqual(pat['pct_captado'], 50)
        self.assertEqual(ind.financeiro(projetos, [])['patrocinio'], pat)


class RelatoriosTests(SimpleTestCase):
    def test_vencimentos_pela_aprovacao(self):
        projetos = [
            # Aprovado em 01/05/2026: parcial vence em 01/11/2026 (13 dias depois de HOJE).
            _projeto('A', data_aprovacao_inst=date(2026, 5, 1), fim_coleta=date(2028, 1, 1)),
            # Coleta terminou em 15/10/2026: final vence em 14/11/2026.
            _projeto('B', data_aprovacao_inst=date(2026, 1, 5), fim_coleta=date(2026, 10, 15)),
            # Parcial venceu em 05/10/2026 (14 dias atrás).
            _projeto('C', data_aprovacao_inst=date(2026, 4, 5)),
            # Parcial venceu em 05/08/2026, antes da data de corte da cobrança.
            _projeto('D', data_aprovacao_inst=date(2026, 2, 5)),
        ]
        rel = ind.relatorios(projetos, HOJE, cobrar_desde=date(2026, 9, 1))
        self.assertEqual(rel['pendentes'], 1)
        janelas = {j['dias']: j for j in rel['janelas']}
        self.assertEqual(janelas[30]['n'], 2)
        self.assertEqual(janelas[30]['finais'], 1)
        visoes = rel['grafico']['visoes']
        prazo = dict(zip(visoes['prazo']['labels'], visoes['prazo']['values']))
        self.assertEqual(prazo['Em atraso'], 1)
        self.assertEqual(prazo['Vencem em até 30 d'], 2)
        self.assertEqual(sum(visoes['tipo']['values']), sum(prazo.values()))
        primeira = rel['lista'][0]
        self.assertEqual((primeira['codigo'], primeira['tipo'], primeira['venceu_ha']), ('C', 'Parcial', 14))
        self.assertNotIn('D', [l['codigo'] for l in rel['lista']])  # antes do corte

        # Com a entrega registrada, C deixa de ser pendente e o parcial de A, entregue
        # antes do vencimento, sai da lista e da contagem do que vai vencer.
        entregas = [
            EntregaRelatorio('C', 'Parcial', '1º ciclo', date(2026, 10, 5), date(2026, 10, 10)),
            EntregaRelatorio('A', 'Parcial', '1º ciclo', date(2026, 11, 1), date(2026, 10, 15)),
        ]
        rel = ind.relatorios(projetos, HOJE, entregas=entregas, cobrar_desde=date(2026, 9, 1))
        self.assertEqual(rel['pendentes'], 0)
        self.assertEqual({j['dias']: j['n'] for j in rel['janelas']}[30], 1)
        self.assertEqual(rel['entregas'], {'total': 2, 'no_prazo': 1, 'com_atraso': 1, 'pct_no_prazo': 50})
        self.assertNotIn(('A', 'Parcial'), [(l['codigo'], l['tipo']) for l in rel['lista']])


class DadosBancoTests(SimpleTestCase):
    def test_nivel_pelo_detalhamento_ou_pelo_grupo(self):
        from projetos import classificacao as c
        pos, grad = c.POS_GRADUACAO, c.GRADUACAO
        self.assertEqual(dados_banco.niveis_academicos(pos, c.MESTRADO), ['Mestrado'])
        self.assertEqual(dados_banco.niveis_academicos(pos, c.POS_DOUTORADO), ['Pós-doutorado'])
        self.assertEqual(dados_banco.niveis_academicos(pos, c.ESPECIALIZACAO), ['Especialização'])
        self.assertEqual(dados_banco.niveis_academicos(pos, ''), ['Pós-graduação (sem detalhe)'])
        self.assertEqual(dados_banco.niveis_academicos(grad, c.PIC), ['PIC'])
        self.assertEqual(dados_banco.niveis_academicos(grad, c.PIT), ['PIT'])
        self.assertEqual(dados_banco.niveis_academicos(grad, c.TCC), ['TCC'])
        self.assertEqual(dados_banco.niveis_academicos(grad, 'Extensão'), ['Extensão'])
        self.assertEqual(dados_banco.niveis_academicos(grad, None), ['Graduação (sem detalhe)'])
        self.assertEqual(dados_banco.niveis_academicos(c.OUTROS, c.DETALHE_OUTROS), [])
        self.assertEqual(dados_banco.niveis_academicos(c.CLINICA, c.INICIATIVA_DOCENTES), [])


class RetratosTests(TestCase):
    def test_ida_e_volta_e_retrato_antigo(self):
        Projeto.objects.create(sig_id_projeto='R-1', titulo='Retrato', envolve_outro_hu=True)
        retrato, dados, criado = retratos.atualizar()
        self.assertTrue(criado)
        self.assertEqual(retratos.desserializar(retrato.dados), dados)
        # Sem mudança no banco, não grava outro.
        self.assertFalse(retratos.atualizar()[2])
        # Retrato da versão 1 (com eventos e campos que saíram) continua abrindo.
        antigo = {'versao': 1, 'eventos': [{'projeto_id': 'X'}], 'projetos': [
            {'sig_id_projeto': 'X', 'titulo': 'Antigo', 'com_outro_hu': True, 'hospital': 'HUB', 'tcle': 'sim'},
        ], 'itens_orcamento': [{'projeto_id': 'X', 'rubrica': '', 'fonte': 'OUTRA', 'valor': '10'}]}
        dados_antigos = retratos.desserializar(antigo)
        self.assertEqual(dados_antigos.projetos[0].envolve_outro_hu, None)
        self.assertEqual(dados_antigos.itens_orcamento[0].valor, Decimal('10'))
        # Campos da versão 3 ficam com o valor padrão.
        self.assertEqual((dados_antigos.projetos[0].captado, dados_antigos.projetos[0].pendencias),
                         (Decimal('0'), []))
        self.assertEqual(dados_antigos.pesquisadores, [])

    def test_retrato_com_tipo_de_fomento_unico_vira_lista(self):
        antigo = {'projetos': [
            {'sig_id_projeto': 'X', 'titulo': 'A', 'tipo_fomento': 'PRIVADO NACIONAL'},
            {'sig_id_projeto': 'Y', 'titulo': 'B', 'tipo_fomento': None},
        ]}
        projetos = retratos.desserializar(antigo).projetos
        self.assertEqual([p.tipos_fomento for p in projetos], [['PRIVADO NACIONAL'], []])


class FomentoNoPainelTests(TestCase):
    def test_varios_tipos_e_fontes_por_projeto(self):
        from projetos.models import FomentoProjeto, ProvedorFomento
        p = Projeto.objects.create(sig_id_projeto='F-1', titulo='F', instituicao_proponente='HUB/EBSERH')
        cnpq = ProvedorFomento.objects.get_or_create(nome_provedor='CNPq')[0]
        FomentoProjeto.objects.create(projeto=p, tipo='PÚBLICO NACIONAL', fonte=cnpq)
        FomentoProjeto.objects.create(projeto=p, tipo=Projeto.TIPO_PROPRIO)
        dados = dados_banco.carregar().projetos[0]
        self.assertEqual(dados.tipos_fomento, ['PÚBLICO NACIONAL', Projeto.TIPO_PROPRIO])
        self.assertEqual(dados.provedor_fomento, 'CNPq')
        self.assertTrue(dados.patrocinado)
        self.assertTrue(dados.hub_proponente)
        serie = ind.contar([dados, _projeto('Z')], lambda x: x.tipos_fomento or ['Não informado'])
        self.assertEqual(sum(serie['values']), 3)


class ViewsTests(TestCase):
    TELAS = ('dashboard', 'dashboard_mais', 'dashboard_tempo', 'dashboard_financeiro', 'dashboard_relatorios')

    def setUp(self):
        self.user = User.objects.create_superuser('admin', 'admin@exemplo.org', 'senha-teste-123')
        self.client.force_login(self.user)

    def test_todas_as_telas_abrem_vazias_e_com_dados(self):
        for nome in self.TELAS:
            with self.subTest(nome=nome, dados=False):
                self.assertEqual(self.client.get(reverse(nome)).status_code, 200)
        humanos, _ = ClassificacaoInstitucional.objects.get_or_create(nome_classificacao=COM_HUMANOS)
        p = Projeto.objects.create(
            sig_id_projeto='T-1', titulo='Projeto de teste', tipo_pesq='Observacional',
            data_aprovacao_inst=date(2025, 1, 10), inicio_coleta=date(2025, 2, 1),
            fim_coleta=date(2030, 1, 1), envolve_outro_hu=False,
        )
        p.classificacoes.add(humanos)
        for nome in self.TELAS:
            with self.subTest(nome=nome, dados=True):
                resposta = self.client.get(reverse(nome))
                self.assertEqual(resposta.status_code, 200)
                self.assertNotContains(resposta, 'dados de exemplo')

    def test_filtros_por_querystring(self):
        Projeto.objects.create(sig_id_projeto='T-1', titulo='Projeto de teste', tipo_pesq='Observacional')
        self.assertEqual(self.client.get(reverse('dashboard'), {'ano': 'abc'}).status_code, 200)
        resposta = self.client.get(reverse('dashboard_tempo'), {'tipo': 'Observacional'})
        self.assertEqual(resposta.context['tipo_selecionado'], 'Observacional')
        resposta = self.client.get(reverse('dashboard_financeiro'), {'tipo': 'inexistente'})
        self.assertEqual(resposta.context['tipo_selecionado'], '')

    def test_blocos_sem_dado_ficam_escondidos(self):
        Projeto.objects.create(sig_id_projeto='T-1', titulo='Projeto de teste')
        resposta = self.client.get(reverse('dashboard'))
        self.assertContains(resposta, 'data-grafico="perfil"')
        self.assertNotContains(resposta, 'Hospitais parceiros')
        self.assertNotContains(resposta, '"valor": "niveis"')

    def test_exige_login(self):
        self.client.logout()
        for nome in self.TELAS:
            with self.subTest(nome=nome):
                self.assertEqual(self.client.get(reverse(nome)).status_code, 302)

    def test_retrato_guardado(self):
        Projeto.objects.create(sig_id_projeto='T-1', titulo='Projeto de teste')
        self.client.get(reverse('dashboard'))
        self.assertEqual(Retrato.objects.count(), 1)


class VinculoNoPainelTests(TestCase):
    def test_vinculos_vem_do_pesquisador(self):
        from contas.models import Pesquisador
        from projetos.models import Participacao, VinculoPesquisador
        projeto = Projeto.objects.create(sig_id_projeto='V-1', titulo='V')
        for nome, vinculo in (('a', 'Servidor HUB'), ('b', None), ('c', 'Graduando')):
            v = VinculoPesquisador.objects.get_or_create(nome_vinculo=vinculo)[0] if vinculo else None
            p = Pesquisador.objects.create(user=User.objects.create(username=nome), vinculo=v)
            Participacao.objects.create(pesquisador=p, projeto=projeto)
        self.assertEqual(dados_banco.carregar().projetos[0].vinculos, ['Graduando', 'Servidor HUB'])


class AcompanhamentoNoPainelTests(TestCase):
    def test_captado_produtos_e_pendencias_vem_do_banco(self):
        from projetos.models import LancamentoFinanceiro, PendenciaPesquisador, ProdutoCientifico, TipoProduto
        p = Projeto.objects.create(sig_id_projeto='A-1', titulo='A')
        L = LancamentoFinanceiro
        for categoria, valor in ((L.GRU, '300'), (L.AQUISICAO, '200'), (L.RECRUTAMENTO, '999')):
            L.objects.create(projeto=p, categoria=categoria, data=date(2026, 5, 1), valor=Decimal(valor))
        artigo = TipoProduto.objects.get_or_create(nome='Artigo')[0]
        ProdutoCientifico.objects.create(projeto=p, tipo=artigo, situacao=ProdutoCientifico.GERADO)
        ProdutoCientifico.objects.create(projeto=p, tipo=artigo, situacao=ProdutoCientifico.ESPERADO)
        PendenciaPesquisador.objects.create(projeto=p, enviado_em=date(2026, 5, 4), motivo='x')
        dados = dados_banco.carregar().projetos[0]
        self.assertEqual(dados.captado, Decimal('500'))  # GRU + aquisições
        self.assertEqual(dados.produtos_gerados, ['Artigo'])  # o esperado não conta
        self.assertEqual(dados.pendencias, [['2026-05-04', '']])


# =====================================================================================
# Funções auxiliares dos indicadores e comandos aplicar_carga / atualizar_indicadores.
# =====================================================================================

class AuxiliaresIndicadoresTests(SimpleTestCase):
    def test_serie_com_outros(self):
        from collections import Counter
        contagem = Counter({'A': 5, 'B': 3, 'C': 2, 'D': 1})
        self.assertEqual(ind.serie_com_outros(contagem, 2), {'labels': ['A', 'B', ind.OUTROS], 'values': [5, 3, 3]})
        self.assertEqual(ind.serie_com_outros(contagem, 10)['labels'], ['A', 'B', 'C', 'D'])
        valores = Counter({'A': Decimal('10.5'), 'B': Decimal('1'), 'C': Decimal('2.25')})
        self.assertEqual(ind.serie_com_outros(valores, 1)['values'][-1], 3.25)

    def test_faixa(self):
        faixas = ind.FAIXAS_DURACAO_COLETA
        self.assertEqual(ind._faixa(3, faixas), 'Até 6 meses')
        self.assertEqual(ind._faixa(6, faixas), '6 a 12 meses')
        self.assertEqual(ind._faixa(6, faixas, inclusivo=True), 'Até 6 meses')
        self.assertEqual(ind._faixa(500, faixas), '24 meses ou mais')
        self.assertEqual(ind._faixa(500, [('a', 1), ('b', 2)]), 'b')  # sem faixa aberta: a última

    def test_controle(self):
        simples = ind.controle('x', 'X', [('a', 'A'), ('b', 'B', 'grupo')])
        self.assertEqual(simples['padrao'], 'a')
        self.assertEqual(simples['opcoes'][1], {'valor': 'b', 'rotulo': 'B', 'grupo': 'grupo'})
        self.assertEqual(ind.controle('x', 'X', [('a', 'A')], multiplo=True)['padrao'], ['a'])
        self.assertEqual(ind.controle('x', 'X', [], multiplo=True)['padrao'], [])
        self.assertEqual(ind.controle('x', 'X', [])['padrao'], '')

    def test_instituicao_agrupa_variacoes(self):
        casos = {None: ind.NAO_INFORMADO, '': ind.NAO_INFORMADO, 'HUB - Hospital': 'HUB/Ebserh',
                 'hub/ebserh': 'HUB/Ebserh', 'UnB/ Faculdade de Medicina': 'UnB – Faculdade de Medicina',
                 'Outra instituição': 'Outra instituição'}
        for nome, esperado in casos.items():
            with self.subTest(nome=nome):
                self.assertEqual(ind._instituicao(nome), esperado)

    def test_retrato_recusa_tipo_desconhecido(self):
        self.assertEqual(retratos._para_json(date(2026, 1, 2)), '2026-01-02')
        self.assertEqual(retratos._para_json(Decimal('1.50')), '1.50')
        with self.assertRaises(TypeError):
            retratos._para_json(object())


class MetodologiaNoPainelTests(TestCase):
    def test_sem_metodologia_ou_sem_valor(self):
        from projetos.models import DelineamentoMetodologico
        p = Projeto.objects.create(sig_id_projeto='M-1', titulo='Sem metodologia')
        self.assertEqual(dados_banco._metodologia(p), '')
        DelineamentoMetodologico.objects.create(projeto=p, metodologia='qualitativo')
        p = Projeto.objects.get(pk='M-1')
        self.assertNotEqual(dados_banco._metodologia(p), '')


class ComandosBase(TestCase):
    def rodar(self, comando, *args, entrada=None):
        from io import StringIO
        from unittest import mock

        from django.core.management import call_command

        saida = StringIO()
        if entrada is None:
            call_command(comando, *args, stdout=saida)
        else:
            with mock.patch('sys.stdin', StringIO(entrada)):
                call_command(comando, *args, stdout=saida)
        return saida.getvalue()


class AtualizarIndicadoresTests(ComandosBase):
    def test_grava_so_quando_muda_ou_forcado(self):
        Projeto.objects.create(sig_id_projeto='R-1', titulo='Um')
        self.assertIn('gravado: 1 projetos.', self.rodar('atualizar_indicadores', '--descricao', 'Mensal'))
        self.assertEqual((Retrato.objects.get().origem, Retrato.objects.get().descricao), ('manual', 'Mensal'))
        self.assertIn('Nada gravado.', self.rodar('atualizar_indicadores'))
        self.rodar('atualizar_indicadores', '--forcar')
        Projeto.objects.create(sig_id_projeto='R-2', titulo='Dois')
        self.assertIn('gravado: 2 projetos.', self.rodar('atualizar_indicadores'))
        self.assertEqual(Retrato.objects.count(), 3)


class AplicarCargaTests(ComandosBase):
    """O SQLite dos testes só executa um comando por chamada; a carga real (Postgres) tem
    vários, mas o caminho do comando é o mesmo."""

    def setUp(self):
        Projeto.objects.create(sig_id_projeto='C-1', titulo='Antes')
        self.sql = f"UPDATE {Projeto._meta.db_table} SET titulo = 'Depois' WHERE sig_id_projeto = 'C-1'"

    def test_arquivo(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / 'carga_teste.sql'
            arquivo.write_text(self.sql, encoding='utf-8')
            saida = self.rodar('aplicar_carga', str(arquivo))
        self.assertIn('Carga aplicada. Retrato', saida)
        self.assertEqual(Projeto.objects.get(pk='C-1').titulo, 'Depois')
        retrato = Retrato.objects.get()
        self.assertEqual((retrato.origem, retrato.descricao), ('carga', 'Carga: carga_teste.sql'))

    def test_entrada_padrao_e_carga_sem_mudanca(self):
        self.rodar('atualizar_indicadores')
        saida = self.rodar('aplicar_carga', '-', '--nome', 'planilha.sql', entrada=self.sql)
        self.assertIn('(antes: 1)', saida)
        self.assertEqual(Retrato.objects.first().descricao, 'Carga: planilha.sql')
        saida = self.rodar('aplicar_carga', '-', entrada=self.sql)
        self.assertIn('os dados não mudaram. Nenhum retrato novo.', saida)
        self.assertEqual(Retrato.objects.count(), 2)

    def test_erros(self):
        from django.core.management import CommandError
        casos = {
            'arquivo inexistente': (('/nao/existe.sql',), None, 'Arquivo não encontrado'),
            'carga vazia': (('-',), '   \n', 'A carga está vazia.'),
            'SQL inválido': (('-',), 'UPDATE tabela_que_nao_existe SET x = 1', 'A carga falhou e foi desfeita'),
        }
        for caso, (args, entrada, mensagem) in casos.items():
            with self.subTest(caso=caso), self.assertRaisesMessage(CommandError, mensagem):
                self.rodar('aplicar_carga', *args, entrada=entrada)
        self.assertFalse(Retrato.objects.exists())
        self.assertEqual(Projeto.objects.get(pk='C-1').titulo, 'Antes')
