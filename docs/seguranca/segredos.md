# Segredos

Onde ficam as senhas e chaves do ELO, quem pode ver e como trocá-las.

## Quais são

| Segredo | Para quê | Onde |
|---------|----------|------|
| `DJANGO_SECRET_KEY` | assina as sessões e os tokens de formulário | `.env` |
| `DB_PASSWORD` | o ELO entrar no PostgreSQL | `.env` |
| `AUTH_LDAP_BIND_PASSWORD` | a conta de serviço buscar usuários no AD | `.env` |
| `EMAIL_HOST_PASSWORD` | mandar e-mail pelo servidor do hospital | `.env` |
| Chave do CallMeBot de cada pesquisador | mandar WhatsApp para aquele celular | banco, cadastro do pesquisador |

## Onde ficam e onde não podem ficar

O `.env` fica só na pasta da instalação, no servidor:

- legível só pelo administrador: `sudo chmod 600 .env` (ver [Instalação](../operacao/instalacao.md#2-criar-o-env));
- fora do repositório: o `.gitignore` ignora `.env`;
- fora do pacote: o `gerar_pacote.ps1` só leva arquivos versionados e se recusa a gerar um zip com `.env`; o `atualizar.sh` se recusa a aplicar um pacote que tenha um;
- fora da imagem Docker: o `.dockerignore` exclui `.env`. O Docker passa as variáveis ao contêiner na hora de criá-lo.

Quem pode rodar `docker` no servidor consegue ler essas variáveis (`docker inspect`). Na prática, acesso ao Docker do servidor é acesso a todos os segredos.

Nunca mande o `.env` por e-mail ou chat, nem cole valores numa issue ou num PR. Use a via que a infra indicar.

## Quando trocar

- quando sai da equipe alguém que viu o `.env`;
- quando há suspeita de vazamento (ver [Logs e incidentes](../operacao/logs-e-incidentes.md#suspeita-de-vazamento-ou-de-acesso-indevido));
- quando o valor foi para o Git, mesmo que apagado depois: o histórico guarda;
- na periodicidade da política de senhas do hospital, para as senhas de serviço.

## Como trocar

Todas seguem o mesmo fim: editar o `.env` e **recriar** o contêiner. `docker compose restart` não relê o `.env`.

```bash
sudo nano .env
sudo docker compose up -d
```

**Como conferir:** `sudo docker compose ps` mostra o `web` `running`, e a tela de login abre. Para cada segredo, o teste específico está abaixo.

### `DJANGO_SECRET_KEY`

Gere uma chave nova:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(50))"
```

Coloque no `.env` e recrie o contêiner. **Efeito:** todas as sessões abertas deixam de valer e todos precisam entrar de novo. Nada mais muda: o ELO não guarda nada assinado com a chave além das sessões. Avise a UGPesq antes.

### `DB_PASSWORD`

1. Combine a hora com a infra: o ELO fica fora do ar entre os dois passos seguintes.
2. A infra troca a senha do usuário do ELO no PostgreSQL.
3. Coloque a nova no `.env` e recrie o contêiner.

**Como conferir:** `sudo docker compose logs --tail 20 web` sem erro de autenticação no banco, e a lista de projetos abre.

### `AUTH_LDAP_BIND_PASSWORD`

1. A infra troca a senha da conta de serviço no AD.
2. Coloque a nova no `.env` e recrie o contêiner.

Entre os dois passos ninguém consegue entrar. **Como conferir:** uma pessoa entra pelo AD. Se falhar, veja [Instalação → Problemas comuns](../operacao/instalacao.md#problemas-comuns).

### `EMAIL_HOST_PASSWORD`

1. A infra troca a senha da conta de e-mail.
2. Coloque a nova no `.env` e recrie o contêiner.

**Como conferir:**

```bash
sudo docker compose exec web python manage.py sendtestemail endereco@hospital.example
```

Troque pelo seu e-mail. A mensagem de teste do Django precisa chegar.

### Chave do CallMeBot de um pesquisador

A chave é do pesquisador, não do hospital. Se vazou, o pesquisador gera uma nova no CallMeBot e a UGPesq atualiza o cadastro dele em **Pesquisadores**. O ELO não tem como invalidar a chave antiga: isso é com o CallMeBot.
