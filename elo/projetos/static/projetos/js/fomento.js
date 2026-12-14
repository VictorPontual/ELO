// Fomento em linhas (tipo + fonte), blocos de patrocínio e NIS, e totais do orçamento.
document.addEventListener('DOMContentLoaded', function () {
    const NOVA_FONTE = '__criar_nova_fonte__';
    const prefixo = 'fomentos';
    const linhas = document.getElementById('linhasFomento');
    const modelo = document.getElementById('modeloLinhaFomento');
    const totalForms = document.getElementById(`id_${prefixo}-TOTAL_FORMS`);
    const botaoAdicionar = document.getElementById('botaoAdicionarFomento');
    const blocoPatrocinio = document.getElementById('blocoPatrocinio');
    const tipoProprio = blocoPatrocinio ? blocoPatrocinio.dataset.tipoProprio : 'PRÓPRIO PESQUISADOR';

    // --- Linhas de fomento -------------------------------------------------
    function prepararSelectFonte(select) {
        if (!select || select.dataset.preparado) return;
        select.dataset.preparado = '1';
        const opcao = document.createElement('option');
        opcao.value = NOVA_FONTE;
        opcao.textContent = '+ Nova fonte de fomento';
        opcao.style.fontWeight = 'bold';
        opcao.style.color = 'var(--teal)';
        select.insertBefore(opcao, select.options[1] || null);
        select.addEventListener('change', function () {
            if (this.value === NOVA_FONTE) {
                this.value = '';
                abrirModalFonte(this);
            }
        });
    }

    function prepararLinha(linha) {
        const fonte = linha.querySelector('.fomento-fonte');
        prepararSelectFonte(fonte);
        const tipo = linha.querySelector('.fomento-tipo');
        // Próprio pesquisador não tem fonte: o campo some e o valor é limpo.
        function ajustarFonte() {
            const proprio = tipo && tipo.value === tipoProprio;
            const grupo = linha.querySelector('.grupo-fonte');
            if (grupo) grupo.classList.toggle('sem-fonte', proprio);
            if (proprio && fonte) fonte.value = '';
        }
        if (tipo) {
            tipo.addEventListener('change', function () { ajustarFonte(); atualizarBlocos(); });
            ajustarFonte();
        }
        // O "×" marca o DELETE do formset (escondido) e a linha some da tela.
        const remover = linha.querySelector('input[type=checkbox][name$="-DELETE"]');
        const botao = linha.querySelector('.btn-remover');
        if (botao) {
            botao.addEventListener('click', function () {
                if (remover) remover.checked = true;
                linha.classList.add('linha-removida');
                atualizarBlocos();
            });
        }
        // Formulário devolvido com erro: a linha já marcada continua escondida.
        if (remover && remover.checked) linha.classList.add('linha-removida');
    }

    if (linhas) linhas.querySelectorAll('.linha-fomento').forEach(prepararLinha);

    if (botaoAdicionar && modelo && totalForms) {
        botaoAdicionar.addEventListener('click', function () {
            const indice = parseInt(totalForms.value, 10);
            const html = modelo.innerHTML.replace(/__prefix__/g, String(indice));
            const temp = document.createElement('div');
            temp.innerHTML = html.trim();
            const linha = temp.firstElementChild;
            linhas.appendChild(linha);
            totalForms.value = String(indice + 1);
            prepararLinha(linha);
        });
    }

    // --- Modal "nova fonte" (compartilhado pelas linhas) --------------------
    let selectDestino = null;
    const modalFonte = document.getElementById('modalCriarProvedorFomento');
    const inputFonte = document.getElementById('nomeProvedorFomentoInput');

    function abrirModalFonte(select) {
        if (!modalFonte) return;
        selectDestino = select;
        modalFonte.style.display = 'block';
        inputFonte.focus();
    }

    function fecharModalFonte() {
        modalFonte.style.display = 'none';
        inputFonte.value = '';
    }

    function criarFonte() {
        const nome = inputFonte.value.trim();
        if (!nome) {
            alert('Digite o nome da fonte de fomento.');
            return;
        }
        const params = new URLSearchParams();
        params.append('nome_provedor', nome);
        fetch(window.urlCriarProvedorFomento, {
            method: 'POST',
            headers: {
                'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value,
                'X-Requested-With': 'XMLHttpRequest'
            },
            body: params
        })
            .then(r => r.json())
            .then(data => {
                if (!data.success) {
                    alert('Erro ao criar a fonte: ' + (data.error || 'tente novamente'));
                    return;
                }
                // A fonte nova entra em todas as linhas (e no modelo das linhas novas).
                const selects = Array.from(document.querySelectorAll('.fomento-fonte'));
                const doModelo = modelo ? modelo.content.querySelector('.fomento-fonte') : null;
                if (doModelo) selects.push(doModelo);
                selects.forEach(function (sel) {
                    if (!Array.from(sel.options).some(o => o.value === String(data.id))) {
                        const op = document.createElement('option');
                        op.value = data.id;
                        op.textContent = data.nome;
                        sel.appendChild(op);
                    }
                });
                if (selectDestino) selectDestino.value = data.id;
                fecharModalFonte();
            })
            .catch(() => alert('Erro na comunicação com o servidor'));
    }

    if (modalFonte) {
        const fechar = modalFonte.querySelector('.close');
        if (fechar) fechar.addEventListener('click', fecharModalFonte);
        const cancelar = document.getElementById('botaoCancelarProvedorFomento');
        if (cancelar) cancelar.addEventListener('click', fecharModalFonte);
        const criar = document.getElementById('botaoCriarProvedorFomento');
        if (criar) criar.addEventListener('click', criarFonte);
        inputFonte.addEventListener('keypress', function (e) {
            if (e.key === 'Enter') { e.preventDefault(); criarFonte(); }
        });
    }

    // --- Mostrar/esconder blocos ---------------------------------------------
    function patrocinado() {
        if (!linhas) return false;
        return Array.from(linhas.querySelectorAll('.linha-fomento')).some(function (linha) {
            const tipo = linha.querySelector('.fomento-tipo');
            const remover = linha.querySelector('input[name$="-DELETE"]');
            return tipo && tipo.value && tipo.value !== tipoProprio && !(remover && remover.checked);
        });
    }

    function mostrar(el, sim) {
        if (el) el.style.display = sim ? '' : 'none';
    }

    const intermediacao = document.getElementById('id_intermediacao_cro_aro');
    const formalizacao = document.getElementById('id_formalizacao_instrumento');
    const dt = document.getElementById('id_desenvolvimento_tecnologico');

    function atualizarBlocos() {
        // Escondido não apaga: os valores continuam no formulário e são salvos.
        // Um erro devolvido pelo servidor nunca fica escondido.
        const temErro = blocoPatrocinio && blocoPatrocinio.querySelector('.error');
        mostrar(blocoPatrocinio, patrocinado() || Boolean(temErro));
        mostrar(document.getElementById('grupoIntermediacao'), intermediacao && intermediacao.checked);
        mostrar(document.getElementById('grupoInstrumento'), formalizacao && formalizacao.checked);
        mostrar(document.getElementById('grupoNis'), dt && ['sim', 'duvida'].includes(dt.value));
    }

    [intermediacao, formalizacao, dt].forEach(function (el) {
        if (el) el.addEventListener('change', atualizarBlocos);
    });
    atualizarBlocos();

    // --- Totais do orçamento (o servidor recalcula ao exibir) ----------------
    function numero(id) {
        const el = document.getElementById(id);
        if (!el || el.value === '') return null;
        const v = parseFloat(el.value.replace(',', '.'));
        return isNaN(v) ? null : v;
    }

    function formatar(v) {
        return v === null ? '' : v.toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    }

    function atualizarTotais() {
        const valor = numero('id_valor_por_paciente');
        const n = numero('id_n_participantes_previsto');
        const inclusoes = (valor !== null && n !== null) ? valor * n : null;
        const partes = [inclusoes, numero('id_taxas_hub'), numero('id_ressarcimento_estimado_hub'), numero('id_doa_hub')];
        const preenchidas = partes.filter(p => p !== null);
        const global = preenchidas.length ? preenchidas.reduce((a, b) => a + b, 0) : null;
        const campoInclusoes = document.getElementById('totalInclusoes');
        const campoGlobal = document.getElementById('valorGlobalEstimado');
        if (campoInclusoes) campoInclusoes.value = formatar(inclusoes);
        if (campoGlobal) campoGlobal.value = formatar(global);
    }

    document.querySelectorAll('.campo-orcamento').forEach(function (el) {
        el.addEventListener('input', atualizarTotais);
    });
    atualizarTotais();
});
