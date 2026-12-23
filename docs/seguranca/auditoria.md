# Auditoria

O que o ELO registra sobre quem fez o quê, onde ver e o que fica de fora.

## Registros

| Registro | O que guarda | Quem vê | Onde |
|----------|--------------|---------|------|
| Registro de ações | cada gravação feita por uma conta logada | superusuário | menu **Registro de Ações** |
| Histórico do projeto | cada campo alterado num projeto, com valor antigo e novo | quem vê o projeto | aba **Histórico** do projeto |
| Avisos enviados | cada aviso e cobrança, com destino, texto e resultado | quem vê o projeto | aba **Avisos** do projeto |
| Histórico do administrador do Django | cada mudança feita em `/admin/` | superusuário | `/admin/`, **Ações recentes** e o histórico de cada objeto |

## Registro de ações

Gravado pelo `RegistroAcoesMiddleware` (`elo/contas/middleware.py`) para toda requisição POST, PUT, PATCH ou DELETE de uma conta logada que não termina em erro do servidor.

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
| Gravações que deram erro 500 | o registro só guarda o que deu certo |
| Remoções feitas pelo link (GET) | bug conhecido das três rotas de remoção (ver [Segurança e privacidade](index.md#pontos-de-atencao-conhecidos)) |

## Limites

- **IP.** O IP vem do primeiro valor do cabeçalho `X-Forwarded-For`. O Traefik acrescenta o IP real no fim desse cabeçalho, mas o primeiro valor pode ter sido enviado pelo próprio navegador. Use o IP como indício, não como prova. A conta e a hora são confiáveis.
- **Integridade.** Os registros ficam no mesmo banco que o resto. Quem tem acesso direto ao banco consegue alterá-los. Os backups guardam cópias de cada dia.
- **Retenção.** Nada é apagado: o registro cresce sem limite. O prazo está em [Dados pessoais → Retenção](dados-pessoais.md#retencao).
- **Leitura.** A tela de Registro de Ações exige superusuário. O nível "ver" dado a uma conta de equipe nessa área hoje não tem efeito.

## Como usar numa investigação

1. Pergunte à UGPesq qual projeto ou pessoa, e em que período.
2. **Registro de Ações**, filtrando pelo login, mostra o que a conta gravou e quando.
3. A aba **Histórico** do projeto mostra o valor antigo e o novo de cada campo alterado.
4. Os logs do contêiner mostram as páginas abertas no período, se ainda existirem (ver [Logs e incidentes](../operacao/logs-e-incidentes.md#rotacao)).
5. Se é um incidente com dados pessoais, siga [Suspeita de vazamento](../operacao/logs-e-incidentes.md#suspeita-de-vazamento-ou-de-acesso-indevido).
