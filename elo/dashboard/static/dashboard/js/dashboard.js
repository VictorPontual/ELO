// Gráficos dinâmicos dos dashboards.
//
// Cada card [data-grafico="chave"] lê charts[chave] = {inicio, controles, visoes}
// (montado em dashboard/indicadores.py). O título do card é uma frase com os
// controles dentro: "[Aprovações ▾] por [ano | trimestre | bimestre]". Cada
// combinação de escolhas tem uma visão pré-calculada; trocar uma escolha só
// troca os dados do gráfico. A escolha fica guardada na sessão do navegador,
// então sobrevive à troca de ano, de tipo de estudo ou de retrato.
document.addEventListener('DOMContentLoaded', function () {
    const dataElement = document.getElementById('dashboard-charts-data');
    if (!dataElement || typeof Chart === 'undefined') {
        return;
    }

    const chartsData = JSON.parse(dataElement.textContent);

    // Uma série por vez: ciano; período em curso: laranja. Os dois se separam
    // em qualquer tipo de daltonismo (ΔE OKLab ≥ 15); o laranja fica em 2,98:1
    // sobre o branco, por isso o período em curso também leva "(em curso)" no
    // rótulo e os números estão na tabela.
    const cores = {
        serie: '#00a3a3',
        destaque: '#d78124',
        grade: 'rgba(88, 97, 116, 0.15)',
        superficie: '#ffffff',
    };

    const reduzirMovimento = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    Chart.defaults.font.family = "'IBM Plex Sans', 'Segoe UI', Tahoma, sans-serif";
    Chart.defaults.color = '#586174';

    const formatos = {
        num: function (v) { return Number(v).toLocaleString('pt-BR'); },
        brl: function (v) { return 'R$ ' + Math.round(v).toLocaleString('pt-BR'); },
        dias: function (v) { return Number(v).toLocaleString('pt-BR', { maximumFractionDigits: 1 }) + ' d'; },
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
            const valido = c.opcoes.some(function (o) { return o.valor === salvo[c.nome]; });
            estado[c.nome] = valido ? salvo[c.nome] : c.padrao;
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
            plugins: {
                legend: { display: false },
                tooltip: {
                    displayColors: false,
                    callbacks: {
                        title: function (itens) { return ref.v.labels[itens[0].dataIndex]; },
                        label: function (ctx) {
                            const fmt = formatos[ref.v.formato] || formatos.num;
                            return fmt(horizontal ? ctx.parsed.x : ctx.parsed.y);
                        },
                    },
                },
            },
            scales: scales,
        };
    }

    function dataset(v) {
        return {
            data: v.values,
            backgroundColor: v.values.map(function (_, i) { return i === v.destaque ? cores.destaque : cores.serie; }),
            borderColor: cores.superficie,
            borderWidth: v.orientacao === 'h' ? { top: 2, bottom: 2 } : { left: 2, right: 2 },
            borderSkipped: 'start',
            borderRadius: 4,
            maxBarThickness: v.orientacao === 'h' ? 22 : 56,
        };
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
        const ref = { v: null, maxRotulo: 30 };
        let grafico = null;

        if (cfg.inicio) frase.appendChild(texto(cfg.inicio));
        cfg.controles.forEach(function (c) {
            if (c.antes) frase.appendChild(texto(c.antes));
            frase.appendChild(criarControle(c, estado, function () {
                guardar(card.dataset.grafico, estado);
                render();
            }));
            if (c.depois) frase.appendChild(texto(c.depois));
        });
        // Mede depois que a fonte da frase carregar (senão mede com a fonte reserva).
        const ajustarTodas = function () { frase.querySelectorAll('select').forEach(ajustarLargura); };
        ajustarTodas();
        if (document.fonts) document.fonts.ready.then(ajustarTodas);

        function preencherTabela(v) {
            const fmt = formatos[v.formato] || formatos.num;
            corpoTabela.replaceChildren.apply(corpoTabela, v.labels.map(function (rotulo, i) {
                const tr = document.createElement('tr');
                const td1 = document.createElement('td');
                td1.textContent = rotulo;
                const td2 = document.createElement('td');
                td2.className = 'n';
                td2.textContent = v.values[i] === null ? '—' : fmt(v.values[i]);
                tr.append(td1, td2);
                return tr;
            }));
        }

        function render() {
            const chaveVisao = cfg.controles.map(function (c) { return estado[c.nome]; }).join('|');
            const v = cfg.visoes[chaveVisao];
            const temDados = Boolean(v && v.labels.length);

            titulo.textContent = v ? v.titulo : '';
            nota.textContent = v ? v.nota : '';
            nota.hidden = !(v && v.nota);
            rodape.textContent = temDados ? v.rodape : '';
            rodape.hidden = !(temDados && v.rodape);
            area.hidden = !temDados;
            vazio.hidden = temDados;
            tabela.hidden = !temDados;

            if (!temDados) {
                if (grafico) { grafico.destroy(); grafico = null; }
                return;
            }

            const horizontal = v.orientacao === 'h';
            // Barras horizontais: altura pela quantidade de categorias.
            area.style.height = horizontal ? Math.max(140, v.labels.length * 32 + 40) + 'px' : alturaVertical + 'px';
            ref.maxRotulo = Math.max(14, Math.round(area.clientWidth / 16));
            canvas.setAttribute('aria-label', v.titulo);
            preencherTabela(v);

            const trocouOrientacao = !grafico || ref.v.orientacao !== v.orientacao;
            ref.v = v;
            if (trocouOrientacao) {
                if (grafico) grafico.destroy();
                grafico = new Chart(canvas, {
                    type: 'bar',
                    data: { labels: v.labels, datasets: [dataset(v)] },
                    options: opcoesGrafico(ref),
                });
            } else {
                grafico.data.labels = v.labels;
                grafico.data.datasets = [dataset(v)];
                grafico.resize();
                grafico.update();
            }
        }

        render();
    }

    document.querySelectorAll('[data-grafico]').forEach(montar);
});
