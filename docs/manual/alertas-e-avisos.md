# Alertas, cobranças e avisos

O ELO mostra alertas para o que está atrasado, e a UGPesq decide quando cobrar o pesquisador. Além disso, o servidor manda sozinho um aviso periódico a cada projeto. Esta página explica como agir em cada caso.

Cobranças e avisos vão só para o **pesquisador principal** do projeto. Sem ele, não sai nada, mesmo que haja outras pessoas na equipe. A aba **Avisos** da edição do projeto mostra quem é o pesquisador principal.

| O quê | Quem dispara | Vai para | Canal |
|-------|--------------|----------|-------|
| Alerta de parecer do CEP | o ELO, sozinho, na lista de projetos | ninguém: é só um sinal na tela | — |
| Alerta de relatório | o ELO, sozinho, na lista de projetos | ninguém: é só um sinal na tela | — |
| Cobrança | a UGPesq, por um botão | o pesquisador principal | e-mail |
| Aviso periódico | o servidor, sozinho, quando a infra agenda o envio | o pesquisador principal | e-mail, WhatsApp ou os dois, conforme a preferência dele |
| Aviso ao NIS | o ELO, ao salvar um projeto marcado para avaliação do Núcleo de Inovação | o e-mail do NIS definido em Ajustes | e-mail |

## Os alertas

No alto da lista de projetos ficam os quadros **Parecer do CEP pendente** e **Relatório pendente**, com os mais atrasados primeiro. Na tabela, a coluna **Alerta** mostra ⚠️ (CEP) e 📄 (relatório).

![Quadros de alertas na lista de projetos](img/lista-projetos.png)

- **Parecer do CEP pendente:** o projeto foi aprovado institucionalmente há 6 meses ou mais (prazo de Ajustes) e não tem parecer registrado. Projetos com parecer "N/A" ou que não envolvem seres humanos não entram.
- **Relatório pendente:** um relatório venceu e não tem entrega registrada.

A regra completa está em [CEP e relatórios](../regras/cep-e-relatorios.md).

### Fazer um alerta sumir

O alerta some sozinho quando o motivo deixa de existir. Enviar uma cobrança **não** apaga o alerta.

| Alerta | Para sumir |
|--------|------------|
| Parecer do CEP | na edição do projeto, preencha **Parecer CEP** e a **Data do Parecer CEP**, ou marque o parecer como "N/A" se ele não se aplica, e salve |
| Relatório | registre a entrega (ver [Relatórios](relatorios.md)) |

## Cobrar o pesquisador

A cobrança é um e-mail ao pesquisador principal do projeto. O texto padrão fica em [Ajustes](administracao.md#ajustes).

### Com o texto padrão

1. No quadro de alertas, clique em **Enviar cobrança** na linha do projeto.
2. Confirme a pergunta "Enviar cobrança por e-mail ao pesquisador principal?".

### Com o texto editado

1. Na tabela de projetos, clique no ícone ⚠️ ou 📄 da coluna **Alerta**.
2. A janela **Enviar cobrança** mostra o destinatário, o assunto e a mensagem. Edite o que quiser. A mudança vale só para esta cobrança.
3. Clique em **Enviar cobrança**.
4. Confirme a pergunta "Enviar este e-mail de cobrança ao pesquisador principal?".

![Janela de cobrança com o texto editável](img/cobranca.png)

**Como conferir:**

- aparece a mensagem "Cobrança enviada por e-mail." no alto;
- na edição do projeto, aba **Avisos**, a cobrança aparece em **Avisos Enviados**, com a data e o resultado.

Se aparecer "Não foi possível enviar a cobrança", o motivo vem junto. O mais comum é o pesquisador principal estar sem e-mail, ou o projeto não ter pesquisador principal: corrija o cadastro dele e envie de novo. Se o motivo for o servidor de e-mail, avise quem administra o ELO.

Não há como desfazer um e-mail enviado.

Depois de uma cobrança, o aviso periódico daquele projeto só volta a sair quando passar o intervalo dos avisos (30 dias por padrão).

## O aviso periódico

O servidor envia um aviso ao pesquisador principal de cada projeto, pedindo para manter os dados atualizados. Cada projeto recebe no máximo um aviso a cada 30 dias (o intervalo é configurável), contando também as cobranças.

O envio depende de uma tarefa agendada no servidor pela infra do hospital (em geral, nos dias úteis). Se ninguém recebe aviso nenhum, pergunte à infra se a tarefa está agendada (ver [Tarefas agendadas](../operacao/tarefas-agendadas.md)).

Projetos sem pesquisador principal, ou cujo pesquisador principal não tem preferência de contato marcada, não recebem.

### Mudar o texto ou o intervalo

O texto e o intervalo valem para todos os projetos, mas ficam na aba **Avisos** da edição de qualquer projeto.

1. Abra a edição de um projeto qualquer e vá para a aba **Avisos**.
2. Em **Mensagem do Aviso**, mude o **Assunto**, a **Mensagem do aviso** ou o **Intervalo entre avisos (dias)**. Na mensagem, `{nome}`, `{titulo}` e `{sig_id}` são trocados pelo nome do pesquisador, o título e o código SIG de cada projeto.
3. Para suspender todos os avisos, desmarque **Envio de avisos ativo**.
4. Clique em **Salvar Mensagem**.

![Aba Avisos da edição do projeto](img/aba-avisos.png)

**Como conferir:** abra a aba **Avisos** de outro projeto: o texto novo aparece lá também.

**Para desfazer:** volte o texto anterior e salve. Anote o texto antes de mudar: a mudança não fica no histórico.

### Ver o que foi enviado

Na aba **Avisos** de cada projeto, **Avisos Enviados** lista os avisos e as cobranças daquele projeto, com a data, o canal, o destino e se deu certo. A mesma aba mostra quem é o pesquisador principal e a preferência de contato dele.

## O aviso ao Núcleo de Inovação

Quando um projeto tem **Desenvolvimento Tecnológico** "Sim" ou "Em dúvida" e é marcado para avaliação pelo Núcleo de Inovação, o ELO manda um e-mail ao NIS ao salvar o projeto, uma vez só. O resultado aparece no alto da tela.

Para mandar de novo, use o botão **Reenviar ao NIS** na edição do projeto. O endereço do NIS fica em [Ajustes](administracao.md#ajustes).

## Tipos de aviso

![Tela de tipos de aviso](img/tipos-de-aviso.png)

O menu **Avisos** cadastra tipos de aviso, com nome, assunto e mensagem. Hoje nenhum envio usa esses tipos: cadastrar um tipo não faz nada ser enviado ([#40](https://github.com/VictorPontual/ELO/issues/40)). Os textos que de fato são enviados são o do aviso periódico (acima) e os das cobranças (em Ajustes).
