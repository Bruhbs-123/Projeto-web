from django.apps import AppConfig
from django.db.models.signals import post_migrate


class ContasConfig(AppConfig):
    name = 'contas'

    def ready(self):
        from .perfis import criar_perfis

        # Depois de cada `python manage.py migrate`, cria os perfis Abrigo e Tutor.
        post_migrate.connect(criar_perfis, sender=self)
