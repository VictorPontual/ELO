# Nova instância em outro HU

Como instalar o ELO para outro hospital universitário da rede. Cada hospital tem a sua instalação, com servidor, banco e AD próprios: os dados de um hospital nunca ficam no banco de outro.

!!! warning "Ainda não foi feito"
    Até hoje o ELO só roda num hospital. Esta página descreve o que muda segundo o código atual, mas nenhuma segunda instalação foi feita a partir dela. Quem fizer a primeira, corrija a página no mesmo PR.

## O que é igual e o que muda

| Item | Igual para todos | Muda por hospital |
|------|------------------|-------------------|
| Código | sim, gerado da mesma `main` | — |
| Pacote e atualização | sim, o mesmo `.zip` | a pasta da instalação |
| Banco | — | um PostgreSQL só do hospital |
| `.env` | — | todos os valores: chave, banco, AD, e-mail |
| Endereço do site | — | label `Host(...)` do `docker-compose.yml` |
| Grupos do AD | — | DNs dos grupos de equipe e de superusuário |
| Listas de domínio | as da rede (hospitais da rede, classificação institucional) | as locais (ver abaixo) |
| Textos com o nome do hospital | — | hoje fixos no código (ver abaixo) |

## Limitações atuais

Algumas coisas do hospital atual estão no código. Enquanto não virarem configuração, uma segunda instalação as herda:

- **Nome do hospital na tela de login**: a frase abaixo do logo, em `elo/contas/templates/contas/login.html`.
- **Campo "Parceria HUB/UNB"** do projeto: o campo `parceria_HUB_UNB` marca a integração com a universidade do hospital atual, e o painel o usa no indicador "Integração HU–IES". Em outro hospital, o rótulo precisa mudar para a universidade de lá.
- **Exemplo no cadastro de hospital parceiro**: o texto de exemplo do campo, em `editar_projeto.html`.
- **Listas iniciais locais**: as unidades organizacionais, as fundações de apoio, as instituições proponentes, as especialidades e as linhas de pesquisa vêm de `elo/projetos/forms.py` e são do hospital atual. O sistema cria os valores que faltam sempre que um formulário abre e nunca apaga: um valor apagado no banco volta. Para outro hospital, essas listas precisam sair do código. As listas completas estão em [Listas de domínio](../referencia/listas.md).

Transformar esses pontos em configuração é a [issue #36](https://github.com/VictorPontual/ELO/issues/36), que precisa ser resolvida antes da primeira instalação em outro hospital. Não faça uma cópia do repositório por hospital: as correções deixariam de chegar a todos.

## Passo a passo

1. **Combine com o novo hospital** quem faz cada papel de [Quem faz o quê](index.md#quem-faz-o-que): a infra de lá aplica o pacote e cuida do banco, e a unidade de pesquisa de lá faz o papel da UGPesq.

2. **Peça à infra de lá** os itens de [Instalação → O que pedir à infra antes](instalacao.md#o-que-pedir-a-infra-antes), incluindo os grupos do AD de lá para `LDAP_STAFF_GROUP_DN` e `LDAP_SUPERUSER_GROUP_DN`.

3. **Ajuste o endereço** no `docker-compose.yml` da instalação nova, depois de copiar o pacote para o servidor. Dois labels citam o roteador do Traefik:

    ```yaml
    - "traefik.http.routers.elo.rule=Host(`elo.hospital.example`)"
    - "traefik.http.routers.elo.middlewares=public-chain@file"
    ```

    O nome do middleware (`public-chain@file`) é da infra do hospital atual: **pedir à infra de lá** o equivalente, ou retirar a linha. No `docker-compose.yml` do repositório, o label do middleware aponta hoje para um roteador com outro nome, e não para o `elo` ([issue #35](https://github.com/VictorPontual/ELO/issues/35)); confira o seu antes de copiar.

    Como esse arquivo vem no pacote, a mudança se perde na próxima atualização. Para mantê-la, coloque os labels num `docker-compose.override.yml` na pasta da instalação. O `atualizar.sh` preserva esse arquivo.

4. **Siga a [Instalação no servidor](instalacao.md)** do passo 2 em diante, com o `.env` de lá. Gere uma `DJANGO_SECRET_KEY` nova: nunca reaproveite a de outro hospital.

5. **Agende as tarefas** como em [Tarefas agendadas](tarefas-agendadas.md) e combine o backup como em [Backup e restauração](backup.md).

6. **Carga de dados antigos** (opcional): se o hospital tem uma planilha de projetos, adapte a [Carga da planilha](carga-planilha.md). Os scripts de `importacao/` foram escritos para a planilha do hospital atual; as colunas e as regras de limpeza vão precisar de ajuste.

7. **Dê acesso à equipe**: o superusuário entra e libera as áreas de cada pessoa em **Gerenciar acessos** (ver [Permissões](../seguranca/permissoes.md)).

**Como conferir:** a [validação da instalação](instalacao.md#validacao) passa, uma pessoa da unidade de pesquisa de lá entra pelo AD de lá e não vê nenhum projeto do outro hospital.

## Atualizar várias instâncias

Cada hospital recebe o mesmo pacote e aplica com o mesmo `atualizar.sh`. Combine a ordem: primeiro um hospital, e os outros depois de alguns dias sem problema. O backup antes da atualização vale para cada banco separadamente.
