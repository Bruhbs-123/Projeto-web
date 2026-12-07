from django.db import models


class Tutor(models.Model):
    nome = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    telefone = models.CharField(max_length=20)
    endereco = models.CharField(max_length=255, blank=True, null=True)
    cep = models.CharField(max_length=9, blank=True, null=True)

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

    def __str__(self):
        return self.nome
