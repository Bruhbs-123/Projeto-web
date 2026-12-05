// Botão "Imprimir / salvar em PDF" dos relatórios
document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('[data-imprimir]').forEach(function (botao) {
        botao.addEventListener('click', function () {
            window.print();
        });
    });
});
