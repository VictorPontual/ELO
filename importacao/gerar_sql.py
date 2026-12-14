"""Gera o script SQL idempotente de carga da planilha para o Postgres do ELO.

Uso (da raiz do repositório, depois de limpar_csvs.py):
    python -I importacao/gerar_sql.py importacao/limpos importacao/carga_planilha.sql

Garantias do script gerado:
  * roda numa única transação; qualquer erro desfaz tudo (use psql -v ON_ERROR_STOP=1);
  * não apaga nem altera registros existentes: projeto com SIG já cadastrado é ignorado
    inteiro (inclusive participantes/unidades/fomentos dele). A única exceção é completar
    campos VAZIOS de projetos já cadastrados (subtipo de pesquisa e "envolve outro HU"),
    que entraram na carga depois; valor já preenchido nunca é trocado;
  * não copia ids seriais: pessoas são resolvidas na hora por e-mail ou, sem e-mail, por
    nome normalizado; só se não existirem é criada a conta técnica inativa (mesmo padrão
    do cadastro manual em contas/views.py);
  * pode ser executado mais de uma vez: a segunda execução não insere nada.
"""
import csv
import datetime as dt
import os
import sys

# Tabela de conversão da classificação institucional (sem Django), compartilhada
# com a migração do app projetos.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'elo'))
from projetos import classificacao  # noqa: E402

ACENTOS_DE = 'áàâãäéèêëíìîïóòôõöúùûüçñÁÀÂÃÄÉÈÊËÍÌÎÏÓÒÔÕÖÚÙÛÜÇÑ'
ACENTOS_PARA = 'aaaaaeeeeiiiiooooouuuucnAAAAAEEEEIIIIOOOOOUUUUCN'


def ler(limpos, nome):
    with open(os.path.join(limpos, nome), encoding='utf-8', newline='') as fh:
        return list(csv.DictReader(fh))


def q(v):
    """Literal SQL (NULL para vazio)."""
    if v is None or v == '':
        return 'NULL'
    return "'" + str(v).replace("'", "''") + "'"


def b(v):
    return 'TRUE' if v == 'True' else 'FALSE'


def b_ou_nulo(v):
    """Booleano que aceita "não informado" (vazio -> NULL)."""
    return {'True': 'TRUE', 'False': 'FALSE'}.get(v, 'NULL')


def valores(linhas, cols, fmt):
    return ',\n'.join('  (' + ', '.join(fmt[c](l[c]) for c in cols) + ')' for l in linhas)


