// Menu do celular (botão ☰) e menu da conta.
document.addEventListener('DOMContentLoaded', function () {
    var botao = document.querySelector('.menu-botao');
    var menu = document.getElementById('menu-principal');
    if (botao && menu) {
        botao.addEventListener('click', function () {
            var aberto = menu.classList.toggle('aberto');
            botao.setAttribute('aria-expanded', aberto ? 'true' : 'false');
            botao.setAttribute('aria-label', aberto ? 'Fechar menu' : 'Abrir menu');
        });
    }

    // Fecha o menu da conta ao clicar fora dele.
    document.addEventListener('click', function (evento) {
        document.querySelectorAll('details.menu-conta[open]').forEach(function (conta) {
            if (!conta.contains(evento.target)) {
                conta.removeAttribute('open');
            }
        });
    });
});
