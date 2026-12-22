<!-- Gerado por scripts/gerar_referencia_docs.py. Não edite à mão: rode o script (docs/referencia/index.md). -->

# Listas de domínio e classificação

Valores que o sistema cria quando faltam, ao abrir os formulários. Ele nunca apaga: valores vindos da carga da planilha ou criados pela equipe continuam. A equipe pode criar novos valores pelo botão "+" dos formulários.

## Classificação institucional e detalhamento

Regras de `projetos/classificacao.py`. O detalhamento só aceita as opções da classificação escolhida. Sem opções, o projeto fica sem detalhamento. Ver também [Cadastro de projeto](../regras/cadastro-de-projeto.md).

| Classificação institucional | Detalhamentos aceitos |
|---|---|
| Projeto de graduação | Projeto de graduação - TCC; Projeto de graduação - PIC; Projeto de graduação - PIT |
| Projeto de pós-graduação | Projeto de pós-graduação - especialização lato sensu; Projeto de pós-graduação - residência; Projeto de pós-graduação - mestrado; Projeto de pós-graduação - doutorado; Projeto de pós-graduação - pós-doutorado |
| Pesquisa clínica patrocinada | sem detalhamento |
| Pesquisa clínica | Pesquisa de iniciativa dos colaboradores; Pesquisa de iniciativa de docentes |
| Pesquisa de desenvolvimento tecnológico | Pesquisa de iniciativa dos colaboradores; Pesquisa de iniciativa de docentes |
| Outros | Outros |

## Listas iniciais

### `DESENHOS_ESTUDO_INICIAIS`

