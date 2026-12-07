from datetime import date, timedelta
from unittest.mock import Mock, patch

import requests
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from . import services
from .forms import AdocaoForm
from tutores.models import Tutor

from .models import Adocao, Animal


def resposta_falsa(status=200, dados=None):
    resposta = Mock()
    resposta.status_code = status
    resposta.json.return_value = dados
    return resposta


def criar_animal(**extra):
    dados = dict(nome='Rex', especie='cachorro', idade=3, porte='M', cep='01001000')
    dados.update(extra)
    return Animal.objects.create(**dados)


class ServicesTests(TestCase):
    @patch('animais.services.requests.get')
    def test_listar_racas_retorna_id_e_nome_ordenados(self, mock_get):
        mock_get.return_value = resposta_falsa(200, [
            {'id': 'beng', 'name': 'Bengal'},
            {'id': 'abys', 'name': 'Abyssinian'},
        ])
        racas = services.listar_racas('gato')
        self.assertEqual(len(racas), 2)
        self.assertEqual(racas[0], {'id': 'abys', 'nome': 'Abyssinian'})

    @patch('animais.services.requests.get')
    def test_chamada_usa_timeout_de_5_segundos(self, mock_get):
        mock_get.return_value = resposta_falsa(200, [])
        services.listar_racas('cachorro')
        self.assertEqual(mock_get.call_args.kwargs['timeout'], 5)

    def test_especie_sem_api_gera_erro(self):
        with self.assertRaises(services.ErroAPI):
            services.listar_racas('outro')

    @patch('animais.services.requests.get')
    def test_timeout_gera_erro_tratado(self, mock_get):
        mock_get.side_effect = requests.exceptions.Timeout
        with self.assertRaises(services.ErroAPI):
            services.listar_racas('gato')

    @patch('animais.services.requests.get')
    def test_falha_de_rede_gera_erro_tratado(self, mock_get):
        mock_get.side_effect = requests.exceptions.ConnectionError
        with self.assertRaises(services.ErroAPI):
            services.listar_racas('gato')

    @patch('animais.services.requests.get')
    def test_chave_invalida_401(self, mock_get):
        mock_get.return_value = resposta_falsa(401, {})
        with self.assertRaises(services.ErroAPI):
            services.listar_racas('cachorro')

    @patch('animais.services.requests.get')
    def test_limite_de_requisicoes_429(self, mock_get):
        mock_get.return_value = resposta_falsa(429, {})
        with self.assertRaises(services.ErroAPI):
            services.buscar_foto('gato', 'abys')

    @patch('animais.services.requests.get')
    def test_buscar_foto_retorna_url(self, mock_get):
        mock_get.return_value = resposta_falsa(200, [{'url': 'https://exemplo.com/gato.jpg'}])
        self.assertEqual(
            services.buscar_foto('gato', 'abys'),
            'https://exemplo.com/gato.jpg',
        )

    @patch('animais.services.requests.get')
    def test_buscar_foto_lista_vazia_retorna_none(self, mock_get):
        mock_get.return_value = resposta_falsa(200, [])
        self.assertIsNone(services.buscar_foto('gato', 'abys'))


class EndpointsTests(TestCase):
    @patch('animais.services.listar_racas')
    def test_endpoint_racas_ok(self, mock_listar):
        mock_listar.return_value = [{'id': 'abys', 'nome': 'Abyssinian'}]
        resposta = self.client.get(reverse('animal-racas', args=['gato']))
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()['racas'][0]['nome'], 'Abyssinian')

    @patch('animais.services.listar_racas')
    def test_endpoint_racas_erro_da_api_retorna_400(self, mock_listar):
        mock_listar.side_effect = services.ErroAPI('A API demorou demais para responder.')
        resposta = self.client.get(reverse('animal-racas', args=['gato']))
        self.assertEqual(resposta.status_code, 400)
        self.assertIn('erro', resposta.json())

    @patch('animais.services.buscar_foto')
    def test_endpoint_foto_ok(self, mock_foto):
        mock_foto.return_value = 'https://exemplo.com/gato.jpg'
        resposta = self.client.get(reverse('animal-foto', args=['gato', 'abys']))
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()['foto_url'], 'https://exemplo.com/gato.jpg')

    @patch('animais.services.buscar_foto')
    def test_endpoint_foto_sem_imagem(self, mock_foto):
        mock_foto.return_value = None
        resposta = self.client.get(reverse('animal-foto', args=['gato', 'abys']))
        self.assertEqual(resposta.status_code, 200)
        self.assertIsNone(resposta.json()['foto_url'])


