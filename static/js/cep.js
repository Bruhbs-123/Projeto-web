// Preenche o endereço automaticamente a partir do CEP.
// Funciona em qualquer formulário que tenha os campos id_cep e id_endereco
// (cadastro de tutor e cadastro de abrigo).
document.addEventListener('DOMContentLoaded', function () {
    var campoCep = document.getElementById('id_cep');
    var campoEndereco = document.getElementById('id_endereco');
    if (!campoCep || !campoEndereco) {
        return;
    }

    var mensagem = document.createElement('span');
    mensagem.className = 'aviso-campo';
    campoCep.insertAdjacentElement('afterend', mensagem);

    campoCep.addEventListener('blur', function () {
        var cep = campoCep.value.replace(/\D/g, '');

        if (cep === '') {
            mensagem.textContent = '';
            return;
        }

        mensagem.textContent = 'Buscando endereço...';

        // Chama o NOSSO servidor, que por sua vez consulta a ViaCEP.
        fetch('/tutores/cep/' + cep + '/')
            .then(function (resposta) {
                return resposta.json().then(function (dados) {
                    return { ok: resposta.ok, dados: dados };
                });
            })
            .then(function (resultado) {
                if (!resultado.ok) {
                    mensagem.textContent = resultado.dados.erro + ' Digite o endereço manualmente.';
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
