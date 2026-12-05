document.addEventListener('DOMContentLoaded', function () {
    var campoCep = document.getElementById('id_cep');
    var campoEndereco = document.getElementById('id_endereco');

    var mensagem = document.createElement('p');
    mensagem.className = 'dica';
    campoCep.insertAdjacentElement('afterend', mensagem);

    campoCep.addEventListener('blur', function () {
        var cep = campoCep.value.replace(/\D/g, '');

        if (cep === '') {
            mensagem.textContent = '';
            return;
        }

        mensagem.textContent = 'Buscando endereço...';

        fetch('/tutores/cep/' + cep + '/')
            .then(function (resposta) {
                return resposta.json().then(function (dados) {
                    return { ok: resposta.ok, dados: dados };
                });
            })
            .then(function (resultado) {
                if (!resultado.ok) {
                    mensagem.textContent = resultado.dados.erro;
                    return;
                }

                campoEndereco.value = resultado.dados.endereco;
                mensagem.textContent = 'Endereço preenchido.';
            })
            .catch(function () {
                mensagem.textContent = 'Não foi possível buscar o CEP. Digite o endereço manualmente.';
            });
    });
});
