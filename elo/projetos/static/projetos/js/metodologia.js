// Metodologia: mostra só os campos da metodologia escolhida e, no ensaio
// clínico, os dados do registro só quando "Possui registro?" for Sim.
document.addEventListener('DOMContentLoaded', function () {
    const bloco = document.getElementById('blocoMetodologia');
    if (!bloco) return;

    const metodologia = document.getElementById('id_met_metodologia');
    const possuiRegistro = document.getElementById('id_met-possui_registro');

    function atualizar() {
        const escolhida = metodologia ? metodologia.value : '';
        bloco.querySelectorAll('[data-metodologia]').forEach(function (grupo) {
            grupo.style.display = grupo.dataset.metodologia === escolhida ? '' : 'none';
        });
        const comRegistro = possuiRegistro && possuiRegistro.value === 'True';
        bloco.querySelectorAll('[data-registro]').forEach(function (grupo) {
            grupo.style.display = comRegistro ? '' : 'none';
        });
    }

    if (metodologia) metodologia.addEventListener('change', atualizar);
    if (possuiRegistro) possuiRegistro.addEventListener('change', atualizar);
    atualizar();
});
