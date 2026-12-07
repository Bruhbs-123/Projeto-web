from datetime import date, timedelta
from unittest.mock import Mock, patch

import requests
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from . import services
from .forms import AdocaoForm
from tutores.models import Tutor

from .models import Adocao, Animal, SolicitacaoAdocao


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
    def setUp(self):
        # o relatório mostra nomes de tutores: só abrigo e administrador podem ver
        self.client.force_login(usuario_com_perfil('Abrigo'))

    def test_visitante_vai_para_o_login(self):
        self.client.logout()
        for sufixo in ['', '?formato=csv']:
            resposta = self.client.get(reverse('animal-relatorio-adocoes') + sufixo)
            self.assertEqual(resposta.status_code, 302)
            self.assertIn(reverse('login'), resposta['Location'])

    def test_tutor_nao_pode_ver_nem_baixar(self):
        self.client.force_login(usuario_com_perfil('Tutor'))
        for sufixo in ['', '?formato=csv']:
            resposta = self.client.get(reverse('animal-relatorio-adocoes') + sufixo)
            self.assertEqual(resposta.status_code, 403)

    def test_link_do_relatorio_so_aparece_para_quem_pode(self):
        self.assertContains(self.client.get(reverse('adocao-list')), 'Relatório do mês')
        self.client.logout()
        self.assertNotContains(self.client.get(reverse('adocao-list')), 'Relatório do mês')

    def test_lista_de_adocoes_esconde_tutor_de_quem_nao_pode_ver(self):
        tutor = Tutor.objects.create(nome='Carla Souza', email='carla@exemplo.com', telefone='1')
        Adocao.objects.create(animal=criar_animal(nome='Pipoca'), tutor=tutor, observacoes='Mora em apartamento')

        resposta = self.client.get(reverse('adocao-list'))  # logado como abrigo
        self.assertContains(resposta, 'Carla Souza')
        self.assertContains(resposta, 'Mora em apartamento')

        for usuario in [None, usuario_com_perfil('Tutor')]:  # visitante e tutor
            self.client.logout()
            if usuario:
                self.client.force_login(usuario)
            resposta = self.client.get(reverse('adocao-list'))
            self.assertContains(resposta, 'Pipoca')  # quem foi adotado continua público
            self.assertNotContains(resposta, 'Carla Souza')
            self.assertNotContains(resposta, 'Mora em apartamento')
            self.assertNotContains(resposta, 'Tutor (adotante)')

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

    def test_pagina_tem_botoes_de_imprimir_e_exportar(self):
        resposta = self.client.get(reverse('animal-relatorio-adocoes') + '?mes=2026-11')
        self.assertContains(resposta, 'window.print()')
        self.assertContains(resposta, '?mes=2026-11&amp;formato=csv')

    def test_exporta_csv_do_mes_escolhido(self):
        tutor = Tutor.objects.create(nome='Ana', email='ana@exemplo.com', telefone='1')
        Adocao.objects.create(animal=criar_animal(nome='Pipoca', raca='Vira-lata'), tutor=tutor, data=date(2026, 11, 5))
        Adocao.objects.create(animal=criar_animal(nome='OutroMes'), tutor=tutor, data=date(2026, 10, 5))

        resposta = self.client.get(reverse('animal-relatorio-adocoes') + '?mes=2026-11&formato=csv')

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta['Content-Type'], 'text/csv; charset=utf-8')
        self.assertIn('adocoes-2026-11.csv', resposta['Content-Disposition'])
        linhas = resposta.content.decode('utf-8-sig').splitlines()
        self.assertEqual(linhas[0], 'Animal;Espécie;Raça;Tutor;Data da adoção')
        self.assertEqual(linhas[1:], ['Pipoca;Cachorro;Vira-lata;Ana;05/11/2026'])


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
        self.assertEqual(self.nomes('/api/v1/animais/'), ['Rex', 'Mimi'])

    def test_filtros(self):
        self.assertEqual(self.nomes('/api/v1/animais/?especie=gato'), ['Mimi'])
        self.assertEqual(self.nomes('/api/v1/animais/?porte=g'), ['Rex'])
        self.assertEqual(self.nomes('/api/v1/animais/?idade_max=2'), ['Mimi'])

    def test_detalhe(self):
        rex = Animal.objects.get(nome='Rex')
        resposta = self.client.get(f'/api/v1/animais/{rex.pk}/')
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()['porte_nome'], 'Grande')

    def test_detalhe_de_adotado_retorna_404(self):
        adotado = Animal.objects.get(nome='Adotado')
        self.assertEqual(self.client.get(f'/api/v1/animais/{adotado.pk}/').status_code, 404)

    def test_cadastrar_sem_token_retorna_401(self):
        resposta = self.client.post('/api/v1/animais/', {'nome': 'X'})
        self.assertEqual(resposta.status_code, 401)

    def test_token_e_cadastro_com_token(self):
        from django.contrib.auth.models import User
        User.objects.create_user('equipe', password='Senha!Forte123')
        tokens = self.client.post('/api/v1/token/', {'username': 'equipe', 'password': 'Senha!Forte123'},
                                  content_type='application/json')
        self.assertEqual(tokens.status_code, 200)
        cabecalho = {'HTTP_AUTHORIZATION': 'Bearer ' + tokens.json()['access']}
        resposta = self.client.post('/api/v1/animais/', {
            'nome': 'Luna', 'especie': 'gato', 'idade': 1, 'porte': 'P', 'cep': '70040010',
        }, content_type='application/json', **cabecalho)
        self.assertEqual(resposta.status_code, 201)
        self.assertEqual(resposta.json()['cep'], '70040-010')
        invalido = self.client.post('/api/v1/animais/', {
            'nome': 'X', 'especie': 'gato', 'idade': -1, 'porte': 'P', 'cep': '123',
        }, content_type='application/json', **cabecalho)
        self.assertEqual(invalido.status_code, 400)

    def test_senha_errada_no_token_retorna_401(self):
        resposta = self.client.post('/api/v1/token/', {'username': 'x', 'password': 'y'},
                                    content_type='application/json')
        self.assertEqual(resposta.status_code, 401)

    def test_animal_sem_abrigo_vem_com_abrigo_nome_nulo(self):
        rex = Animal.objects.get(nome='Rex')
        self.assertIsNone(self.client.get(f'/api/v1/animais/{rex.pk}/').json()['abrigo_nome'])


