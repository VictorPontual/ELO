# Relatórios

Como registrar que um pesquisador entregou um relatório, e como desfazer um registro feito por engano. Você precisa de "Ver e editar" na área Projetos.

O ELO calcula sozinho quais relatórios cada projeto deve e quando vencem, a partir da data de aprovação institucional e do fim da coleta. A regra completa está em [CEP e relatórios](../regras/cep-e-relatorios.md#relatorios). Resumo:

- em cada ciclo de 12 meses: um relatório **parcial** aos 6 meses e um **anual** aos 12, enquanto a coleta não termina;
- um relatório **final**, 30 dias depois do fim da coleta.

## Registrar uma entrega

Há dois caminhos. Os dois gravam a mesma coisa.

### Pela lista de projetos

Use quando o relatório aparece no quadro **Relatório pendente**.

1. No menu, **Projetos**.
2. No quadro **Relatório pendente**, encontre o projeto.
3. Ajuste a data ao lado do botão para a data em que o relatório chegou.
4. Clique em **Registrar entrega**.

Esse caminho registra o relatório que o alerta cobra, o mais antigo pendente. Se o projeto tem mais de um pendente, registre os outros pela aba Acompanhamento.

### Pela aba Acompanhamento

Use para qualquer relatório, inclusive os que ainda não venceram ou os que vieram antes da data de início da cobrança.

1. Abra a edição do projeto (lista de projetos, **+**, **Editar**).
2. Aba **Acompanhamento**, bloco **Relatórios**.
3. Na linha do relatório, informe a data de entrega e, se quiser, uma observação, como o número do processo.
4. Clique em **Registrar entrega**.

![Bloco Relatórios da aba Acompanhamento](img/relatorios-projeto.png)

**Como conferir:**

- a linha do relatório passa a **Entregue**, com a data. Se a data é depois do vencimento, aparece "(com atraso)";
- o alerta de relatório some da lista de projetos, se era esse o relatório cobrado;
- a aba **Histórico** mostra "Entrega do relatório ... registrada".

A data de entrega não pode estar no futuro. Para corrigir a data ou a observação de uma entrega, remova a entrega e registre de novo.

## Desfazer uma entrega

1. Na aba **Acompanhamento**, bloco **Relatórios**, clique no ✕ ao lado da data de entrega.
2. Confirme a pergunta "Remover o registro desta entrega? O relatório volta a ficar pendente.". Apesar da pergunta, um relatório que venceu antes da data de corte volta a **Não cobrado**, e um que ainda não venceu volta a **A vencer** ([#45](https://github.com/VictorPontual/ELO/issues/45)).

**Como conferir:** a linha volta a **Pendente** (ou **Não cobrado** ou **A vencer**, como no passo 2), e a remoção fica no **Histórico**.

## O que significa cada situação

| Situação | Significado |
|----------|-------------|
| A vencer | o vencimento ainda não chegou |
| Pendente | venceu e não tem entrega. Gera o alerta na lista de projetos |
| Não cobrado | venceu antes da data em que o ELO começou a cobrar (definida em Ajustes), e não tem entrega. Não gera alerta. Registre a entrega se souber que ela aconteceu |
| Entregue | tem entrega registrada |

## Casos especiais

- **O projeto não mostra relatórios:** falta a data de aprovação institucional. Preencha na aba **Detalhes do Projeto**.
- **A coleta foi prorrogada:** o calendário é recalculado com o novo fim da coleta. Os relatórios já entregues continuam entregues.
- **A data de aprovação foi corrigida:** as entregas já registradas continuam. Se uma delas não bater mais com o calendário novo, ela aparece numa linha à parte. Confira com cuidado e, se for o caso, remova e registre de novo.
- **Cobrar um relatório:** ver [Alertas, cobranças e avisos](alertas-e-avisos.md#cobrar-o-pesquisador).
