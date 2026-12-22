# ELO

Sistema em que a Unidade de Gestão da Pesquisa (UGPesq) de um hospital universitário registra e acompanha os projetos de pesquisa da instituição: cadastro de projetos e pesquisadores, prazos do comitê de ética, relatórios, avisos e um painel de indicadores.

Feito em Django e PostgreSQL. Cada hospital tem a própria instalação.

**Documentação:** <https://victorpontual.github.io/ELO/>

## Início rápido

Com Git e Docker instalados:

```bash
git clone https://github.com/VictorPontual/ELO.git
cd ELO
docker compose -f docker-compose.dev.yml up --build
```

Em outro terminal, crie o seu usuário:

```bash
docker compose -f docker-compose.dev.yml exec web python manage.py createsuperuser
```

Abra <http://localhost:8000>. O caminho sem Docker, os testes e a instalação no servidor estão na documentação:

- [Ambiente local](https://victorpontual.github.io/ELO/primeiros-passos/ambiente-local/)
- [Testes](https://victorpontual.github.io/ELO/desenvolvimento/testes/)
- [Instalação no servidor](https://victorpontual.github.io/ELO/operacao/instalacao/) e [atualização](https://victorpontual.github.io/ELO/operacao/atualizacao/)

## Licença

[MIT](LICENSE).
