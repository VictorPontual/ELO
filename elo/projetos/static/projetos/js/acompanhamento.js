// Edição do projeto: motivo da prorrogação e campos do lançamento por categoria.
document.addEventListener('DOMContentLoaded', function () {
    const grupo = document.getElementById('grupoProrrogacao');
    const fim = document.getElementById('id_fim_coleta');
    if (grupo && fim) {
        const original = grupo.dataset.fimOriginal;
        const atualizar = function () {
            grupo.style.display = (original && fim.value && fim.value !== original) ? '' : 'none';
        };
        fim.addEventListener('change', atualizar);
        atualizar();
    }

    const categoria = document.getElementById('id_lanc_categoria');
    if (categoria) {
        const campos = document.querySelectorAll('#formLancamento [data-lanc]');
        const visiveis = {
            recrutamento: ['quantidade'],
            aquisicao: ['valor', 'item'],
        };
        const atualizarLanc = function () {
            const mostrar = visiveis[categoria.value] || ['valor'];
            campos.forEach(function (el) {
                el.style.display = mostrar.includes(el.dataset.lanc) ? '' : 'none';
            });
        };
        categoria.addEventListener('change', atualizarLanc);
        atualizarLanc();
    }
});
