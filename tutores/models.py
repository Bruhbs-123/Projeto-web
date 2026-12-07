from django.conf import settings
from django.db import models


class Tutor(models.Model):
    nome = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    telefone = models.CharField(max_length=20)
    endereco = models.CharField(max_length=255, blank=True, null=True)
    cep = models.CharField(max_length=9, blank=True, null=True)
    # Conta de login do tutor (opcional: o abrigo pode cadastrar o adotante antes dele criar conta).
    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                   null=True, blank=True, related_name='tutor')

    class Meta:
        verbose_name_plural = "tutores"

    def __str__(self):
        return self.nome


class Abrigo(models.Model):
    """ONG ou protetor que cadastra animais para adoção."""

    nome = models.CharField(max_length=100)
    responsavel = models.CharField(max_length=100, blank=True, null=True)
    email = models.EmailField(unique=True)
    telefone = models.CharField(max_length=20)
    cep = models.CharField(max_length=9, blank=True, null=True)
    endereco = models.CharField(max_length=255, blank=True, null=True)
    foto_url = models.URLField("foto (endereço da imagem)", blank=True,
                               help_text="Logo ou foto do abrigo. No navegador: botão direito na imagem → "
                                         "\"Copiar endereço da imagem\".")
    descricao = models.TextField("sobre o abrigo", blank=True)
    # Conta de login de quem administra o abrigo.
    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                   null=True, blank=True, related_name='abrigo')

    def __str__(self):
        return self.nome