class DocumentacaoApiTests(TestCase):
    def test_schema_openapi_descreve_rotas_e_filtros(self):
        resposta = self.client.get(reverse('api-schema'), {'format': 'json'})
        self.assertEqual(resposta.status_code, 200)
        schema = resposta.json()
        self.assertEqual(schema['info']['version'], '1.0.0')
        self.assertIn('/api/v1/animais/', schema['paths'])
        self.assertIn('/api/v1/animais/{id}/', schema['paths'])
        filtros = [p['name'] for p in schema['paths']['/api/v1/animais/']['get']['parameters']]
        for nome in ['especie', 'porte', 'idade_max', 'cep', 'abrigo', 'page']:
            self.assertIn(nome, filtros)
        self.assertEqual(sorted(schema['paths']['/api/v1/animais/']), ['get', 'post'])
        self.assertIn('/api/v1/token/', schema['paths'])

    def test_paginas_de_documentacao_abrem(self):
        self.assertEqual(self.client.get(reverse('api-docs')).status_code, 200)
        # A documentação existe, mas não aparece no menu (é para outros sistemas, não para quem usa o site).
        self.assertNotContains(self.client.get(reverse('home')), '>API</a>')
        self.assertEqual(self.client.get(reverse('api-redoc')).status_code, 200)

    def test_endereco_api_leva_para_a_documentacao(self):
        self.assertRedirects(self.client.get('/api/'), reverse('api-docs'))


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


