"""Erros do servidor precisam aparecer em `docker compose logs web`.

Sem a configuração de LOGGING do settings.py, com DEBUG=False o Django só
manda o erro 500 por e-mail aos ADMINS (que o ELO não tem) e o traceback se
perde. Ver docs/operacao/logs-e-incidentes.md."""
import logging

from django.test import SimpleTestCase


class LogsTests(SimpleTestCase):
    def test_logger_django_escreve_no_console_sem_depender_do_debug(self):
        handlers = logging.getLogger('django').handlers
        self.assertTrue(handlers)
        for handler in handlers:
            self.assertIsInstance(handler, logging.StreamHandler)
            self.assertEqual(handler.filters, [], 'filtro faria o log depender do DEBUG')

    def test_erro_500_e_registrado_e_404_nao(self):
        logger = logging.getLogger('django.request')
        self.assertTrue(logger.isEnabledFor(logging.ERROR))
        self.assertFalse(logger.isEnabledFor(logging.WARNING))

    def test_erros_do_app_vao_para_o_console(self):
        raiz = logging.getLogger()
        self.assertTrue(any(isinstance(h, logging.StreamHandler) for h in raiz.handlers))
        self.assertTrue(logging.getLogger('projetos.notificacoes').isEnabledFor(logging.WARNING))
