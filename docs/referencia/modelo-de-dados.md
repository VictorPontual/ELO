<!-- Gerado por scripts/gerar_referencia_docs.py. Não edite à mão: rode o script (docs/referencia/index.md). -->

# Modelo de dados

O ELO tem 43 models em três apps: `contas`, `projetos` e `dashboard`. Esta página é gerada a partir deles: o diagrama mostra as ligações e o dicionário mostra cada campo.

Os usuários vêm do `auth.User` do Django, criado no primeiro login pelo AD. Tabelas do próprio Django (sessões, permissões, admin) não aparecem aqui.

**Como ler o dicionário:** "Obrigatório" diz se o formulário exige o campo (`blank=False`). "Automático" é preenchido pelo sistema.

## App `contas`

```mermaid
erDiagram
    User ||--o{ AcessoPagina : "user"
    User ||--o| SessaoAtiva : "user"
    User |o--o{ RegistroAcao : "user"
    User ||--o| Pesquisador : "user"
    VinculoPesquisador |o--o{ Pesquisador : "vinculo"
```

### AcessoPagina

**Acesso a página** · tabela `contas_acessopagina`

Nível de acesso de um usuário a uma página/área do sistema.

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `id` | `BigAutoField` | automático | — | ID. Chave primária. |
| `user` | FK → `auth.User` | sim | — | — |
| `area` | `CharField(30)` | sim | — | Valores: `projetos`, `dashboard`, `pesquisadores`, `avisos`, `ajustes`, `registro_acoes`. |
| `nivel` | `CharField(10)` | sim | `'nenhum'` | Valores: `nenhum`, `ver`, `editar`. |

Únicos em conjunto: `user`, `area`.

### SessaoAtiva

**Sessão ativa** · tabela `contas_sessaoativa`

Registra a sessão ativa de cada usuário para impedir uso simultâneo em dispositivos diferentes. Ao logar em um novo dispositivo, a sessão anterior é invalidada.

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `id` | `BigAutoField` | automático | — | ID. Chave primária. |
| `user` | 1:1 → `auth.User` | sim | — | — |
| `session_key` | `CharField(40)` | sim | — | — |
| `atualizado_em` | `DateTimeField` | automático | — | — |

### RegistroAcao

**Registro de ação** · tabela `contas_registroacao`

Registro de ações realizadas pelas contas, visível apenas ao super admin.

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `id` | `BigAutoField` | automático | — | ID. Chave primária. |
| `user` | FK → `auth.User` | não | — | — |
| `username` | `CharField(150)` | não | — | — |
| `acao` | `CharField(255)` | sim | — | — |
| `metodo` | `CharField(10)` | não | — | — |
| `caminho` | `CharField(255)` | não | — | — |
| `ip` | `GenericIPAddressField` | não | — | — |
| `criado_em` | `DateTimeField` | automático | — | — |

### Pesquisador

