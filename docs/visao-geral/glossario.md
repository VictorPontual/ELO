# Glossário

Termos do domínio e do código, em ordem alfabética. Quando o termo tem um nome no código, ele aparece entre parênteses.

Anuência (carta de anuência)
:   Documento em que o hospital autoriza a pesquisa. No ELO, a data dela é a **aprovação institucional** (`data_aprovacao_inst`), que vem antes do parecer do CEP.

Aprovação institucional
:   Ver **anuência**. É a data a partir da qual contam os prazos do CEP e dos relatórios.

ARO e CRO
:   Organizações que intermediam estudos patrocinados. CRO (*Contract Research Organization*) é uma empresa contratada pelo patrocinador. ARO (*Academic Research Organization*) é uma organização acadêmica.

Área
:   Parte do sistema cujo acesso é liberado por conta: Projetos, Dashboard, Pesquisadores, Avisos, Ajustes e Registro de ações. Em cada área a conta tem "sem acesso", "ver" ou "ver e editar". Ver [Rotas e permissões](../referencia/rotas.md#matriz-de-permissoes-por-area).

Aviso periódico
:   Mensagem enviada de tempos em tempos ao pesquisador principal de cada projeto, pelo comando `enviar_avisos`. O texto e o intervalo ficam em `ConfiguracaoAviso`.

CEP
:   Comitê de Ética em Pesquisa. Analisa os projetos com seres humanos. O ELO registra se o parecer foi entregue (ou se não se aplica) e a data dele, e alerta quando passa o prazo.

Classificação institucional
:   Tipo do projeto para a UGPesq: graduação, pós-graduação, pesquisa clínica patrocinada, pesquisa clínica, desenvolvimento tecnológico ou outros. No banco fica em `Projeto.tipo_pesq`. Cada uma tem o seu **detalhamento** (`Projeto.sub_tipo_pesq`). Ver [Listas de domínio](../referencia/listas.md).

Cobrança
:   E-mail enviado pela equipe a partir de um alerta de CEP ou de relatório. O texto padrão fica em **Ajustes** e pode ser editado antes do envio.

Conta administrativa
:   Conta com `is_staff`. Só essas contas entram no ELO. No AD, vem do grupo definido em `LDAP_STAFF_GROUP_DN`.

Detalhamento
:   Ver **classificação institucional**.

Fomento
:   Financiamento do projeto. Um projeto pode ter vários tipos de fomento (`FomentoProjeto`), cada um com a sua fonte (`ProvedorFomento`).

GRU
:   Guia de Recolhimento da União. No financeiro realizado, o valor captado por GRU entra nos recursos captados.

HU e HUB
:   HU é hospital universitário. HUB é o Hospital Universitário de Brasília, para o qual o ELO foi feito. Vários nomes do código (`parceria_HUB_UNB`, `papel_HUB_multi`) vêm daí.

Líder do projeto
:   Pesquisador com a função "Pesquisador principal" na equipe. Recebe os avisos e as cobranças. Sem ele, o sistema usa o primeiro participante.

Multicêntrico
:   Estudo feito em mais de um centro. O ELO registra o papel do HUB (coordenador, coparticipante ou participante) e os hospitais parceiros.

NIS
:   Núcleo de Inovação, ligado à unidade de inovação tecnológica do hospital (UGITS/NIS). Recebe um e-mail quando um projeto com desenvolvimento tecnológico é marcado para avaliação.

Pendência
:   Projeto devolvido ao pesquisador para correção. Enquanto está aberta, o projeto mostra "Aguardando pesquisador", e os dias dela saem do **tempo líquido institucional**.

Prorrogação
:   Mudança do fim da coleta de um projeto. O ELO guarda a data antiga, a nova, quem alterou e o motivo.

Rede HU Brasil
:   Rede dos hospitais universitários federais. A lista dos hospitais vem de `elo/projetos/hospitais_rede.py`.

Relatório parcial, anual e final
:   Relatórios que o pesquisador entrega à UGPesq. Os vencimentos contam a partir da aprovação institucional, em ciclos configurados em **Ajustes**. As regras estão em `elo/projetos/alertas.py`.

Retrato
:   Cópia dos dados do painel num momento (`dashboard.Retrato`). Permite ver os números de antes. Um retrato novo só é gravado quando os dados mudam.

Sessão única
:   Regra de que cada conta tem uma sessão aberta por vez. Entrar em outro dispositivo encerra a sessão anterior.

SIG
:   Sistema institucional em que o pesquisador submete o projeto. O código do projeto no SIG (`sig_id_projeto`) é a chave do projeto no ELO.

Superusuário
:   Conta com acesso total. Libera as áreas das outras contas e vê o registro de ações. No AD, vem do grupo definido em `LDAP_SUPERUSER_GROUP_DN`.

TCLE
:   Termo de Consentimento Livre e Esclarecido, assinado pelo participante da pesquisa.

Tempo líquido institucional
:   Dias úteis da liberação para análise até a aprovação institucional, menos os dias de pendência com o pesquisador nesse intervalo.

UGPesq
:   Unidade de Gestão da Pesquisa do hospital. É quem usa o ELO e quem responde pelas regras de negócio.

Vínculo
:   Relação da pessoa com o hospital (servidor, residente, docente, graduando...). É um dado do pesquisador, não da participação. Alguns vínculos contam como membro do HU. Ver [Listas de domínio](../referencia/listas.md).
