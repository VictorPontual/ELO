"""Envio de avisos periódicos aos líderes dos projetos.

O canal é escolhido de acordo com a preferência de comunicação do pesquisador
(`preferencia_comunicacao_email` e/ou `preferencia_comunicacao_celular`):

- E-mail: usa o backend de e-mail configurado em settings.
- WhatsApp: usa a API gratuita do CallMeBot (https://www.callmebot.com/blog/free-api-whatsapp-messages/).
  Cada pesquisador precisa ter uma `whatsapp_apikey` gerada gratuitamente.

O envio é propositalmente isolado neste módulo: para trocar de provedor de
WhatsApp basta reescrever `enviar_whatsapp`.
"""

import logging
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import urlopen

from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from .models import AvisoEnviado, ConfiguracaoAviso, Participacao

logger = logging.getLogger(__name__)

CALLMEBOT_URL = 'https://api.callmebot.com/whatsapp.php'

FUNCAO_LIDER = 'Pesquisador principal'


def obter_lider(projeto):
    """Retorna o Pesquisador líder do projeto, ou o primeiro participante como fallback."""
    # Lista de projetos: as participações já vieram no prefetch, sem nova consulta.
    if 'participacao_set' in getattr(projeto, '_prefetched_objects_cache', {}):
        participacoes = sorted(projeto.participacao_set.all(), key=lambda p: p.pk)
        participacao = next((p for p in participacoes if p.funcao_id == FUNCAO_LIDER), None)
        if participacao is None and participacoes:
            participacao = participacoes[0]
        return participacao.pesquisador if participacao else None
    participacao = (
        Participacao.objects
        .filter(projeto=projeto, funcao__nome_funcao=FUNCAO_LIDER)
        .select_related('pesquisador__user')
        .first()
    )
    if participacao is None:
        participacao = (
            Participacao.objects
            .filter(projeto=projeto)
            .select_related('pesquisador__user')
            .first()
        )
    return participacao.pesquisador if participacao else None


def renderizar_mensagem(template, pesquisador, projeto):
    """Substitui as variáveis {nome}, {titulo} e {sig_id} no texto do aviso."""
    nome = pesquisador.user.get_full_name() or pesquisador.user.username
    contexto = {
        'nome': nome,
        'titulo': projeto.titulo,
        'sig_id': projeto.sig_id_projeto,
    }

    class _ComPadrao(dict):
        def __missing__(self, key):
            return '{' + key + '}'

    try:
        return template.format_map(_ComPadrao(contexto))
    except (ValueError, IndexError):
        # Texto com chaves malformadas: devolve o template original sem quebrar o envio.
        return template


def enviar_email(pesquisador, assunto, mensagem):
    """Envia o aviso por e-mail. Retorna (sucesso, detalhe)."""
    email = (pesquisador.user.email or '').strip()
    if not email:
        return False, 'Pesquisador sem e-mail cadastrado.'
    try:
        send_mail(
            assunto,
            mensagem,
            getattr(settings, 'DEFAULT_FROM_EMAIL', None),
            [email],
            fail_silently=False,
        )
        return True, f'E-mail enviado para {email}.'
    except Exception as exc:  # noqa: BLE001 - registramos qualquer falha de envio
        logger.exception('Falha ao enviar e-mail de aviso')
        return False, f'Erro ao enviar e-mail: {exc}'


def enviar_whatsapp(pesquisador, mensagem):
    """Envia o aviso por WhatsApp via CallMeBot. Retorna (sucesso, detalhe)."""
    numero = (pesquisador.celular or '').strip()
    apikey = (pesquisador.whatsapp_apikey or '').strip()
    if not numero:
        return False, 'Pesquisador sem celular cadastrado.'
    if not apikey:
        return False, 'Pesquisador sem apikey do WhatsApp (CallMeBot) configurada.'

    numero_limpo = ''.join(ch for ch in numero if ch.isdigit() or ch == '+')
    url = (
        f'{CALLMEBOT_URL}?phone={quote(numero_limpo)}'
        f'&text={quote(mensagem)}&apikey={quote(apikey)}'
    )
    try:
        with urlopen(url, timeout=20) as resposta:
            corpo = resposta.read().decode('utf-8', errors='ignore')
        return True, f'WhatsApp enviado para {numero_limpo}. Resposta: {corpo[:200]}'
    except URLError as exc:
        logger.exception('Falha ao enviar WhatsApp de aviso')
        return False, f'Erro ao enviar WhatsApp: {exc}'


