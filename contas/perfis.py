"""Perfis de acesso do sistema.

Cada perfil é um Grupo do Django com uma lista de permissões.
- Abrigo: cuida dos animais, dos abrigos, registra adoções e cuida da saúde
  dos animais que ainda estão com ele.
- Tutor: cuida da saúde do animal que adotou (vacinas e consultas).
Os grupos dizem O QUE cada perfil pode fazer; DE QUAIS animais é decidido em
contas/acesso.py (cada um só mexe nos animais que estão sob seus cuidados).
Visitantes sem login só veem a busca de animais, os relatórios e a API.
O administrador (superusuário) pode tudo.
"""
from django.contrib.auth.management import create_permissions
from django.contrib.auth.models import Group, Permission

PERFIS = {
    'Abrigo': [
        'animais.add_animal', 'animais.change_animal', 'animais.delete_animal',
        'animais.add_adocao', 'animais.view_adocao',  # view_adocao: relatório de adoções
        'tutores.add_abrigo', 'tutores.change_abrigo', 'tutores.delete_abrigo',
        'tutores.add_tutor', 'tutores.change_tutor',
        'saude.add_historicovacina', 'saude.change_historicovacina', 'saude.delete_historicovacina',
        'saude.add_consulta', 'saude.change_consulta', 'saude.delete_consulta',
    ],
    'Tutor': [
        'tutores.add_tutor', 'tutores.change_tutor',
        'saude.add_historicovacina', 'saude.change_historicovacina', 'saude.delete_historicovacina',
        'saude.add_consulta', 'saude.change_consulta', 'saude.delete_consulta',
    ],
}


def criar_perfis(sender=None, apps=None, **kwargs):
    """Cria (ou atualiza) os grupos Abrigo e Tutor. Roda sozinho após cada `migrate`."""
    from django.apps import apps as django_apps

    # Garante que as permissões de todos os apps já existem no banco.
    for app_config in django_apps.get_app_configs():
        create_permissions(app_config, verbosity=0)

    for nome, permissoes in PERFIS.items():
        grupo, _ = Group.objects.get_or_create(name=nome)
        lista = []
        for codigo in permissoes:
            app_label, codename = codigo.split('.')
            lista.append(Permission.objects.get(content_type__app_label=app_label, codename=codename))
        grupo.permissions.set(lista)
