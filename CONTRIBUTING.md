# Como contribuir com o ELO

Regras de trabalho para quem altera o código ou a documentação. Para montar o ambiente, comece pelo [roteiro de entrada](https://victorpontual.github.io/ELO/primeiros-passos/).

## Branches

| Branch | Para quê | Recebe merge de |
|---|---|---|
| `dev` | Integração. Todo PR de trabalho vai para cá. | branches de trabalho |
| `main` | O que vai para o servidor do hospital. Um push aqui publica este site. | `dev`, por PR, quando há uma versão para instalar |
| `demo` | Demonstração com dados fictícios, num ambiente separado. | `dev`, quando a demo precisa ser atualizada |

Para cada mudança, crie uma branch a partir da `dev` atualizada, com um prefixo que diga o tipo:

```bash
git switch dev
git pull
git switch -c fix/remocao-por-get
```

Prefixos: `feat/`, `fix/`, `docs/`, `test/`, `refactor/` e `chore/`. Uma branch trata de um assunto. Se aparecer outro, abra outra branch ou uma issue.

## Identidade Git

O repositório é público: o nome e o e-mail de cada commit ficam visíveis. Use a sua conta do GitHub e o e-mail `noreply` dela, que aparece em GitHub › Settings › Emails e termina em `users.noreply.github.com`. Configure os dois só neste repositório:

```bash
git config user.name "Seu nome ou usuário do GitHub"
git config user.email "o e-mail noreply do GitHub"
```

**Como conferir:** antes do primeiro commit, rode `git var GIT_AUTHOR_IDENT`. Deve aparecer o nome e o e-mail acima. Não faça commits com contas de outras pessoas.

## Commits

Mensagem curta, em português, no formato `tipo(escopo): o que muda`:

```text
feat(dashboard): vários indicadores no mesmo gráfico
fix(projetos): fomento sem fonte no próprio pesquisador
docs: tipo de pesquisa com uma opção só
test: endpoints e controle de acesso de todas as rotas
```

- **Tipos:** `feat` (funcionalidade), `fix` (correção), `docs`, `test`, `refactor` (muda o código sem mudar o comportamento), `chore` (ferramentas e configuração) e `merge`.
- **Escopo** (opcional): a app (`contas`, `projetos`, `dashboard`) ou a parte do repositório (`pacote`, `demo`).
- Se precisar explicar o porquê, deixe uma linha em branco e escreva no corpo.
- Nunca faça commit de `.env`, senhas, chaves, dados reais de projetos ou pessoas, nem de endereços internos do hospital.

## Pull requests

1. Rode a suíte de testes e, se mexeu na documentação, o build do site. Ver [Testes](https://victorpontual.github.io/ELO/desenvolvimento/testes/) e [Como editar a documentação](https://victorpontual.github.io/ELO/desenvolvimento/documentacao/).
2. Abra o PR para a `dev` e preencha o modelo: o que muda, como testar e a lista de conferência.
3. Ligue o PR à issue: `Closes #N` quando o PR cumpre todos os critérios dela, ou `Refs #N` quando falta algo que depende de outra pessoa.
4. Espere os workflows ficarem verdes: **Ambiente local** (sobe o ambiente e roda os testes, com e sem Docker) e **Documentação** (site, informação não pública, links e referência gerada).
5. Peça revisão a outra pessoa da equipe. Quem revisa confere a definição de pronto abaixo e testa o que o PR diz em "Como testar".

Para levar a `dev` à `main`, abra um PR da `dev` para a `main` com a lista do que entra na versão. Depois do merge, gere o pacote e siga [Atualização e rollback](https://victorpontual.github.io/ELO/operacao/atualizacao/).

## Definição de pronto

Um PR está pronto para merge quando:

- [ ] faz uma coisa só, descrita no título;
- [ ] tem teste para o comportamento novo ou para o bug corrigido;
- [ ] a suíte passa, sem falha nova (as falhas esperadas são só as dos bugs conhecidos);
- [ ] se mudou um model, tem a migration e ela foi aplicada num banco local;
- [ ] se criou uma rota, ela está no `CATALOGO` dos testes e em `URL_AREA` (ou em `ROTAS_LIVRES`);
- [ ] se criou uma variável de ambiente, ela está no `.env.example`;
- [ ] se mudou um comportamento, a página correspondente do site foi atualizada;
- [ ] se mudou model, rota ou `.env.example`, a referência foi gerada de novo (`python scripts/gerar_referencia_docs.py`);
- [ ] não tem dado real, senha nem endereço interno;
- [ ] os workflows estão verdes e alguém revisou.

## Padrões

Código, interface e testes: [Padrões de código e de interface](https://victorpontual.github.io/ELO/desenvolvimento/padroes/). Passo a passo das mudanças mais comuns: guias de [migration](https://victorpontual.github.io/ELO/desenvolvimento/guias/migration/), [rota](https://victorpontual.github.io/ELO/desenvolvimento/guias/rota/), [indicador](https://victorpontual.github.io/ELO/desenvolvimento/guias/indicador/) e [aviso](https://victorpontual.github.io/ELO/desenvolvimento/guias/aviso/).

## Segurança

Não abra issue pública para uma vulnerabilidade. Use o relato privado do GitHub, na aba **Security** do repositório.
