# 0001 · Gerador do site e regra de informação pública

- **Status:** Aceita
- **Data:** 2026-12-21
- **Issue:** [#8](https://github.com/VictorPontual/ELO/issues/8)

## Contexto

O ELO vai passar por várias equipes ao longo do tempo. A documentação estava espalhada pelo repositório e parte dela não correspondia mais ao código. A [issue #7](https://github.com/VictorPontual/ELO/issues/7) pede um site no GitHub Pages, escrito em Markdown no próprio repositório, com busca em português, diagramas em texto e publicação automática.

O gerador precisa durar tanto quanto o projeto. Os critérios foram: situação de manutenção, busca em português, suporte a Mermaid e custo de trocar de ferramenta no futuro.

Além disso, o repositório é público, e o site também será. Era preciso decidir onde ficaria a informação restrita: rede e servidores do hospital, contatos da infra e procedimentos internos.

## Alternativas consideradas

- **MkDocs com o tema Material.** Era a escolha mais comum para documentação em Markdown. O suporte oficial do tema terminou em 05/11/2026 e a equipe que o mantinha passou a desenvolver o Zensical. Começar um projeto de longo prazo numa ferramenta sem suporte seria criar uma migração certa.
- **Sphinx.** Maduro e mantido, mas pensado para documentação de bibliotecas Python. Markdown exige a extensão MyST, Mermaid exige outra extensão, e a configuração em Python é mais trabalhosa para quem só quer escrever uma página.
- **Zensical.** Sucessor do MkDocs Material, feito pela mesma equipe. Usa Markdown com as mesmas extensões (`pymdownx`), tem busca embutida com idioma configurável, desenha Mermaid sem plugin e cria o projeto já com o workflow do GitHub Pages. É uma ferramenta nova (versão 0.1 em dezembro de 2026), o que é o principal risco.
- **Documentação restrita num local interno** (wiki ou pasta da rede do hospital). Exigiria alguém para manter o acesso e a sincronia entre dois lugares, e o conteúdo restrito tenderia a ficar velho.

## Decisão

**Gerador:** Zensical, com a versão fixada em `requirements-docs.txt`.

Um protótipo confirmou antes da escolha:

- busca configurada em português (`language = "pt"`);
- diagrama Mermaid desenhado na página, sem plugin;
- menu com seções e páginas fora do menu;
- `zensical build --strict` falhando com link interno ou âncora quebrados.

### Só informação pública { #informacao-publica }

Não existe local para documentação restrita. O site e o repositório registram **só o que pode ser público**:

- nada de senhas, chaves, endereços IP, nomes de servidores, domínios internos, contatos ou nomes de pessoas;
- nada de dados reais de projetos ou pesquisadores, inclusive em capturas de tela;
- exemplos usam valores fictícios: domínios `.example` e endereços `192.0.2.x`, reservados para documentação;
- quando um passo depende de informação interna, a página diz a quem pedir: à **infra do hospital** (rede, servidor, certificados, AD) ou à **UGPesq** (regras de negócio e dados).

Antes de cada PR de documentação, procure padrões proibidos, como IPs privados e domínios internos. O comando está em [Como editar a documentação](../desenvolvimento/documentacao.md#antes-de-abrir-o-pr).

## Consequências

- O conteúdo é Markdown comum com extensões `pymdownx`. Se o Zensical for abandonado, a troca de gerador fica concentrada em `zensical.toml` e no workflow, sem reescrever as páginas.
- Por ser uma ferramenta nova, atualizações do Zensical podem mudar o comportamento. A versão fica fixada e só sobe num PR que mostre o build `--strict` passando.
- As ferramentas da documentação não entram na imagem de produção nem no pacote de atualização do hospital.
- Sem local restrito, a infra do hospital e a UGPesq continuam sendo a fonte da informação interna. Cada nova equipe precisa saber a quem pedir, e o site precisa dizer isso onde fizer falta.
