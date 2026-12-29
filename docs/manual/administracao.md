# Administração

Liberar o acesso de alguém, ver quem fez o quê e mudar os prazos e textos do ELO. **Acessos** e **Registro de Ações** só aparecem para quem administra o ELO (o superusuário). **Ajustes** aparece para quem tem a área liberada.

## Liberar o acesso de alguém

Só o superusuário.

1. Peça à pessoa que entre no ELO uma vez com o login da rede. Ela vai voltar para a tela de entrada, sem aviso ([#26](https://github.com/VictorPontual/ELO/issues/26)): é o esperado, a conta passa a existir.
2. No menu, **Acessos**.
3. Na linha da pessoa, escolha o nível de cada área: **Sem acesso**, **Ver** ou **Ver e editar** (em **Dashboard** e **Registro de Ações**, só **Sem acesso** e **Ver**). Na coluna **Registro de Ações**, deixe **Sem acesso**: com **Ver**, o link aparece no menu, mas a tela só abre para o superusuário ([#25](https://github.com/VictorPontual/ELO/issues/25)).
4. Clique em **Salvar acessos**.

![Tela Gerenciar Acessos](img/acessos.png)

**Como conferir:** a mensagem "Acessos atualizados com sucesso." aparece, e a pessoa, ao entrar de novo, vê no menu só as áreas liberadas.

**Para desfazer:** volte o nível anterior e salve. A mudança vale na próxima página que a pessoa abrir.

Se a pessoa não aparece na lista depois de entrar, ou se aparece "Acesso permitido apenas para contas administrativas" ou "Usuário ou senha incorretos" com a senha certa, ela não está no grupo do ELO na rede: peça à infra do hospital.

Para cortar o acesso de alguém que saiu da equipe, marque **Sem acesso** em todas as áreas e peça à infra que tire a pessoa do grupo do ELO na rede. O roteiro completo está em [Autenticação → Tirar o acesso de alguém](../seguranca/autenticacao.md#tirar-o-acesso-de-alguem), e o que cada nível permite em [Permissões](../seguranca/permissoes.md).

Sugestão: uma vez por semestre, revise a tela de Acessos e tire quem não precisa mais.

## Ver quem fez o quê

Só o superusuário. No menu, **Registro de Ações**.

![Tela Registro de Ações](img/registro-acoes.png)

A tela lista as 500 ações mais recentes: cada entrada no sistema e cada tentativa de gravar algo, com a conta, a ação, a data e a hora. Para ver uma pessoa, escolha a conta na lista do alto, que começa em "Todas as contas".

Uma linha mostra que a conta **tentou** gravar: um formulário com erro também aparece. Para saber o que mudou de fato num projeto, veja a aba **Histórico** do projeto. Os detalhes estão em [Auditoria](../seguranca/auditoria.md).

## Ajustes

No menu, **Ajustes**. Para salvar, é preciso "Ver e editar" na área Ajustes.

![Tela Ajustes](img/ajustes.png)

| Bloco | O que muda |
|-------|------------|
| Alerta de parecer do CEP | ligar ou desligar o alerta, o prazo em meses depois da aprovação institucional e o texto do e-mail de cobrança |
| Alerta de relatório | ligar ou desligar o alerta, o ciclo dos relatórios em meses, a data a partir da qual os relatórios são cobrados e o texto do e-mail de cobrança |
| Núcleo de Inovação (UGITS/NIS) | o e-mail que recebe o aviso dos projetos com desenvolvimento tecnológico |

1. Mude o que precisar.
2. Clique em **Salvar Ajustes**.

**Como conferir:** a mensagem "Ajustes salvos com sucesso!" aparece. Para os prazos, a lista de projetos passa a mostrar os alertas com a regra nova.

**Para desfazer:** volte os valores anteriores e salve. Anote os valores antes de mudar: os Ajustes não têm histórico.

Nos textos dos e-mails, as palavras entre chaves, como `{nome}` e `{titulo}`, são trocadas pelos dados de cada projeto. A lista das que valem aparece abaixo de cada campo.

Cuidado com o **ciclo dos relatórios**: mudar o ciclo muda o calendário de todos os projetos, inclusive o passado, e entregas já registradas podem passar a corresponder a outro relatório. Combine antes com a equipe. O efeito de cada parâmetro está em [Regras → Ajustes](../regras/ajustes.md).

### Produtos esperados

Em **Ajustes**, o link **Produtos esperados por detalhamento** abre a tela onde se define, para cada detalhamento (TCC, mestrado, pesquisa clínica...), quais produtos científicos se espera do projeto.

1. Escolha o detalhamento.
2. Marque os tipos de produto.
3. Salve.

É só uma sugestão: na aba Acompanhamento dos projetos com aquele detalhamento, aparecem botões para incluir esses produtos como esperados. Nada é criado sozinho.

## O texto do aviso periódico

Não fica em Ajustes, e sim na aba **Avisos** da edição de qualquer projeto. Ver [Alertas, cobranças e avisos → O aviso periódico](alertas-e-avisos.md#o-aviso-periodico).
