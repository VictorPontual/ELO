# Como editar a documentação

Este site é gerado pelo [Zensical](https://zensical.org/) a partir dos arquivos Markdown da pasta `docs/`. A documentação muda junto com o código: um PR que altera o comportamento do sistema também atualiza a página correspondente.

## Onde fica cada coisa

| Arquivo ou pasta | Para quê |
|------------------|----------|
| `docs/` | Páginas do site, uma pasta por seção |
| `docs/decisoes/` | Registros de decisão ([ADRs](../decisoes/index.md)) |
| `zensical.toml` | Nome do site, menu, tema e extensões de Markdown |
| `requirements-docs.txt` | Versões fixadas das ferramentas do site |
| `scripts/verificar_docs.py` | Procura informação que não pode ser publicada |
| `.github/workflows/docs.yml` | Verifica o site nos PRs e publica a partir da `main` |

Nenhum desses arquivos entra na imagem Docker de produção nem no pacote de atualização enviado ao hospital.

## Ver o site localmente

Você precisa de Python 3.11 ou mais novo. Use um ambiente virtual só para a documentação, separado do ambiente do Django.

Na raiz do repositório, na primeira vez:

=== "Windows (PowerShell)"

    ```powershell
    python -m venv .venv-docs
    .venv-docs\Scripts\Activate.ps1
    pip install -r requirements-docs.txt
    ```

=== "Linux e macOS"

    ```bash
    python3 -m venv .venv-docs
    source .venv-docs/bin/activate
    pip install -r requirements-docs.txt
    ```

Depois, sempre que for editar, ative o ambiente e rode:

```bash
zensical serve
```

Abra <http://localhost:8000>. O site é refeito a cada arquivo salvo. Se a porta 8000 já estiver ocupada, por exemplo pelo `runserver` do Django, use outra: `zensical serve -a localhost:8001`.

**Como conferir:** a página inicial abre e uma alteração salva em `docs/index.md` aparece no navegador sem reiniciar o comando.

Para parar, use ++ctrl+c++. Para desfazer a instalação, apague a pasta `.venv-docs`.

## Escrever uma página

1. Crie o arquivo `.md` na pasta da seção, com nome em minúsculas e hífens, por exemplo `docs/operacao/backup.md`.
2. Comece com um título `#` e escreva em português.
3. Inclua a página no `nav` do `zensical.toml`. Uma página fora do `nav` é publicada, mas ninguém a encontra pelo menu.
4. Use links relativos entre arquivos Markdown, como `[Backup](../operacao/backup.md)`. O build confere esses links.

Cada página de procedimento diz **o que fazer**, **como conferir** que deu certo e, quando couber, **como desfazer**.

### Diagramas

Desenhe diagramas em [Mermaid](https://mermaid.js.org/), dentro de um bloco de código `mermaid`. O texto fica versionado e qualquer pessoa consegue editar.

````markdown
```mermaid
flowchart LR
    navegador[Navegador] --> elo[ELO]
    elo --> banco[(PostgreSQL)]
```
````

Resultado:

```mermaid
flowchart LR
    navegador[Navegador] --> elo[ELO]
    elo --> banco[(PostgreSQL)]
```

### Só informação pública

O site e o repositório são públicos. Não escreva senhas, endereços IP, nomes de servidores, contatos, nomes de pessoas ou dados reais. Use valores fictícios:

| Em vez de | Use |
|-----------|-----|
| nome ou domínio de servidor | `elo.hospital.example` |
| endereço IP | `192.0.2.10` (faixa `192.0.2.0/24`) |
| e-mail | `ugpesq@hospital.example` |

Quando faltar uma informação interna, escreva a quem pedir: "pedir à infra do hospital" ou "pedir à UGPesq". O motivo está no [ADR 0001](../decisoes/0001-gerador-zensical.md#informacao-publica).

## Antes de abrir o PR

Com o ambiente `.venv-docs` ativo, na raiz do repositório:

```bash
zensical build --strict
python scripts/verificar_docs.py
```

**Como conferir:**

- o build termina com `No issues found`. Com `--strict`, qualquer link para página ou âncora inexistente interrompe o build;
- o script termina com `Nenhuma informação não pública encontrada.`

Se um comando da página depende do servidor do hospital e você não pôde executá-lo, diga isso na descrição do PR para que a infra confira.

## O que acontece depois

O workflow `.github/workflows/docs.yml` repete essas verificações em todo PR para a `dev` ou a `main` e também confere os links do site já gerado. Se falhar, o PR mostra o erro.

Quando um PR chega à `main`, o mesmo workflow publica o site no GitHub Pages, sem passo manual. A publicação leva alguns minutos e aparece na aba **Actions** do repositório.

## Problemas comuns

`zensical: command not found` ou `O termo 'zensical' não é reconhecido`
:   O ambiente `.venv-docs` não está ativo. Ative-o com o comando de [Ver o site localmente](#ver-o-site-localmente).

`Activate.ps1 não pode ser carregado porque a execução de scripts foi desabilitada`
:   O PowerShell está bloqueando scripts. Rode uma vez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` e tente de novo.

`page does not exist` ou `anchor does not exist` no build
:   Um link aponta para um arquivo ou título que não existe. A mensagem mostra o arquivo e a linha. Âncoras são o título em minúsculas, sem acentos e com hífens: `## Antes de abrir o PR` vira `#antes-de-abrir-o-pr`.

A página nova não aparece no menu
:   Falta incluí-la no `nav` do `zensical.toml`.

## Atualizar o Zensical

1. Num ambiente virtual limpo, instale a versão nova: `pip install -U zensical`.
2. Rode `zensical build --strict` e confira o site com `zensical serve`.
3. Copie a saída de `pip freeze` para o `requirements-docs.txt`, mantendo o comentário do topo.
4. Abra um PR só com essa mudança.

Para desfazer, volte o `requirements-docs.txt` à versão anterior.