def _registrar(projeto, pesquisador, canal, destino, assunto, mensagem, sucesso, detalhe):
    return AvisoEnviado.objects.create(
        projeto=projeto,
        pesquisador=pesquisador,
        canal=canal,
        destino=destino,
        assunto=assunto,
        mensagem=mensagem,
        sucesso=sucesso,
        detalhe=detalhe,
    )


def renderizar_mensagem_alerta(template, pesquisador, projeto, config):
    """Renderiza a mensagem de um alerta (CEP/relatório) com suas variáveis."""
    from .alertas import relatorio_cobrado

    nome = pesquisador.user.get_full_name() or pesquisador.user.username
    relatorio = relatorio_cobrado(projeto, config, timezone.localdate())
    contexto = {
        'nome': nome,
        'titulo': projeto.titulo,
        'sig_id': projeto.sig_id_projeto,
        'data_aprovacao': projeto.data_aprovacao_inst.strftime('%d/%m/%Y') if projeto.data_aprovacao_inst else '-',
        'data_parecer_cep': projeto.data_parecer_cep.strftime('%d/%m/%Y') if projeto.data_parecer_cep else '-',
        'prazo_cep': config.prazo_cep_meses,
        'prazo_relatorio': config.prazo_relatorio_meses,
        'tipo_relatorio': relatorio['tipo'].lower() if relatorio else '-',
        'vencimento_relatorio': relatorio['prazo'].strftime('%d/%m/%Y') if relatorio else '-',
    }

    class _ComPadrao(dict):
        def __missing__(self, key):
            return '{' + key + '}'

    try:
        return template.format_map(_ComPadrao(contexto))
    except (ValueError, IndexError):
        return template


def montar_cobranca_email(projeto, tipo, config=None):
    """Monta (sem enviar) a cobrança de um alerta.

    Retorna (pesquisador, assunto, mensagem). `pesquisador` é None quando não há
    líder no projeto; nesse caso assunto/mensagem vêm vazios. Usado para
    pré-visualizar o e-mail antes do envio."""
    from .models import ConfiguracaoAlertas

    if config is None:
        config = ConfiguracaoAlertas.carregar()

    pesquisador = obter_lider(projeto)
    if pesquisador is None:
        return None, '', ''

    if tipo == 'cep':
        assunto = config.assunto_cep
        template = config.mensagem_cep
    elif tipo == 'relatorio':
        assunto = config.assunto_relatorio
        template = config.mensagem_relatorio
    else:
        return pesquisador, '', ''

    mensagem = renderizar_mensagem_alerta(template, pesquisador, projeto, config)
    return pesquisador, assunto, mensagem


def enviar_cobranca_email(projeto, tipo, config=None, assunto=None, mensagem=None):
    """Envia por e-mail a cobrança de um alerta (CEP ou relatório) ao pesquisador
    principal. Retorna (sucesso, detalhe).

    Se `assunto`/`mensagem` forem informados (ex.: editados pelo usuário no
    popup), usa-os; caso contrário gera o texto padrão da configuração."""
    if config is None:
        from .models import ConfiguracaoAlertas
        config = ConfiguracaoAlertas.carregar()

    pesquisador, assunto_padrao, mensagem_padrao = montar_cobranca_email(projeto, tipo, config)
    if pesquisador is None:
        return False, 'Projeto sem pesquisador principal associado.'
    if tipo not in ('cep', 'relatorio'):
        return False, 'Tipo de alerta inválido.'

    assunto_final = assunto if assunto else assunto_padrao
    mensagem_final = mensagem if mensagem else mensagem_padrao

    sucesso, detalhe = enviar_email(pesquisador, assunto_final, mensagem_final)
    _registrar(
        projeto, pesquisador, 'email',
        (pesquisador.user.email or '').strip(),
        assunto_final, mensagem_final, sucesso, detalhe,
    )
    return sucesso, detalhe


