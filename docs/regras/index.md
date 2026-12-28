# Regras de negócio

As regras que o ELO segue e que não aparecem só olhando as telas. Cada uma indica o módulo do código que a implementa, para quem precisar mudar.

!!! warning "Pendente de validação pela UGPesq"
    As regras foram conferidas com o código em 23/12/2026. Ainda falta a validação da UGPesq, pedida na [issue #12](https://github.com/VictorPontual/ELO/issues/12). Onde o código e a especificação de 14/12/2026 divergem, a página diz qual dos dois vale hoje.

## Páginas

| Página | Assunto |
|--------|---------|
| [Cadastro de projeto](cadastro-de-projeto.md) | campos, classificação, metodologia, fomento, equipe, prorrogação, pendências, acompanhamento e histórico |
| [CEP e relatórios](cep-e-relatorios.md) | quando o parecer é cobrado, calendário dos relatórios, entregas e cobranças |
| [Indicadores do painel](indicadores.md) | definição, fórmula e fonte de cada número do painel |
| [Ajustes](ajustes.md) | o que pode ser mudado sem programador, e o efeito de cada parâmetro |

## Regras gerais

| Tema | Regra | Onde está no código |
|------|-------|---------------------|
| Quem registra | Só a equipe da UGPesq usa o ELO. O pesquisador não entra no sistema: recebe avisos e cobranças. | `contas/views.py` (login só para contas administrativas) |
| ELO e planilha | O ELO substitui a planilha de controle. A planilha antiga entrou por uma [carga única](../operacao/carga-planilha.md). | `importacao/`, `dashboard/management/commands/aplicar_carga.py` |
| Abrangência | Hoje só o HUB usa o ELO. No futuro, cada HU terá a própria instância (ver [Nova instância](../operacao/nova-instancia.md)). | — |
| Painel | Mostra só dados do banco do ELO, sem dados de exemplo. Um bloco sem dado preenchido fica escondido. | `dashboard/dados_banco.py`, `dashboard/views.py` |
| Aprovação institucional | É a data da anuência, que vem antes da submissão ao CEP. Os prazos de CEP e de relatório contam dela. | `projetos/alertas.py` |
| Carga da planilha | Em projeto já cadastrado, a carga só completa campos vazios (detalhamento e "envolve outro HU"). | `importacao/` |
| Financeiro | Orçamento, ressarcimento e GRU fazem parte do ELO. Rubrica e contrapartida não foram incluídas na especificação. | `projetos/models.py` (`Projeto`, `LancamentoFinanceiro`) |

## Perguntas em aberto

Decisões que dependem da UGPesq. A situação de cada uma está na issue.

| Assunto | Issue |
|---------|-------|
| O início da coleta é a data prevista ou a real? | [#14](https://github.com/VictorPontual/ELO/issues/14) |
| Registrar projeto cancelado, inativo ou arquivado | [#15](https://github.com/VictorPontual/ELO/issues/15) |
| Conferir os projetos sem parecer do CEP há mais de 6 meses | [#16](https://github.com/VictorPontual/ELO/issues/16) |
| Metodologia dos projetos importados da planilha | [#17](https://github.com/VictorPontual/ELO/issues/17) |
| Equipe dos projetos de residência com um só responsável | [#18](https://github.com/VictorPontual/ELO/issues/18) |
| Detalhamento da classificação dos projetos de 2024 em diante | [#19](https://github.com/VictorPontual/ELO/issues/19) |
| Hospitais e papel do HUB nos projetos com outros HUs | [#20](https://github.com/VictorPontual/ELO/issues/20) |
| Vínculo e formação dos pesquisadores importados | [#21](https://github.com/VictorPontual/ELO/issues/21) |
| Registrar TCLE, TRL, propriedade intelectual e acesso a dados | [#22](https://github.com/VictorPontual/ELO/issues/22) |
| Mostrar as prorrogações no painel | [#23](https://github.com/VictorPontual/ELO/issues/23) |
| Devoluções ao pesquisador e etapas da tramitação no painel | [#24](https://github.com/VictorPontual/ELO/issues/24) |
| Campos obrigatórios da Proposta ELO que estão opcionais | [#28](https://github.com/VictorPontual/ELO/issues/28) |
| Formato e texto de campos diferentes da Proposta ELO | [#29](https://github.com/VictorPontual/ELO/issues/29) |
| "Em andamento" com duas contagens diferentes no painel | [#39](https://github.com/VictorPontual/ELO/issues/39) |
| Tipos de aviso cadastrados que nenhum envio usa | [#40](https://github.com/VictorPontual/ELO/issues/40) |

**Como conferir:** a lista de issues abertas com o rótulo [`question`](https://github.com/VictorPontual/ELO/issues?q=is%3Aissue+is%3Aopen+label%3Aquestion) deve bater com esta tabela, fora a [#23](https://github.com/VictorPontual/ELO/issues/23), que é uma melhoria e só tem o rótulo `enhancement`. Quando uma pergunta for decidida, atualize a regra na página certa e tire a linha daqui.
