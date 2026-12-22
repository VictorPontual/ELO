<!-- Gerado por scripts/gerar_referencia_docs.py. Não edite à mão: rode o script (docs/referencia/index.md). -->

# Rotas e permissões

O ELO tem 49 rotas, fora as do admin do Django em `/admin/`. Esta página é gerada a partir de `elo/*/urls.py`, de `contas/acesso.py` e do `CATALOGO` de `elo/tests/apoio.py`.

Toda rota exige uma conta administrativa logada (`is_staff`), menos a de login. O superusuário passa em tudo. Para as outras contas, a coluna "Para abrir" diz o nível exigido num GET e "Para enviar" o nível exigido num POST. O fluxo completo está em [Controle de acesso](../arquitetura/fluxos.md#controle-de-acesso).

A coluna "GET do superusuário" é o que os testes esperam (`tests/test_controle_acesso.py`).

## Todas as rotas

| Caminho | Nome | View | Área | Para abrir | Para enviar | GET do superusuário | Notas |
|---|---|---|---|---|---|---|---|
| `/` | `home` | `elo.urls.home` | — | conta logada | conta logada | 302 (redireciona) | Fora do controle por página de propósito. |
| `/contas/` | `login` | `contas.views.UserLoginView` | — | sem login | sem login | 200 | Fora do controle por página de propósito. |
| `/contas/cadastro/` | `cadastro` | `contas.views.UserCadastroView` | Pesquisadores | Ver e editar | Ver e editar | 200 | — |
| `/contas/pesquisadores/` | `lista_pesquisadores` | `contas.views.lista_pesquisadores` | Pesquisadores | Ver | Ver e editar | 200 | — |
| `/contas/pesquisadores/<int:pk>/editar/` | `editar_pesquisador` | `contas.views.editar_pesquisador` | Pesquisadores | Ver e editar | Ver e editar | 200 | — |
| `/contas/registro-acoes/` | `registro_acoes` | `contas.views.registro_acoes` | Registro de Ações | só superusuário | só superusuário | 200 | Liberar a área na tela Acessos não basta: a view exige superusuário. |
| `/contas/acessos/` | `gerenciar_acessos` | `contas.views.gerenciar_acessos` | — | só superusuário | só superusuário | 200 | — |
| `/contas/logout/` | `logout` | `django.contrib.auth.views.LogoutView` | — | conta logada | conta logada | 405 (só POST) | Fora do controle por página de propósito. |
| `/projetos/` | `lista_projetos` | `projetos.views.lista_projetos` | Projetos | Ver | Ver e editar | 200 | — |
| `/projetos/cadastro/` | `cadastro_projeto` | `projetos.views.cadastro_projeto` | Projetos | Ver e editar | Ver e editar | 200 | — |
| `/projetos/ajustes/` | `ajustes` | `projetos.views.ajustes` | Ajustes | Ver | Ver e editar | 200 | — |
| `/projetos/editar/<str:projeto_id>/demandas/` | `salvar_demandas` | `projetos.views_acompanhamento.salvar_demandas` | Projetos | Ver | Ver e editar | 405 (só POST) | — |
| `/projetos/editar/<str:projeto_id>/produtos/` | `adicionar_produto` | `projetos.views_acompanhamento.adicionar_produto` | Projetos | Ver | Ver e editar | 405 (só POST) | — |
| `/projetos/editar/<str:projeto_id>/produtos/<int:produto_id>/gerado/` | `marcar_produto_gerado` | `projetos.views_acompanhamento.marcar_produto_gerado` | Projetos | Ver | Ver e editar | 405 (só POST) | — |
| `/projetos/editar/<str:projeto_id>/produtos/<int:produto_id>/remover/` | `remover_produto` | `projetos.views_acompanhamento.remover_produto` | Projetos | Ver | Ver e editar | 405 (só POST) | — |
| `/projetos/editar/<str:projeto_id>/lancamentos/` | `adicionar_lancamento` | `projetos.views_acompanhamento.adicionar_lancamento` | Projetos | Ver | Ver e editar | 405 (só POST) | — |
| `/projetos/editar/<str:projeto_id>/lancamentos/<int:lancamento_id>/remover/` | `remover_lancamento` | `projetos.views_acompanhamento.remover_lancamento` | Projetos | Ver | Ver e editar | 405 (só POST) | — |
| `/projetos/editar/<str:projeto_id>/pendencias/` | `abrir_pendencia` | `projetos.views_acompanhamento.abrir_pendencia` | Projetos | Ver | Ver e editar | 405 (só POST) | — |
| `/projetos/editar/<str:projeto_id>/pendencias/<int:pendencia_id>/retorno/` | `fechar_pendencia` | `projetos.views_acompanhamento.fechar_pendencia` | Projetos | Ver | Ver e editar | 405 (só POST) | — |
| `/projetos/ajustes/produtos-esperados/` | `produtos_esperados` | `projetos.views_acompanhamento.produtos_esperados` | Ajustes | Ver | Ver e editar | 200 | — |
| `/projetos/avisos/` | `gerenciar_avisos` | `projetos.views.gerenciar_avisos` | Avisos | Ver | Ver e editar | 200 | — |
| `/projetos/avisos/<int:pk>/editar/` | `editar_aviso` | `projetos.views.editar_aviso` | Avisos | Ver e editar | Ver e editar | 200 | — |
| `/projetos/avisos/<int:pk>/remover/` | `remover_aviso` | `projetos.views.remover_aviso` | Avisos | Ver | Ver e editar | 405 (só POST) | — |
| `/projetos/editar/<str:projeto_id>/` | `editar_projeto` | `projetos.views.editar_projeto` | Projetos | Ver e editar | Ver e editar | 200 | — |
| `/projetos/editar/<str:projeto_id>/adicionar-pesquisador/` | `adicionar_pesquisador` | `projetos.views.adicionar_pesquisador` | Projetos | Ver | Ver e editar | 302 (redireciona) | — |
| `/projetos/editar/<str:projeto_id>/remover-pesquisador/<int:participacao_id>/` | `remover_pesquisador` | `projetos.views.remover_pesquisador` | Projetos | Ver | Ver e editar | apaga (ver nota) | Bug conhecido: hoje também apaga num GET, até para quem só tem "ver". |
| `/projetos/editar/<str:projeto_id>/adicionar-unidade/` | `adicionar_unidade` | `projetos.views.adicionar_unidade` | Projetos | Ver | Ver e editar | 302 (redireciona) | — |
| `/projetos/editar/<str:projeto_id>/remover-unidade/<int:envolve_id>/` | `remover_unidade` | `projetos.views.remover_unidade` | Projetos | Ver | Ver e editar | apaga (ver nota) | Bug conhecido: hoje também apaga num GET, até para quem só tem "ver". |
| `/projetos/editar/<str:projeto_id>/adicionar-hospital/` | `adicionar_hospital` | `projetos.views.adicionar_hospital` | Projetos | Ver | Ver e editar | 302 (redireciona) | — |
| `/projetos/editar/<str:projeto_id>/remover-hospital/<int:parceria_id>/` | `remover_hospital` | `projetos.views.remover_hospital` | Projetos | Ver | Ver e editar | apaga (ver nota) | Bug conhecido: hoje também apaga num GET, até para quem só tem "ver". |
| `/projetos/editar/<str:projeto_id>/avisos/salvar/` | `salvar_config_aviso` | `projetos.views.salvar_config_aviso` | Projetos | Ver | Ver e editar | 302 (redireciona) | — |
| `/projetos/editar/<str:projeto_id>/relatorios/entrega/` | `registrar_entrega_relatorio` | `projetos.views.registrar_entrega_relatorio` | Projetos | Ver | Ver e editar | 405 (só POST) | — |
| `/projetos/editar/<str:projeto_id>/relatorios/entrega/<int:entrega_id>/remover/` | `remover_entrega_relatorio` | `projetos.views.remover_entrega_relatorio` | Projetos | Ver | Ver e editar | 405 (só POST) | — |
| `/projetos/alertas/<str:projeto_id>/cobrar/<str:tipo>/` | `enviar_cobranca_alerta` | `projetos.views.enviar_cobranca_alerta` | Projetos | Ver e editar | Ver e editar | 405 (só POST) | — |
| `/projetos/projeto/<str:projeto_id>/reenviar-nis/` | `reenviar_nis` | `projetos.views.reenviar_nis` | Projetos | Ver e editar | Ver e editar | 405 (só POST) | — |
| `/projetos/ajax/criar-unidade/` | `criar_unidade_ajax` | `projetos.views.criar_unidade_ajax` | Projetos | Ver | Ver e editar | 405 (só POST) | AJAX: POST com `X-Requested-With`, responde JSON. |
| `/projetos/ajax/criar-hospital/` | `criar_hospital_ajax` | `projetos.views.criar_hospital_ajax` | Projetos | Ver | Ver e editar | 405 (só POST) | AJAX: POST com `X-Requested-With`, responde JSON. |
| `/projetos/ajax/criar-opcao-metodologia/<str:lista>/` | `criar_opcao_metodologia_ajax` | `projetos.views.criar_opcao_metodologia_ajax` | Projetos | Ver | Ver e editar | 405 (só POST) | AJAX: POST com `X-Requested-With`, responde JSON. |
| `/projetos/ajax/criar-sub-tipo-pesquisa/` | `criar_sub_tipo_pesquisa_ajax` | `projetos.views.criar_sub_tipo_pesquisa_ajax` | Projetos | Ver | Ver e editar | 405 (só POST) | AJAX: POST com `X-Requested-With`, responde JSON. |
| `/projetos/ajax/criar-linha-pesquisa/` | `criar_linha_pesquisa_ajax` | `projetos.views.criar_linha_pesquisa_ajax` | Projetos | Ver | Ver e editar | 405 (só POST) | AJAX: POST com `X-Requested-With`, responde JSON. |
| `/projetos/ajax/criar-especialidade/` | `criar_especialidade_ajax` | `projetos.views.criar_especialidade_ajax` | Projetos | Ver | Ver e editar | 405 (só POST) | AJAX: POST com `X-Requested-With`, responde JSON. |
| `/projetos/ajax/criar-instituicao/` | `criar_instituicao_ajax` | `projetos.views.criar_instituicao_ajax` | Projetos | Ver | Ver e editar | 405 (só POST) | AJAX: POST com `X-Requested-With`, responde JSON. |
| `/projetos/ajax/criar-funcao/` | `criar_funcao_ajax` | `projetos.views.criar_funcao_ajax` | Projetos | Ver | Ver e editar | 405 (só POST) | AJAX: POST com `X-Requested-With`, responde JSON. |
| `/projetos/ajax/criar-provedor-fomento/` | `criar_provedor_fomento_ajax` | `projetos.views.criar_provedor_fomento_ajax` | Projetos | Ver | Ver e editar | 405 (só POST) | AJAX: POST com `X-Requested-With`, responde JSON. |
| `/dashboard/` | `dashboard` | `dashboard.views.dashboard` | Dashboard | Ver | não aceita | 200 | — |
| `/dashboard/mais-indicadores/` | `dashboard_mais` | `dashboard.views.mais_indicadores` | Dashboard | Ver | não aceita | 200 | — |
| `/dashboard/tempo-por-etapa/` | `dashboard_tempo` | `dashboard.views.tempo_por_etapa` | Dashboard | Ver | não aceita | 200 | — |
| `/dashboard/financeiro/` | `dashboard_financeiro` | `dashboard.views.financeiro` | Dashboard | Ver | não aceita | 200 | — |
| `/dashboard/relatorios/` | `dashboard_relatorios` | `dashboard.views.relatorios` | Dashboard | Ver | não aceita | 200 | — |

## Matriz de permissões por área

O superusuário define, na tela **Acessos**, o nível de cada conta em cada área: sem acesso, ver, ou ver e editar. Sem registro, vale "sem acesso". Áreas marcadas como só leitura não aceitam "editar". Uma tela que abre com "ver" continua exigindo "ver e editar" para salvar o formulário dela (POST).

| Área | Só leitura | Página de entrada | Telas que abrem com "ver" | Telas que exigem "ver e editar" | Ações (exigem "ver e editar" no POST) |
|---|---|---|---|---|---|
| Projetos (`projetos`) | não | `lista_projetos` | `lista_projetos` | `cadastro_projeto`, `editar_projeto` | `salvar_demandas`, `adicionar_produto`, `marcar_produto_gerado`, `remover_produto`, `adicionar_lancamento`, `remover_lancamento`, `abrir_pendencia`, `fechar_pendencia`, `adicionar_pesquisador`, `remover_pesquisador`, `adicionar_unidade`, `remover_unidade`, `adicionar_hospital`, `remover_hospital`, `salvar_config_aviso`, `registrar_entrega_relatorio`, `remover_entrega_relatorio`, `enviar_cobranca_alerta`, `reenviar_nis`, `criar_unidade_ajax`, `criar_hospital_ajax`, `criar_opcao_metodologia_ajax`, `criar_sub_tipo_pesquisa_ajax`, `criar_linha_pesquisa_ajax`, `criar_especialidade_ajax`, `criar_instituicao_ajax`, `criar_funcao_ajax`, `criar_provedor_fomento_ajax` |
| Dashboard (`dashboard`) | sim | `dashboard` | `dashboard`, `dashboard_mais`, `dashboard_tempo`, `dashboard_financeiro`, `dashboard_relatorios` | não se aplica | não se aplica |
| Pesquisadores (`pesquisadores`) | não | `lista_pesquisadores` | `lista_pesquisadores` | `cadastro`, `editar_pesquisador` | — |
| Avisos (`avisos`) | não | `gerenciar_avisos` | `gerenciar_avisos` | `editar_aviso` | `remover_aviso` |
| Ajustes (`ajustes`) | não | `ajustes` | `ajustes`, `produtos_esperados` | — | — |
| Registro de Ações (`registro_acoes`) (a view exige superusuário) | sim | `registro_acoes` | `registro_acoes` | não se aplica | não se aplica |

Quem não tem acesso à página pedida vai para a primeira área liberada, na ordem da tabela. Sem nenhuma área liberada, a sessão é encerrada.

**Bug conhecido, remoções por GET:** `remover_pesquisador`, `remover_unidade` e `remover_hospital` não exigem POST. Um GET (abrir o link) também apaga, e o controle de acesso só barra escrita em POST, então até quem só tem "ver" consegue apagar. Os testes `RemocaoPorGetTests` (`tests/test_controle_acesso.py`) descrevem o comportamento certo e estão marcados como falha esperada até a correção.
