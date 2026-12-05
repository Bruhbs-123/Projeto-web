from datetime import date, timedelta

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from animais.models import Animal
from saude.models import HistoricoVacina
from tutores.models import Tutor


def criar_animal(**extra):
    dados = dict(nome='Rex', especie='cachorro', idade=3, porte='M', cep='70000000')
    dados.update(extra)
    return Animal.objects.create(**dados)


class BaseAPITest(TestCase):
    def setUp(self):
        cache.clear()  # zera o limite de requisições entre os testes
        self.client = APIClient()
        self.usuario = User.objects.create_user('equipe', password='Senha!Forte123')

    def autenticar(self):
        """Obtém o token JWT pela API, como um cliente de verdade faria."""
        resposta = self.client.post('/api/token/', {'username': 'equipe', 'password': 'Senha!Forte123'},
                                    format='json')
        self.assertEqual(resposta.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION='Bearer ' + resposta.json()['access'])


class TokenTests(BaseAPITest):
    def test_token_retorna_access_e_refresh(self):
        resposta = self.client.post('/api/token/', {'username': 'equipe', 'password': 'Senha!Forte123'},
                                    format='json')
        self.assertEqual(resposta.status_code, 200)
        self.assertIn('access', resposta.json())
        self.assertIn('refresh', resposta.json())

    def test_senha_errada_retorna_401(self):
        resposta = self.client.post('/api/token/', {'username': 'equipe', 'password': 'errada'}, format='json')
        self.assertEqual(resposta.status_code, 401)

    def test_refresh_gera_novo_access(self):
        tokens = self.client.post('/api/token/', {'username': 'equipe', 'password': 'Senha!Forte123'},
                                  format='json').json()
        resposta = self.client.post('/api/token/refresh/', {'refresh': tokens['refresh']}, format='json')
        self.assertEqual(resposta.status_code, 200)
        self.assertIn('access', resposta.json())

    def test_token_invalido_retorna_401(self):
        self.client.credentials(HTTP_AUTHORIZATION='Bearer token-falso')
        resposta = self.client.get('/api/tutores/')
        self.assertEqual(resposta.status_code, 401)


