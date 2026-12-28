# Perguntas frequentes

## Acesso

**Digito a senha certa e volto para a tela de entrada, sem aviso.**
Em geral, a sua conta ainda não tem nenhuma área liberada ([#26](https://github.com/VictorPontual/ELO/issues/26)). Peça a quem administra o ELO (ver [Liberar o acesso de alguém](administracao.md#liberar-o-acesso-de-alguem)).

**Estava no ELO e, de repente, voltei para a tela de entrada.**
Alguém entrou com a sua conta em outro computador ou navegador, talvez você mesmo. Cada conta tem uma sessão por vez. Se não foi você, troque a senha da rede e avise quem administra o ELO.

**Ao salvar, aparece "Você tem acesso apenas de visualização nesta página.".**
Você tem só "Ver" naquela área. Peça "Ver e editar" a quem administra o ELO.

**Ao clicar em Editar num projeto, volto para a lista com "Você tem acesso apenas de visualização nesta página.".**
Abrir a edição de um projeto exige "Ver e editar" em Projetos. Com "Ver", use o botão **+** da lista para ver os dados.

**Aparece "Você não tem acesso a esta página.".**
A área não está liberada para você. O ELO leva você para a primeira área liberada. Em algumas telas, como as do Dashboard, a mensagem não aparece.

## Projetos

**Ao cadastrar um projeto apareceu "você não possui um perfil de pesquisador". Deu errado?**
Não: o projeto foi salvo. Edite o projeto e inclua o pesquisador principal ([#41](https://github.com/VictorPontual/ELO/issues/41)).

**Cadastrei um projeto e eu apareço como pesquisador principal.**
A sua conta tem um cadastro de pesquisador, e o ELO inclui quem cadastra como pesquisador principal. Edite o projeto, tire você da equipe e inclua a pessoa certa ([#41](https://github.com/VictorPontual/ELO/issues/41)).

**Como marco um projeto como cancelado ou arquivado?**
Ainda não há como ([#15](https://github.com/VictorPontual/ELO/issues/15)).

**Errei um valor e já salvei. Como volto?**
A aba **Histórico** do projeto mostra o valor antigo. Edite de novo com ele.

**Criei uma opção nova numa lista por engano (uma unidade, uma especialidade).**
As telas não apagam opções, nem o `/admin/`. Peça a quem administra o ELO: a remoção precisa de acesso ao servidor.

**O projeto não mostra relatórios na aba Acompanhamento.**
Falta a data de aprovação institucional.

## Alertas e cobranças

**Enviei a cobrança e o alerta continua lá.**
É o esperado: a cobrança não apaga o alerta. Ele some quando o parecer ou a entrega do relatório são registrados.

**Um projeto que não envolve seres humanos aparece com alerta de CEP.**
O campo **Tipo de pesquisa** está vazio. Sem ele, o ELO não sabe se o projeto envolve seres humanos e cobra o parecer. Preencha o tipo de pesquisa.

**Um projeto antigo aparece com relatório "Não cobrado".**
O relatório venceu antes da data em que o ELO começou a cobrar (Ajustes). Se a entrega aconteceu, registre-a; se não, a linha só informa.

**A cobrança deu erro.**
Veja o motivo na mensagem. O mais comum é o pesquisador principal estar sem e-mail, ou o projeto não ter pesquisador principal. Corrija o cadastro dele e envie de novo.

**O pesquisador diz que não recebe os avisos.**
Na aba **Avisos** do projeto, confira:
- quem aparece em "Pesquisador principal". Se a aba diz que o projeto não tem pesquisador principal, inclua um na equipe;
- qual a preferência de contato dele;
- o resultado dos últimos envios em **Avisos Enviados**.

Para WhatsApp, a pessoa precisa ter a chave do CallMeBot cadastrada (ver [Pesquisadores → Avisos por WhatsApp](pesquisadores.md#avisos-por-whatsapp)). Peça também que ela olhe a caixa de spam.

**Cadastrei um tipo de aviso no menu Avisos e nada foi enviado.**
Os tipos de aviso ainda não são usados por nenhum envio ([#40](https://github.com/VictorPontual/ELO/issues/40)).

## Painel

**Um número do painel não bate com o que eu esperava.**
Todos os números vêm do cadastro. Confira a definição em [Indicadores do painel](../regras/indicadores.md) e se os projetos envolvidos têm as datas e os campos preenchidos.

**O "Em andamento" do número em destaque é diferente do gráfico "Situação dos estudos".**
São contagens diferentes ([#39](https://github.com/VictorPontual/ELO/issues/39)). O número em destaque conta os projetos aprovados com a coleta não encerrada. O gráfico conta os projetos com a coleta já iniciada.

**Preciso do número que estava no painel no mês passado.**
No seletor **Dados de**, escolha a data mais próxima. O painel mostra os dados como eram naquele dia, com os parâmetros de Ajustes de hoje. A lista tem só as 30 datas mais recentes: se o ELO mudou muito desde então, a data que você procura pode não estar nela.

## Dados pessoais

**Um pesquisador pediu para ver ou apagar os dados dele.**
Ver [Dados pessoais → Pedidos dos titulares](../seguranca/dados-pessoais.md#pedidos-dos-titulares). Para apagar, só quem administra o ELO.

**Posso colocar dados reais numa issue do GitHub ou mandar uma captura de tela com dados reais?**
Não. O GitHub do ELO é público. Troque nomes, e-mails e títulos por `...` antes.
