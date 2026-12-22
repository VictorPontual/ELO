"""O .env.example da raiz lista exatamente as variáveis que o sistema lê.

Fontes conferidas: os os.environ.get(...) de elo/elo/settings.py e as variáveis
${VAR} do docker-compose.yml. Variável nova no código sem entrada no .env.example
(ou entrada que o código não lê mais) faz o teste falhar.
"""
import re
from pathlib import Path

from django.test import SimpleTestCase

RAIZ = Path(__file__).resolve().parents[2]

LIDAS_NO_SETTINGS = re.compile(r"os\.environ\.get\(\s*['\"]([A-Z0-9_]+)['\"]")
LIDAS_NO_COMPOSE = re.compile(r"\$\$?\{([A-Z0-9_]+)")
DEFINIDAS_NO_EXEMPLO = re.compile(r'^([A-Z0-9_]+)=', re.MULTILINE)


def _ler(relativo):
    return (RAIZ / relativo).read_text(encoding='utf-8')


class EnvExampleTests(SimpleTestCase):
    def test_env_example_tem_todas_as_variaveis_lidas_pelo_sistema(self):
        lidas = set(LIDAS_NO_SETTINGS.findall(_ler('elo/elo/settings.py')))
        lidas |= set(LIDAS_NO_COMPOSE.findall(_ler('docker-compose.yml')))
        definidas = set(DEFINIDAS_NO_EXEMPLO.findall(_ler('.env.example')))

        self.assertEqual(lidas - definidas, set(), 'faltam no .env.example')
        self.assertEqual(definidas - lidas, set(), 'estão no .env.example, mas o código não lê')

    def test_env_example_nao_tem_variavel_repetida(self):
        definidas = DEFINIDAS_NO_EXEMPLO.findall(_ler('.env.example'))
        repetidas = {nome for nome in definidas if definidas.count(nome) > 1}
        self.assertEqual(repetidas, set())