def enviar_aviso_para_lider(projeto, config=None):
    """Envia o aviso ao líder do projeto pelos canais que ele prefere.

    Cria um registro `AvisoEnviado` para cada canal utilizado. Retorna a lista
    de registros criados (vazia quando não há líder ou preferência definida).
    """
    if config is None:
        config = ConfiguracaoAviso.carregar()

    pesquisador = obter_lider(projeto)
    if pesquisador is None:
        return []

    mensagem = renderizar_mensagem(config.mensagem, pesquisador, projeto)
    registros = []

    if pesquisador.preferencia_comunicacao_email:
        sucesso, detalhe = enviar_email(pesquisador, config.assunto, mensagem)
        registros.append(_registrar(
            projeto, pesquisador, 'email',
            (pesquisador.user.email or '').strip(),
            config.assunto, mensagem, sucesso, detalhe,
        ))

    if pesquisador.preferencia_comunicacao_celular:
        sucesso, detalhe = enviar_whatsapp(pesquisador, mensagem)
        registros.append(_registrar(
            projeto, pesquisador, 'whatsapp',
            (pesquisador.celular or '').strip(),
            config.assunto, mensagem, sucesso, detalhe,
        ))

    return registros


# --- Aviso ao Núcleo de Inovação (UGITS/NIS) -----------------------------------

def _natureza_dt(projeto):
    from .models import DelineamentoMetodologico
    met = DelineamentoMetodologico.objects.filter(projeto=projeto).first()
    if met and met.natureza_desenvolvimento:
        return met.get_natureza_desenvolvimento_display()
    return '-'


def _texto_aviso_nis(projeto):
    lider = obter_lider(projeto)
    if lider:
        nome_lider = lider.user.get_full_name() or lider.user.username
        email_lider = lider.user.email or '-'
    else:
        nome_lider, email_lider = '-', '-'
    data_sig = projeto.data_ent_sig.strftime('%d/%m/%Y') if projeto.data_ent_sig else '-'
    linhas = [
        'Projeto com desenvolvimento tecnológico enviado para avaliação do NIS.',
        '',
        f'SIG: {projeto.sig_id_projeto}',
        f'Título: {projeto.titulo}',
        f'Apelido: {projeto.apelido or "-"}',
        f'Classificação institucional: {projeto.tipo_pesq or "-"}',
        f'Pesquisador principal: {nome_lider}',
        f'E-mail do pesquisador principal: {email_lider}',
        f'Desenvolvimento tecnológico: {projeto.get_desenvolvimento_tecnologico_display() or "-"}',
        f'Natureza do desenvolvimento tecnológico: {_natureza_dt(projeto)}',
        f'Data de entrada no SIG: {data_sig}',
    ]
    return f'ELO: projeto {projeto.sig_id_projeto} para avaliação do NIS', '\n'.join(linhas)


def enviar_aviso_nis(projeto, usuario=None):
    """Envia o aviso ao NIS e grava nis_enviado_em. Retorna (sucesso, detalhe)."""
    from django.utils import timezone

    from .models import ConfiguracaoAlertas

    destino = (ConfiguracaoAlertas.carregar().email_nis or '').strip()
    if not destino:
        return False, 'E-mail do NIS não configurado em Ajustes; o aviso não foi enviado.'
    assunto, mensagem = _texto_aviso_nis(projeto)
    try:
        send_mail(assunto, mensagem, getattr(settings, 'DEFAULT_FROM_EMAIL', None),
                  [destino], fail_silently=False)
    except Exception as exc:  # noqa: BLE001 - qualquer falha de envio vira aviso na tela
        logger.exception('Falha ao enviar o aviso ao NIS')
        return False, f'Erro ao enviar o aviso ao NIS: {exc}'
    reenvio = projeto.nis_enviado_em is not None
    projeto.nis_enviado_em = timezone.now()
    projeto.save(update_fields=['nis_enviado_em'])
    from . import historico
    historico.registrar(projeto, 'nis', usuario=usuario,
                        descricao=f'Aviso {"reenviado" if reenvio else "enviado"} ao NIS ({destino}).')
    return True, f'Aviso enviado ao NIS ({destino}).'


def notificar_nis_se_preciso(projeto, usuario=None):
    """Envia o aviso uma única vez, quando o projeto está marcado para o NIS.
    Retorna (sucesso, detalhe) ou None se não havia nada a enviar."""
    if projeto.enviar_nis != 'sim' or projeto.nis_enviado_em:
        return None
    if projeto.desenvolvimento_tecnologico not in projeto.DT_COM_NIS:
        return None
    return enviar_aviso_nis(projeto, usuario=usuario)