class AnimaisAPITests(BaseAPITest):
    def setUp(self):
        super().setUp()
        self.rex = criar_animal(nome='Rex', especie='cachorro', porte='G', idade=5)
        self.mimi = criar_animal(nome='Mimi', especie='gato', porte='P', idade=2, cep='71000000')
        self.bob = criar_animal(nome='Bob', disponivel_adocao=False, data_adocao=date.today())

    def nomes(self, resposta):
        return [a['nome'] for a in resposta.json()['results']]

    def test_lista_publica_sem_token(self):
        resposta = self.client.get('/api/animais/')
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(self.nomes(resposta), ['Mimi', 'Rex'])  # Bob já foi adotado

    def test_resposta_paginada(self):
        resposta = self.client.get('/api/animais/').json()
        for chave in ['count', 'next', 'previous', 'results']:
            self.assertIn(chave, resposta)

    def test_paginacao_de_20_itens(self):
        for i in range(25):
            criar_animal(nome=f'Animal {i:02d}')
        resposta = self.client.get('/api/animais/').json()
        self.assertEqual(len(resposta['results']), 20)
        self.assertIsNotNone(resposta['next'])

    def test_com_token_lista_tambem_adotados(self):
        self.autenticar()
        resposta = self.client.get('/api/animais/')
        self.assertEqual(self.nomes(resposta), ['Bob', 'Mimi', 'Rex'])

    def test_filtros(self):
        self.assertEqual(self.nomes(self.client.get('/api/animais/?especie=gato')), ['Mimi'])
        self.assertEqual(self.nomes(self.client.get('/api/animais/?porte=g')), ['Rex'])
        self.assertEqual(self.nomes(self.client.get('/api/animais/?idade=2')), ['Mimi'])
        self.assertEqual(self.nomes(self.client.get('/api/animais/?cep=71000-000')), ['Mimi'])
        self.assertEqual(self.nomes(self.client.get('/api/animais/?especie=cachorro&idade=2')), [])

    def test_filtro_invalido_retorna_400(self):
        resposta = self.client.get('/api/animais/?especie=dragao&idade=abc')
        self.assertEqual(resposta.status_code, 400)
        self.assertIn('especie', resposta.json())
        self.assertIn('idade', resposta.json())

    def test_detalhe_publico(self):
        resposta = self.client.get(f'/api/animais/{self.rex.pk}/')
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()['especie_nome'], 'Cachorro')

    def test_detalhe_de_adotado_sem_token_retorna_404(self):
        self.assertEqual(self.client.get(f'/api/animais/{self.bob.pk}/').status_code, 404)

    def test_inexistente_retorna_404(self):
        self.assertEqual(self.client.get('/api/animais/9999/').status_code, 404)

    def test_nao_expoe_dados_pessoais_do_tutor(self):
        tutor = Tutor.objects.create(nome='Ana', email='ana@exemplo.com', telefone='61999999999')
        self.rex.tutor = tutor
        self.rex.save()
        texto = self.client.get(f'/api/animais/{self.rex.pk}/').content.decode()
        self.assertNotIn('ana@exemplo.com', texto)
        self.assertNotIn('61999999999', texto)

    def test_criar_sem_token_retorna_401(self):
        resposta = self.client.post('/api/animais/', {'nome': 'Luna'}, format='json')
        self.assertEqual(resposta.status_code, 401)
        self.assertFalse(Animal.objects.filter(nome='Luna').exists())

    def test_criar_com_token_retorna_201(self):
        self.autenticar()
        resposta = self.client.post('/api/animais/', {
            'nome': 'Luna', 'especie': 'gato', 'idade': 1, 'porte': 'P', 'cep': '70040-010',
        }, format='json')
        self.assertEqual(resposta.status_code, 201)
        self.assertEqual(resposta.json()['cep'], '70040010')
        self.assertTrue(Animal.objects.filter(nome='Luna').exists())

    def test_criar_com_dados_invalidos_retorna_400(self):
        self.autenticar()
        resposta = self.client.post('/api/animais/', {
            'nome': '', 'especie': 'dragao', 'idade': -1, 'porte': 'X', 'cep': '123',
            'data_adocao': str(date.today() + timedelta(days=5)),
        }, format='json')
        self.assertEqual(resposta.status_code, 400)
        for campo in ['nome', 'especie', 'idade', 'porte', 'cep', 'data_adocao']:
            self.assertIn(campo, resposta.json())

    def test_alterar_com_token(self):
        self.autenticar()
        resposta = self.client.patch(f'/api/animais/{self.rex.pk}/', {'idade': 6}, format='json')
        self.assertEqual(resposta.status_code, 200)
        self.rex.refresh_from_db()
        self.assertEqual(self.rex.idade, 6)

    def test_alterar_sem_token_retorna_401(self):
        resposta = self.client.patch(f'/api/animais/{self.rex.pk}/', {'idade': 6}, format='json')
        self.assertEqual(resposta.status_code, 401)

    def test_excluir_com_token_retorna_204(self):
        self.autenticar()
        resposta = self.client.delete(f'/api/animais/{self.rex.pk}/')
        self.assertEqual(resposta.status_code, 204)
        self.assertFalse(Animal.objects.filter(pk=self.rex.pk).exists())

    def test_vacinas_do_animal_exige_token(self):
        HistoricoVacina.objects.create(animal=self.rex, nome_vacina='V10',
                                       data_aplicacao=date.today() - timedelta(days=3))
        self.assertEqual(self.client.get(f'/api/animais/{self.rex.pk}/vacinas/').status_code, 401)
        self.autenticar()
        resposta = self.client.get(f'/api/animais/{self.rex.pk}/vacinas/')
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()['animal'], 'Rex')
        self.assertEqual(resposta.json()['vacinas'][0]['nome_vacina'], 'V10')