class RelatorioAdocoesTests(TestCase):
    def test_mostra_so_adocoes_do_mes_atual(self):
        hoje = date.today()
        mes_passado = hoje.replace(day=1) - timedelta(days=1)
        tutor = Tutor.objects.create(nome='Ana', email='ana@exemplo.com', telefone='1')
        Adocao.objects.create(animal=criar_animal(nome='AdotadoHoje'), tutor=tutor, data=hoje)
        Adocao.objects.create(animal=criar_animal(nome='AdotadoAntigo'), tutor=tutor, data=mes_passado)
        criar_animal(nome='SemAdocao')

        resposta = self.client.get(reverse('animal-relatorio-adocoes'))

        self.assertEqual(resposta.status_code, 200)
        nomes = [a.animal.nome for a in resposta.context['adocoes']]
        self.assertEqual(nomes, ['AdotadoHoje'])

    def test_mes_invalido_nao_quebra(self):
        resposta = self.client.get(reverse('animal-relatorio-adocoes') + '?mes=abc')
        self.assertEqual(resposta.status_code, 200)


class ApiAnimaisTests(TestCase):
    def setUp(self):
        criar_animal(nome='Rex', especie='cachorro', porte='G', idade=5)
        criar_animal(nome='Mimi', especie='gato', porte='P', idade=1)
        criar_animal(nome='Adotado', status='adotado')

    def nomes(self, url):
        resposta = self.client.get(url)
        self.assertEqual(resposta.status_code, 200)
        return [a['nome'] for a in resposta.json()['results']]

    def test_lista_so_disponiveis(self):
        self.assertEqual(self.nomes('/api/animais/'), ['Rex', 'Mimi'])

    def test_filtros(self):
        self.assertEqual(self.nomes('/api/animais/?especie=gato'), ['Mimi'])
        self.assertEqual(self.nomes('/api/animais/?porte=g'), ['Rex'])
        self.assertEqual(self.nomes('/api/animais/?idade_max=2'), ['Mimi'])

    def test_detalhe(self):
        rex = Animal.objects.get(nome='Rex')
        resposta = self.client.get(f'/api/animais/{rex.pk}/')
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()['porte_nome'], 'Grande')

    def test_detalhe_de_adotado_retorna_404(self):
        adotado = Animal.objects.get(nome='Adotado')
        self.assertEqual(self.client.get(f'/api/animais/{adotado.pk}/').status_code, 404)

    def test_api_e_somente_leitura(self):
        resposta = self.client.post('/api/animais/', {'nome': 'X'})
        self.assertEqual(resposta.status_code, 405)


def usuario_com_perfil(perfil, nome=None):
    """Cria um usuário já dentro do grupo (perfil) e ligado a um cadastro de Abrigo ou Tutor."""
    from django.contrib.auth.models import Group, User
    from tutores.models import Abrigo
    nome = nome or perfil
    usuario = User.objects.create_user(username=f'user_{nome}', password='senha-teste-123')
    usuario.groups.add(Group.objects.get(name=perfil))
    modelo = Abrigo if perfil == 'Abrigo' else Tutor
    modelo.objects.create(nome=nome, email=f'{nome}@exemplo.com', telefone='1', usuario=usuario)
    return usuario


class ErroChaveTests(TestCase):
    @patch('animais.services.requests.get')
    def test_403_vira_mensagem_de_chave(self, mock_get):
        mock_get.return_value = resposta_falsa(status=403)
        with self.assertRaisesMessage(services.ErroAPI, 'Chave da API inválida ou ausente.'):
            services.listar_racas('cachorro')


class AdocaoTests(TestCase):
    def setUp(self):
        self.tutor = Tutor.objects.create(nome='Ana', email='ana@exemplo.com', telefone='1')
        self.animal = criar_animal()

    def test_registrar_adocao_atualiza_o_animal(self):
        Adocao.objects.create(animal=self.animal, tutor=self.tutor)
        self.animal.refresh_from_db()
        self.assertEqual(self.animal.status, 'adotado')
        self.assertEqual(self.animal.tutor, self.tutor)

    def test_nao_adota_animal_ja_adotado(self):
        self.animal.status = 'adotado'
        self.animal.save()
        with self.assertRaisesMessage(ValidationError, 'não está disponível'):
            Adocao(animal=self.animal, tutor=self.tutor).clean()

    def test_data_futura_gera_erro(self):
        adocao = Adocao(animal=self.animal, tutor=self.tutor, data=date.today() + timedelta(days=1))
        with self.assertRaisesMessage(ValidationError, 'não pode ser futura'):
            adocao.clean()

    def test_formulario_so_oferece_animais_adotaveis(self):
        criar_animal(nome='JaAdotado', status='adotado')
        criar_animal(nome='EmProcesso', status='em_processo')
        nomes = [a.nome for a in AdocaoForm().fields['animal'].queryset]
        self.assertEqual(sorted(nomes), ['EmProcesso', 'Rex'])


