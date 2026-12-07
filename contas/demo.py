"""Contas de demonstração, usadas na apresentação.

Elas não têm senha (set_unusable_password): ninguém consegue entrar nelas
pela tela de login. O único jeito de usá-las é o botão do modo demonstração,
que só existe quando DEMO_MODE está ligado.

Cada conta fica ligada a um cadastro: demo_abrigo ao "Abrigo Patas Felizes"
e demo_tutor à tutora "Ana Ribeiro".
"""
from django.contrib.auth.models import Group, User

from tutores.models import Abrigo, Tutor

ABRIGO_DEMO = {'nome': 'Abrigo Patas Felizes', 'responsavel': 'Carla Souza',
               'email': 'contato@patasfelizes.exemplo', 'telefone': '(61) 3333-1001',
               'cep': '70040010', 'endereco': 'Setor Bancário Sul, Brasília, DF',
               'foto_url': 'https://cdn2.thedogapi.com/images/SkmRJl9VQ_1280.jpg',
               'descricao': 'Resgatamos cães e gatos em Brasília desde 2015. Todos os animais saem '
                            'vacinados, vermifugados e castrados.'}
TUTOR_DEMO = {'nome': 'Ana Ribeiro', 'email': 'ana.ribeiro@exemplo.com', 'telefone': '(61) 99999-0001',
              'cep': '70040010', 'endereco': 'Setor Bancário Sul, Brasília, DF'}

CONTAS_DEMO = {
    'abrigo': {'username': 'demo_abrigo', 'nome': 'Abrigo Patas Felizes', 'grupo': 'Abrigo',
               'modelo': Abrigo, 'cadastro': ABRIGO_DEMO},
    'tutor': {'username': 'demo_tutor', 'nome': 'Ana (tutora)', 'grupo': 'Tutor',
              'modelo': Tutor, 'cadastro': TUTOR_DEMO},
}


def obter_usuario_demo(perfil):
    """Devolve a conta de demonstração do perfil, criando o que ainda não existir."""
    dados = CONTAS_DEMO[perfil]
    usuario, criado = User.objects.get_or_create(
        username=dados['username'],
        defaults={'first_name': dados['nome']},
    )
    if criado:
        usuario.set_unusable_password()
        usuario.save()
    usuario.groups.add(Group.objects.get(name=dados['grupo']))

    # Liga a conta ao cadastro do abrigo/tutor (é isso que define "quais animais são dela").
    cadastro, _ = dados['modelo'].objects.get_or_create(
        email=dados['cadastro']['email'], defaults=dados['cadastro'])
    if cadastro.usuario_id != usuario.pk:
        cadastro.usuario = usuario
        cadastro.save()
    return usuario
