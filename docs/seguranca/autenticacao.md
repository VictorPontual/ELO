# Autenticação

Como alguém entra no ELO, quanto tempo fica dentro e como tirar o acesso.

O desenho do fluxo está em [Fluxos → Autenticação e sessão única](../arquitetura/fluxos.md#autenticacao-e-sessao-unica).

## Login pelo AD

Com `AUTH_LDAP_SERVER_URI` preenchida no `.env`, o único jeito de entrar é pelo Active Directory:

1. a pessoa digita login e senha do AD na tela do ELO;
2. o ELO procura o login no AD com a conta de serviço (`AUTH_LDAP_BIND_DN`) e confere a senha no próprio AD;
3. no primeiro login, o ELO cria a conta local, sem senha utilizável; a cada login, copia do AD o nome, o sobrenome e o e-mail, e recalcula se a pessoa é de equipe ou superusuário pelos grupos.

O ELO nunca guarda a senha de quem entra pelo AD. Com o AD ligado, o login por senha local é desligado: nem um superusuário criado com `createsuperuser` consegue entrar.

Sem `AUTH_LDAP_SERVER_URI` (ambiente local e demo), vale o login local do Django, com senha guardada no banco em hash.

## Quem pode entrar

Só contas de equipe (`is_staff`) ou superusuário (`is_superuser`). Uma conta comum é recusada na tela de login com "Acesso permitido apenas para contas administrativas".

| Variável | Efeito |
|----------|--------|
| `LDAP_STAFF_GROUP_DN` | quem está nesse grupo do AD vira conta de equipe a cada login; quem sai do grupo perde no login seguinte |
| `LDAP_SUPERUSER_GROUP_DN` | idem, para superusuário |
| `LDAP_REQUIRE_GROUP_DN` | se preenchida, só quem está nesse grupo consegue entrar, mesmo com a senha certa |

Os três exigem `LDAP_GROUP_SEARCH_BASE`. Detalhes em [Variáveis de ambiente](../referencia/variaveis.md).

Ser de equipe não dá acesso a nenhuma tela: o superusuário ainda precisa liberar as áreas, em **Acessos** (ver [Permissões](permissoes.md)). Os pesquisadores cadastrados no ELO também são contas do Django, mas sem senha e sem `is_staff`: não entram.

Há um problema conhecido no primeiro login: se o login do AD de alguém da equipe for igual ao de um pesquisador já cadastrado, o ELO usa a conta do pesquisador ([#37](https://github.com/VictorPontual/ELO/issues/37)).

### O primeiro superusuário

- **Com `LDAP_SUPERUSER_GROUP_DN`:** quem está no grupo vira superusuário ao entrar. É o caminho recomendado, porque o controle fica no AD. Ponha a pessoa também no grupo de `LDAP_STAFF_GROUP_DN`: sem isso ela entra no ELO, mas não no `/admin/`.
- **Sem o grupo:** a pessoa entra uma vez pelo AD, como equipe, e alguém com acesso ao servidor a promove:

    ```bash
    sudo docker compose exec web python manage.py shell -c "from django.contrib.auth.models import User; print(User.objects.filter(username='login.da.pessoa').update(is_superuser=True))"
    ```

    Esperado: `1`. Com `LDAP_SUPERUSER_GROUP_DN` preenchida, essa mudança é desfeita no próximo login de quem não está no grupo.

## Sessão única

Cada conta tem uma sessão por vez. Se a pessoa entra em outro computador ou navegador, a sessão anterior é apagada no momento do novo login: na próxima página que ela abrir lá, volta para a tela de login, sem mensagem. Isso evita que uma conta seja usada por duas pessoas ao mesmo tempo.

## Duração da sessão

O ELO usa o padrão do Django: a sessão dura **duas semanas** desde o login e continua depois de fechar o navegador. Num computador compartilhado, a pessoa precisa clicar em **Sair**.

Encurtar é uma decisão a tomar com a UGPesq e a infra (variáveis `SESSION_COOKIE_AGE` e `SESSION_EXPIRE_AT_BROWSER_CLOSE` do Django, hoje não configuradas no `settings.py`).

As sessões vencidas ficam no banco até a tarefa `clearsessions` rodar (ver [Tarefas agendadas](../operacao/tarefas-agendadas.md)).

## Tirar o acesso de alguém

Tirar a pessoa do grupo do AD impede o próximo login, mas **não** encerra uma sessão já aberta, que continua valendo por até duas semanas. Para cortar na hora:

1. **Conta de equipe:** o superusuário abre **Acessos** e marca "Sem acesso" em todas as áreas da pessoa. Na próxima página que ela abrir, a sessão é encerrada, e ela volta para a tela de login, sem aviso ([#26](https://github.com/VictorPontual/ELO/issues/26)).
2. **Superusuário:** em `/admin/`, **Usuários**, desmarque "Status de superusuário" e "Membro da equipe" da conta. A sessão é encerrada na próxima página, e a pessoa volta para a tela de login, também sem aviso.
3. Em ambos os casos, peça à infra que tire a pessoa dos grupos do ELO no AD. Sem isso, o login seguinte devolve o `is_staff` ou o `is_superuser`.

Desmarcar "Ativo" no `/admin/` não basta com o AD ligado: o ELO não confere esse campo numa sessão já aberta.

**Como conferir:** no **Registro de ações**, a conta não tem nenhuma ação depois da hora do corte.

## Conta de emergência

Para quando o AD está fora do ar por muito tempo e alguém precisa usar o ELO. Exige acesso ao servidor e desliga o login de todos os outros enquanto durar.

1. Na pasta da instalação, guarde uma cópia do `.env` e esvazie `AUTH_LDAP_SERVER_URI`:

    ```bash
    sudo cp .env .env.antes-emergencia
    sudo sed -i 's/^AUTH_LDAP_SERVER_URI=.*/AUTH_LDAP_SERVER_URI=/' .env
    sudo docker compose up -d
    ```

2. Crie a conta, com uma senha forte:

    ```bash
    sudo docker compose exec web python manage.py createsuperuser --username emergencia --email emergencia@hospital.example
    ```

3. Use o ELO com essa conta. As contas do AD não entram enquanto isso: elas não têm senha local.

4. Quando o AD voltar, apague a conta e restaure o `.env`:

    ```bash
    sudo docker compose exec web python manage.py shell -c "from django.contrib.auth.models import User; print(User.objects.filter(username='emergencia').delete())"
    sudo mv .env.antes-emergencia .env
    sudo docker compose up -d
    ```

**Como conferir:** o login pelo AD volta a funcionar, e `emergencia` não entra mais. As ações feitas com a conta continuam no Registro de ações, com o nome `emergencia`.

Não deixe uma conta local criada "por garantia": com o AD ligado ela não entra, e se alguém desligar o AD, ela vira uma porta com senha local.
