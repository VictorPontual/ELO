# Criar um tipo de aviso

"Aviso" no ELO pode ser duas coisas. Veja qual é a sua antes de começar:

- **Um texto cadastrado na tela Avisos** (model `TipoAviso`). Não precisa de código: veja a primeira seção.
- **Um envio automático novo**, como a cobrança de CEP ou o aviso ao NIS: uma regra que decide quando mandar, para quem e por qual canal. Precisa de código: veja a segunda seção.

Como os avisos existentes funcionam: [Fluxos › Avisos](../../arquitetura/fluxos.md#avisos).

## Texto na tela Avisos

Quem tem "ver e editar" na área Avisos cadastra, em **Avisos**, um tipo com nome, assunto e mensagem. A mensagem aceita `{nome}`, `{titulo}` e `{sig_id}`.

!!! warning "Hoje nenhum envio usa esses textos"
    O cadastro existe, mas nem o comando `enviar_avisos` nem as cobranças leem o `TipoAviso`. Para que um tipo cadastrado seja enviado, é preciso escrever o envio, como na seção abaixo, lendo o texto de `TipoAviso` em vez de `ConfiguracaoAlertas`. Antes, confirme com a **UGPesq** como o envio deve ser escolhido (por projeto, por data, manual): a decisão está na [issue #40](https://github.com/VictorPontual/ELO/issues/40).

## Envio automático novo

O exemplo é fictício: avisar o líder do projeto por e-mail quando a coleta termina em 30 dias. Os comandos rodam na pasta `elo/` com `DJANGO_SETTINGS_MODULE=elo.settings_localtest`, como em [Testes](../testes.md#como-rodar).

### 1. Decida as quatro coisas

| Pergunta | No exemplo | Onde fica |
|---|---|---|
| Quando enviar? | fim da coleta em 30 dias | uma função de regra, testável sem banco |
| Para quem? | líder do projeto | `obter_lider(projeto)` em `projetos/notificacoes.py` |
| Por qual canal? | e-mail | `enviar_email` e, se fizer sentido, `enviar_whatsapp` |
| Quem dispara? | o agendador, uma vez por dia | um comando de `manage.py`, ou um botão (view com `@require_POST`) |

Leve a regra à **UGPesq** antes de escrever: o prazo, o texto e quem recebe são decisão dela.

### 2. Texto e configuração

Textos que a equipe pode querer mudar ficam no banco, editáveis em **Ajustes**, e não no código. Acrescente os campos a `ConfiguracaoAlertas` em `elo/projetos/models.py`, com o texto padrão numa constante, e crie a migration ([guia](migration.md)):

```python
ASSUNTO_FIM_COLETA_PADRAO = 'A coleta do seu projeto termina em breve'

fim_coleta_ativo = models.BooleanField(default=False, verbose_name='Aviso de fim da coleta ativo')
assunto_fim_coleta = models.CharField(max_length=255, default=ASSUNTO_FIM_COLETA_PADRAO)
mensagem_fim_coleta = models.TextField(default='Olá {nome}, a coleta de "{titulo}" termina em 30 dias.')
```

Comece com o aviso **desligado** (`default=False`): ele só passa a sair quando a equipe ligar em Ajustes. Inclua os campos no formulário de Ajustes (`ConfiguracaoAlertasForm`, em `elo/projetos/forms.py`).

### 3. O envio

Em `elo/projetos/notificacoes.py`, reaproveite as peças que já existem: `obter_lider`, `renderizar_mensagem` (troca `{nome}`, `{titulo}` e `{sig_id}`), `enviar_email` e `_registrar`, que grava o `AvisoEnviado`.

```python
def enviar_aviso_fim_coleta(projeto, config):
    """Avisa o líder de que a coleta termina em breve. Retorna (sucesso, detalhe)."""
    pesquisador = obter_lider(projeto)
    if pesquisador is None:
        return False, 'Projeto sem pesquisador principal associado.'
    mensagem = renderizar_mensagem(config.mensagem_fim_coleta, pesquisador, projeto)
    sucesso, detalhe = enviar_email(pesquisador, config.assunto_fim_coleta, mensagem)
    _registrar(projeto, pesquisador, 'email', (pesquisador.user.email or '').strip(),
               config.assunto_fim_coleta, mensagem, sucesso, detalhe)
    return sucesso, detalhe
```

- Todo envio a pesquisador fica em `AvisoEnviado`, com sucesso ou falha. É assim que o comando sabe o que já foi enviado.
- Uma falha de envio vira `(False, detalhe)` e nunca derruba o resto. Trate as exceções do canal. O bug do WhatsApp em [Testes](../testes.md#bugs-encontrados) mostra o que acontece quando uma escapa.
- Não envie duas vezes a mesma coisa: confira o último `AvisoEnviado` do projeto, como faz `enviar_avisos`, ou grave a data do envio no projeto, como faz o aviso ao NIS (`nis_enviado_em`).
- Texto com variável nova: monte o contexto como em `renderizar_mensagem_alerta`, com a classe que deixa variáveis desconhecidas como estão.

### 4. O disparo

Para um envio periódico, crie um comando em `elo/projetos/management/commands/`, seguindo `enviar_avisos.py`: leia a configuração, saia sem fazer nada se ela estiver desligada, ofereça `--projeto` para testar com um projeto só, e escreva no fim os totais de sucesso e falha. Diga no PR que a **infra do hospital** precisa agendar o comando no servidor.

Para um envio por botão, crie a rota com `@require_POST` seguindo o [guia de rota](rota.md), e mostre o resultado com `messages.success` ou `messages.error`.

### 5. Testes

Nenhum teste pode enviar de verdade. O Django troca o e-mail pela caixa `mail.outbox` nos testes, e o WhatsApp é substituído com `mock.patch('projetos.notificacoes.urlopen')`. A classe `NotificacoesBase`, em `elo/tests/projetos/test_unitarios.py`, já monta um projeto com líder:

```python
class AvisoFimColetaTests(NotificacoesBase):
    def test_envia_ao_lider_e_registra(self):
        from django.core import mail

        from projetos.models import AvisoEnviado, ConfiguracaoAlertas
        from projetos.notificacoes import enviar_aviso_fim_coleta

        sucesso, _ = enviar_aviso_fim_coleta(self.projeto, ConfiguracaoAlertas.carregar())
        self.assertTrue(sucesso)
        self.assertEqual(mail.outbox[0].to, ['lider@exemplo.org'])
        self.assertIn('Estudo N', mail.outbox[0].body)
        self.assertTrue(AvisoEnviado.objects.filter(projeto=self.projeto, sucesso=True).exists())
```

Teste também: projeto sem líder, líder sem e-mail, falha do servidor de e-mail (`mock.patch('projetos.notificacoes.send_mail', side_effect=OSError(...))`), aviso desligado e o não reenvio.

```bash
python manage.py test tests.projetos
```

### 6. Documentação

Acrescente a mensagem nova à tabela de [Fluxos › Avisos](../../arquitetura/fluxos.md#avisos) e descreva a regra em Regras de negócio. Se o comando precisa ser agendado, inclua-o na página de operação das tarefas agendadas.

**Como conferir:** sem `EMAIL_HOST` no `.env` local, o e-mail aparece no log do contêiner (`docker compose -f docker-compose.dev.yml logs web`) ou no terminal do `runserver`, e o envio aparece no admin do Django em **Avisos enviados**.

**Para desfazer:** desligue o aviso em Ajustes. Isso para os envios sem precisar de uma versão nova.
