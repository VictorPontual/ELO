# Auditoria

O que o ELO registra sobre quem fez o quê, onde ver e o que fica de fora.

## Registros

| Registro | O que guarda | Quem vê | Onde |
|----------|--------------|---------|------|
| Registro de ações | cada tentativa de gravação de uma conta logada, e cada login | superusuário | menu **Registro de Ações** |
| Histórico do projeto | cada campo alterado num projeto, com valor antigo e novo | quem tem "editar" em Projetos | aba **Histórico** do projeto |
| Avisos enviados | cada aviso e cobrança, com destino, texto e resultado | quem tem "editar" em Projetos | aba **Avisos** do projeto |
| Histórico do administrador do Django | cada mudança feita em `/admin/` | superusuário | `/admin/`, **Ações recentes** e o histórico de cada objeto |

## Registro de ações

Gravado pelo `RegistroAcoesMiddleware` (`elo/contas/middleware.py`) para toda requisição POST, PUT, PATCH ou DELETE de uma conta logada que não termina em erro do servidor. O login com sucesso também entra, como "Efetuou login".

A linha é gravada mesmo quando a gravação não aconteceu: um pedido negado por falta de permissão, um formulário com erro ou uma falha de CSRF também aparecem, por exemplo, como "Editou um projeto". A linha mostra que a conta tentou; para saber se algo mudou, confira a aba **Histórico** do projeto.

| Campo | Conteúdo |
|-------|----------|
| Conta | a conta e o login; o login continua no registro se a conta for apagada |
| Ação | um texto legível, como "Editou um projeto", ou o nome da rota quando não há texto |
| Método e caminho | por exemplo `POST /projetos/editar/.../` |
| IP | ver [Limites](#limites) |
| Data e hora | do servidor, mostrada no horário de Brasília |

A tela mostra os 500 registros mais recentes e filtra por login. Não há exportação: para um período maior, peça uma consulta ao banco à infra.

### O que não entra

| Fica de fora | Por quê |
|--------------|---------|
| Páginas só abertas (GET) | o registro é só de gravação |
| Saída (logout) | quando o registro é gravado, a conta já saiu |
| Tentativas de login que falham | não há conta logada |
| Gravações que deram erro 500 | o registro ignora respostas de erro do servidor |
| Remoções feitas pelo link (GET) | bug conhecido das três rotas de remoção (ver [Segurança e privacidade](index.md#pontos-de-atencao-conhecidos)) |

## Limites

- **IP.** O IP vem do primeiro valor do cabeçalho `X-Forwarded-For`. Se o Traefik repassa ou descarta um `X-Forwarded-For` vindo do navegador depende da configuração dele (pergunte à infra do hospital). Quando repassa, o primeiro valor pode ter sido escrito pelo próprio navegador. Use o IP como indício, não como prova. A conta e a hora são confiáveis.
- **Integridade.** Os registros ficam no mesmo banco que o resto. Quem tem acesso direto ao banco consegue alterá-los. Os backups guardam cópias de cada dia.
- **Retenção.** Nada é apagado: o registro cresce sem limite. O prazo está em [Dados pessoais → Retenção](dados-pessoais.md#retencao).
- **Leitura.** A tela de Registro de Ações exige superusuário. O nível "ver" dado a uma conta de equipe nessa área hoje não tem efeito.

## Como usar numa investigação

1. Pergunte à UGPesq qual projeto ou pessoa, e em que período.
2. **Registro de Ações**, filtrando pelo login, mostra quando a conta entrou e o que tentou gravar.
3. A aba **Histórico** do projeto mostra o valor antigo e o novo de cada campo alterado.
4. Os logs do contêiner mostram as páginas abertas no período, se ainda existirem (ver [Logs e incidentes](../operacao/logs-e-incidentes.md#rotacao)).
5. Se é um incidente com dados pessoais, siga [Suspeita de vazamento](../operacao/logs-e-incidentes.md#suspeita-de-vazamento-ou-de-acesso-indevido).
