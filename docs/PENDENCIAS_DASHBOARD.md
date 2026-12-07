# Dashboard: decisões e pendências

Situação em dezembro de 2026, depois da revisão do painel a partir do relatório de análise dos
indicadores. A partir desta versão, o dashboard mostra **apenas dados do banco do ELO**.
Os dados de exemplo foram retirados.

## Regras adotadas

| Tema | Regra |
|---|---|
| Quem registra | Quem registra qualquer informação no ELO é a equipe da UGPesq. O pesquisador não preenche nada. |
| ELO e planilha | O ELO substitui a planilha de controle. |
| Abrangência | Hoje só o HUB usa o ELO. No futuro, cada HU da rede terá a sua própria instância. |
| Colunas novas | Só entram no banco campos que existem nos CSVs da planilha. |
| Aprovação × CEP | A "aprovação institucional" do ELO é a data de anuência, que vem antes da submissão ao CEP. |
| CEP | Só é exigido de pesquisa com seres humanos. Não há cobrança de parecer para projetos com parecer "não se aplica" nem para projetos cuja classificação é só "não envolve seres humanos". Projetos sem classificação continuam sendo cobrados, porque não dá para dispensá-los. |
| Prazo do CEP | O alerta aparece 6 meses depois da aprovação institucional sem parecer. Esse prazo pode ser mudado em Ajustes. |
| Relatórios | A contagem começa na aprovação institucional. Em cada ciclo de 12 meses há um relatório **parcial aos 6 meses** e um **anual aos 12**, enquanto a coleta não termina. O **final** vence 30 dias depois do fim da coleta. O ciclo pode ser mudado em Ajustes. |
| Alerta de relatório | Fica até a UGPesq **registrar a entrega** (no aviso da tela de projetos ou na edição do projeto). Só são cobrados relatórios que vencem a partir da data de corte definida em Ajustes, que por padrão é o dia em que a função entrou no ar, porque as entregas antigas não foram anotadas no ELO. |
| Financeiro | Contrapartida, ressarcimento, custo para o HU e rubrica estão fora do escopo do ELO. |
| Hospitais | Os quadros "por hospital" foram trocados por "hospitais parceiros". |

## O que mudou nos dados

- **Subtipo (nível acadêmico):** a carga passa a preenchê-lo a partir do tipo detalhado da planilha de 2022–2023 (mestrado, doutorado, residência, PROADI-SUS…). São 188 projetos. De 2024 em diante, a planilha só traz o grupo (lato sensu, stricto sensu, graduação), e o painel mostra esses projetos como "(sem detalhe)".
- **Envolve outro HU da Rede Ebserh:** é um campo novo no cadastro, carregado da coluna da planilha de 2024–2026. São 24 projetos com "sim", 401 com "não" e 211 sem informação.
- **Carga em banco existente:** a carga nova só completa esses dois campos quando estão vazios e não altera mais nada. Veja a seção F do RUNBOOK_DEPLOY.md.

## Registro de entrega dos relatórios

- A UGPesq registra a entrega de cada relatório (parcial, anual ou final) com a data em que ele chegou e uma observação opcional, como o nº do SEI. O ELO grava quem registrou e quando.
- O registro pode ser feito no botão **Registrar entrega** do aviso, na tela de projetos, ou na seção **Relatórios** da edição do projeto. Essa seção mostra o calendário completo do projeto e permite desfazer um registro.
- O detalhe do projeto, na tela de projetos, lista os relatórios entregues com as datas.
- A tela Relatórios do painel mostra os vencidos sem entrega e quantas entregas foram no prazo ou com atraso.
- Cada relatório é identificado pelo tipo e pelo ciclo. Se a data de aprovação for corrigida, a entrega continua valendo para o mesmo relatório.

## Quadros retirados do painel

Esses quadros mostravam dados de exemplo porque o dado não existe nem na planilha nem no cadastro. Eles foram retirados e só voltam quando a UGPesq passar a registrar o dado. O código antigo desses quadros, com o desenho dos gráficos, está no commit `71ad196` e pode ser reaproveitado.

