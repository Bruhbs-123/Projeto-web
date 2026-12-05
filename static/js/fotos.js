// Se a foto do animal não carregar (link quebrado ou bloqueado pela CSP), mostra a patinha no lugar.
document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('.animal-foto img').forEach(function (img) {
        function trocar() {
            var icone = document.createElement('span');
            icone.setAttribute('aria-hidden', 'true');
            icone.textContent = '🐾';
            img.replaceWith(icone);
        }
        if (img.complete && img.naturalWidth === 0) {
            trocar();
        } else {
            img.addEventListener('error', trocar);
        }
    });
});
