from unittest.mock import Mock, patch

import requests
from django.test import TestCase
from django.urls import reverse

from .models import Abrigo, Tutor
from .services import ViaCEPError, buscar_endereco

DADOS_SE = {
    'cep': '01001-000',
    'logradouro': 'Praça da Sé',
    'bairro': 'Sé',
    'localidade': 'São Paulo',
    'uf': 'SP',
}


def resposta_falsa(dados):
    resposta = Mock()
    resposta.json.return_value = dados
    return resposta


class BuscarEnderecoTests(TestCase):
    @patch('tutores.services.requests.get')
    def test_cep_valido_retorna_endereco_completo(self, mock_get):
        mock_get.return_value = resposta_falsa(DADOS_SE)
        resultado = buscar_endereco('01001000')
        self.assertEqual(resultado['cep'], '01001000')
        self.assertEqual(resultado['endereco'], 'Praça da Sé, Sé, São Paulo, SP')

    @patch('tutores.services.requests.get')
    def test_cep_com_traco_e_limpo_antes_da_consulta(self, mock_get):
        mock_get.return_value = resposta_falsa(DADOS_SE)
        buscar_endereco('01001-000')
        self.assertEqual(
            mock_get.call_args.args[0],
            'https://viacep.com.br/ws/01001000/json/',
        )

    @patch('tutores.services.requests.get')
    def test_cep_inexistente_gera_erro(self, mock_get):
        mock_get.return_value = resposta_falsa({'erro': 'true'})
        with self.assertRaisesMessage(ViaCEPError, 'CEP não encontrado.'):
            buscar_endereco('99999999')

    @patch('tutores.services.requests.get')
    def test_cep_com_menos_de_8_digitos_gera_erro_sem_chamar_a_api(self, mock_get):
        with self.assertRaisesMessage(ViaCEPError, 'CEP deve ter 8 dígitos.'):
            buscar_endereco('123')
        mock_get.assert_not_called()

    @patch('tutores.services.requests.get')
    def test_cep_vazio_gera_erro(self, mock_get):
        with self.assertRaisesMessage(ViaCEPError, 'CEP deve ter 8 dígitos.'):
            buscar_endereco('')
        mock_get.assert_not_called()

    @patch('tutores.services.requests.get')
    def test_timeout_gera_erro_tratado(self, mock_get):
        mock_get.side_effect = requests.exceptions.Timeout
        with self.assertRaisesMessage(ViaCEPError, 'A ViaCEP demorou demais para responder.'):
            buscar_endereco('01001000')

    @patch('tutores.services.requests.get')
    def test_falha_de_rede_gera_erro_tratado(self, mock_get):
        mock_get.side_effect = requests.exceptions.ConnectionError
        with self.assertRaisesMessage(ViaCEPError, 'Não foi possível consultar a ViaCEP.'):
            buscar_endereco('01001000')

    @patch('tutores.services.requests.get')
    def test_resposta_http_com_erro_gera_erro_tratado(self, mock_get):
        resposta = Mock()
        resposta.raise_for_status.side_effect = requests.exceptions.HTTPError
        mock_get.return_value = resposta
        with self.assertRaises(ViaCEPError):
            buscar_endereco('01001000')

    @patch('tutores.services.requests.get')
    def test_resposta_que_nao_e_json_gera_erro_tratado(self, mock_get):
        resposta = Mock()
        resposta.json.side_effect = ValueError
        mock_get.return_value = resposta
        with self.assertRaises(ViaCEPError):
            buscar_endereco('01001000')

    @patch('tutores.services.requests.get')
    def test_chamada_usa_timeout_de_5_segundos(self, mock_get):
        mock_get.return_value = resposta_falsa(DADOS_SE)
        buscar_endereco('01001000')
        self.assertEqual(mock_get.call_args.kwargs['timeout'], 5)

    @patch('tutores.services.requests.get')
    def test_endereco_ignora_partes_vazias(self, mock_get):
        mock_get.return_value = resposta_falsa({
            'logradouro': '',
            'bairro': '',
            'localidade': 'Cidade Pequena',
            'uf': 'XX',
        })
        resultado = buscar_endereco('12345678')
        self.assertEqual(resultado['endereco'], 'Cidade Pequena, XX')