| Quadro | O que precisaria existir para voltar |
|---|---|
| Tramitação e devoluções (etapas da análise, tempo em cada unidade) | Registro de cada etapa da análise, com datas e devoluções |
| TCLE | Campo sobre o TCLE no cadastro |
| TRL e propriedade intelectual | Campos de maturidade tecnológica e de PI |
| Centros dos multicêntricos | Lista dos centros participantes. O campo já existe no cadastro, mas está vazio |
| Acesso e dados | Campos de acesso a prontuário, dados e amostras |
| Produtos esperados e gerados | Registro de produtos |
| Prorrogações | Registro de prorrogações |
| Rubrica, custo para o HU, ressarcimento, contrapartida | Fora do escopo, por decisão |

Os quadros **vínculo da equipe**, **nível acadêmico**, **hospitais parceiros** e **papel do HUB** aparecem sozinhos quando houver pelo menos um projeto com o dado preenchido.

## Números com os dados atuais (636 projetos da planilha)

Esses números foram conferidos em 06/12/2026 numa cópia local carregada com a planilha. Eles mudam com o tempo e com o que for registrado.

- **Sem parecer do CEP há mais de 6 meses:** 222 projetos. 169 envolvem seres humanos e 53 não têm classificação, todos de 2022–2023. Ficam fora da cobrança 13 projetos que não envolvem humanos e 6 com parecer "não se aplica".
- **Relatórios vencidos há até 30 dias:** 31, sendo 12 anuais, 12 finais e 7 parciais. Com o registro de entrega, o alerta passa a contar só o que vence depois da data de corte.
- **Relatórios que vencem nos próximos 30, 90 e 180 dias:** 38, 111 e 161.

## Perguntas para o cliente

**Processo e regras**

1. A data de início da coleta na planilha é a prevista pelo pesquisador ou a data em que a coleta começou de fato? Ela é atualizada depois? Em cerca de metade dos projetos, essa data é anterior à aprovação.
2. Um projeto pode ser inativado, arquivado ou cancelado? Isso aparece uma vez na planilha de 2023. Quais situações um projeto pode ter?

**CEP**

3. Os 53 projetos de 2022–2023 sem classificação envolvem seres humanos? É possível informar isso para eles?
4. Há 169 projetos com seres humanos, aprovados entre 2024 e 2026, sem parecer do CEP registrado há mais de 6 meses. São pendências reais ou o parecer chegou e não foi anotado?
5. Quando a coluna "Situação Parecer CEP" está em branco, isso quer dizer "não entregue" ou "não verificado"?

**Dados da planilha**

6. Em 2026, o que significa a coluna "Metodologia: estudo com seres humanos – observacional ou intervencionista", preenchida com sim/não?
7. Uma pesquisadora da Anestesiologia aparece como responsável em 52 projetos, quase todos de residência e em geral sozinha. Ela é a preceptora ou coordenadora da residência e assina pelos residentes? Se sim, dá para informar os residentes de cada projeto?
8. Dá para completar o nível acadêmico exato (iniciação científica, TCC, residência, especialização, mestrado, doutorado, pós-doc) dos projetos de 2024 em diante? A planilha desses anos só traz o grupo.

**Multicêntricos**

9. Nos 24 projetos que "envolvem outro HU da Rede Ebserh", quais são esses hospitais e qual é o papel do HUB em cada um (coordenador, coparticipante ou participante)?

**Rotina da UGPesq no ELO**

10. A UGPesq tem como saber o vínculo de cada pessoa da equipe (servidor Ebserh, docente, residente, pós-graduando, graduando, externo)? Esse dado vem em algum documento da submissão?
11. TCLE, nível de maturidade tecnológica (TRL), propriedade intelectual, produtos esperados e gerados e prorrogações estavam na proposta. Esses indicadores continuam sendo importantes? A UGPesq tem acesso a esses dados para registrá-los?
12. Como os relatórios e os pareceres do CEP chegam hoje à UGPesq: e-mail, SEI, SIG ou outro meio? O ELO deveria registrar a entrega dos relatórios? Para isso, a equipe precisaria anotar cada entrega.