Arquivo `elo/projetos/forms.py` · alimenta [DesenhoEstudo](modelo-de-dados.md#desenhoestudo) · 12 valores.

- Coorte
- Caso-controle
- Transversal
- Série de casos
- Relato de caso
- Ecológico
- Acurácia diagnóstica
- Validação de instrumento ou escala
- Associação genética
- Farmacoepidemiologia
- Série temporal
- Outro

### `INTERVENCOES_INICIAIS`

Arquivo `elo/projetos/forms.py` · alimenta [IntervencaoTestada](modelo-de-dados.md#intervencaotestada) · 7 valores.

- Medicamento
- Vacina
- Dispositivo
- Procedimento
- Comportamental
- Dieta ou suplemento
- Outro

### `TECNICAS_COLETA_INICIAIS`

Arquivo `elo/projetos/forms.py` · alimenta [TecnicaColeta](modelo-de-dados.md#tecnicacoleta) · 9 valores.

- Entrevista semiestruturada
- Entrevista em profundidade
- Grupo focal
- Observação participante
- Análise documental
- Oficina
- Questionário com perguntas abertas
- Consenso (Delphi)
- Outros

### `FONTES_DADOS_FIXAS`

Arquivo `elo/projetos/forms.py` · alimenta [FonteDados](modelo-de-dados.md#fontedados) · 5 valores.

- Prontuário eletrônico
- Questionário
- Entrevista
- Amostra biológica
- Base secundária

### `TIPOS_INSTRUMENTO_INICIAIS`

Arquivo `elo/projetos/forms.py` · alimenta [TipoInstrumento](modelo-de-dados.md#tipoinstrumento) · 5 valores.

- Contrato de Pesquisa Clínica
- Acordo de Parceria para PD&I
- Convênio de PD&I
- Acordo de Cooperação Técnica
- Outros

### `FUNDACOES_INICIAIS`

Arquivo `elo/projetos/forms.py` · alimenta [FundacaoInterveniente](modelo-de-dados.md#fundacaointerveniente) · 2 valores.

- FINATEC
- FUNDMED

### `LINHAS_PESQUISA_INICIAIS`

Arquivo `elo/projetos/forms.py` · alimenta [LinhaPesquisa](modelo-de-dados.md#linhapesquisa) · 15 valores.

- Doenças cardiovasculares
- Doenças do sistema nervoso
- Doenças em nefrologia
- Doenças em oncologia e onco-hematologia
- Doenças infecciosas e parasitárias
- Doenças inflamatórias e imunomediadas
- Doenças respiratórias
- Ensino em saúde
- Estudos em endocrinologia e transtornos do metabolismo
- Geriatria, gerontologia, envelhecimento e longevidade
- Saúde Bucal
- Saúde da mulher
- Saúde mental
- Transplante de órgãos, células e tecidos
- Outras

### `ESPECIALIDADES_PROPONENTE_INICIAIS`

Arquivo `elo/projetos/forms.py` · alimenta [EspecialidadeProponente](modelo-de-dados.md#especialidadeproponente) · 57 valores.

??? note "Ver os 57 valores"

    - Anestesiologia
    - Arquivologia
    - Biblioteconomia
    - Cardiologia
    - Ciências biológicas
    - Cirurgia do aparelho digestivo
    - Cirurgia geral
    - Cirurgia oncológica
    - Cirurgia pediátrica
    - Cirurgia vascular
    - Cirurgia videolaparoscópica
    - Clínica médica
    - Coloproctologia
    - Dermatologia
    - Doenças infecto parasitárias
    - Endocrinologia
    - Endocrinologia pediátrica
    - Enfermagem
    - Engenharia de energia ciência de dados
    - Epidemiologia-saúde coletiva
    - Farmácia
    - Fisioterapia
    - Gastroenterologia
    - Geriatria
    - Ginecologia
    - Hepatologia
    - Infectologia
    - Mastologia
    - Medicina
    - Medicina intensiva
    - Medicina Tropical
    - Microbiologia
    - Nefrologia
    - Neurologia
    - Nutrição
    - Obstetrícia
    - Odontologia
    - Oftalmologia
    - Onco-hematologia
    - Oncologia clínica
    - Otorrinolaringologia
    - Patologia
    - Pedagogia
    - Pediatria
    - Pneumologia
    - Processamento de dados
    - Psicologia
    - Psiquiatria
    - Radiologia
    - Radioterapia
    - Reumatologia
    - Saúde coletiva
    - Serviço social
    - Terapia ocupacional
    - Transplante
    - Urologia
    - outros

### `INSTITUICOES_PROPONENTE_INICIAIS`

Arquivo `elo/projetos/forms.py` · alimenta [InstituicaoProponente](modelo-de-dados.md#instituicaoproponente) · 27 valores.

??? note "Ver os 27 valores"

    - HUB/EBSERH
    - UNB/Faculdade de Agronomia e Medicina Veterinária
    - UNB/Faculdade de Arquitetura e Urbanismo
    - UNB/Faculdade de Ciência da Informação
    - UNB/Faculdade de Ciências da Saúde
    - UNB/Faculdade de Comunicação
    - UNB/Faculdade de Direito
    - UNB/Faculdade de Economia, Administração, Contabilidade e Gestão de Políticas Públicas
    - UNB/Faculdade de Educação
    - UNB/Faculdade de Educação Física
    - UNB/Faculdade de Medicina
    - UNB/Faculdade de Tecnologia
    - UNB/Faculdade UnB Ceilândia
    - UNB/Faculdade UnB Gama
    - UNB/Faculdade UnB Planaltina
    - UNB/Instituto de Artes
    - UNB/Instituto de Ciência Política
    - UNB/Instituto de Ciências Biológicas
    - UNB/Instituto de Ciências Exatas
    - UNB/Instituto de Ciências Humanas
    - UNB/Instituto de Ciências Sociais
    - UNB/Instituto de Física
    - UNB/Instituto de Geociências
    - UNB/Instituto de Letras
    - UNB/Instituto de Psicologia
    - UNB/Instituto de Química
    - UNB/Instituto de Relações Internacionais

### `CLASSIFICACOES_INSTITUCIONAIS_FIXAS`

Arquivo `elo/projetos/forms.py` · alimenta [ClassificacaoInstitucional](modelo-de-dados.md#classificacaoinstitucional) · 3 valores.

- Pesquisa com seres humanos SEM intervenção
- Pesquisa com seres humanos COM intervenção
- Pesquisa QUE NÃO ENVOLVE seres humanos

### `FUNCOES_PARTICIPACAO_INICIAIS`

Arquivo `elo/projetos/forms.py` · alimenta [FuncaoPesquisador](modelo-de-dados.md#funcaopesquisador) · 5 valores.

- Pesquisador principal
- Sub-investigador
- Coordenador
- Equipe de pesquisa
- Bolsista

### `VINCULOS_INICIAIS`

Arquivo `elo/projetos/forms.py` · alimenta [VinculoPesquisador](modelo-de-dados.md#vinculopesquisador) · 9 valores.

| Vínculo | Conta como membro do HU |
|---|---|
| Servidor HUB | sim |
| Docente da UnB com atuação no HU | sim |
| Residente do HUB | sim |
| Profissional do HUB com outro vínculo | sim |
| Docente da UnB sem atuação no HUB | não |
| Pós-graduando | não |
| Graduando | não |
| Pesquisador de outra instituição | não |
| Voluntário ou outro | não |

### `PROVEDORES_FOMENTO_INICIAIS`

Arquivo `elo/projetos/forms.py` · alimenta [ProvedorFomento](modelo-de-dados.md#provedorfomento) · 9 valores.

- CNPq
- CAPES
- FAP-DF
- FINEP
- Ministério da Saúde
- Fundação de apoio
- Indústria / Patrocinador
- Recursos próprios
- Outro

### `UNIDADES_ORGANIZACIONAIS_INICIAIS`

Arquivo `elo/projetos/forms.py` · alimenta [Unidade](modelo-de-dados.md#unidade) · 75 valores.

??? note "Ver os 75 valores"

    - GERÊNCIA DE ATENÇÃO À SAÚDE
    - Unidade Multiprofissional
    - Unidade do Sistema Urinário
    - Unidade do Sistema Cardiovascular
    - Unidade de Vigilância em Saúde
    - Unidade de Urgência e Emergência
    - Unidade de Transplantes
    - Unidade de Terapia Intensiva Neonatal
    - Unidade de Terapia Intensiva Adulto
    - Unidade de Sistemas de Informação e Inteligência de Dados
    - Unidade de Serviços Gerais
    - Unidade de Saúde Ocupacional e Segurança do Trabalho
    - Unidade de Saúde Mental
    - Unidade de Saúde da Mulher
    - Unidade de Saúde Bucal
    - Unidade de Regulação Assistencial
    - Unidade de Planejamento, Gestão de Riscos e Controles Internos
    - Unidade de Planejamento e Gestão Orçamentária
    - Unidade de Planejamento e Dimensionamento de Estoques
    - Unidade de Patrimônio
    - Unidade de Oncologia
    - Unidade de Laboratório de Análises Clínicas
    - Unidade de Infraestrutura, Suporte e Segurança de Tecnologia da Informação
    - Unidade de Hematologia e Hemoterapia
    - Unidade de Gestão e Processamento da Informação Assistencial
    - Unidade de Gestão de Pós-Graduação
    - Unidade de Gestão de Graduação, Ensino Técnico e Extensão
    - Unidade de Gestão da Qualidade e Segurança do Paciente
    - Unidade de Gestão da Pesquisa
    - Unidade de Gestão da Inovação Tecnológica em Saúde
    - Unidade de Fiscalização Administrativa de Contratos
    - Unidade de Execução Orçamentária e Financeira
    - Unidade de Especialidades Clínicas
    - Unidade de e-Saúde
    - Unidade de Diagnósticos Especializados
    - Unidade de Diagnóstico por Imagem
    - Unidade de Desenvolvimento de Pessoal
    - Unidade de Contratualização
    - Unidade de Contratos
    - Unidade de Comunicação Social
    - Unidade de Compras e Licitações
    - Unidade de Clínica Cirúrgica
    - Unidade de Bloco Cirúrgico e Processamento de Materiais Esterilizados
    - Unidade de Anatomia Patológica
    - Unidade de Ambulatório
    - Unidade de Almoxarifado e Controle de Estoques
    - Unidade de Administração de Pessoal
    - Unidade da Criança e do Adolescente
    - SUPERINTENDÊNCIA
    - Setor de Tecnologia da Informação e Saúde Digital
    - Setor de Paciente Crítico
    - Setor de Infraestrutura Física
    - Setor de Hotelaria Hospitalar
    - Setor de Governança e Estratégia
    - Setor de Gestão Orçamentária e Financeira
    - Setor de Gestão do Ensino
    - Setor de Gestão da Qualidade
    - Setor de Gestão da Pesquisa e da Inovação Tecnológica em Saúde
    - Setor de Farmácia Hospitalar
    - Setor de Engenharia Clínica
    - Setor de Contratualização e Regulação
    - Setor de Contabilidade
    - Setor de Apoio Diagnóstico e Terapêutico
    - Setor de Administração
    - Setor de Abastecimento Farmacêutico e Suprimentos
    - GERÊNCIA DE ENSINO E PESQUISA
    - GERÊNCIA ADMINISTRATIVA
    - Divisão Médica
    - Divisão de Logística e Infraestrutura
    - Divisão de Gestão do Cuidado
    - Divisão de Gestão de Pessoas
    - Divisão de Enfermagem
    - Divisão de Apoio Diagnóstico e Terapêutico
    - Divisão de Administração e Finanças
    - OUTRO

### `DEMANDAS_INICIAIS`

Arquivo `elo/projetos/acompanhamento.py` · alimenta [DemandaCentro](modelo-de-dados.md#demandacentro) · 8 valores.

- Apoio ao recrutamento
- Apoio para coleta e processamento de amostras
- Armazenamento de amostras
- Enfermagem de pesquisa
- Apoio técnico-científico
- Apoio regulatório e CEP
- Apoio para formalização de instrumento de PD&I
- Farmácia de pesquisa

### `TIPOS_PRODUTO_INICIAIS`

Arquivo `elo/projetos/acompanhamento.py` · alimenta [TipoProduto](modelo-de-dados.md#tipoproduto) · 22 valores.

??? note "Ver os 22 valores"

    - Artigo científico
    - Resumo ou apresentação em congresso
    - Capítulo de livro
    - Livro
    - Tese
    - Dissertação
    - TCC ou monografia
    - Relatório técnico
    - Nota técnica ou parecer
    - Protocolo clínico ou POP
    - Material educacional
    - Curso ou capacitação
    - Banco de dados
    - Software ou aplicativo
    - Registro de software
    - Patente
    - Desenho industrial ou marca
    - Dispositivo ou protótipo
    - Processo ou método
    - Política ou recomendação para a gestão
    - Evento científico
    - Outro

A lista de hospitais da Rede HU Brasil fica em `elo/projetos/hospitais_rede.py` e é carregada por migração.
