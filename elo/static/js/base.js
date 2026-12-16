document.addEventListener('DOMContentLoaded', function() {
    // Menu recolhível em tela estreita (o CSS só esconde a lista quando a
    // classe menu-recolhivel está no nav, então sem JS o menu fica aberto).
    const nav = document.querySelector('header nav');
    const botaoMenu = nav && nav.querySelector('.menu-botao');
    const listaMenu = nav && nav.querySelector('#menu-principal');
    if (botaoMenu && listaMenu) {
        nav.classList.add('menu-recolhivel');
        botaoMenu.hidden = false;
        const abrirMenu = function (aberto) {
            listaMenu.classList.toggle('aberto', aberto);
            botaoMenu.setAttribute('aria-expanded', String(aberto));
        };
        botaoMenu.addEventListener('click', function () {
            abrirMenu(botaoMenu.getAttribute('aria-expanded') !== 'true');
        });
        document.addEventListener('keydown', function (e) {
            if (e.key === 'Escape' && botaoMenu.getAttribute('aria-expanded') === 'true') {
                abrirMenu(false);
                botaoMenu.focus();
            }
        });
    }

    console.log('ELO System loaded');
    
    // Add active class to current nav item
    const currentPath = window.location.pathname;
    const navLinks = document.querySelectorAll('header nav ul li a');
    
    navLinks.forEach(link => {
        if (link.getAttribute('href') === currentPath) {
            link.setAttribute('aria-current', 'page');  // cor no base.css
        }
    });
});
