from io import StringIO

from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from animais.models import Animal


class PerfisTests(TestCase):
    def test_perfis_sao_criados_no_migrate(self):
        abrigo = Group.objects.get(name='Abrigo')
        tutor = Group.objects.get(name='Tutor')
        self.assertTrue(abrigo.permissions.filter(codename='add_animal').exists())
        self.assertTrue(tutor.permissions.filter(codename='add_historicovacina').exists())
        self.assertFalse(tutor.permissions.filter(codename='add_animal').exists())


class CadastroTests(TestCase):
    def test_cadastro_cria_usuario_no_perfil_escolhido_e_ja_entra(self):
        resposta = self.client.post(reverse('cadastro'), {
            'username': 'patas', 'first_name': 'Patas Felizes', 'email': 'patas@exemplo.com',
            'perfil': 'Abrigo', 'telefone': '61999990000', 'password1': 'umaSenhaForte!2026', 'password2': 'umaSenhaForte!2026',
        })
        self.assertRedirects(resposta, reverse('home'))
        usuario = User.objects.get(username='patas')
        self.assertTrue(usuario.groups.filter(name='Abrigo').exists())
        self.assertEqual(int(self.client.session['_auth_user_id']), usuario.pk)

    def test_senhas_diferentes_nao_cadastram(self):
        self.client.post(reverse('cadastro'), {
            'username': 'x', 'first_name': 'X', 'email': 'x@exemplo.com', 'perfil': 'Tutor',
            'password1': 'umaSenhaForte!2026', 'password2': 'outraSenha!2026',
        })
        self.assertFalse(User.objects.filter(username='x').exists())


class PaginasTests(TestCase):
    def test_pagina_inicial_mostra_contagem(self):
        Animal.objects.create(nome='Rex', especie='cachorro', idade=3, porte='M', cep='01001000')
        resposta = self.client.get(reverse('home'))
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.context['total_disponiveis'], 1)

    def test_pagina_de_login(self):
        self.assertEqual(self.client.get(reverse('login')).status_code, 200)


