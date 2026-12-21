# 0002 · Cadastro de projeto e pesquisador segundo a "Proposta ELO"

- **Status:** Aceita
- **Data:** 2026-12-14
- **Origem:** especificação de 14/12/2026, revisada com a UGPesq. As regras de negócio resultantes estão em [Cadastro de projeto](../regras/cadastro-de-projeto.md).

## Contexto

A "Proposta ELO", documento revisado com a UGPesq, define as informações que o cadastro de projeto e de pesquisador precisa guardar. Ela substituiu as decisões de 02/12/2026 onde havia conflito:

- o financeiro (orçamento, ressarcimentos, GRU) passou a entrar no ELO;
- o cadastro pode ter campos que não existem na planilha antiga;
- o ELO passou a registrar a entrega dos relatórios.

Continuaram valendo duas decisões anteriores: quem preenche o ELO é a equipe da UGPesq, e o pesquisador não usa o sistema; e cada hospital terá a própria instância, sem configuração "por hospital" dentro de uma instância.

A proposta tem três princípios:

- **Um dado, um lugar.** Totais e indicadores são calculados, nunca digitados.
- **O formulário se adapta.** As perguntas-chave abrem ou escondem blocos.
- **Trilha de eventos.** Toda mudança fica registrada com data, hora e autor.

## Alternativas consideradas

**Formulário**

- **Uma página com blocos que abrem e fecham.** A equipe da UGPesq conhece os campos e edita mais do que cadastra.
- **Passo a passo, uma etapa por tela.** Corrigir um campo exigiria navegar entre etapas.

**Entrega**

- **Em cinco fases**, cada uma testada e publicada separadamente.
- **Tudo de uma vez numa branch.** Migração grande demais e risco concentrado.

## Decisão

- Formulário em **uma página com blocos**.
- Entrega em **cinco fases**: (1) troca de nomes, classificação, apelido, metodologia e conversão dos projetos; (2) perguntas-chave, NIS, HUs da rede, fomento múltiplo, patrocínio, instrumento jurídico e orçamento; (3) vínculo no pesquisador, ORCID e função "Bolsista"; (4) aba Acompanhamento, pendências, prorrogação e histórico; (5) indicadores e ajustes dos alertas.
- Toda mudança de dado vem por migration, incluindo as conversões dos projetos existentes.

Ficou fora do escopo:

- etapas e prazos configuráveis por hospital da rede;
- área de acesso para o pesquisador;
- criação automática dos produtos esperados (a tela de ajustes é só sugestão).

## Consequências

- **Dados antigos não podem sumir.** A conversão mantém como "valor antigo" o que não tem correspondência nas listas novas, e os projetos antigos começam com metodologia "não informada" e histórico vazio, sem travar a edição.
- **Relatórios antigos não viram atraso.** Uma data de corte, definida em Ajustes, separa os relatórios que são cobrados dos que aparecem como "não cobrado".
- **O vínculo passou a ser da pessoa, não da participação.** Mudar o vínculo de alguém muda o que aparece em todos os projetos e indicadores dessa pessoa, inclusive os antigos. Isso foi aceito.
- **Nomes no código diferentes dos rótulos.** Para não quebrar a carga e o painel, os campos `tipo_pesq` e `classificacoes` mantiveram os nomes antigos. Na tela, `tipo_pesq` aparece como "Classificação institucional" e `classificacoes` como "Tipo de pesquisa".
- Cada fase também atualiza o painel e a importação quando eles leem um campo alterado.