class BuscaNaTelaTests(TestCase):
    def setUp(self):
        criar_animal(nome='Rex', especie='cachorro', porte='G')
        criar_animal(nome='Mimi', especie='gato', porte='P')
        criar_animal(nome='Adotado', status='adotado')

    def nomes(self, query=''):
        resposta = self.client.get(reverse('animal-list') + query)
        self.assertEqual(resposta.status_code, 200)
        return sorted(a.nome for a in resposta.context['object_list'])

    def test_mostra_disponiveis_por_padrao(self):
        self.assertEqual(self.nomes(), ['Mimi', 'Rex'])

    def test_filtra_por_especie_e_porte(self):
        self.assertEqual(self.nomes('?especie=gato'), ['Mimi'])
        self.assertEqual(self.nomes('?porte=G'), ['Rex'])

    def test_situacao_todos_mostra_adotados(self):
        self.assertEqual(self.nomes('?status=todos'), ['Adotado', 'Mimi', 'Rex'])

    def test_ficha_do_animal(self):
        rex = Animal.objects.get(nome='Rex')
        resposta = self.client.get(reverse('animal-detail', args=[rex.pk]))
        self.assertContains(resposta, 'Rex')


class PermissoesAnimaisTests(TestCase):
    def test_visitante_e_mandado_para_o_login(self):
        resposta = self.client.get(reverse('animal-create'))
        self.assertRedirects(resposta, reverse('login') + '?next=' + reverse('animal-create'))

    def test_perfil_tutor_nao_cadastra_animal(self):
        self.client.force_login(usuario_com_perfil('Tutor'))
        self.assertEqual(self.client.get(reverse('animal-create')).status_code, 403)

    def test_perfil_abrigo_cadastra_animal(self):
        usuario = usuario_com_perfil('Abrigo')
        self.client.force_login(usuario)
        resposta = self.client.post(reverse('animal-create'), {
            'nome': 'Bolt', 'especie': 'cachorro', 'idade': 2, 'porte': 'M',
            'cep': '70000000', 'status': 'disponivel',
        })
        self.assertRedirects(resposta, reverse('animal-list'))
        # O animal fica automaticamente no abrigo de quem cadastrou.
        self.assertEqual(Animal.objects.get(nome='Bolt').abrigo, usuario.abrigo)

    def test_abrigo_nao_edita_animal_de_outro_abrigo(self):
        dono = usuario_com_perfil('Abrigo', 'Patas')
        animal = criar_animal()
        animal.abrigo = dono.abrigo
        animal.save()
        self.client.force_login(usuario_com_perfil('Abrigo', 'Miados'))
        self.assertEqual(self.client.get(reverse('animal-update', args=[animal.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse('animal-delete', args=[animal.pk])).status_code, 404)
        self.client.force_login(dono)
        self.assertEqual(self.client.get(reverse('animal-update', args=[animal.pk])).status_code, 200)

    def test_perfil_abrigo_registra_adocao(self):
        tutor = Tutor.objects.create(nome='Ana', email='ana@exemplo.com', telefone='1')
        usuario = usuario_com_perfil('Abrigo')
        animal = criar_animal()
        animal.abrigo = usuario.abrigo
        animal.save()
        self.client.force_login(usuario)
        resposta = self.client.post(reverse('adocao-create'), {
            'animal': animal.pk, 'tutor': tutor.pk, 'data': date.today().isoformat(),
        })
        self.assertRedirects(resposta, reverse('adocao-list'))
        animal.refresh_from_db()
        self.assertEqual(animal.status, 'adotado')


class MensagensTests(TestCase):
    """Mensagens de sucesso e de erro, como nos slides (messages.success / messages.error)."""

    def setUp(self):
        self.client.force_login(usuario_com_perfil('Abrigo'))

    def test_mensagem_de_sucesso_ao_cadastrar(self):
        resposta = self.client.post(reverse('animal-create'), {
            'nome': 'Bolt', 'especie': 'cachorro', 'idade': 2, 'porte': 'M',
            'cep': '70000000', 'status': 'disponivel',
        }, follow=True)
        self.assertContains(resposta, 'Animal &quot;Bolt&quot; cadastrado com sucesso!')
        self.assertContains(resposta, 'mensagem-success')

    def test_mensagem_de_erro_quando_o_formulario_tem_problema(self):
        resposta = self.client.post(reverse('animal-create'), {'nome': ''})
        self.assertContains(resposta, 'Não foi possível salvar. Confira os campos destacados.')
        self.assertContains(resposta, 'mensagem-error')