class ModoDemonstracaoTests(TestCase):
    @override_settings(DEMO_MODE=True)
    def test_virar_visitante_numa_pagina_privada_vai_para_o_inicio(self):
        # Antes: o abrigo estava em "Adotantes", virava visitante e caía na tela de login.
        self.client.post(reverse('entrar-demo', args=['abrigo']), {'next': '/'})
        privadas = ['/tutores/', '/saude/vacinas/', '/animais/novo/', '/animais/relatorio/adocoes/',
                    '/saude/vacinas/pendentes/', '/contas/login/?next=/tutores/', '/admin/']
        for pagina in privadas:
            resposta = self.client.post(reverse('entrar-demo', args=['visitante']), {'next': pagina})
            self.assertRedirects(resposta, reverse('home'), msg_prefix=pagina)

    @override_settings(DEMO_MODE=True)
    def test_barra_na_tela_de_login_leva_para_a_pagina_pedida(self):
        resposta = self.client.post(reverse('entrar-demo', args=['abrigo']), {'next': '/contas/login/?next=/tutores/'})
        self.assertRedirects(resposta, '/tutores/')

    @override_settings(DEMO_MODE=True)
    def test_virar_visitante_numa_pagina_publica_continua_nela(self):
        for pagina in ['/animais/', '/tutores/abrigos/', '/animais/adocoes/', '/animais/?especie=gato']:
            resposta = self.client.post(reverse('entrar-demo', args=['visitante']), {'next': pagina})
            self.assertRedirects(resposta, pagina, msg_prefix=pagina)

    @override_settings(DEMO_MODE=True)
    def test_tela_de_login_tem_botoes_demo_que_levam_para_a_pagina_pedida(self):
        resposta = self.client.get(reverse('login') + '?next=/saude/vacinas/')
        self.assertContains(resposta, reverse('entrar-demo', args=['abrigo']))
        self.assertContains(resposta, reverse('entrar-demo', args=['tutor']))
        self.assertContains(resposta, 'name="next" value="/saude/vacinas/"', count=3)  # login normal + 2 demo

    @override_settings(DEMO_MODE=False)
    def test_sem_modo_demo_a_tela_de_login_nao_tem_botoes(self):
        resposta = self.client.get(reverse('login'))
        self.assertNotContains(resposta, reverse('entrar-demo', args=['abrigo']))

    @override_settings(DEMO_MODE=True)
    def test_codigo_de_seguranca_vencido_volta_com_aviso(self):
        # Simula uma página antiga: o formulário manda um código CSRF que não vale mais.
        cliente = self.client_class(enforce_csrf_checks=True)
        cliente.get(reverse('home'))
        resposta = cliente.post(reverse('entrar-demo', args=['visitante']),
                                {'csrfmiddlewaretoken': 'x' * 64, 'next': '/animais/'},
                                HTTP_REFERER='http://testserver/animais/')
        self.assertRedirects(resposta, 'http://testserver/animais/', fetch_redirect_response=False)
        aviso = [str(m) for m in cliente.get('/animais/').context['messages']]
        self.assertTrue(any('desatualizada' in m for m in aviso))

    @override_settings(DEMO_MODE=True)
    def test_botao_abrigo_entra_sem_senha(self):
        resposta = self.client.post(reverse('entrar-demo', args=['abrigo']), {'next': '/animais/'})
        self.assertRedirects(resposta, '/animais/')
        usuario = User.objects.get(username='demo_abrigo')
        self.assertEqual(int(self.client.session['_auth_user_id']), usuario.pk)
        self.assertTrue(usuario.groups.filter(name='Abrigo').exists())
        # Com a conta demo, o abrigo já consegue abrir o cadastro de animal.
        self.assertEqual(self.client.get(reverse('animal-create')).status_code, 200)

    @override_settings(DEMO_MODE=True)
    def test_visitante_sai_da_conta(self):
        self.client.post(reverse('entrar-demo', args=['tutor']))
        self.client.post(reverse('entrar-demo', args=['visitante']))
        self.assertNotIn('_auth_user_id', self.client.session)

    @override_settings(DEMO_MODE=True)
    def test_conta_demo_nao_tem_senha(self):
        self.client.post(reverse('entrar-demo', args=['tutor']))
        self.assertFalse(User.objects.get(username='demo_tutor').has_usable_password())

    @override_settings(DEMO_MODE=True)
    def test_nao_aceita_get_nem_link_externo(self):
        self.assertEqual(self.client.get(reverse('entrar-demo', args=['abrigo'])).status_code, 405)
        resposta = self.client.post(reverse('entrar-demo', args=['abrigo']), {'next': 'https://site-malicioso.com'})
        self.assertRedirects(resposta, reverse('home'))

    @override_settings(DEMO_MODE=False)
    def test_desligado_em_producao(self):
        self.assertEqual(self.client.post(reverse('entrar-demo', args=['abrigo'])).status_code, 404)
        self.assertNotContains(self.client.get(reverse('home')), 'Modo demonstração')

    def test_comando_criar_demo_nao_duplica(self):
        call_command('criar_demo', stdout=StringIO())
        call_command('criar_demo', stdout=StringIO())
        self.assertEqual(Animal.objects.filter(nome='Thor').count(), 1)
        self.assertEqual(Animal.objects.get(nome='Bento').status, 'adotado')
        self.assertTrue(User.objects.filter(username='demo_abrigo').exists())


class CadastroLigaContaTests(TestCase):
    def cadastrar(self, perfil, email):
        return self.client.post(reverse('cadastro'), {
            'username': 'nova', 'first_name': 'Nova Conta', 'email': email, 'telefone': '1',
            'perfil': perfil, 'password1': 'umaSenhaForte!2026', 'password2': 'umaSenhaForte!2026',
        })

    def test_conta_de_abrigo_ganha_cadastro_de_abrigo(self):
        self.cadastrar('Abrigo', 'novo@abrigo.com')
        self.assertEqual(User.objects.get(username='nova').abrigo.email, 'novo@abrigo.com')

    def test_tutor_com_email_ja_cadastrado_assume_os_pets(self):
        from tutores.models import Tutor
        tutor = Tutor.objects.create(nome='Ana', email='ana@exemplo.com', telefone='1')
        self.cadastrar('Tutor', 'ana@exemplo.com')
        tutor.refresh_from_db()
        self.assertEqual(tutor.usuario.username, 'nova')

    def test_email_ja_ligado_a_outra_conta_e_recusado(self):
        from tutores.models import Tutor
        dona = User.objects.create_user(username='dona', password='x')
        Tutor.objects.create(nome='Ana', email='ana@exemplo.com', telefone='1', usuario=dona)
        resposta = self.cadastrar('Tutor', 'ana@exemplo.com')
        self.assertContains(resposta, 'Já existe uma conta ligada a este e-mail.')


