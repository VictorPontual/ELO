// Gráficos dinâmicos dos dashboards.
//
// Cada card [data-grafico="chave"] lê charts[chave] = {inicio, controles, visoes}
// (montado em dashboard/indicadores.py). O título do card é uma frase com os
// controles dentro: "[Aprovações ▾] por [ano | trimestre | bimestre]". Cada
// combinação de escolhas tem uma visão pré-calculada; trocar uma escolha só
// troca os dados do gráfico. A escolha fica guardada na sessão do navegador,
// então sobrevive à troca de ano, de classificação ou de retrato.
//
// Um controle `multiplo` vira uma fileira de bolhas abaixo da frase: cada bolha
// ligada põe a sua visão no gráfico como mais uma série, na cor da bolha.
document.addEventListener('DOMContentLoaded', function () {
    const dataElement = document.getElementById('dashboard-charts-data');
    if (!dataElement || typeof Chart === 'undefined') {
        return;
    }

    const chartsData = JSON.parse(dataElement.textContent);

    // Gráficos sem bolhas (uma série): ciano; período em curso: laranja. Os dois se separam
    // em qualquer tipo de daltonismo (ΔE OKLab ≥ 15); o laranja fica em 2,98:1
    // sobre o branco, por isso o período em curso também leva "(em curso)" no
    // rótulo e os números estão na tabela.
    const cores = {
        serie: '#00a3a3',
        destaque: '#d78124',
        grade: 'rgba(88, 97, 116, 0.15)',
        superficie: '#ffffff',
    };

    // Várias séries: uma cor fixa por opção da bolha (a cor segue a opção, não
    // a posição entre as ligadas). Paleta validada para daltonismo entre séries
    // vizinhas; como qualquer par pode ficar lado a lado, a identidade também
    // vem da bolha (legenda), do formato do ponto nas linhas, do tooltip e da
    // tabela. Nas barras, o período em curso fica num tom mais claro da série.
    const paleta = ['#00a3a3', '#f47230', '#257de0', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647'];
    const pontos = ['circle', 'rect', 'triangle', 'rectRot', 'rectRounded'];  // formas com preenchimento

    function clarear(hex, alfa) {
        const n = parseInt(hex.slice(1), 16);
        return 'rgba(' + (n >> 16) + ', ' + ((n >> 8) & 255) + ', ' + (n & 255) + ', ' + alfa + ')';
    }

    const reduzirMovimento = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    Chart.defaults.font.family = "'IBM Plex Sans', 'Segoe UI', Tahoma, sans-serif";
    Chart.defaults.color = '#586174';

    const formatos = {
        num: function (v) { return Number(v).toLocaleString('pt-BR'); },
        brl: function (v) { return 'R$ ' + Math.round(v).toLocaleString('pt-BR'); },
        dias: function (v) { return Number(v).toLocaleString('pt-BR', { maximumFractionDigits: 1 }) + ' d'; },
        pct: function (v) { return Number(v).toLocaleString('pt-BR', { maximumFractionDigits: 0 }) + '%'; },
    };

    // Rótulos curtos para o eixo (o tooltip e a tabela mantêm o valor completo).
    const formatosEixo = {
        brl: function (v) {
            if (Math.abs(v) >= 1e6) return 'R$ ' + (v / 1e6).toLocaleString('pt-BR', { maximumFractionDigits: 1 }) + ' mi';
            if (Math.abs(v) >= 1e3) return 'R$ ' + (v / 1e3).toLocaleString('pt-BR', { maximumFractionDigits: 0 }) + ' mil';
            return 'R$ ' + v;
        },
    };

    function encurtar(texto, max) {
        texto = String(texto);
        return texto.length > max ? texto.slice(0, max - 1) + '…' : texto;
    }

    // --- Estado guardado na sessão ---
    function chaveSessao(chave) {
        return 'elo-dashboard:' + location.pathname + ':' + chave;
    }

    function estadoInicial(chave, controles) {
        let salvo = {};
        try {
            salvo = JSON.parse(sessionStorage.getItem(chaveSessao(chave))) || {};
        } catch (e) { /* sessão indisponível: usa o padrão */ }
        const estado = {};
        controles.forEach(function (c) {
            const existe = function (valor) { return c.opcoes.some(function (o) { return o.valor === valor; }); };
            if (c.multiplo) {
                const lista = Array.isArray(salvo[c.nome]) ? salvo[c.nome].filter(existe) : [];
                estado[c.nome] = lista.length ? lista : c.padrao.slice();
            } else {
                estado[c.nome] = existe(salvo[c.nome]) ? salvo[c.nome] : c.padrao;
            }
        });
        return estado;
    }

    function guardar(chave, estado) {
        try {
            sessionStorage.setItem(chaveSessao(chave), JSON.stringify(estado));
        } catch (e) { /* sem sessão, a escolha só vale até recarregar */ }
    }

    // --- Controles da frase ---
    function texto(conteudo) {
        const span = document.createElement('span');
        span.className = 'gd-texto';
        span.textContent = conteudo;
        return span;
    }

    // Até 3 opções curtas viram botões (todas à vista); mais que isso, lista.
    function usaBotoes(c) {
        return c.opcoes.length <= 3 && c.opcoes.every(function (o) { return !o.grupo && o.rotulo.length <= 24; });
    }

    function criarControle(c, estado, aoMudar) {
        if (usaBotoes(c)) {
            const grupo = document.createElement('span');
            grupo.className = 'seg-toggle gd-seg';
            grupo.setAttribute('role', 'group');
            grupo.setAttribute('aria-label', c.rotulo);
            const botoes = c.opcoes.map(function (o) {
                const btn = document.createElement('button');
                btn.type = 'button';
                btn.className = 'seg-btn';
                btn.textContent = o.rotulo;
                btn.setAttribute('aria-pressed', String(o.valor === estado[c.nome]));
                btn.addEventListener('click', function () {
                    botoes.forEach(function (b) { b.setAttribute('aria-pressed', String(b === btn)); });
                    estado[c.nome] = o.valor;
                    aoMudar();
                });
                grupo.appendChild(btn);
                return btn;
            });
            return grupo;
        }

        const caixa = document.createElement('span');
        caixa.className = 'gd-select';
        const select = document.createElement('select');
        select.setAttribute('aria-label', c.rotulo);
        let optgroup = null;
        c.opcoes.forEach(function (o) {
            if (o.grupo && (!optgroup || optgroup.label !== o.grupo)) {
                optgroup = document.createElement('optgroup');
                optgroup.label = o.grupo;
                select.appendChild(optgroup);
            }
            const opt = new Option(o.rotulo, o.valor, false, o.valor === estado[c.nome]);
            (o.grupo ? optgroup : select).appendChild(opt);
        });
        select.addEventListener('change', function () {
            estado[c.nome] = select.value;
            ajustarLargura(select);
            aoMudar();
        });
        caixa.appendChild(select);
        return caixa;
    }

    // Bolhas: cada opção liga/desliga uma série. Sempre fica pelo menos uma.
    function criarBolhas(c, estado, aoMudar) {
        const fileira = document.createElement('div');
        fileira.className = 'gd-bolhas';
        fileira.setAttribute('role', 'group');
        fileira.setAttribute('aria-label', c.rotulo + ' no gráfico (escolha um ou mais)');
        const rotulo = document.createElement('span');
        rotulo.className = 'gd-bolhas-rotulo';
        rotulo.textContent = c.rotulo + ':';
        fileira.appendChild(rotulo);
        const botoes = c.opcoes.map(function (o, i) {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.className = 'gd-bolha';
            btn.style.setProperty('--cor', paleta[i % paleta.length]);
            const marca = document.createElement('span');
            marca.className = 'gd-bolha-cor';
            marca.setAttribute('aria-hidden', 'true');
            btn.append(marca, document.createTextNode(o.rotulo));
            btn.addEventListener('click', function () {
                const ligadas = estado[c.nome];
                const pos = ligadas.indexOf(o.valor);
                if (pos >= 0) {
                    if (ligadas.length === 1) return; // não deixa o gráfico vazio
                    ligadas.splice(pos, 1);
                } else {
                    ligadas.push(o.valor);
                }
                // Mantém a ordem das opções (a legenda e a tabela seguem essa ordem).
                estado[c.nome] = c.opcoes.map(function (x) { return x.valor; })
                    .filter(function (v) { return ligadas.indexOf(v) >= 0; });
                sincronizar();
                aoMudar();
            });
            fileira.appendChild(btn);
            return btn;
        });
        function sincronizar() {
            const ligadas = estado[c.nome];
            botoes.forEach(function (btn, i) {
                const ligada = ligadas.indexOf(c.opcoes[i].valor) >= 0;
                btn.setAttribute('aria-pressed', String(ligada));
                btn.title = ligada && ligadas.length === 1 ? 'Pelo menos uma fica ligada' : '';
            });
        }
        sincronizar();
        return fileira;
    }

    // A lista ocupa só a largura da opção escolhida, para a frase não ter buracos.
    const regua = document.createElement('canvas').getContext('2d');
    function ajustarLargura(select) {
        const estilo = getComputedStyle(select);
        regua.font = estilo.fontWeight + ' ' + estilo.fontSize + ' ' + estilo.fontFamily;
        const textoEscolhido = select.options[select.selectedIndex].text;
        const folga = parseFloat(estilo.paddingLeft) + parseFloat(estilo.paddingRight) + 4;
        select.style.width = Math.ceil(regua.measureText(textoEscolhido).width + folga) + 'px';
    }

    // --- Gráfico ---
    function opcoesGrafico(ref) {
        // `ref.v` é a visão atual: os callbacks leem dela, então trocar a visão
        // não exige recriar o gráfico (só a troca de orientação recria).
        const horizontal = ref.v.orientacao === 'h';
        const eixoValor = horizontal ? 'x' : 'y';
        const eixoRotulo = horizontal ? 'y' : 'x';
        const scales = {};
        scales[eixoValor] = {
            beginAtZero: true,
            grid: { color: cores.grade },
            border: { display: false },
            ticks: {
                precision: 0,
                maxRotation: 0,
                callback: function (valor) {
                    const v = ref.v;
                    return (formatosEixo[v.formato] || formatos[v.formato] || formatos.num)(valor);
                },
            },
        };
        scales[eixoRotulo] = {
            grid: { display: false },
            ticks: horizontal ? {
                autoSkip: false,
                callback: function (valor) { return encurtar(this.getLabelForValue(valor), ref.maxRotulo); },
            } : { maxRotation: 0, autoSkip: true },
        };
        return {
            indexAxis: horizontal ? 'y' : 'x',
            maintainAspectRatio: false,
            animation: reduzirMovimento ? false : { duration: 250 },
            interaction: { mode: 'index', axis: eixoRotulo, intersect: false },
            plugins: {
                legend: { display: false },
                tooltip: {
                    displayColors: ref.varias,
                    callbacks: {
                        title: function (itens) { return ref.v.labels[itens[0].dataIndex]; },
                        label: function (ctx) {
                            const fmt = formatos[ref.v.formato] || formatos.num;
                            const valor = horizontal ? ctx.parsed.x : ctx.parsed.y;
                            const txt = valor === null || valor === undefined ? '—' : fmt(valor);
                            return ref.varias ? ctx.dataset.label + ': ' + txt : txt;
                        },
                    },
                },
            },
            scales: scales,
        };
    }

    // s: {rotulo, valores, cor, ponto, destaque}; v: visão base (orientação, tipo).
    function dataset(s, v, emBolhas) {
        if (v.tipo === 'linha') {
            return {
                type: 'line',
                label: s.rotulo,
                data: s.valores,
                borderColor: s.cor,
                backgroundColor: s.cor,
                borderWidth: 2,
                pointStyle: s.ponto,
                pointRadius: 5,
                pointHoverRadius: 7,
                pointBorderColor: cores.superficie,
                pointBorderWidth: 1,
                tension: 0,
                spanGaps: false,
            };
        }
        const corDestaque = emBolhas ? clarear(s.cor, 0.4) : cores.destaque;
        return {
            label: s.rotulo,
            data: s.valores,
            backgroundColor: s.valores.map(function (_, i) { return i === s.destaque ? corDestaque : s.cor; }),
            borderColor: cores.superficie,
            borderWidth: v.orientacao === 'h' ? { top: 2, bottom: 2 } : { left: 2, right: 2 },
            borderSkipped: 'start',
            borderRadius: 4,
            maxBarThickness: v.orientacao === 'h' ? 22 : 56,
        };
    }

    // Une os rótulos das séries (a primeira manda na ordem). Anos ficam em
    // ordem crescente; "Outros" fica no fim.
    function unirRotulos(series) {
        const todos = [];
        series.forEach(function (s) {
            s.v.labels.forEach(function (r) { if (todos.indexOf(r) < 0) todos.push(r); });
        });
        if (series.length > 1 && todos.every(function (r) { return /^\d{4}$/.test(r); })) {
            todos.sort();
        }
        const outros = todos.indexOf('Outros');
        if (outros >= 0) todos.push(todos.splice(outros, 1)[0]);
        return todos;
    }

    function unicos(lista) {
        return lista.filter(function (x, i) { return x && lista.indexOf(x) === i; });
    }

    function montar(card) {
        const cfg = chartsData[card.dataset.grafico];
        if (!cfg) return;

        const frase = card.querySelector('.gd-frase');
        const titulo = card.querySelector('[data-titulo]');
        const nota = card.querySelector('[data-nota]');
        const area = card.querySelector('.grafico');
        const canvas = area.querySelector('canvas');
        const vazio = card.querySelector('.vazio');
        const rodape = card.querySelector('[data-rodape]');
        const tabela = card.querySelector('.gd-tabela');
        const corpoTabela = tabela.querySelector('tbody');
        const alturaVertical = area.offsetHeight;

        const estado = estadoInicial(card.dataset.grafico, cfg.controles);
        const ref = { v: null, maxRotulo: 30, varias: false };
        let grafico = null;
        let tipoAtual = null;
        const aoMudar = function () {
            guardar(card.dataset.grafico, estado);
            render();
        };
        const multiplo = cfg.controles.filter(function (c) { return c.multiplo; })[0] || null;

        if (cfg.inicio) frase.appendChild(texto(cfg.inicio));
        cfg.controles.forEach(function (c) {
            if (c.multiplo) return;
            if (c.antes) frase.appendChild(texto(c.antes));
            frase.appendChild(criarControle(c, estado, aoMudar));
            if (c.depois) frase.appendChild(texto(c.depois));
        });
        if (multiplo) frase.after(criarBolhas(multiplo, estado, aoMudar));
        // Mede depois que a fonte da frase carregar (senão mede com a fonte reserva).
        const ajustarTodas = function () { frase.querySelectorAll('select').forEach(ajustarLargura); };
        ajustarTodas();
        if (document.fonts) document.fonts.ready.then(ajustarTodas);

        const cabecalhoTabela = tabela.querySelector('thead tr');

        function celula(tag, conteudo, classe) {
            const el = document.createElement(tag);
            el.textContent = conteudo;
            if (classe) el.className = classe;
            return el;
        }

        function preencherTabela(rotulos, series, formato) {
            const fmt = formatos[formato] || formatos.num;
            cabecalhoTabela.replaceChildren.apply(cabecalhoTabela, [celula('th', '')].concat(
                series.map(function (s) { return celula('th', series.length > 1 ? s.rotulo : 'Valor', 'n'); })
            ));
            corpoTabela.replaceChildren.apply(corpoTabela, rotulos.map(function (rotulo, i) {
                const tr = document.createElement('tr');
                tr.appendChild(celula('td', rotulo));
                series.forEach(function (s) {
                    const valor = s.valores[i];
                    tr.appendChild(celula('td', valor === null || valor === undefined ? '—' : fmt(valor), 'n'));
                });
                return tr;
            }));
        }

        // Visões das séries ligadas: uma por bolha (ou só a da frase, sem bolhas).
        function seriesEscolhidas() {
            const valores = multiplo ? estado[multiplo.nome] : [null];
            return valores.map(function (valor) {
                const chave = cfg.controles.map(function (c) { return c.multiplo ? valor : estado[c.nome]; }).join('|');
                const indice = multiplo ? multiplo.opcoes.findIndex(function (o) { return o.valor === valor; }) : 0;
                const opcao = multiplo ? multiplo.opcoes[indice] : null;
                return {
                    v: cfg.visoes[chave],
                    rotulo: opcao ? opcao.rotulo : '',
                    cor: multiplo ? paleta[indice % paleta.length] : cores.serie,
                    ponto: pontos[indice % pontos.length],
                };
            }).filter(function (s) { return s.v; });
        }

        function render() {
            const series = seriesEscolhidas();
            const comDados = series.filter(function (s) { return s.v.labels.length; });
            const temDados = comDados.length > 0;
            const varias = series.length > 1;
            const base = (comDados[0] || series[0] || {}).v;

            // Séries de tamanhos diferentes (ex.: um ano × todos os projetos) só
            // se comparam em percentual do total de cada uma.
            const emPercentual = varias && series.every(function (s) { return s.v.total; });
            const rotulos = unirRotulos(comDados);
            comDados.forEach(function (s) {
                s.destaque = s.v.destaque === null ? null : rotulos.indexOf(s.v.labels[s.v.destaque]);
                s.valores = rotulos.map(function (r) {
                    const i = s.v.labels.indexOf(r);
                    if (i < 0) return emPercentual ? 0 : null;
                    return emPercentual ? 100 * s.v.values[i] / s.v.total : s.v.values[i];
                });
            });
            const formato = emPercentual ? 'pct' : base && base.formato;

            titulo.textContent = series.map(function (s) { return s.v.titulo; }).join(' · ');
            // Frase a frase, para a mesma observação não se repetir entre as séries.
            const notas = unicos([].concat.apply([], series.map(function (s) {
                return (s.v.nota || '').split(/(?<=\.)\s+/);
            })));
            if (emPercentual) notas.push('Em percentual dos projetos de cada recorte; passe o mouse para ver.');
            nota.textContent = notas.join(' ');
            nota.hidden = !notas.length;
            const rodapes = series.filter(function (s) { return s.v.labels.length && s.v.rodape; }).map(function (s) {
                return varias ? s.rotulo + ' — ' + s.v.rodape : s.v.rodape;
            });
            rodape.textContent = rodapes.join(' · ');
            rodape.hidden = !rodapes.length;
            area.hidden = !temDados;
            vazio.hidden = temDados;
            tabela.hidden = !temDados;

            if (!temDados) {
                if (grafico) { grafico.destroy(); grafico = null; }
                return;
            }

            const v = { orientacao: base.orientacao, tipo: base.tipo, formato: formato, labels: rotulos };
            const horizontal = v.orientacao === 'h';
            // Barras horizontais: altura pela quantidade de categorias (e de séries).
            const porCategoria = 32 + (comDados.length - 1) * 16;
            area.style.height = horizontal ? Math.max(140, rotulos.length * porCategoria + 40) + 'px' : alturaVertical + 'px';
            ref.maxRotulo = Math.max(14, Math.round(area.clientWidth / 16));
            canvas.setAttribute('aria-label', titulo.textContent);
            preencherTabela(rotulos, comDados, formato);

            const datasets = comDados.map(function (s) { return dataset(s, v, Boolean(multiplo)); });
            const tipo = v.orientacao + v.tipo;
            const recriar = !grafico || tipoAtual !== tipo;
            ref.v = v;
            ref.varias = comDados.length > 1;
            tipoAtual = tipo;
            if (recriar) {
                if (grafico) grafico.destroy();
                grafico = new Chart(canvas, {
                    type: 'bar',
                    data: { labels: rotulos, datasets: datasets },
                    options: opcoesGrafico(ref),
                });
            } else {
                grafico.options.plugins.tooltip.displayColors = ref.varias;
                grafico.data.labels = rotulos;
                grafico.data.datasets = datasets;
                grafico.resize();
                grafico.update();
            }
        }

        render();
    }

    document.querySelectorAll('[data-grafico]').forEach(montar);
});