def imagem_png(nome='rex.png'):
    """Gera uma imagem PNG pequena de verdade (o ImageField confere se é imagem)."""
    from io import BytesIO
    from PIL import Image
    from django.core.files.uploadedfile import SimpleUploadedFile
    arquivo = BytesIO()
    Image.new('RGB', (10, 10), 'orange').save(arquivo, 'PNG')
    return SimpleUploadedFile(nome, arquivo.getvalue(), content_type='image/png')


class FotoDoAnimalTests(TestCase):
    """O abrigo envia a foto real; a foto da raça (API) só aparece se não houver a real, com aviso."""

    def setUp(self):
        import shutil
        import tempfile
        from django.test import override_settings
        # As fotos dos testes vão para uma pasta temporária, apagada no final.
        self.pasta = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.pasta, ignore_errors=True)
        configuracao = override_settings(MEDIA_ROOT=self.pasta)
        configuracao.enable()
        self.addCleanup(configuracao.disable)
        self.usuario = usuario_com_perfil('Abrigo')
        self.client.force_login(self.usuario)
        self.dados = {'nome': 'Bolt', 'especie': 'cachorro', 'idade': 2, 'porte': 'M',
                      'cep': '70000000', 'status': 'disponivel'}

    def test_abrigo_envia_a_foto_real(self):
        resposta = self.client.post(reverse('animal-create'), {**self.dados, 'foto': imagem_png()})
        self.assertRedirects(resposta, reverse('animal-list'))
        animal = Animal.objects.get(nome='Bolt')
        self.assertTrue(animal.foto.name.startswith('animais/'))
        self.assertFalse(animal.foto_ilustrativa)
        ficha = self.client.get(reverse('animal-detail', args=[animal.pk]))
        self.assertContains(ficha, animal.foto.url)
        self.assertNotContains(ficha, 'Foto ilustrativa da raça')

    def test_formulario_envia_arquivos(self):
        resposta = self.client.get(reverse('animal-create'))
        self.assertContains(resposta, 'enctype="multipart/form-data"')
        self.assertContains(resposta, 'name="foto"')

    def test_arquivo_que_nao_e_imagem_e_recusado(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        falso = SimpleUploadedFile('virus.png', b'isto nao e uma imagem', content_type='image/png')
        resposta = self.client.post(reverse('animal-create'), {**self.dados, 'foto': falso})
        self.assertEqual(resposta.status_code, 200)
        self.assertFalse(Animal.objects.filter(nome='Bolt').exists())
        self.assertTrue(resposta.context['form'].errors['foto'])

    def test_foto_grande_demais_e_recusada(self):
        with patch('animais.forms.TAMANHO_MAXIMO_FOTO', 10):  # limite minúsculo só para o teste
            resposta = self.client.post(reverse('animal-create'), {**self.dados, 'foto': imagem_png()})
        self.assertContains(resposta, 'passa de 5 MB')
        self.assertFalse(Animal.objects.filter(nome='Bolt').exists())

    def test_sem_foto_real_mostra_a_da_raca_com_aviso(self):
        animal = criar_animal(foto_url='https://images.dog.ceo/breeds/labrador/1.jpg')
        self.assertTrue(animal.foto_ilustrativa)
        for pagina in [reverse('animal-list'), reverse('animal-detail', args=[animal.pk])]:
            resposta = self.client.get(pagina)
            self.assertContains(resposta, 'https://images.dog.ceo/breeds/labrador/1.jpg')
            self.assertContains(resposta, 'Foto ilustrativa da raça')

    def test_api_informa_a_foto_e_se_e_ilustrativa(self):
        criar_animal(nome='Ilustrado', foto_url='https://images.dog.ceo/breeds/labrador/1.jpg')
        self.client.post(reverse('animal-create'), {**self.dados, 'foto': imagem_png()})
        dados = {a['nome']: a for a in self.client.get('/api/v1/animais/').json()['results']}
        self.assertTrue(dados['Ilustrado']['foto_ilustrativa'])
        self.assertIsNone(dados['Ilustrado']['foto'])
        self.assertFalse(dados['Bolt']['foto_ilustrativa'])
        self.assertTrue(dados['Bolt']['foto'].startswith('http://testserver/media/animais/'))


class FichaEscondeTutorTests(TestCase):
    def test_nome_do_tutor_so_aparece_para_quem_pode(self):
        tutor = Tutor.objects.create(nome='Carla Souza', email='carla@exemplo.com', telefone='1')
        animal = criar_animal(status='adotado', tutor=tutor)
        url = reverse('animal-detail', args=[animal.pk])
        self.assertNotContains(self.client.get(url), 'Carla Souza')  # visitante
        self.client.force_login(usuario_com_perfil('Tutor'))
        self.assertNotContains(self.client.get(url), 'Carla Souza')  # outro tutor
        self.client.force_login(usuario_com_perfil('Abrigo'))
        self.assertContains(self.client.get(url), 'Carla Souza')


class PedidoDeAdocaoTests(TestCase):
    """Caso de uso UC06 - Solicitar Adoção: o tutor pede pelo site, o abrigo aprova ou recusa."""

    def setUp(self):
        from tutores.models import Abrigo
        self.conta_abrigo = usuario_com_perfil('Abrigo', 'Patas')
        self.abrigo = self.conta_abrigo.abrigo
        self.animal = criar_animal(nome='Thor', abrigo=self.abrigo)
        self.conta_ana = usuario_com_perfil('Tutor', 'Ana')
        self.ana = self.conta_ana.tutor
        self.url = reverse('solicitar-adocao', args=[self.animal.pk])

    def pedir(self, conta=None, mensagem='Moro em casa com quintal.'):
        self.client.force_login(conta or self.conta_ana)
        return self.client.post(self.url, {'mensagem': mensagem})

    def test_visitante_ve_o_botao_e_vai_para_o_login(self):
        ficha = self.client.get(reverse('animal-detail', args=[self.animal.pk]))
        self.assertContains(ficha, 'Quero adotar')
        self.assertRedirects(self.client.get(self.url), reverse('login') + '?next=' + self.url)

    def test_tutor_pede_animal_fica_em_processo_e_abrigo_e_avisado(self):
        from django.core import mail
        self.client.force_login(self.conta_ana)
        tela = self.client.get(self.url)
        self.assertContains(tela, 'Ana@exemplo.com')  # mostra os dados de contato do cadastro
        resposta = self.pedir()
        self.assertRedirects(resposta, reverse('solicitacao-list'))
        pedido = SolicitacaoAdocao.objects.get()
        self.assertEqual((pedido.tutor, pedido.status), (self.ana, 'pendente'))
        self.animal.refresh_from_db()
        self.assertEqual(self.animal.status, 'em_processo')
        self.assertEqual(mail.outbox[0].to, ['Patas@exemplo.com'])
        self.assertIn('Moro em casa com quintal.', mail.outbox[0].body)

    def test_segundo_tutor_nao_consegue_pedir_e_ve_parecidos(self):
        self.pedir()
        criar_animal(nome='Bidu', abrigo=self.abrigo)  # outro cachorro disponível
        bia = usuario_com_perfil('Tutor', 'Bia')
        resposta = self.pedir(bia)
        self.assertRedirects(resposta, reverse('animal-detail', args=[self.animal.pk]))
        self.assertEqual(SolicitacaoAdocao.objects.count(), 1)
        ficha = self.client.get(reverse('animal-detail', args=[self.animal.pk]))
        self.assertContains(ficha, 'já tem um pedido de adoção em andamento')
        self.assertNotContains(ficha, 'Quero adotar')
        self.assertContains(ficha, 'Bidu')  # fluxo 3a: sugere animais parecidos

    def test_banco_nao_aceita_dois_pedidos_pendentes_para_o_mesmo_animal(self):
        from django.db import IntegrityError, transaction
        SolicitacaoAdocao.objects.create(animal=self.animal, tutor=self.ana)
        outro = Tutor.objects.create(nome='Bia', email='bia@exemplo.com', telefone='2')
        with self.assertRaises(IntegrityError), transaction.atomic():
            SolicitacaoAdocao.objects.create(animal=self.animal, tutor=outro)
        # Pedidos já encerrados não contam: pode haver um novo pendente.
        SolicitacaoAdocao.objects.update(status='recusada')
        SolicitacaoAdocao.objects.create(animal=self.animal, tutor=outro)

    def test_abrigo_nao_ve_o_botao_nem_consegue_pedir(self):
        self.client.force_login(self.conta_abrigo)
        self.assertNotContains(self.client.get(reverse('animal-detail', args=[self.animal.pk])), 'Quero adotar')
        self.client.post(self.url, {'mensagem': ''})
        self.assertFalse(SolicitacaoAdocao.objects.exists())

    def test_abrigo_ve_so_pedidos_dos_seus_animais_e_o_contador(self):
        self.pedir()
        self.client.force_login(self.conta_abrigo)
        lista = self.client.get(reverse('solicitacao-list'))
        self.assertContains(lista, 'Ana@exemplo.com')
        self.assertContains(lista, '<span class="contador">1</span>', html=True)
        self.client.force_login(usuario_com_perfil('Abrigo', 'Outro'))
        self.assertNotContains(self.client.get(reverse('solicitacao-list')), 'Ana@exemplo.com')

    def test_abrigo_recusa_e_animal_volta_a_ficar_disponivel(self):
        self.pedir()
        pedido = SolicitacaoAdocao.objects.get()
        self.client.force_login(self.conta_abrigo)
        self.client.post(reverse('solicitacao-responder', args=[pedido.pk, 'recusar']))
        pedido.refresh_from_db()
        self.animal.refresh_from_db()
        self.assertEqual((pedido.status, self.animal.status), ('recusada', 'disponivel'))

    def test_abrigo_aprova_e_vai_registrar_a_adocao(self):
        self.pedir()
        pedido = SolicitacaoAdocao.objects.get()
        self.client.force_login(self.conta_abrigo)
        resposta = self.client.post(reverse('solicitacao-responder', args=[pedido.pk, 'aprovar']))
        self.assertRedirects(resposta, f"{reverse('adocao-create')}?animal={self.animal.pk}&tutor={self.ana.pk}")
        Adocao.objects.create(animal=self.animal, tutor=self.ana)
        pedido.refresh_from_db()
        self.animal.refresh_from_db()
        self.assertEqual((pedido.status, self.animal.status, self.animal.tutor), ('aprovada', 'adotado', self.ana))

    def test_outro_abrigo_nao_responde_pedido(self):
        self.pedir()
        pedido = SolicitacaoAdocao.objects.get()
        self.client.force_login(usuario_com_perfil('Abrigo', 'Outro'))
        resposta = self.client.post(reverse('solicitacao-responder', args=[pedido.pk, 'recusar']))
        self.assertEqual(resposta.status_code, 404)

    def test_tutor_cancela_e_so_o_proprio_pedido(self):
        self.pedir()
        pedido = SolicitacaoAdocao.objects.get()
        self.client.force_login(usuario_com_perfil('Tutor', 'Bia'))
        self.assertEqual(self.client.post(reverse('solicitacao-responder', args=[pedido.pk, 'cancelar'])).status_code, 404)
        self.client.force_login(self.conta_ana)
        self.client.post(reverse('solicitacao-responder', args=[pedido.pk, 'cancelar']))
        pedido.refresh_from_db()
        self.animal.refresh_from_db()
        self.assertEqual((pedido.status, self.animal.status), ('cancelada', 'disponivel'))
        ficha = self.client.get(reverse('animal-detail', args=[self.animal.pk]))
        self.assertContains(ficha, 'Cancelado pelo adotante')
        self.assertContains(ficha, 'Quero adotar')  # pode pedir de novo