class MenuTests(TestCase):
    """Barra de navegação: poucos itens, item atual destacado e abas dentro das seções."""

    def menu(self, resposta):
        html = resposta.content.decode()
        return html[html.index('id="menu-principal"'):html.index('</nav>', html.index('id="menu-principal"'))]

    def entrar(self, perfil):
        from animais.tests import usuario_com_perfil
        usuario = usuario_com_perfil(perfil)
        self.client.force_login(usuario)
        return usuario

    def test_visitante_ve_so_inicio_abrigos_e_entrar(self):
        menu = self.menu(self.client.get(reverse('home')))
        for item in ['>Início<', '>Abrigos<', '>Entrar<', '>Criar conta<']:
            self.assertIn(item, menu)
        for item in ['Encontrar um pet', '>Adoções', 'Saúde', 'Vacinas', 'Consultas', 'Meus pedidos']:
            self.assertNotIn(item, menu)

    def test_tutor_tem_meus_pedidos_saude_e_menu_da_conta(self):
        self.entrar('Tutor')
        menu = self.menu(self.client.get(reverse('home')))
        for item in ['>Início<', '>Abrigos<', '>Meus pedidos<', '>Saúde<', '>Meu cadastro<', '>Sair<']:
            self.assertIn(item, menu)
        self.assertNotIn('>Adoções', menu)

    def test_abrigo_tem_adocoes_e_saude(self):
        self.entrar('Abrigo')
        menu = self.menu(self.client.get(reverse('home')))
        for item in ['>Início<', '>Abrigos<', '>Adoções', '>Saúde<', '>Meu abrigo<', '>Sair<']:
            self.assertIn(item, menu)
        self.assertNotIn('Meus pedidos', menu)

    def test_item_da_pagina_atual_fica_destacado(self):
        self.entrar('Abrigo')
        casos = {reverse('home'): 'Início', reverse('saude:consulta_list'): 'Saúde',
                 reverse('adocao-list'): 'Adoções', reverse('abrigo-list'): 'Abrigos'}
        for pagina, item in casos.items():
            menu = self.menu(self.client.get(pagina))
            self.assertRegex(menu, rf'class="ativo" aria-current="page">{item}', msg=pagina)

    def test_saude_tem_abas_vacinas_consultas_e_pendentes(self):
        self.entrar('Tutor')
        resposta = self.client.get(reverse('saude:consulta_list'))
        self.assertContains(resposta, 'aria-label="Saúde"')
        self.assertContains(resposta, 'class="ativo" aria-current="page">Consultas<')
        self.assertContains(resposta, '>Doses pendentes<')

    def test_abas_de_adocoes_so_para_o_abrigo(self):
        resposta = self.client.get(reverse('adocao-list'))  # visitante: lista pública, sem abas
        self.assertNotContains(resposta, 'aria-label="Adoções"')
        self.entrar('Abrigo')
        resposta = self.client.get(reverse('tutor-list'))
        self.assertContains(resposta, 'aria-label="Adoções"')
        self.assertContains(resposta, 'class="ativo" aria-current="page">Adotantes<')
        self.assertContains(resposta, '>Relatório do mês<')

    def test_pagina_inicial_tem_a_busca(self):
        resposta = self.client.get(reverse('home') + '?especie=gato')
        self.assertContains(resposta, 'id="busca"')
        self.assertContains(resposta, 'name="especie"')
        self.assertEqual(resposta.context['filtros']['especie'], 'gato')