def main(limpos, saida):
    projetos = ler(limpos, 'projetos.csv')
    # Antigo "tipo de pesquisa" -> classificação institucional + detalhamento novos.
    for p in projetos:
        tipo, sub = classificacao.converter(p['tipo_pesq'], p.get('sub_tipo_pesq'))
        p['tipo_pesq'], p['sub_tipo_pesq'] = tipo or '', sub or ''
    pessoas = ler(limpos, 'pesquisadores.csv')
    partic = ler(limpos, 'participacoes.csv')
    unidades = ler(limpos, 'unidades.csv')
    classif = ler(limpos, 'classificacoes.csv')
    fomentos = ler(limpos, 'fomentos.csv')

    # valores de domínio realmente usados pelos dados (seed + novos)
    dom = {
        'projetos_tipopesquisa': ('nome_tipo', {p['tipo_pesq'] for p in projetos}),
        'projetos_linhapesquisa': ('nome_linha', {p['linhas_pesq'] for p in projetos}),
        'projetos_especialidadeproponente': ('nome_especialidade', {p['especialidade_proponente'] for p in projetos}),
        'projetos_instituicaoproponente': ('nome_instituicao', {p['instituicao_proponente'] for p in projetos}),
        'projetos_provedorfomento': ('nome_provedor', {p['provedor_fomento'] for p in projetos}),
        'projetos_unidade': ('nome_unidade', {u['unidade'] for u in unidades}),
        'projetos_classificacaoinstitucional': ('nome_classificacao', {c['classificacao'] for c in classif}),
        'projetos_funcaopesquisador': ('nome_funcao', {p['funcao'] for p in partic}),
        'projetos_vinculopesquisador': ('nome_vinculo', {'Não informado'}),
    }
    # novos valores sem projeto (ex.: instituições da lista oficial em tipos.CSV)
    for d in ler(limpos, 'dominios_novos.csv'):
        dom[d['tabela']][1].add(d['valor'])

    pcols = ['sig_id_projeto', 'data_ent_sig', 'data_lib_analise', 'titulo', 'tipo_pesq', 'sub_tipo_pesq',
             'envolve_outro_hu', 'desenvolvimento_tecnologico', 'multicentrico', 'especialidade_proponente',
             'instituicao_proponente', 'linhas_pesq',
             'inicio_coleta', 'fim_coleta', 'data_aprovacao_inst', 'parecer_cep', 'data_parecer_cep',
             'parceria_HUB_UNB']
    datas = {'data_ent_sig', 'data_lib_analise', 'inicio_coleta', 'fim_coleta', 'data_aprovacao_inst', 'data_parecer_cep'}
    bools = {'multicentrico', 'parceria_HUB_UNB'}
    pfmt = {c: (lambda v: q(v) + ('::date' if v else '')) if c in datas else (b if c in bools else q) for c in pcols}
    pfmt['envolve_outro_hu'] = b_ou_nulo
    # Só o detalhamento padrão vira opção da lista; um valor antigo fica só no projeto.
    subtipos = sorted({(p['sub_tipo_pesq'], p['tipo_pesq']) for p in projetos
                       if classificacao.detalhamento_valido(p['tipo_pesq'], p['sub_tipo_pesq'])})

    norm_sql = (f"lower(regexp_replace(btrim(translate({{x}}, '{ACENTOS_DE}', '{ACENTOS_PARA}')), '\\s+', ' ', 'g'))")
    nome_user = norm_sql.format(x="u.first_name || CASE WHEN u.last_name <> '' THEN ' ' || u.last_name ELSE '' END")

    out = []
    w = out.append
    w(f'-- Carga da planilha de projetos no ELO — gerado em {dt.datetime.now():%Y-%m-%d %H:%M}')
    w(f'-- {len(projetos)} projetos, {len(pessoas)} pessoas, {len(partic)} participações, '
      f'{len(unidades)} unidades, {len(classif)} classificações, {len(fomentos)} fomentos.')
    w('-- Aplicar com:  psql -v ON_ERROR_STOP=1 -f carga_planilha.sql')
    w('-- Idempotente: não altera nem apaga registros existentes; pode ser reexecutado.')
    w("SET client_encoding = 'UTF8';")
    w('BEGIN;\n')

    w('-- 1) domínios (só insere os que faltam)')
    for tabela, (col, vals) in dom.items():
        vals = sorted(v for v in vals if v)
        if vals:
            w(f'INSERT INTO {tabela} ({col}) VALUES\n' + ',\n'.join(f'  ({q(v)})' for v in vals)
              + f'\nON CONFLICT ({col}) DO NOTHING;')
    if subtipos:
        w('INSERT INTO projetos_subtipopesquisa (nome_sub_tipo, tipo_id) VALUES\n'
          + ',\n'.join(f'  ({q(st)}, {q(t)})' for st, t in subtipos)
          + '\nON CONFLICT (nome_sub_tipo, tipo_id) DO NOTHING;')
    w('')

    w('-- 2) projetos novos (SIG já existente é ignorado, com tudo o que depende dele)')
    w('CREATE TEMP TABLE _novos (sig varchar(100) PRIMARY KEY) ON COMMIT DROP;')
    cols_sql = ', '.join(f'"{c}"' if c != c.lower() else c for c in pcols)
    fixas = ("formalizacao_instrumento, apelido, intermediacao_cro_aro, tipo_intermediadora, publicacao_dou",
             "FALSE, '', FALSE, '', ''")
    w(f'WITH ins AS (\n  INSERT INTO projetos_projeto ({cols_sql}, {fixas[0]})\n  SELECT v.*, {fixas[1]} FROM (VALUES\n'
      + valores(projetos, pcols, pfmt)
      + f'\n  ) AS v({cols_sql})\n  ON CONFLICT (sig_id_projeto) DO NOTHING\n  RETURNING sig_id_projeto\n)\n'
      + 'INSERT INTO _novos SELECT sig_id_projeto FROM ins;')
    w('')

    w('-- 2b) projetos já cadastrados: só completa campos vazios (nunca troca valor preenchido)')
    w('CREATE TEMP TABLE _completa (sig varchar(100) PRIMARY KEY, tipo text, sub text, outro_hu boolean) '
      'ON COMMIT DROP;')
    w('INSERT INTO _completa VALUES\n'
      + ',\n'.join(f"  ({q(p['sig_id_projeto'])}, {q(p['tipo_pesq'])}, {q(p['sub_tipo_pesq'])}, "
                   f"{b_ou_nulo(p['envolve_outro_hu'])})" for p in projetos) + ';')
    w("""DO $$
DECLARE n_sub int; n_hu int;
BEGIN
  UPDATE projetos_projeto p SET sub_tipo_pesq = c.sub
  FROM _completa c
  WHERE p.sig_id_projeto = c.sig AND c.sub IS NOT NULL
    AND coalesce(p.sub_tipo_pesq, '') = '' AND p.tipo_pesq = c.tipo;
  GET DIAGNOSTICS n_sub = ROW_COUNT;
  UPDATE projetos_projeto p SET envolve_outro_hu = c.outro_hu
  FROM _completa c
  WHERE p.sig_id_projeto = c.sig AND c.outro_hu IS NOT NULL AND p.envolve_outro_hu IS NULL;
  GET DIAGNOSTICS n_hu = ROW_COUNT;
  RAISE NOTICE 'Projetos completados: subtipo em %, envolve outro HU em %', n_sub, n_hu;
END $$;""")
    w('')

    w('-- 3) pessoas: resolve por e-mail, senão por nome; cria conta técnica inativa se não existir')
    w('CREATE TEMP TABLE _pessoas (chave text PRIMARY KEY, nome text, email text, username text, '
      'nome_norm text, user_id int) ON COMMIT DROP;')
    w('INSERT INTO _pessoas (chave, nome, email, username, nome_norm) VALUES\n'
      + ',\n'.join(f"  ({q(p['chave'])}, {q(p['nome'])}, {q(p['email']) if p['email'] else chr(39)*2}, "
                   f"{q(p['username'])}, {q(p['nome_normalizado'])})" for p in pessoas) + ';')
    w('CREATE TEMP TABLE _partic (sig text, chave text, funcao text) ON COMMIT DROP;')
    w('INSERT INTO _partic VALUES\n'
      + ',\n'.join(f"  ({q(p['sig'])}, {q(p['chave_pessoa'])}, {q(p['funcao'])})" for p in partic) + ';')
    w('-- só interessam pessoas ligadas a projetos que entraram agora')
    w('DELETE FROM _pessoas p WHERE NOT EXISTS (SELECT 1 FROM _partic t JOIN _novos n ON n.sig = t.sig WHERE t.chave = p.chave);')
    w(f"""UPDATE _pessoas p SET user_id = (
  SELECT min(u.id) FROM auth_user u
  WHERE (p.email <> '' AND lower(u.email) = p.email)
     OR (p.email = '' AND {nome_user} = p.nome_norm));""")
    w(f"""DO $$
DECLARE r record; cand text; n int; novo_id int;
BEGIN
  FOR r IN SELECT * FROM _pessoas WHERE user_id IS NULL ORDER BY chave LOOP
    cand := r.username; n := 0;
    WHILE EXISTS (SELECT 1 FROM auth_user WHERE username = cand) LOOP
      n := n + 1; cand := r.username || '_' || n;
    END LOOP;
    INSERT INTO auth_user (password, is_superuser, username, first_name, last_name, email,
                           is_staff, is_active, date_joined)
    VALUES ('!' || md5(random()::text || clock_timestamp()::text), FALSE, cand, r.nome, '', r.email,
            FALSE, FALSE, now())
    RETURNING id INTO novo_id;
    UPDATE _pessoas SET user_id = novo_id WHERE chave = r.chave;
  END LOOP;
END $$;""")
    w("""INSERT INTO pesquisador (user_id, formacao, preferencia_comunicacao_celular, preferencia_comunicacao_email)
SELECT user_id, 'graduacao', FALSE, FALSE FROM _pessoas
ON CONFLICT (user_id) DO NOTHING;""")
    w('')

    w('-- 4) vínculos dos projetos novos')
    com_fomento = [p for p in projetos if p.get('tipo_fomento')]
    if com_fomento:
        w('INSERT INTO projetos_fomentoprojeto (projeto_id, tipo, fonte_id)\nSELECT v.sig, v.tipo, v.fonte FROM (VALUES\n'
          + ',\n'.join(f"  ({q(p['sig_id_projeto'])}, {q(p['tipo_fomento'])}, "
                       f"{q(p['provedor_fomento']) if p.get('provedor_fomento') else 'NULL'})" for p in com_fomento)
          + '\n) AS v(sig, tipo, fonte) JOIN _novos n ON n.sig = v.sig;')
    w("""INSERT INTO projetos_participacao (pesquisador_id, projeto_id, funcao_id, vinculo_id)
SELECT p.user_id, t.sig, t.funcao, 'Não informado'
FROM _partic t JOIN _novos n ON n.sig = t.sig JOIN _pessoas p ON p.chave = t.chave
ON CONFLICT (pesquisador_id, projeto_id) DO NOTHING;""")
    if unidades:
        w('INSERT INTO projetos_envolve (projeto_id, unidade_id)\nSELECT v.sig, v.u FROM (VALUES\n'
          + ',\n'.join(f"  ({q(u['sig'])}, {q(u['unidade'])})" for u in unidades)
          + '\n) AS v(sig, u) JOIN _novos n ON n.sig = v.sig\nON CONFLICT (unidade_id, projeto_id) DO NOTHING;')
    if classif:
        w('INSERT INTO projetos_projeto_classificacoes (projeto_id, classificacaoinstitucional_id)\n'
          'SELECT v.sig, v.c FROM (VALUES\n'
          + ',\n'.join(f"  ({q(c['sig'])}, {q(c['classificacao'])})" for c in classif)
          + '\n) AS v(sig, c) JOIN _novos n ON n.sig = v.sig\n'
            'ON CONFLICT (projeto_id, classificacaoinstitucional_id) DO NOTHING;')
    if fomentos:
        w('INSERT INTO projetos_fomento (projeto_id, valor, fonte, tipo_fonte, tipo_valor)\n'
          'SELECT v.sig, v.valor, v.fonte, v.tipo_fonte, v.tipo_valor FROM (VALUES\n'
          + ',\n'.join(f"  ({q(f['sig'])}, {f['valor']}::numeric, {q(f['fonte'])}, {q(f['tipo_fonte'])}, "
                       f"{q(f['tipo_valor'])})" for f in fomentos)
          + '\n) AS v(sig, valor, fonte, tipo_fonte, tipo_valor) JOIN _novos n ON n.sig = v.sig;')
    w('')

    w('-- 5) conferência: aborta (ROLLBACK) se algo ficou inconsistente')
    w(f"""DO $$
DECLARE np int; nu int; npa int; faltando int;
BEGIN
  SELECT count(*) INTO np FROM _novos;
  SELECT count(*) INTO nu FROM _pessoas;
  SELECT count(*) INTO npa FROM projetos_participacao pa JOIN _novos n ON n.sig = pa.projeto_id;
  SELECT count(*) INTO faltando FROM _partic t JOIN _novos n ON n.sig = t.sig
    LEFT JOIN _pessoas p ON p.chave = t.chave WHERE p.user_id IS NULL;
  IF faltando > 0 THEN
    RAISE EXCEPTION 'Carga abortada: % participações sem pesquisador resolvido', faltando;
  END IF;
  RAISE NOTICE 'Projetos novos: % (de {len(projetos)} na planilha) | pessoas envolvidas: % | participações: %', np, nu, npa;
END $$;""")
    w('\nCOMMIT;')

    with open(saida, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(out) + '\n')
    print(f'gerado {saida} ({os.path.getsize(saida) / 1024:.0f} KB)')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit('uso: gerar_sql.py <limpos> <saida.sql>')
    main(*sys.argv[1:])
