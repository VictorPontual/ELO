# O que é o ELO

O ELO é o sistema em que a **Unidade de Gestão da Pesquisa (UGPesq)** de um hospital universitário registra e acompanha os projetos de pesquisa feitos no hospital. Ele foi feito para o Hospital Universitário de Brasília (HUB), da Rede HU Brasil, mas cada hospital pode ter a sua instalação.

## Que problema resolve

O ELO substitui as planilhas em que os projetos eram acompanhados (elas são importadas na [carga inicial](../operacao/carga-planilha.md)). Ele guarda os projetos num banco de dados e, a partir do que está cadastrado:

- **calcula os prazos** do parecer do comitê de ética (CEP) e dos relatórios parciais, anuais e finais, e mostra os alertas na lista de projetos;
- **envia os avisos e as cobranças** ao pesquisador por e-mail ou WhatsApp, com textos padrão que a equipe ajusta;
- **monta o painel de indicadores**: quantos projetos foram aprovados, em quanto tempo, com que fomento.

## Quem usa

| Quem | O que faz no ELO |
|---|---|
| **Equipe da UGPesq** | Cadastra e edita projetos e pesquisadores, registra entregas e pendências, envia cobranças e consulta o painel. Cada pessoa tem acesso só às áreas liberadas para ela. |
| **Administrador do sistema** (superusuário) | Tudo o que a equipe faz, mais liberar as áreas de cada conta (tela **Acessos**) e consultar o **Registro de ações**. |
| **Pesquisadores** | Não entram no sistema. Recebem os avisos e as cobranças por e-mail ou WhatsApp. |
| **Núcleo de Inovação (NIS)** | Não entra no sistema. Recebe por e-mail os projetos com desenvolvimento tecnológico marcados para avaliação. |

O login é feito com a conta do Active Directory (AD) do hospital. Só entram contas administrativas (`is_staff`), definidas por um grupo do AD.

## Escopo

O ELO cobre:

- **Cadastro de projetos:** identificação, classificação institucional, metodologia, fomento, patrocínio, orçamento, equipe, unidades e hospitais parceiros. Regras em [Cadastro de projeto](../regras/cadastro-de-projeto.md).
- **Cadastro de pesquisadores:** formação, vínculo, ORCID e como preferem receber avisos.
- **Acompanhamento:** relatórios devidos e entregues, pendências com o pesquisador, prorrogações, demandas, produtos científicos e financeiro realizado.
- **Alertas e avisos:** alerta de parecer do CEP e de relatório na lista de projetos, cobrança por e-mail, aviso periódico ao pesquisador principal e aviso ao NIS.
- **Painel de indicadores:** aprovações, andamento, tempo por etapa, financeiro e relatórios, com retratos que guardam os números de cada momento.
- **Histórico e auditoria:** histórico de cada projeto e registro das ações de escrita de cada conta.
- **Carga inicial:** importação dos projetos das planilhas antigas. Ver [Carga da planilha](../operacao/carga-planilha.md).

## Fora do escopo

- **Submissão pelo pesquisador.** O pesquisador submete o projeto no sistema institucional (o SIG) e no CEP. No ELO, só a UGPesq registra.
- **Integração automática com o SIG ou com o CEP.** Os dados entram digitados pela equipe ou pela carga da planilha.
- **Dados que não estão no cadastro.** O painel só mostra o que existe no banco. Indicadores que dependem de dados ainda não cadastrados (tramitação, TCLE, maturidade tecnológica) estão nas [issues do repositório](https://github.com/VictorPontual/ELO/issues).
- **Uma instalação para vários hospitais.** Cada hospital tem a sua instalação, com banco e AD próprios.

O que ainda está por fazer ou por decidir fica nas [issues abertas](https://github.com/VictorPontual/ELO/issues). As decisões já tomadas estão nos [ADRs](../decisoes/index.md).

## Próximos passos

- Termos do domínio: [Glossário](glossario.md).
- Para quem vai alterar o código: [Roteiro de entrada](../primeiros-passos/index.md).
- Como o sistema está montado: [Arquitetura](../arquitetura/index.md).