class TutoresAPITests(BaseAPITest):
    def test_tutores_exigem_token(self):
        self.assertEqual(self.client.get('/api/tutores/').status_code, 401)

    def test_crud_de_tutor_com_token(self):
        self.autenticar()
        resposta = self.client.post('/api/tutores/', {
            'nome': 'Ana', 'email': 'ana@exemplo.com', 'telefone': '61999999999', 'cep': '70040-010',
        }, format='json')
        self.assertEqual(resposta.status_code, 201)
        tutor_id = resposta.json()['id']
        self.assertEqual(resposta.json()['cep'], '70040010')

        self.assertEqual(self.client.get('/api/tutores/?nome=an').json()['count'], 1)
        self.assertEqual(self.client.patch(f'/api/tutores/{tutor_id}/', {'telefone': '6133333333'},
                                           format='json').status_code, 200)
        self.assertEqual(self.client.delete(f'/api/tutores/{tutor_id}/').status_code, 204)

    def test_email_repetido_retorna_400(self):
        Tutor.objects.create(nome='Ana', email='ana@exemplo.com', telefone='1')
        self.autenticar()
        resposta = self.client.post('/api/tutores/', {'nome': 'Outra', 'email': 'ana@exemplo.com',
                                                      'telefone': '2'}, format='json')
        self.assertEqual(resposta.status_code, 400)
        self.assertIn('email', resposta.json())


class VacinasAPITests(BaseAPITest):
    def setUp(self):
        super().setUp()
        self.animal = criar_animal()

    def test_vacinas_exigem_token(self):
        self.assertEqual(self.client.get('/api/vacinas/').status_code, 401)

    def test_registrar_vacina_valida(self):
        self.autenticar()
        resposta = self.client.post('/api/vacinas/', {
            'animal': self.animal.pk, 'nome_vacina': 'Antirrábica',
            'data_aplicacao': str(date.today()), 'proxima_dose': str(date.today() + timedelta(days=365)),
        }, format='json')
        self.assertEqual(resposta.status_code, 201)
        self.assertEqual(resposta.json()['animal_nome'], 'Rex')

    def test_aplicacao_futura_retorna_400(self):
        self.autenticar()
        resposta = self.client.post('/api/vacinas/', {
            'animal': self.animal.pk, 'nome_vacina': 'V10',
            'data_aplicacao': str(date.today() + timedelta(days=1)),
        }, format='json')
        self.assertEqual(resposta.status_code, 400)
        self.assertIn('data_aplicacao', resposta.json())

    def test_proxima_dose_antes_da_aplicacao_retorna_400(self):
        self.autenticar()
        resposta = self.client.post('/api/vacinas/', {
            'animal': self.animal.pk, 'nome_vacina': 'V10',
            'data_aplicacao': str(date.today()), 'proxima_dose': str(date.today() - timedelta(days=1)),
        }, format='json')
        self.assertEqual(resposta.status_code, 400)
        self.assertIn('proxima_dose', resposta.json())

    def test_filtro_por_animal(self):
        outro = criar_animal(nome='Mimi', especie='gato')
        HistoricoVacina.objects.create(animal=self.animal, nome_vacina='V10', data_aplicacao=date.today())
        HistoricoVacina.objects.create(animal=outro, nome_vacina='V4', data_aplicacao=date.today())
        self.autenticar()
        resposta = self.client.get(f'/api/vacinas/?animal={outro.pk}')
        self.assertEqual([v['nome_vacina'] for v in resposta.json()['results']], ['V4'])
        self.assertEqual(self.client.get('/api/vacinas/?animal=abc').status_code, 400)


class DocumentacaoAPITests(BaseAPITest):
    def test_swagger_redoc_e_schema_respondem(self):
        for url in ['/api/docs/', '/api/redoc/', '/api/schema/']:
            self.assertEqual(self.client.get(url).status_code, 200, url)


class LimiteRequisicoesTests(BaseAPITest):
    def test_anonimo_recebe_429_ao_passar_do_limite(self):
        from rest_framework.throttling import AnonRateThrottle

        limite_original = AnonRateThrottle.THROTTLE_RATES
        AnonRateThrottle.THROTTLE_RATES = {'anon': '3/min', 'user': '1000/hour'}
        try:
            codigos = [self.client.get('/api/animais/').status_code for _ in range(4)]
        finally:
            AnonRateThrottle.THROTTLE_RATES = limite_original
        self.assertEqual(codigos, [200, 200, 200, 429])
