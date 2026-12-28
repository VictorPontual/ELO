# Manual do usuário

Para a equipe da UGPesq que usa o ELO no dia a dia. Cada página é organizada por tarefa: o que fazer, como conferir que deu certo e, quando dá, como desfazer.

As telas das imagens vêm de uma cópia de demonstração, com projetos e pessoas inventados.

!!! note "Em validação"
    Este manual ainda vai ser testado por uma pessoa da UGPesq, que vai fazer as tarefas principais seguindo só estas páginas ([issue #12](https://github.com/VictorPontual/ELO/issues/12)). Se algo aqui não bate com o que você vê na tela, avise quem cuida do ELO.

## Tarefas

| Quero... | Página |
|----------|--------|
| cadastrar, encontrar, editar ou acompanhar um projeto | [Projetos](projetos.md) |
| cadastrar ou corrigir um pesquisador, ou colocá-lo num projeto | [Pesquisadores](pesquisadores.md) |
| registrar ou desfazer a entrega de um relatório | [Relatórios](relatorios.md) |
| cobrar um parecer ou um relatório, ou mudar o aviso periódico | [Alertas, cobranças e avisos](alertas-e-avisos.md) |
| ler os números do painel | [Painel](painel.md) |
| liberar o acesso de alguém, ver quem fez o quê ou mudar um prazo | [Administração](administracao.md) |
| tirar uma dúvida rápida | [Perguntas frequentes](perguntas-frequentes.md) |

As regras por trás das telas (quando um alerta aparece, como cada número é calculado) estão em [Regras de negócio](../regras/index.md).

## Entrar no ELO

![Tela de entrada do ELO](img/login.png)

1. Abra o endereço do ELO no navegador. O endereço não fica neste site: **pedir à UGPesq**.
2. Em **Usuário**, digite o seu login da rede do hospital, o mesmo do computador, sem o domínio.
3. Em **Senha**, a senha da rede.
4. Clique em **Entrar**.

**Como conferir:** a tela da primeira área liberada para você abre, em geral a lista de projetos, e o seu nome aparece no alto, em "Olá, _nome_".

Se não entrar:

| Mensagem | O que fazer |
|----------|-------------|
| "Usuário ou senha incorretos. A senha diferencia maiúsculas de minúsculas." | confira o login e a senha da rede. Se a senha da rede venceu, troque-a no computador antes. Se a senha está certa e a mensagem continua, a sua conta pode não estar no grupo do ELO na rede: peça à infra do hospital |
| "Acesso permitido apenas para contas administrativas." | a sua conta não está no grupo do ELO na rede: peça à infra do hospital |
| nenhuma: a tela de entrada volta, sem aviso ([#26](https://github.com/VictorPontual/ELO/issues/26)) | a conta existe, mas ainda não tem nenhuma área liberada: peça a quem administra o ELO (ver [Acessos](administracao.md#liberar-o-acesso-de-alguem)) |

## Navegar

O menu no alto mostra só as áreas liberadas para você:

| Menu | Para quê |
|------|----------|
| **Projetos** | a lista de projetos, os alertas de CEP e de relatório, o cadastro e a edição dos projetos |
| **Dashboard** | o painel com os indicadores |
| **Pesquisadores** | a lista de pesquisadores, o cadastro e a edição |
| **Avisos** | os tipos de aviso (ver [Alertas, cobranças e avisos](alertas-e-avisos.md#tipos-de-aviso)) |
| **Ajustes** | prazos dos alertas, textos das cobranças e e-mail do Núcleo de Inovação |
| **Registro de Ações** e **Acessos** | só para quem administra o ELO |

Em cada área, você pode ter acesso só para **ver** ou para **ver e editar**. Com "ver", os botões de salvar não funcionam, e algumas telas, como a edição de um projeto, não abrem.

## Sair

Clique em **Sair**, no canto direito do menu.

Cada conta tem uma sessão por vez: se você entrar em outro computador, a sessão do primeiro é encerrada, e lá a próxima página volta para a tela de entrada. Sem clicar em **Sair**, a sessão continua aberta por até duas semanas no mesmo navegador. Num computador compartilhado, sempre saia.