class EndpointCepTests(TestCase):
    @patch('tutores.views.buscar_endereco')
    def test_cep_valido_retorna_200(self, mock_buscar):
        mock_buscar.return_value = {'cep': '01001000', 'endereco': 'Praça da Sé, Sé, São Paulo, SP'}
        resposta = self.client.get(reverse('consultar-cep', args=['01001000']))
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()['cep'], '01001000')

    @patch('tutores.views.buscar_endereco')
    def test_cep_inexistente_retorna_400(self, mock_buscar):
        mock_buscar.side_effect = ViaCEPError('CEP não encontrado.')
        resposta = self.client.get(reverse('consultar-cep', args=['99999999']))
        self.assertEqual(resposta.status_code, 400)
        self.assertEqual(resposta.json()['erro'], 'CEP não encontrado.')

    def test_cep_invalido_retorna_400(self):
        resposta = self.client.get(reverse('consultar-cep', args=['123']))
        self.assertEqual(resposta.status_code, 400)
        self.assertEqual(resposta.json()['erro'], 'CEP deve ter 8 dígitos.')

    @patch('tutores.services.requests.get')
    def test_timeout_da_viacep_retorna_400(self, mock_get):
        mock_get.side_effect = requests.exceptions.Timeout
        resposta = self.client.get(reverse('consultar-cep', args=['01001000']))
        self.assertEqual(resposta.status_code, 400)
        self.assertEqual(resposta.json()['erro'], 'A ViaCEP demorou demais para responder.')

class AbrigoTests(TestCase):
    def entrar_como(self, perfil):
        from django.contrib.auth.models import Group, User
        usuario = User.objects.create_user(username=perfil, password='senha-teste-123')
        usuario.groups.add(Group.objects.get(name=perfil))
        self.client.force_login(usuario)

    def test_lista_de_abrigos_e_publica(self):
        Abrigo.objects.create(nome='Patas Felizes', email='patas@exemplo.com', telefone='1')
        self.assertContains(self.client.get(reverse('abrigo-list')), 'Patas Felizes')

    def test_perfil_abrigo_cadastra_abrigo(self):
        self.entrar_como('Abrigo')
        resposta = self.client.post(reverse('abrigo-create'), {
            'nome': 'Patas Felizes', 'email': 'patas@exemplo.com', 'telefone': '61999999999',
        })
        self.assertRedirects(resposta, reverse('abrigo-list'))
        self.assertTrue(Abrigo.objects.filter(nome='Patas Felizes').exists())

    def test_perfil_tutor_nao_cadastra_abrigo(self):
        self.entrar_como('Tutor')
        self.assertEqual(self.client.get(reverse('abrigo-create')).status_code, 403)