**Pesquisador** · tabela `pesquisador`

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `user` | 1:1 → `auth.User` | sim | — | Chave primária. |
| `formacao` | `CharField(15)` | sim | `'graduacao'` | Valores: `graduacao`, `mestrado`, `doutorado`. |
| `celular` | `CharField(25)` | não | — | — |
| `preferencia_comunicacao_celular` | `BooleanField` | sim | `False` | — |
| `preferencia_comunicacao_email` | `BooleanField` | sim | `False` | — |
| `vinculo` | FK → [VinculoPesquisador](#vinculopesquisador) | não | — | Vínculo. |
| `orcid` | `CharField(19)` | não | `''` | ORCID. |
| `whatsapp_apikey` | `CharField(100)` | não | — | Chave (apikey) gratuita do CallMeBot para envio de WhatsApp. O pesquisador gera a chave adicionando o contato do CallMeBot e enviando a mensagem de autorização. Necessária apenas se a preferência de comunicação for por celular/WhatsApp. |

## App `projetos`

```mermaid
erDiagram
    TipoPesquisa ||--o{ SubTipoPesquisa : "tipo"
    OrganizacaoIntermediadora |o--o{ Projeto : "intermediadora"
    TipoInstrumento |o--o{ Projeto : "tipo_instrumento"
    FundacaoInterveniente |o--o{ Projeto : "fundacao_interveniente"
    Pesquisador }o--o{ Projeto : "pesquisadores"
    Unidade }o--o{ Projeto : "unidades"
    HospitalHubBrasil }o--o{ Projeto : "hospitais_parceiros"
    ClassificacaoInstitucional }o--o{ Projeto : "classificacoes"
    DemandaCentro }o--o{ Projeto : "demandas"
    Projeto ||--o| DelineamentoMetodologico : "projeto"
    DesenhoEstudo |o--o{ DelineamentoMetodologico : "desenho"
    IntervencaoTestada |o--o{ DelineamentoMetodologico : "intervencao"
    TecnicaColeta |o--o{ DelineamentoMetodologico : "tecnica_coleta"
    FonteDados }o--o{ DelineamentoMetodologico : "fontes_dados"
    Projeto ||--o{ FomentoProjeto : "projeto"
    ProvedorFomento |o--o{ FomentoProjeto : "fonte"
    Projeto ||--o{ Fomento : "projeto"
    Pesquisador ||--o{ Participacao : "pesquisador"
    Projeto ||--o{ Participacao : "projeto"
    FuncaoPesquisador |o--o{ Participacao : "funcao"
    Unidade ||--o{ Envolve : "unidade"
    Projeto ||--o{ Envolve : "projeto"
    HospitalHubBrasil ||--o{ ParceriaHospital : "hospital"
    Projeto ||--o{ ParceriaHospital : "projeto"
    Projeto ||--o{ AvisoEnviado : "projeto"
    Pesquisador ||--o{ AvisoEnviado : "pesquisador"
    Projeto ||--o{ ProdutoCientifico : "projeto"
    TipoProduto ||--o{ ProdutoCientifico : "tipo"
    User |o--o{ ProdutoCientifico : "registrado_por"
    SubTipoPesquisa ||--o{ SugestaoProdutoEsperado : "subtipo"
    TipoProduto ||--o{ SugestaoProdutoEsperado : "tipo_produto"
    Projeto ||--o{ EntregaRelatorio : "projeto"
    User |o--o{ EntregaRelatorio : "registrado_por"
    Projeto ||--o{ LancamentoFinanceiro : "projeto"
    User |o--o{ LancamentoFinanceiro : "registrado_por"
    Projeto ||--o{ PendenciaPesquisador : "projeto"
    User |o--o{ PendenciaPesquisador : "registrado_por"
    Projeto ||--o{ ProrrogacaoColeta : "projeto"
    User |o--o{ ProrrogacaoColeta : "registrado_por"
    Projeto ||--o{ EventoProjeto : "projeto"
    User |o--o{ EventoProjeto : "usuario"
```

### Unidade

**Unidade** · tabela `projetos_unidade`

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `nome_unidade` | `CharField(255)` | sim | — | Chave primária. |

### ClassificacaoInstitucional

**Tipo de pesquisa (seres humanos)** · tabela `projetos_classificacaoinstitucional`

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `nome_classificacao` | `CharField(255)` | sim | — | Chave primária. |

### TipoPesquisa

**Classificação institucional** · tabela `projetos_tipopesquisa`

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `nome_tipo` | `CharField(255)` | sim | — | Chave primária. |

### SubTipoPesquisa

**Detalhamento da classificação** · tabela `projetos_subtipopesquisa`

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `id` | `BigAutoField` | automático | — | ID. Chave primária. |
| `nome_sub_tipo` | `CharField(255)` | sim | — | — |
| `tipo` | FK → [TipoPesquisa](#tipopesquisa) | sim | — | — |

Únicos em conjunto: `nome_sub_tipo`, `tipo`.

### LinhaPesquisa

**Linha de pesquisa** · tabela `projetos_linhapesquisa`

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `nome_linha` | `CharField(255)` | sim | — | Chave primária. |

### EspecialidadeProponente

**Especialidade do proponente** · tabela `projetos_especialidadeproponente`

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `nome_especialidade` | `CharField(255)` | sim | — | Chave primária. |

### InstituicaoProponente

**Instituição proponente** · tabela `projetos_instituicaoproponente`

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `nome_instituicao` | `CharField(255)` | sim | — | Chave primária. |

### ProvedorFomento

**Fonte de fomento** · tabela `projetos_provedorfomento`

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `nome_provedor` | `CharField(255)` | sim | — | Chave primária. |

### HospitalHubBrasil

**Hospital da rede hubrasil** · tabela `projetos_hospitalhubbrasil`

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `nome_hospital` | `CharField(255)` | sim | — | Chave primária. |

### VinculoPesquisador

**Vínculo do pesquisador** · tabela `projetos_vinculopesquisador`

Vínculo da pessoa (seção 3 da Proposta ELO). Fica no pesquisador, não na participação.

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `nome_vinculo` | `CharField(255)` | sim | — | Chave primária. |
| `conta_como_membro_hu` | `BooleanField` | sim | `False` | Conta como membro do HU. Usado no indicador de integração entre o HU e a universidade. |

### FuncaoPesquisador

**Função do pesquisador** · tabela `projetos_funcaopesquisador`

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `nome_funcao` | `CharField(255)` | sim | — | Chave primária. |

### OrganizacaoIntermediadora

**Organização intermediadora (cro/aro)** · tabela `projetos_organizacaointermediadora`

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `nome` | `CharField(255)` | sim | — | Chave primária. |

### TipoInstrumento

**Tipo de instrumento jurídico** · tabela `projetos_tipoinstrumento`

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `nome` | `CharField(255)` | sim | — | Chave primária. |

### FundacaoInterveniente

**Fundação interveniente** · tabela `projetos_fundacaointerveniente`

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `nome` | `CharField(255)` | sim | — | Chave primária. |

### Projeto

**Projeto** · tabela `projetos_projeto`

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `sig_id_projeto` | `CharField(100)` | sim | — | Chave primária. |
| `sig_id_pesq` | `CharField(100)` | não | — | — |
| `data_ent_sig` | `DateField` | não | — | — |
| `data_lib_analise` | `DateField` | não | — | — |
| `titulo` | `CharField(255)` | sim | — | — |
| `apelido` | `CharField(100)` | não | `''` | Apelido do estudo. |
| `tipo_pesq` | `CharField(255)` | não | — | Classificação institucional. |
| `sub_tipo_pesq` | `CharField(255)` | não | — | Detalhamento da classificação. |
| `desenvolvimento_tecnologico` | `CharField(10)` | não | — | Valores: `sim`, `nao`, `duvida`. |
| `multicentrico` | `BooleanField` | sim | `False` | — |
| `especialidade_proponente` | `CharField(255)` | não | — | — |
| `instituicao_proponente` | `CharField(255)` | não | — | — |
| `formalizacao_instrumento` | `BooleanField` | sim | `False` | — |
| `linhas_pesq` | `TextField` | não | — | — |
| `inicio_coleta` | `DateField` | não | — | — |
| `fim_coleta` | `DateField` | não | — | — |
| `data_aprovacao_inst` | `DateField` | não | — | — |
| `parecer_cep` | `CharField(10)` | não | — | Valores: `sim`, `na`. |
| `data_parecer_cep` | `DateField` | não | — | — |
| `papel_HUB_multi` | `CharField(100)` | não | — | Valores: `coordenador`, `coparticipante`, `participante`. |
| `parceria_HUB_UNB` | `BooleanField` | sim | `False` | — |
| `enviar_nis` | `CharField(5)` | não | — | Enviar para avaliação pelo Núcleo de Inovação (UGITS/NIS)?. Valores: `sim`, `na`. |
| `nis_enviado_em` | `DateTimeField` | não | — | Aviso ao NIS enviado em. |
| `intermediacao_cro_aro` | `BooleanField` | sim | `False` | Intermediação por CRO/ARO. |
| `tipo_intermediadora` | `CharField(3)` | não | `''` | CRO ou ARO. Valores: `CRO`, `ARO`. |
| `intermediadora` | FK → [OrganizacaoIntermediadora](#organizacaointermediadora) | não | — | Organização intermediadora. |
| `tipo_instrumento` | FK → [TipoInstrumento](#tipoinstrumento) | não | — | Tipo de instrumento jurídico. |
| `fundacao_interveniente` | FK → [FundacaoInterveniente](#fundacaointerveniente) | não | — | Fundação interveniente. |
| `data_assinatura_instrumento` | `DateField` | não | — | Data da assinatura do instrumento jurídico. |
| `data_fim_vigencia` | `DateField` | não | — | Data final da vigência. |
| `publicacao_dou` | `CharField(255)` | não | `''` | Publicação no DOU (número). |
| `valor_por_paciente` | `DecimalField` | não | — | Valor estimado por paciente incluído. |
| `n_participantes_previsto` | `PositiveIntegerField` | não | — | Número previsto de participantes. |
| `taxas_hub` | `DecimalField` | não | — | Valor das taxas para o HUB. |
| `ressarcimento_estimado_hub` | `DecimalField` | não | — | Ressarcimento estimado para o HUB (ressarcimento + equipamentos ou manutenções). |
| `doa_hub` | `DecimalField` | não | — | DOA estimado para o HUB. |
| `doa_fundacao` | `DecimalField` | não | — | DOA estimado para a fundação interveniente. |
| `envolve_outro_hu` | `BooleanField` | não | — | Envolve outro HU da Rede Ebserh. |
| `pesquisadores` | N:N → [Pesquisador](#pesquisador) | sim | — | — |
| `unidades` | N:N → [Unidade](#unidade) | sim | — | — |
| `hospitais_parceiros` | N:N → [HospitalHubBrasil](#hospitalhubbrasil) | não | — | — |
| `classificacoes` | N:N → [ClassificacaoInstitucional](#classificacaoinstitucional) | não | — | Tipo de pesquisa. |
| `demandas` | N:N → [DemandaCentro](#demandacentro) | não | — | Demandas ao centro de pesquisa. |

### DesenhoEstudo

**Desenho do estudo** · tabela `projetos_desenhoestudo`

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `nome` | `CharField(255)` | sim | — | Chave primária. |

### IntervencaoTestada

**Intervenção testada** · tabela `projetos_intervencaotestada`

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `nome` | `CharField(255)` | sim | — | Chave primária. |

### TecnicaColeta

**Técnica de coleta** · tabela `projetos_tecnicacoleta`

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `nome` | `CharField(255)` | sim | — | Chave primária. |

### FonteDados

**Fonte dos dados** · tabela `projetos_fontedados`

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `nome` | `CharField(255)` | sim | — | Chave primária. |

### DelineamentoMetodologico

**Delineamento metodológico** · tabela `projetos_delineamentometodologico`

Metodologia (delineamento principal) do projeto: uma por projeto. Só os campos da metodologia escolhida ficam preenchidos.

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `projeto` | 1:1 → [Projeto](#projeto) | sim | — | Chave primária. |
| `metodologia` | `CharField(20)` | sim | — | Valores: `observacional`, `ensaio`, `qualitativo`, `secundarios`, `desenvolvimento`, `ensino`, `outra`. |
| `desenho` | FK → [DesenhoEstudo](#desenhoestudo) | não | — | Desenho do estudo. |
| `direcao_temporal` | `CharField(20)` | não | — | Direção temporal. Valores: `prospectivo`, `retrospectivo`, `ambispectivo`. |
| `fase` | `CharField(20)` | não | — | Fase. Valores: `I`, `II`, `III`, `IV`, `procedimento`, `dispositivo`, `nao_se_aplica`. |
| `intervencao` | FK → [IntervencaoTestada](#intervencaotestada) | não | — | Intervenção testada. |
| `intervencao_descricao` | `TextField` | não | — | Descrição da intervenção. |
| `possui_registro` | `BooleanField` | não | — | Possui registro?. |
| `base_registro` | `CharField(20)` | não | — | Base do registro. Valores: `rebec`, `clinicaltrials`, `outra`. |
| `numero_registro` | `CharField(100)` | não | — | Número do registro. |
| `tecnica_coleta` | FK → [TecnicaColeta](#tecnicacoleta) | não | — | Técnica de coleta. |
| `natureza_secundarios` | `CharField(30)` | não | — | Natureza. Valores: `base_secundaria`, `revisao_sistematica`, `revisao_escopo`, `revisao_integrativa`, `revisao_rapida`, `meta_analise`, `custos`, `modelagem`, `serie_temporal`. |
| `natureza_desenvolvimento` | `CharField(30)` | não | — | Natureza (o que será desenvolvido). Valores: `produto`, `processo`, `servico`, `software`, `aplicativo`, `samd`, `dispositivo`, `ivd`, `biomaterial`, `metodo`. |
| `finalidade` | `CharField(30)` | não | — | Finalidade. Valores: `melhoria_processo`, `avaliacao_servico`, `educacao`, `gestao`. |
| `publico` | `CharField(20)` | não | — | Público. Valores: `profissionais`, `estudantes`, `gestores`. |
| `outra_descricao` | `TextField` | não | — | Descrição da metodologia. |
| `fontes_dados` | N:N → [FonteDados](#fontedados) | não | — | Fontes dos dados. |

### FomentoProjeto

**Fomento do projeto** · tabela `projetos_fomentoprojeto`

Um tipo de fomento do projeto e a fonte dele (o projeto pode ter vários).

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `id` | `BigAutoField` | automático | — | ID. Chave primária. |
| `projeto` | FK → [Projeto](#projeto) | sim | — | — |
| `tipo` | `CharField(50)` | sim | — | Tipo de fomento. Valores: `EDITAL DE AGÊNCIAS DE FOMENTO`, `PÚBLICO NACIONAL`, `PÚBLICO INTERNACIONAL`, `PRIVADO INTERNACIONAL`, `PRIVADO NACIONAL`, `PRÓPRIO PESQUISADOR`, `OUTRA`. |
| `fonte` | FK → [ProvedorFomento](#provedorfomento) | não | — | Fonte de fomento. |

### Fomento

**Fomento** · tabela `projetos_fomento`

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `id` | `BigAutoField` | automático | — | ID. Chave primária. |
| `projeto` | FK → [Projeto](#projeto) | sim | — | — |
| `valor` | `DecimalField` | sim | — | — |
| `fonte` | `CharField(100)` | sim | — | — |
| `tipo_fonte` | `CharField(100)` | não | — | — |
| `tipo_valor` | `CharField(100)` | não | — | — |

### Participacao

**Participacao** · tabela `projetos_participacao`

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `id` | `BigAutoField` | automático | — | ID. Chave primária. |
| `pesquisador` | FK → [Pesquisador](#pesquisador) | sim | — | — |
| `projeto` | FK → [Projeto](#projeto) | sim | — | — |
| `funcao` | FK → [FuncaoPesquisador](#funcaopesquisador) | não | — | — |

Únicos em conjunto: `pesquisador`, `projeto`.

### Envolve

**Envolve** · tabela `projetos_envolve`

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `id` | `BigAutoField` | automático | — | ID. Chave primária. |
| `unidade` | FK → [Unidade](#unidade) | sim | — | — |
| `projeto` | FK → [Projeto](#projeto) | sim | — | — |

Únicos em conjunto: `unidade`, `projeto`.

### ParceriaHospital

**Parceria hospital** · tabela `projetos_parceriahospital`

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `id` | `BigAutoField` | automático | — | ID. Chave primária. |
| `hospital` | FK → [HospitalHubBrasil](#hospitalhubbrasil) | sim | — | — |
| `projeto` | FK → [Projeto](#projeto) | sim | — | — |

Únicos em conjunto: `hospital`, `projeto`.

### ConfiguracaoAviso

**Configuração de aviso** · tabela `projetos_configuracaoaviso`

Configuração global (única) do aviso periódico enviado aos líderes dos projetos.

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `id` | `BigAutoField` | automático | — | ID. Chave primária. |
| `assunto` | `CharField(255)` | sim | `'Aviso sobre seu projeto de…` | — |
| `mensagem` | `TextField` | sim | `'Olá {nome},\n\nEste é um a…` | — |
| `intervalo_dias` | `PositiveIntegerField` | sim | `30` | — |
| `ativo` | `BooleanField` | sim | `True` | — |
| `atualizado_em` | `DateTimeField` | automático | — | — |

### ConfiguracaoAlertas

**Configuração de alertas** · tabela `projetos_configuracaoalertas`

Configuração global (única) dos alertas de CEP e relatório na Main page.

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `id` | `BigAutoField` | automático | — | ID. Chave primária. |
| `cep_ativo` | `BooleanField` | sim | `True` | Alerta de CEP ativo. |
| `prazo_cep_meses` | `PositiveIntegerField` | sim | `6` | Prazo para parecer do CEP (meses após aprovação institucional). |
| `assunto_cep` | `CharField(255)` | sim | `'Pendência: parecer do CEP …` | — |
| `mensagem_cep` | `TextField` | sim | `'Olá {nome},\n\nO projeto "…` | — |
| `relatorio_ativo` | `BooleanField` | sim | `True` | Alerta de relatório ativo. |
| `prazo_relatorio_meses` | `PositiveIntegerField` | sim | `12` | Ciclo dos relatórios (meses após a aprovação institucional). |
| `relatorio_cobrar_desde` | `DateField` | sim | `localdate()` | Cobrar relatórios que vencem a partir de. Relatórios que venceram antes desta data não geram alerta (entregas antigas não foram registradas no ELO). |
| `assunto_relatorio` | `CharField(255)` | sim | `'Pendência: relatório do se…` | — |
| `mensagem_relatorio` | `TextField` | sim | `'Olá {nome},\n\nO relatório…` | — |
| `email_nis` | `CharField(254)` | não | `''` | E-mail do Núcleo de Inovação (UGITS/NIS). Recebe o aviso dos projetos com desenvolvimento tecnológico marcados para avaliação. |
| `atualizado_em` | `DateTimeField` | automático | — | — |

### TipoAviso

**Tipo de aviso** · tabela `projetos_tipoaviso`

Tipo de aviso geral cadastrável, gerenciado na página de avisos.

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `id` | `BigAutoField` | automático | — | ID. Chave primária. |
| `nome` | `CharField(120)` | sim | — | — |
| `assunto` | `CharField(255)` | sim | — | — |
| `mensagem` | `TextField` | sim | — | Variáveis disponíveis: {nome}, {titulo}, {sig_id}. |
| `ativo` | `BooleanField` | sim | `True` | — |
| `criado_em` | `DateTimeField` | automático | — | — |
| `atualizado_em` | `DateTimeField` | automático | — | — |

### AvisoEnviado

**Aviso enviado** · tabela `projetos_avisoenviado`

Registro de cada aviso enviado (ou tentado) a um pesquisador de um projeto.

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `id` | `BigAutoField` | automático | — | ID. Chave primária. |
| `projeto` | FK → [Projeto](#projeto) | sim | — | — |
| `pesquisador` | FK → [Pesquisador](#pesquisador) | sim | — | — |
| `canal` | `CharField(20)` | sim | — | Valores: `email`, `whatsapp`. |
| `destino` | `CharField(255)` | não | — | — |
| `assunto` | `CharField(255)` | não | — | — |
| `mensagem` | `TextField` | sim | — | — |
| `data_envio` | `DateTimeField` | automático | — | — |
| `sucesso` | `BooleanField` | sim | `False` | — |
| `detalhe` | `TextField` | não | — | — |

### DemandaCentro

**Demanda ao centro de pesquisa** · tabela `projetos_demandacentro`

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `nome` | `CharField(255)` | sim | — | Chave primária. |

### TipoProduto

**Tipo de produto científico** · tabela `projetos_tipoproduto`

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `nome` | `CharField(255)` | sim | — | Chave primária. |

### ProdutoCientifico

**Produto científico** · tabela `projetos_produtocientifico`

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `id` | `BigAutoField` | automático | — | ID. Chave primária. |
| `projeto` | FK → [Projeto](#projeto) | sim | — | — |
| `tipo` | FK → [TipoProduto](#tipoproduto) | sim | — | Tipo de produto. |
| `titulo` | `CharField(500)` | não | `''` | Título. |
| `data` | `DateField` | não | — | Data. |
| `link` | `CharField(500)` | não | `''` | Link ou DOI. |
| `situacao` | `CharField(10)` | sim | `'gerado'` | Situação. Valores: `esperado`, `gerado`. |
| `registrado_por` | FK → `auth.User` | não | — | — |
| `registrado_em` | `DateTimeField` | automático | — | — |

### SugestaoProdutoEsperado

**Produto esperado por detalhamento** · tabela `projetos_sugestaoprodutoesperado`

Produtos que se esperam de cada detalhamento (só sugestão; nada é criado sozinho).

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `id` | `BigAutoField` | automático | — | ID. Chave primária. |
| `subtipo` | FK → [SubTipoPesquisa](#subtipopesquisa) | sim | — | — |
| `tipo_produto` | FK → [TipoProduto](#tipoproduto) | sim | — | — |

Únicos em conjunto: `subtipo`, `tipo_produto`.

### EntregaRelatorio

**Entrega de relatório** · tabela `projetos_entregarelatorio`

Entrega de um relatório previsto (parcial, anual ou final), registrada pela UGPesq.

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `id` | `BigAutoField` | automático | — | ID. Chave primária. |
| `projeto` | FK → [Projeto](#projeto) | sim | — | — |
| `tipo` | `CharField(10)` | sim | — | Valores: `Parcial`, `Anual`, `Final`. |
| `periodo` | `CharField(30)` | sim | — | — |
| `vencimento` | `DateField` | sim | — | Vencimento previsto. |
| `data_entrega` | `DateField` | sim | — | Data de entrega. |
| `observacao` | `CharField(255)` | não | — | Observação. |
| `registrado_por` | FK → `auth.User` | não | — | — |
| `registrado_em` | `DateTimeField` | automático | — | — |

### LancamentoFinanceiro

**Lançamento financeiro** · tabela `projetos_lancamentofinanceiro`

Financeiro realizado de um estudo patrocinado; os totais saem da soma.

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `id` | `BigAutoField` | automático | — | ID. Chave primária. |
| `projeto` | FK → [Projeto](#projeto) | sim | — | — |
| `categoria` | `CharField(20)` | sim | — | Categoria. Valores: `recrutamento`, `aquisicao`, `ressarcimento`, `residuo`, `gru`. |
| `data` | `DateField` | sim | — | Data. |
| `valor` | `DecimalField` | não | — | Valor (R$). |
| `quantidade` | `PositiveIntegerField` | não | — | Pacientes incluídos. |
| `item` | `CharField(255)` | não | `''` | Item. |
| `observacao` | `TextField` | não | `''` | Observação. |
| `registrado_por` | FK → `auth.User` | não | — | — |
| `registrado_em` | `DateTimeField` | automático | — | — |

### PendenciaPesquisador

**Pendência com o pesquisador** · tabela `projetos_pendenciapesquisador`

Projeto devolvido ao pesquisador para correção.

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `id` | `BigAutoField` | automático | — | ID. Chave primária. |
| `projeto` | FK → [Projeto](#projeto) | sim | — | — |
| `enviado_em` | `DateField` | sim | — | Devolvido em. |
| `motivo` | `TextField` | sim | — | Motivo. |
| `retornou_em` | `DateField` | não | — | Retornou em. |
| `registrado_por` | FK → `auth.User` | não | — | — |

### ProrrogacaoColeta

**Prorrogação da coleta** · tabela `projetos_prorrogacaocoleta`

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `id` | `BigAutoField` | automático | — | ID. Chave primária. |
| `projeto` | FK → [Projeto](#projeto) | sim | — | — |
| `fim_anterior` | `DateField` | sim | — | Fim anterior. |
| `fim_novo` | `DateField` | sim | — | Fim novo. |
| `motivo` | `TextField` | não | `''` | Motivo. |
| `registrado_por` | FK → `auth.User` | não | — | — |
| `registrado_em` | `DateTimeField` | automático | — | — |

### EventoProjeto

**Evento do projeto** · tabela `projetos_eventoprojeto`

Histórico do projeto: cada campo alterado e cada evento (projetos/historico.py).

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `id` | `BigAutoField` | automático | — | ID. Chave primária. |
| `projeto` | FK → [Projeto](#projeto) | sim | — | — |
| `usuario` | FK → `auth.User` | não | — | — |
| `em` | `DateTimeField` | automático | — | — |
| `tipo` | `CharField(20)` | sim | `'alteracao'` | Valores: `criacao`, `alteracao`, `nis`, `prorrogacao`, `pendencia`, `relatorio`, `parecer`, `equipe`, `vinculo`, `produto`, `lancamento`, `demanda`. |
| `campo` | `CharField(255)` | não | `''` | — |
| `valor_antigo` | `TextField` | não | `''` | — |
| `valor_novo` | `TextField` | não | `''` | — |
| `descricao` | `TextField` | não | `''` | — |

## App `dashboard`

### Retrato

**Retrato dos indicadores** · tabela `dashboard_retrato`

Cópia dos dados do dashboard num momento (projetos, fomento e o que mais existir no banco), para dar para ver os números de antes.

| Campo | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---|---|
| `id` | `BigAutoField` | automático | — | ID. Chave primária. |
| `criado_em` | `DateTimeField` | automático | — | — |
| `origem` | `CharField(20)` | sim | — | Valores: `automatica`, `carga`, `manual`. |
| `descricao` | `CharField(255)` | não | — | — |
| `projetos` | `PositiveIntegerField` | sim | `0` | — |
| `assinatura` | `CharField(64)` | sim | — | — |
| `dados` | `JSONField` | sim | — | — |
