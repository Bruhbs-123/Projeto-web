from datetime import date, timedelta
from unittest.mock import Mock, patch

import requests
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from . import services
from .models import Animal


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
    def setUp(self):
        self.client.force_login(User.objects.create_user('equipe', password='Senha!Forte123'))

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
    def setUp(self):
        self.client.force_login(User.objects.create_user('equipe', password='Senha!Forte123'))

    def test_mostra_so_adocoes_do_mes_atual(self):
        hoje = date.today()
        mes_passado = hoje.replace(day=1) - timedelta(days=1)
        criar_animal(nome='AdotadoHoje', disponivel_adocao=False, data_adocao=hoje)
        criar_animal(nome='AdotadoAntigo', disponivel_adocao=False, data_adocao=mes_passado)
        criar_animal(nome='SemAdocao')

        resposta = self.client.get(reverse('animal-relatorio-adocoes'))

        self.assertEqual(resposta.status_code, 200)
        nomes = [a.nome for a in resposta.context['adotados']]
        self.assertEqual(nomes, ['AdotadoHoje'])

    def test_mes_invalido_nao_quebra(self):
        resposta = self.client.get(reverse('animal-relatorio-adocoes') + '?mes=abc')
        self.assertEqual(resposta.status_code, 200)


class BuscaETelasTests(TestCase):
    def setUp(self):
        criar_animal(nome='Rex', especie='cachorro', porte='G', idade=5, cep='70000-000')
        criar_animal(nome='Mimi', especie='gato', porte='P', idade=2, cep='71000000')
        criar_animal(nome='Bob', especie='cachorro', porte='P', idade=2, cep='71000000',
                     disponivel_adocao=False, data_adocao=date.today())

    def nomes(self, query=''):
        resposta = self.client.get(reverse('animal-list') + query)
        self.assertEqual(resposta.status_code, 200)
        return [a.nome for a in resposta.context['object_list']]

    def test_lista_publica_mostra_so_disponiveis(self):
        self.assertEqual(self.nomes(), ['Mimi', 'Rex'])

    def test_logado_ve_tambem_os_adotados(self):
        self.client.force_login(User.objects.create_user('equipe', password='Senha!Forte123'))
        self.assertEqual(self.nomes(), ['Bob', 'Mimi', 'Rex'])

    def test_filtros_combinados(self):
        self.assertEqual(self.nomes('?especie=cachorro&porte=G'), ['Rex'])
        self.assertEqual(self.nomes('?idade=2'), ['Mimi'])

    def test_busca_por_cep_com_ou_sem_traco(self):
        self.assertEqual(self.nomes('?cep=70000000'), ['Rex'])
        self.assertEqual(self.nomes('?cep=71000-000'), ['Mimi'])

    def test_filtro_invalido_mostra_aviso_e_nao_quebra(self):
        resposta = self.client.get(reverse('animal-list') + '?idade=abc')
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, 'A idade deve ser um número inteiro')

    def test_telas_de_escrita_exigem_login(self):
        animal = Animal.objects.get(nome='Rex')
        for url in [reverse('animal-create'), reverse('animal-update', args=[animal.pk]),
                    reverse('animal-delete', args=[animal.pk]), reverse('animal-relatorio-adocoes')]:
            resposta = self.client.get(url)
            self.assertEqual(resposta.status_code, 302, url)
            self.assertIn(reverse('login'), resposta.url)

    def test_cadastro_pela_tela_com_login(self):
        self.client.force_login(User.objects.create_user('equipe', password='Senha!Forte123'))
        resposta = self.client.post(reverse('animal-create'), {
            'nome': 'Luna', 'especie': 'gato', 'idade': 1, 'porte': 'P',
            'cep': '70040-010', 'disponivel_adocao': 'on',
        })
        self.assertRedirects(resposta, reverse('animal-list'))
        self.assertEqual(Animal.objects.get(nome='Luna').cep, '70040010')

    def test_cadastro_pela_tela_valida_cep(self):
        self.client.force_login(User.objects.create_user('equipe', password='Senha!Forte123'))
        resposta = self.client.post(reverse('animal-create'), {
            'nome': 'Luna', 'especie': 'gato', 'idade': 1, 'porte': 'P', 'cep': '123',
        })
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, 'O CEP deve ter 8 dígitos.')


class LoginTests(TestCase):
    def setUp(self):
        User.objects.create_user('equipe', password='Senha!Forte123')

    def test_login_valido_redireciona(self):
        resposta = self.client.post(reverse('login'), {'username': 'equipe', 'password': 'Senha!Forte123'})
        self.assertRedirects(resposta, reverse('animal-list'))

    def test_login_invalido_mostra_erro(self):
        resposta = self.client.post(reverse('login'), {'username': 'equipe', 'password': 'errada'})
        self.assertContains(resposta, 'Usuário ou senha inválidos.')

    def test_next_externo_e_ignorado(self):
        resposta = self.client.post(reverse('login') + '?next=https://site-malicioso.com',
                                    {'username': 'equipe', 'password': 'Senha!Forte123',
                                     'next': 'https://site-malicioso.com'})
        self.assertRedirects(resposta, reverse('animal-list'))

    def test_logout_so_por_post(self):
        self.client.login(username='equipe', password='Senha!Forte123')
        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)
        self.assertRedirects(self.client.post(reverse('logout')), reverse('login'))
