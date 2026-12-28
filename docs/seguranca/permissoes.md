# Permissões

O que cada conta pode ver e fazer no ELO, e como mudar.

## Perfis

| Perfil | Como se chega a ele | O que pode |
|--------|---------------------|------------|
| Superusuário | grupo `LDAP_SUPERUSER_GROUP_DN` do AD, ou promovido no servidor (ver [Autenticação](autenticacao.md#o-primeiro-superusuario)) | tudo, inclusive **Acessos** e **Registro de ações**; o `/admin/` exige que a conta também seja de equipe |
| Equipe | grupo `LDAP_STAFF_GROUP_DN` do AD | só as áreas que o superusuário liberar, com "ver" ou "editar" |
| Pesquisador | cadastrado no ELO pela UGPesq | não entra no sistema: recebe avisos |

Uma conta de equipe recém-criada não tem nenhuma área: na primeira entrada, ela é desconectada e volta para a tela de login, até o superusuário liberar. O ELO cria o aviso "Sua conta não tem acesso a nenhuma página. Contate o administrador.", mas a tela de login não o mostra ([#26](https://github.com/VictorPontual/ELO/issues/26)).

## Áreas e níveis

O acesso é dado por área, em três níveis:

| Nível | Efeito |
|-------|--------|
| Sem acesso | a área some do menu e as telas dela redirecionam para outra área liberada |
| ver | abre as listas e consultas da área, mas não salva nada; as telas de cadastro e edição, como abrir um projeto ou um pesquisador, exigem "editar" |
| editar | abre e salva |

As áreas, com os nomes da tela de Acessos, são **Projetos**, **Dashboard** (o painel), **Pesquisadores**, **Avisos**, **Ajustes** e **Registro de Ações**. **Dashboard** e **Registro de Ações** são só de leitura: "editar" vira "ver".

A tabela de cada tela com a área e o nível que ela exige, e a matriz por área, são geradas do código (`elo/contas/acesso.py`) e ficam em [Rotas e permissões](../referencia/rotas.md#matriz-de-permissoes-por-area). Como são geradas a cada mudança e conferidas no CI, elas sempre batem com o código.

Telas fora dessa matriz:

- **Acessos** e **Registro de ações** exigem superusuário, qualquer que seja o nível dado (o nível "ver" em Registro de ações hoje não tem efeito: ver [Testes](../desenvolvimento/testes.md));
- a tela de login, o **Sair** e o endereço raiz `/`, que só redireciona, não dependem de área;
- **`/admin/`** é o administrador do Django: só o superusuário tem permissão nos modelos, e a conta precisa ser também de equipe (`is_staff`). Com o AD, são dois grupos separados: quem administra deve estar nos dois.

## Liberar ou mudar o acesso de alguém

Feito pelo superusuário, no ELO:

1. A pessoa entra uma vez pelo AD, para a conta existir. Ela vai ser desconectada, por ainda não ter área.
2. No menu, **Acessos**.
3. Na linha da pessoa, escolha o nível de cada área e clique em **Salvar acessos**.

**Como conferir:** a pessoa entra de novo e vê no menu só as áreas liberadas.

**Para desfazer:** volte o nível para o anterior. A mudança vale na próxima página que a pessoa abrir, sem precisar sair. Para cortar o acesso inteiro, veja [Tirar o acesso de alguém](autenticacao.md#tirar-o-acesso-de-alguem).

Toda gravação na tela de Acessos fica no [Registro de ações](auditoria.md) com a conta de quem gravou.

## Revisão periódica

O ELO não avisa quando alguém muda de setor. Sugestão: a cada semestre, o superusuário confere a tela de Acessos com a UGPesq e tira quem não precisa mais; a infra confere quem está nos grupos do ELO no AD.