class PrivacidadeTutoresTests(TestCase):
    """Dados de tutores são pessoais: só abrigos veem a lista completa."""

    def setUp(self):
        from django.contrib.auth.models import Group, User
        self.ana = Tutor.objects.create(nome='Ana', email='ana@exemplo.com', telefone='1')
        self.bia = Tutor.objects.create(nome='Bia', email='bia@exemplo.com', telefone='2')
        self.conta_ana = User.objects.create_user(username='ana', password='x')
        self.conta_ana.groups.add(Group.objects.get(name='Tutor'))
        self.ana.usuario = self.conta_ana
        self.ana.save()
        self.conta_abrigo = User.objects.create_user(username='abrigo', password='x')
        self.conta_abrigo.groups.add(Group.objects.get(name='Abrigo'))
        Abrigo.objects.create(nome='Patas', email='patas@exemplo.com', telefone='1', usuario=self.conta_abrigo)

    def test_visitante_vai_para_o_login(self):
        resposta = self.client.get(reverse('tutor-list'))
        self.assertRedirects(resposta, reverse('login') + '?next=' + reverse('tutor-list'))

    def test_tutor_ve_so_o_proprio_cadastro(self):
        self.client.force_login(self.conta_ana)
        resposta = self.client.get(reverse('tutor-list'))
        self.assertContains(resposta, 'ana@exemplo.com')
        self.assertNotContains(resposta, 'bia@exemplo.com')
        self.assertEqual(self.client.get(reverse('tutor-update', args=[self.bia.pk])).status_code, 404)

    def test_abrigo_ve_todos(self):
        self.client.force_login(self.conta_abrigo)
        resposta = self.client.get(reverse('tutor-list'))
        self.assertContains(resposta, 'ana@exemplo.com')
        self.assertContains(resposta, 'bia@exemplo.com')

    def test_abrigo_so_edita_quem_ainda_nao_tem_conta(self):
        # Bia foi cadastrada pelo abrigo (sem conta); Ana já criou a conta dela.
        self.client.force_login(self.conta_abrigo)
        self.assertEqual(self.client.get(reverse('tutor-update', args=[self.bia.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse('tutor-update', args=[self.ana.pk])).status_code, 404)
        resposta = self.client.post(reverse('tutor-update', args=[self.ana.pk]),
                                    {'nome': 'Outra', 'email': 'outra@exemplo.com', 'telefone': '9'})
        self.assertEqual(resposta.status_code, 404)
        self.ana.refresh_from_db()
        self.assertEqual(self.ana.email, 'ana@exemplo.com')

        lista = self.client.get(reverse('tutor-list'))
        self.assertContains(lista, reverse('tutor-update', args=[self.bia.pk]))
        self.assertNotContains(lista, reverse('tutor-update', args=[self.ana.pk]))
        self.assertContains(lista, 'Tem conta própria')

    def test_tutor_continua_editando_o_proprio_cadastro(self):
        self.client.force_login(self.conta_ana)
        self.assertEqual(self.client.get(reverse('tutor-update', args=[self.ana.pk])).status_code, 200)


class CadastrarAdotanteNaAdocaoTests(TestCase):
    """O abrigo cadastra o adotante a partir da tela de adoção e volta para ela."""

    def setUp(self):
        from django.contrib.auth.models import Group, User
        conta = User.objects.create_user(username='abrigo', password='x')
        conta.groups.add(Group.objects.get(name='Abrigo'))
        Abrigo.objects.create(nome='Patas', email='patas@exemplo.com', telefone='1', usuario=conta)
        self.client.force_login(conta)
        self.dados = {'nome': 'Carla', 'email': 'carla@exemplo.com', 'telefone': '61999990000'}

    def test_tela_de_adocao_tem_link_para_cadastrar_adotante(self):
        resposta = self.client.get(reverse('adocao-create') + '?animal=3')
        self.assertContains(resposta, reverse('tutor-create') + '?next=/animais/adocoes/nova/%3Fanimal%3D3')

    def test_volta_para_a_adocao_com_o_adotante_escolhido(self):
        proximo = reverse('adocao-create') + '?animal=3'
        resposta = self.client.post(reverse('tutor-create') + '?next=' + proximo.replace('?', '%3F').replace('=', '%3D'),
                                    self.dados)
        carla = Tutor.objects.get(email='carla@exemplo.com')
        self.assertRedirects(resposta, f'{proximo}&tutor={carla.pk}', fetch_redirect_response=False)
        self.assertEqual(self.client.get(f'{proximo}&tutor={carla.pk}').context['form'].initial['tutor'], str(carla.pk))

    def test_endereco_de_volta_de_outro_site_e_ignorado(self):
        resposta = self.client.post(reverse('tutor-create') + '?next=https://site-malicioso.com/', self.dados)
        self.assertRedirects(resposta, reverse('tutor-list'))


class PaginaAbrigosTests(TestCase):
    def test_mostra_foto_e_contagem_de_animais(self):
        from animais.models import Animal
        abrigo = Abrigo.objects.create(nome='Patas', email='patas@exemplo.com', telefone='1',
                                       foto_url='https://exemplo.com/patas.jpg')
        for status in ['disponivel', 'disponivel', 'adotado']:
            Animal.objects.create(nome='X', especie='gato', idade=1, porte='P', cep='1', abrigo=abrigo, status=status)
        resposta = self.client.get(reverse('abrigo-list'))
        self.assertContains(resposta, 'https://exemplo.com/patas.jpg')
        self.assertContains(resposta, '<strong>2</strong> para adoção', html=True)
        self.assertContains(resposta, f'?abrigo={abrigo.pk}')

    def test_busca_filtra_por_abrigo(self):
        from animais.models import Animal
        patas = Abrigo.objects.create(nome='Patas', email='patas@exemplo.com', telefone='1')
        Animal.objects.create(nome='DoPatas', especie='gato', idade=1, porte='P', cep='1', abrigo=patas)
        Animal.objects.create(nome='DeOutro', especie='gato', idade=1, porte='P', cep='1')
        resposta = self.client.get(reverse('animal-list') + f'?abrigo={patas.pk}')
        self.assertEqual([a.nome for a in resposta.context['object_list']], ['DoPatas'])
        self.assertContains(resposta, 'Mostrando os animais de')
