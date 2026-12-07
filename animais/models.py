from datetime import date

from django.core.exceptions import ValidationError
from django.db import models

from tutores.models import Abrigo, Tutor


class Animal(models.Model):
    PORTE_CHOICES = [
        ('P', 'Pequeno'),
        ('M', 'Médio'),
        ('G', 'Grande'),
    ]

    ESPECIE_CHOICES = [
        ('cachorro', 'Cachorro'),
        ('gato', 'Gato'),
        ('outro', 'Outro'),
    ]

    STATUS_CHOICES = [
        ('disponivel', 'Disponível'),
        ('em_processo', 'Em processo'),
        ('adotado', 'Adotado'),
        ('inativo', 'Inativo'),
    ]

    nome = models.CharField(max_length=100)
    especie = models.CharField(max_length=20, choices=ESPECIE_CHOICES)
    raca = models.CharField(max_length=50, blank=True, null=True)
    idade = models.IntegerField(help_text="Idade em anos")
    porte = models.CharField(max_length=1, choices=PORTE_CHOICES)
    descricao = models.TextField(blank=True, null=True)
    cep = models.CharField(max_length=9, help_text="CEP de onde o animal se encontra")
    foto_url = models.URLField(blank=True, null=True)
    abrigo = models.ForeignKey(Abrigo, on_delete=models.SET_NULL, null=True, blank=True, related_name='animais')
    tutor = models.ForeignKey(Tutor, on_delete=models.SET_NULL, null=True, blank=True, related_name='animais')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='disponivel')

    class Meta:
        verbose_name_plural = "animais"

    def __str__(self):
        return f"{self.nome} ({self.especie})"


class Adocao(models.Model):
    """Registro de uma adoção: qual animal foi para qual tutor e quando."""

    animal = models.ForeignKey(Animal, on_delete=models.CASCADE, related_name='adocoes')
    tutor = models.ForeignKey(Tutor, on_delete=models.CASCADE, related_name='adocoes')
    data = models.DateField(default=date.today)
    observacoes = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name = "adoção"
        verbose_name_plural = "adoções"

    def clean(self):
        if self.data and self.data > date.today():
            raise ValidationError("A data da adoção não pode ser futura.")
        if self.animal_id and not self.pk and self.animal.status in ('adotado', 'inativo'):
            raise ValidationError("Este animal não está disponível para adoção.")

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Registrar a adoção também atualiza o animal.
        self.animal.status = 'adotado'
        self.animal.tutor = self.tutor
        self.animal.save()

    def __str__(self):
        return f"{self.animal.nome} adotado por {self.tutor.nome}"
