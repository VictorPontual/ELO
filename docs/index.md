# Documentação do ELO

O ELO é o sistema em que a Unidade de Gestão da Pesquisa (UGPesq) de um hospital universitário registra e acompanha os projetos de pesquisa da instituição: cadastro, pesquisadores, prazos do comitê de ética, relatórios, avisos e um painel de indicadores.

Este site é para quem vai **usar**, **alterar** ou **manter no ar** o ELO, inclusive equipes que não participaram do desenvolvimento original.

!!! info "Site em construção"
    A documentação está sendo escrita em etapas, acompanhadas na [issue #7](https://github.com/VictorPontual/ELO/issues/7). Cada seção aparece no menu quando a etapa dela termina.

## Por onde começar

```mermaid
flowchart LR
    inicio([Você é...])
    inicio --> usuario[Usuário da UGPesq]
    inicio --> dev[Quem vai alterar o código]
    inicio --> ops[Quem mantém o servidor]
    usuario --> manual[Manual do usuário<br/>e regras de negócio]
    dev --> passos[Primeiros passos, arquitetura<br/>e desenvolvimento]
    ops --> operacao[Operação, segurança<br/>e privacidade]
```

### Usuário da UGPesq

Como cadastrar e acompanhar projetos, o que significa cada indicador do painel e quais regras o sistema aplica. Comece pelo [Manual do usuário](manual/index.md), organizado por tarefa:

- [Projetos](manual/projetos.md), [Pesquisadores](manual/pesquisadores.md) e [Relatórios](manual/relatorios.md)
- [Alertas, cobranças e avisos](manual/alertas-e-avisos.md), [Painel](manual/painel.md) e [Administração](manual/administracao.md)
- [Perguntas frequentes](manual/perguntas-frequentes.md)

As regras por trás das telas estão em [Regras de negócio](regras/index.md): [cadastro de projeto](regras/cadastro-de-projeto.md), [CEP e relatórios](regras/cep-e-relatorios.md), [indicadores do painel](regras/indicadores.md) e [ajustes](regras/ajustes.md).

### Quem vai alterar o código

Como subir o ambiente local, como o sistema está organizado e como contribuir. Comece pelo [Roteiro de entrada](primeiros-passos/index.md), que leva, na ordem, a:

- [O que é o ELO](visao-geral/index.md) e o [Glossário](visao-geral/glossario.md)
- [Ambiente local](primeiros-passos/ambiente-local.md), com e sem Docker, e [Variáveis de ambiente](primeiros-passos/variaveis.md)
- [Arquitetura](arquitetura/index.md) e [Fluxos](arquitetura/fluxos.md)
- [Como contribuir](desenvolvimento/contribuir.md), [Padrões](desenvolvimento/padroes.md), [Testes](desenvolvimento/testes.md) e os guias de [migration](desenvolvimento/guias/migration.md), [rota](desenvolvimento/guias/rota.md), [indicador](desenvolvimento/guias/indicador.md) e [aviso](desenvolvimento/guias/aviso.md)
- [Referência](referencia/index.md) gerada do código: modelo de dados, rotas e permissões, variáveis e listas

### Quem mantém o servidor

Comece pela [visão da operação](operacao/index.md), que mostra os ambientes, quem faz o quê e o roteiro de cada tarefa:

- [Instalação no servidor](operacao/instalacao.md), [Atualização e rollback](operacao/atualizacao.md) e [Backup e restauração](operacao/backup.md)
- [Tarefas agendadas](operacao/tarefas-agendadas.md) e [Logs e incidentes](operacao/logs-e-incidentes.md)
- [Carga da planilha](operacao/carga-planilha.md) e [Nova instância em outro HU](operacao/nova-instancia.md)
- [Segurança e privacidade](seguranca/index.md): autenticação, permissões, dados pessoais, auditoria, segredos e como relatar uma vulnerabilidade

## Decisões registradas

As escolhas de arquitetura e de processo ficam registradas como [ADRs](decisoes/index.md), para que uma equipe nova saiba por que as coisas são como são antes de mudá-las.

## O que este site não contém

O repositório e o site são públicos. Por isso, aqui não há senhas, endereços IP, nomes de servidores, contatos ou dados reais do hospital. Os exemplos usam valores fictícios (domínios `.example`, endereços `192.0.2.x`). Quando um passo depender de informação interna, a página diz a quem pedir: à **infra do hospital** (rede, servidor, certificados, AD) ou à **UGPesq** (regras de negócio e dados). A regra está no [ADR 0001](decisoes/0001-gerador-zensical.md#informacao-publica).
