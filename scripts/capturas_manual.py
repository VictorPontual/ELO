"""Refaz as capturas de tela do manual do usuário (docs/manual/img/).

Abre um ELO já rodando, com os dados fictícios da demo, entra com o
superusuário e salva uma imagem de cada tela usada no manual. Nunca use com o
ELO de produção: as imagens vão para o site público. Por isso o script só aceita
endereços locais (localhost, 127.0.0.1) sem --permitir-host, e para antes de
salvar as telas com dados se a lista não tiver o projeto da demo (PROJETO).

Roteiro completo em docs/desenvolvimento/documentacao.md ("Capturas do manual").

Uso, na raiz do repositório:

    pip install playwright
    $env:ELO_CAPTURA_SENHA="<senha do superusuário da demo>"
    python scripts/capturas_manual.py --url http://127.0.0.1:8000 --usuario demo

Usa o Microsoft Edge instalado (--navegador msedge, padrão) ou outro canal do
Playwright (chrome, chromium).
"""
import argparse
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit

HOSTS_LOCAIS = {'localhost', '127.0.0.1', '::1'}
RAIZ = Path(__file__).resolve().parents[1]
SAIDA = RAIZ / 'docs' / 'manual' / 'img'
PROJETO = 'DEMO-2024-056'  # projeto da demo com relatórios, equipe e histórico

# (caminho, nome do arquivo) das telas capturadas como estão ao abrir.
TELAS = [
    ('/contas/pesquisadores/', 'pesquisadores'),
    ('/contas/cadastro/', 'cadastro-pesquisador'),
    ('/projetos/cadastro/', 'cadastro-projeto'),
    ('/dashboard/', 'painel'),
    ('/dashboard/mais-indicadores/', 'painel-mais'),
    ('/dashboard/tempo-por-etapa/', 'painel-tempo'),
    ('/dashboard/financeiro/', 'painel-financeiro'),
    ('/dashboard/relatorios/', 'painel-relatorios'),
    ('/projetos/ajustes/', 'ajustes'),
    ('/projetos/avisos/', 'tipos-de-aviso'),
    ('/contas/acessos/', 'acessos'),
    ('/contas/registro-acoes/', 'registro-acoes'),
]


def argumentos():
    p = argparse.ArgumentParser(description='Refaz as capturas do manual do usuário.')
    p.add_argument('--url', default='http://127.0.0.1:8000', help='endereço do ELO com os dados da demo')
    p.add_argument('--usuario', default='demo', help='login do superusuário da demo')
    p.add_argument('--navegador', default='msedge', help='canal do Playwright (msedge, chrome, chromium)')
    p.add_argument('--permitir-host', action='store_true',
                   help='aceita um endereço que não é local (por exemplo, um contêiner). Só com a demo')
    return p.parse_args()


def main():
    args = argumentos()
    senha = os.environ.get('ELO_CAPTURA_SENHA')
    if not senha:
        sys.exit('Defina ELO_CAPTURA_SENHA com a senha do superusuário da demo.')
    host = urlsplit(args.url).hostname or ''
    if host not in HOSTS_LOCAIS and not args.permitir_host:
        sys.exit(f'{host or args.url} não é um endereço local. As capturas vão para o site público: '
                 'use só um ELO com os dados da demo e, se for o caso, passe --permitir-host.')
    from playwright.sync_api import sync_playwright

    base = args.url.rstrip('/')

    def foto(pg, nome, alvo=None):
        caminho = str(SAIDA / f'{nome}.png')
        if alvo:
            pg.locator(alvo).first.screenshot(path=caminho)
        else:
            pg.screenshot(path=caminho)
        print(nome)

    def abrir(pg, caminho):
        pg.goto(base + caminho)
        pg.wait_for_load_state('networkidle')
        pg.wait_for_timeout(600)  # gráficos terminam de desenhar

    with sync_playwright() as p:
        navegador = p.chromium.launch(channel=None if args.navegador == 'chromium' else args.navegador)
        pg = navegador.new_page(viewport={'width': 1280, 'height': 760}, locale='pt-BR')

        abrir(pg, '/contas/')
        foto(pg, 'login')
        pg.fill('input[name=username]', args.usuario)
        pg.fill('input[name=password]', senha)
        pg.click('button[type=submit]')
        pg.wait_for_load_state('networkidle')

        abrir(pg, '/projetos/')
        if not pg.locator(f'text={PROJETO}').count():
            navegador.close()
            sys.exit(f'A lista de projetos não tem {PROJETO}: este ELO não parece ter só os dados da demo. '
                     'Nenhuma tela com dados foi salva.')
        foto(pg, 'lista-projetos')

        # Um filtro aplicado e o painel aberto com outro campo escolhido.
        pg.click('#btn-abrir-filtros')
        pg.select_option('#filtro-campo', label='Classificação institucional')
        pg.select_option('#filtro-valor-select', label='Pesquisa clínica')
        pg.click('#btn-aplicar-filtro')
        pg.click('#btn-abrir-filtros')
        pg.select_option('#filtro-campo', label='Alerta')
        pg.evaluate('window.scrollTo(0, 470)')
        pg.wait_for_timeout(300)
        foto(pg, 'filtros')

        abrir(pg, '/projetos/')
        pg.locator('.btn-detalhes').first.click()
        pg.wait_for_timeout(400)
        foto(pg, 'detalhes-projeto', '.modal:visible .modal-content')

        abrir(pg, '/projetos/')
        pg.locator('button[title^="Parecer do CEP pendente"]').first.click()
        pg.wait_for_timeout(400)
        foto(pg, 'cobranca', '#modal-cobranca .modal-content')

        abrir(pg, f'/projetos/editar/{PROJETO}/')
        foto(pg, 'editar-projeto')
        pg.locator('button.tab-link', has_text='Acompanhamento').click()
        pg.wait_for_timeout(300)
        foto(pg, 'acompanhamento')
        foto(pg, 'relatorios-projeto', '#relatorios')
        pg.locator('button.tab-link', has_text='Histórico').click()
        pg.wait_for_timeout(300)
        foto(pg, 'historico', '#aba-historico')
        pg.locator('button.tab-link', has_text='Avisos').click()
        pg.wait_for_timeout(300)
        foto(pg, 'aba-avisos')

        for caminho, nome in TELAS:
            abrir(pg, caminho)
            foto(pg, nome)
        navegador.close()


if __name__ == '__main__':
    main()
