from django.contrib.auth.models import Group, User
from django.test import TestCase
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
            'perfil': 'Abrigo', 'password1': 'umaSenhaForte!2026', 'password2': 'umaSenhaForte!2026',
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
